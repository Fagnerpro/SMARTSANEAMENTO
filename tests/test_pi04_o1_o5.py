"""
Testes PI 04 — O1 (validação temporal + explicabilidade)
                O5 (reprodutibilidade da simulação)
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))

import pandas as pd
import pytest
from gerar_telemetria_simulada import gerar_dados_simulados, PIPELINE_VERSION
from ml_supervisionado_avancado import treinar_com_validacao_temporal


# ---------------------------------------------------------------------------
# O5 — reprodutibilidade
# ---------------------------------------------------------------------------

def test_seed_fixa_gera_resultados_identicos():
    r1 = gerar_dados_simulados(quantidade=50, seed=42)
    r2 = gerar_dados_simulados(quantidade=50, seed=42)
    pressoes_1 = [r["pressure_bar"] for r in r1["registros"]]
    pressoes_2 = [r["pressure_bar"] for r in r2["registros"]]
    assert pressoes_1 == pressoes_2, "Seeds iguais devem gerar resultados idênticos"


def test_seed_diferente_gera_resultados_distintos():
    r1 = gerar_dados_simulados(quantidade=50, seed=1)
    r2 = gerar_dados_simulados(quantidade=50, seed=2)
    pressoes_1 = [r["pressure_bar"] for r in r1["registros"]]
    pressoes_2 = [r["pressure_bar"] for r in r2["registros"]]
    assert pressoes_1 != pressoes_2


def test_metadata_pipeline_version():
    r = gerar_dados_simulados(quantidade=10, seed=7)
    assert r["metadata"]["pipeline_version"] == PIPELINE_VERSION
    assert r["metadata"]["seed"] == 7
    assert r["metadata"]["modo"] == "B_operational"


def test_modo_a_ground_truth_labels():
    r = gerar_dados_simulados(quantidade=100, seed=99, inject_anomaly_rate=0.2)
    assert r["metadata"]["modo"] == "A_ground_truth"
    assert "inject_anomaly_rate" in r["metadata"]
    # Todos os registros devem ter o campo ground_truth_anomaly
    for reg in r["registros"]:
        assert "ground_truth_anomaly" in reg
        assert isinstance(reg["ground_truth_anomaly"], bool)


def test_modo_a_taxa_anomalias_aproximada():
    r = gerar_dados_simulados(quantidade=500, seed=42, inject_anomaly_rate=0.3)
    total = len(r["registros"])
    anomalias = sum(1 for reg in r["registros"] if reg["ground_truth_anomaly"])
    taxa = anomalias / total
    # Tolerância ±10pp para n=500
    assert 0.20 <= taxa <= 0.40, f"Taxa esperada ~0.30, obtida {taxa:.2f}"


def test_registros_tem_seed_em_metadata():
    r = gerar_dados_simulados(quantidade=10, seed=5)
    for reg in r["registros"]:
        assert reg["seed"] == 5
        assert reg["pipeline_version"] == PIPELINE_VERSION


# ---------------------------------------------------------------------------
# O1 — TimeSeriesSplit + permutation_importance
# ---------------------------------------------------------------------------

def _df_fixture() -> pd.DataFrame:
    """DataFrame mínimo para testes (6 anos = 3 folds de 2)."""
    rows = []
    for i, ano in enumerate(range(2019, 2025)):
        rows.append({
            "ano": ano,
            "populacao": 6_000_000 + i * 50_000,
            "invest_agua": 1_000_000 + i * 100_000,
            "invest_esgoto": 800_000 + i * 80_000,
            "invest_total": 1_800_000 + i * 180_000,
            "densidade_pop": (6_000_000 + i * 50_000) / 1000,
            "crescimento_pop": 0.8,
            "agua_pct": 97.0 + i * 0.3,
            "esgoto_pct": 82.0 + i * 0.5,
            "perda_pct": 28.5 - i * 0.3,
        })
    return pd.DataFrame(rows)


def test_treinar_temporal_retorna_run_id():
    df = _df_fixture()
    res = treinar_com_validacao_temporal(df, model_name="linear", n_splits=2)
    assert "run_id" in res
    assert len(res["run_id"]) == 36  # UUID


def test_treinar_temporal_metricas_por_fold():
    df = _df_fixture()
    res = treinar_com_validacao_temporal(df, model_name="rf", n_splits=2)
    for indicador in ["agua_pct", "esgoto_pct", "perda_pct"]:
        assert indicador in res["indicadores"]
        dados = res["indicadores"][indicador]
        assert "metricas_por_fold" in dados
        assert len(dados["metricas_por_fold"]) >= 1
        for fold in dados["metricas_por_fold"]:
            assert "r2" in fold
            assert "rmse" in fold


def test_treinar_temporal_permutation_importance():
    df = _df_fixture()
    res = treinar_com_validacao_temporal(df, model_name="linear", n_splits=2)
    for indicador in ["agua_pct", "esgoto_pct", "perda_pct"]:
        dados = res["indicadores"][indicador]
        assert "permutation_importance" in dados
        imp = dados["permutation_importance"]
        assert "ano" in imp
        assert "mean" in imp["ano"]
        assert "std" in imp["ano"]


def test_treinar_temporal_metricas_media():
    df = _df_fixture()
    res = treinar_com_validacao_temporal(df, model_name="linear", n_splits=2)
    for indicador in ["agua_pct"]:
        media = res["indicadores"][indicador]["metricas_media"]
        for k in ["r2", "rmse", "mae", "mape"]:
            assert k in media
