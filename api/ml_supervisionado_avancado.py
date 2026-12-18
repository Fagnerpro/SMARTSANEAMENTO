"""
Módulo O1 — Validação temporal e explicabilidade dos modelos supervisionados.

Implementa:
- TimeSeriesSplit para validação cruzada respeitando ordem cronológica
- permutation_importance para explicabilidade das features
- Registro de cada treino em coleção model_registry (MongoDB)
"""

import time
import uuid
from datetime import timezone, datetime
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import TimeSeriesSplit
from sklearn.preprocessing import StandardScaler

try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False


FEATURE_COLUMNS = [
    "ano", "populacao", "invest_agua", "invest_esgoto",
    "invest_total", "densidade_pop", "crescimento_pop",
]
INDICADORES = ["agua_pct", "esgoto_pct", "perda_pct"]

# Features para dados trimestrais reais da Saneago
FEATURE_COLUMNS_REAL = [
    "ano", "trimestre",
    "agua_populacao_mil", "agua_ligacoes_mil", "agua_extensao_km",
    "esgoto_populacao_mil", "esgoto_ligacoes_mil", "esgoto_extensao_km",
    # Lag features — valor do período anterior (tendência)
    "agua_indice_atd_lag1", "esgoto_indice_atd_lag1",
    # Delta — variação entre períodos (velocidade de mudança)
    "agua_indice_atd_delta", "esgoto_indice_atd_delta",
]
INDICADORES_REAL = {
    "agua_indice_atd": "agua_indice_atd",
    "esgoto_indice_atd": "esgoto_indice_atd",
}


def _mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    mask = y_true != 0
    if not mask.any():
        return 0.0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)


def _metricas(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    return {
        "r2": float(r2_score(y_true, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "mape": _mape(y_true, y_pred),
    }


def _build_model(model_name: str, random_state: int = 42) -> Any:
    if model_name == "linear":
        return LinearRegression()
    if model_name == "rf":
        return RandomForestRegressor(n_estimators=100, max_depth=10,
                                     random_state=random_state, n_jobs=-1)
    if model_name == "xgb":
        if not XGBOOST_AVAILABLE:
            raise ImportError("XGBoost não disponível. pip install xgboost")
        return xgb.XGBRegressor(n_estimators=100, max_depth=6,
                                 learning_rate=0.1, random_state=random_state,
                                 n_jobs=-1, verbosity=0)
    raise ValueError(f"Modelo desconhecido: {model_name}")


def treinar_com_validacao_temporal(
    df: pd.DataFrame,
    model_name: str = "rf",
    n_splits: int = 3,
    random_state: int = 42,
    mongo_db=None,
) -> Dict[str, Any]:
    """
    Treina modelos com TimeSeriesSplit e registra resultados no model_registry.

    Args:
        df: DataFrame com colunas de features e indicadores.
            Deve estar ordenado por 'ano' (crescente).
        model_name: 'linear', 'rf' ou 'xgb'.
        n_splits: Número de folds para TimeSeriesSplit.
        random_state: Seed para reprodutibilidade.
        mongo_db: Conexão MongoDB (opcional — se None, não persiste).

    Returns:
        Dicionário com métricas por fold, importâncias e run_id.
    """
    resultados: Dict[str, Any] = {
        "run_id": str(uuid.uuid4()),
        "model_name": model_name,
        "model_family": "supervised_regression",
        "n_splits": n_splits,
        "random_state": random_state,
        "validation": "time_series_split",
        "indicadores": {},
    }

    tscv = TimeSeriesSplit(n_splits=n_splits)

    for indicador in INDICADORES:
        if indicador not in df.columns:
            continue

        # Prepara features
        df_limpo = df.copy()
        for col in FEATURE_COLUMNS:
            if col not in df_limpo.columns:
                df_limpo[col] = 0

        X = df_limpo[FEATURE_COLUMNS].fillna(0).values
        y = df_limpo[indicador].fillna(0).values

        if len(y) < n_splits + 1:
            resultados["indicadores"][indicador] = {
                "aviso": f"Poucos pontos ({len(y)}) para {n_splits} folds — reduzindo para 2"
            }
            tscv_local = TimeSeriesSplit(n_splits=max(2, len(y) - 1))
        else:
            tscv_local = tscv

        scaler = StandardScaler()
        metricas_folds: List[Dict[str, float]] = []

        for fold, (train_idx, test_idx) in enumerate(tscv_local.split(X)):
            X_train, X_test = X[train_idx], X[test_idx]
            y_train, y_test = y[train_idx], y[test_idx]

            X_train_s = scaler.fit_transform(X_train)
            X_test_s = scaler.transform(X_test)

            modelo = _build_model(model_name, random_state)
            modelo.fit(X_train_s, y_train)
            y_pred = modelo.predict(X_test_s)

            fold_metrics = _metricas(y_test, y_pred)
            fold_metrics["fold"] = fold
            fold_metrics["train_size"] = len(train_idx)
            fold_metrics["test_size"] = len(test_idx)
            metricas_folds.append(fold_metrics)

        # Treina modelo final em todos os dados para permutation importance
        X_all_s = StandardScaler().fit_transform(X)
        modelo_final = _build_model(model_name, random_state)
        modelo_final.fit(X_all_s, y)

        perm = permutation_importance(
            modelo_final, X_all_s, y,
            n_repeats=10, random_state=random_state, n_jobs=-1,
        )
        importancias = {
            FEATURE_COLUMNS[i]: {
                "mean": round(float(perm.importances_mean[i]), 6),
                "std": round(float(perm.importances_std[i]), 6),
            }
            for i in range(len(FEATURE_COLUMNS))
        }

        # Médias entre folds
        metricas_medias = {
            k: round(float(np.mean([f[k] for f in metricas_folds])), 4)
            for k in ["r2", "rmse", "mae", "mape"]
        }

        resultados["indicadores"][indicador] = {
            "metricas_por_fold": metricas_folds,
            "metricas_media": metricas_medias,
            "permutation_importance": importancias,
            "n_pontos": int(len(y)),
        }

    resultados["features"] = FEATURE_COLUMNS
    resultados["created_at"] = datetime.now(timezone.utc).isoformat()
    resultados["tempo_execucao_s"] = None  # preenchido abaixo após medir

    # Persiste no MongoDB se disponível
    if mongo_db is not None:
        try:
            doc = {k: v for k, v in resultados.items()}
            mongo_db["model_registry"].insert_one(doc)
        except Exception as e:
            resultados["_registry_error"] = str(e)

    return resultados


def carregar_df_trimestrais(mongo_db) -> pd.DataFrame:
    """Converte dados_operacionais_trimestrais para DataFrame flat.
    Ordenação OBRIGATÓRIA por (ano, trimestre) — nunca por 'periodo' (string alfanumérica).
    '12M2019' vem antes de '3M2019' alfabeticamente, o que quebraria o TimeSeriesSplit.
    """
    docs = list(
        mongo_db["dados_operacionais_trimestrais"]
        .find({}, {"_id": 0})
        .sort([("ano", 1), ("trimestre", 1)])   # cronológico: Q1 2019 → Q1 2026
    )
    if not docs:
        return pd.DataFrame()
    rows = []
    for d in docs:
        rows.append({
            "periodo": d.get("periodo"),
            "ano": d.get("ano"),
            "trimestre": d.get("trimestre"),
            "agua_indice_atd": d.get("agua", {}).get("indice_atendimento_pct", 0),
            "agua_populacao_mil": d.get("agua", {}).get("populacao_atendida_mil", 0),
            "agua_ligacoes_mil": d.get("agua", {}).get("ligacoes_mil", 0),
            "agua_extensao_km": d.get("agua", {}).get("extensao_rede_km", 0),
            "esgoto_indice_atd": d.get("esgoto", {}).get("indice_atendimento_pct", 0),
            "esgoto_populacao_mil": d.get("esgoto", {}).get("populacao_atendida_mil", 0),
            "esgoto_ligacoes_mil": d.get("esgoto", {}).get("ligacoes_mil", 0),
            "esgoto_extensao_km": d.get("esgoto", {}).get("extensao_rede_km", 0),
        })
    df = pd.DataFrame(rows)

    # Adiciona lag features (valor do trimestre anterior)
    df["agua_indice_atd_lag1"]   = df["agua_indice_atd"].shift(1)
    df["esgoto_indice_atd_lag1"] = df["esgoto_indice_atd"].shift(1)
    # Delta (variação trimestral)
    df["agua_indice_atd_delta"]   = df["agua_indice_atd"].diff()
    df["esgoto_indice_atd_delta"] = df["esgoto_indice_atd"].diff()
    # Remove primeira linha (sem lag disponível)
    df = df.dropna().reset_index(drop=True)

    return df


def treinar_com_dados_reais(
    mongo_db,
    model_name: str = "rf",
    n_splits: int = 5,
    random_state: int = 42,
) -> Dict[str, Any]:
    """
    Treina com dados trimestrais reais da Saneago (dados_operacionais_trimestrais).
    Usa 29 registros (3M2019-3M2026) com features reais: populacao, ligacoes, extensao_rede.
    """
    df = carregar_df_trimestrais(mongo_db)
    if df.empty:
        return {"error": "Nenhum dado em dados_operacionais_trimestrais"}

    resultados: Dict[str, Any] = {
        "run_id": str(uuid.uuid4()),
        "model_name": model_name,
        "model_family": "supervised_regression",
        "fonte": "dados_operacionais_trimestrais",
        "n_splits": n_splits,
        "random_state": random_state,
        "validation": "time_series_split",
        "n_registros": len(df),
        "indicadores": {},
    }

    tscv = TimeSeriesSplit(n_splits=n_splits)

    for indicador in ["agua_indice_atd", "esgoto_indice_atd"]:
        X = df[FEATURE_COLUMNS_REAL].fillna(0).values
        y = df[indicador].fillna(0).values

        scaler = StandardScaler()
        metricas_folds: List[Dict[str, float]] = []

        for fold, (train_idx, test_idx) in enumerate(tscv.split(X)):
            X_train, X_test = X[train_idx], X[test_idx]
            y_train, y_test = y[train_idx], y[test_idx]

            if len(y_test) < 2:
                m = _metricas(y_test, _build_model(model_name, random_state)
                              .fit(scaler.fit_transform(X_train), y_train)
                              .predict(scaler.transform(X_test)))
            else:
                m = _metricas(y_test, _build_model(model_name, random_state)
                              .fit(scaler.fit_transform(X_train), y_train)
                              .predict(scaler.transform(X_test)))
            m["fold"] = fold
            m["train_size"] = len(train_idx)
            m["test_size"] = len(test_idx)
            metricas_folds.append(m)

        # Modelo final em todos os dados
        X_all_s = StandardScaler().fit_transform(X)
        modelo_final = _build_model(model_name, random_state)
        modelo_final.fit(X_all_s, y)

        perm = permutation_importance(
            modelo_final, X_all_s, y,
            n_repeats=10, random_state=random_state, n_jobs=-1,
        )
        importancias = {
            FEATURE_COLUMNS_REAL[i]: {
                "mean": round(float(perm.importances_mean[i]), 6),
                "std": round(float(perm.importances_std[i]), 6),
            }
            for i in range(len(FEATURE_COLUMNS_REAL))
        }

        metricas_medias = {
            k: round(float(np.nanmean([f[k] for f in metricas_folds])), 4)
            for k in ["r2", "rmse", "mae", "mape"]
        }

        resultados["indicadores"][indicador] = {
            "metricas_por_fold": metricas_folds,
            "metricas_media": metricas_medias,
            "permutation_importance": importancias,
            "n_pontos": int(len(y)),
        }

    resultados["features"] = FEATURE_COLUMNS_REAL
    resultados["created_at"] = datetime.now(timezone.utc).isoformat()

    if mongo_db is not None:
        try:
            doc = {k: v for k, v in resultados.items()}
            mongo_db["model_registry"].insert_one(doc)
        except Exception as e:
            resultados["_registry_error"] = str(e)

    return resultados


def listar_model_registry(
    mongo_db,
    model_name: Optional[str] = None,
    limit: int = 10,
) -> List[Dict]:
    """Retorna últimos registros do model_registry."""
    query = {}
    if model_name:
        query["model_name"] = model_name

    cursor = (
        mongo_db["model_registry"]
        .find(query, {"_id": 0})
        .sort("created_at", -1)
        .limit(limit)
    )
    return list(cursor)
