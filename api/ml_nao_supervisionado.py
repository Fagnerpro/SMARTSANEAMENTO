"""
Módulo O3 — Detecção de anomalias com Isolation Forest.

Suporta dois modos:
  Modo A — ground_truth: anomalias injetadas com labels conhecidos.
           Calcula Precision, Recall, F1 e delay de detecção.
  Modo B — operational: sem rótulos.
           Retorna taxa de alerta e distribuição de scores.

Persiste cada run em coleção ``anomalias_eventos`` (MongoDB).
Dispara webhooks com type ``anomaly.isolation_forest`` para registros detectados.
"""

import uuid
from datetime import timezone, datetime
from typing import Any, Dict, List, Optional

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

FEATURES_TELEMETRIA = ["pressure_bar", "battery_pct", "rssi_dbm", "snr_db"]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _extrair_features(registros: List[Dict]) -> np.ndarray:
    """Extrai matriz de features dos registros de telemetria."""
    rows = []
    for r in registros:
        row = [float(r.get(f, 0) or 0) for f in FEATURES_TELEMETRIA]
        rows.append(row)
    return np.array(rows, dtype=float)


def _classificacao_binaria(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """Precision, Recall, F1 binários (1 = anomalia)."""
    tp = int(np.sum((y_true == 1) & (y_pred == 1)))
    fp = int(np.sum((y_true == 0) & (y_pred == 1)))
    fn = int(np.sum((y_true == 1) & (y_pred == 0)))

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall    = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1        = (2 * precision * recall / (precision + recall)
                 if (precision + recall) > 0 else 0.0)
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def _delay_deteccao(registros: List[Dict], pred_labels: np.ndarray) -> Optional[float]:
    """
    Calcula delay médio de detecção (Modo A).

    Delay = diferença de timestamp entre o início de um evento anômalo
    (ground_truth_anomaly=True) e o primeiro ponto em que o modelo o detectou.
    Requer campo ``timestamp`` inteiro (Unix) nos registros.

    Retorna média dos delays em segundos, ou None se não calculável.
    """
    delays = []
    in_event = False
    event_start_ts = None

    for i, reg in enumerate(registros):
        gt = reg.get("ground_truth_anomaly", False)
        detected = pred_labels[i] == 1

        if gt and not in_event:
            in_event = True
            ts = reg.get("timestamp")
            event_start_ts = float(ts) if isinstance(ts, (int, float)) else None

        if in_event and detected and event_start_ts is not None:
            ts = reg.get("timestamp")
            if isinstance(ts, (int, float)):
                delays.append(float(ts) - event_start_ts)
            in_event = False
            event_start_ts = None

        if not gt:
            in_event = False
            event_start_ts = None

    return round(float(np.mean(delays)), 2) if delays else None


# ---------------------------------------------------------------------------
# função principal
# ---------------------------------------------------------------------------

def detectar_anomalias(
    registros: List[Dict],
    contamination: float = 0.1,
    random_state: int = 42,
    modo: str = "B",
    mongo_db=None,
    webhooks: Optional[List[Dict]] = None,
    dmc_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Executa Isolation Forest nos registros de telemetria.

    Args:
        registros: Lista de dicts com campos de telemetria.
        contamination: Fração esperada de anomalias (0–0.5).
        random_state: Seed para reprodutibilidade.
        modo: 'A' (ground truth disponível) ou 'B' (operacional).
        mongo_db: Conexão MongoDB para persistir em anomalias_eventos.
        webhooks: Lista de webhooks para disparar alertas.
        dmc_id: Filtro de DMC (opcional, para metadata).

    Returns:
        Dict com run_id, modo, predições, métricas e anomalias detectadas.
    """
    if not registros:
        return {"error": "Lista de registros vazia"}

    run_id = str(uuid.uuid4())
    now_iso = datetime.now(timezone.utc).isoformat()

    X = _extrair_features(registros)
    scaler = StandardScaler()
    X_s = scaler.fit_transform(X)

    modelo = IsolationForest(
        contamination=contamination,
        random_state=random_state,
        n_jobs=-1,
    )
    modelo.fit(X_s)

    # IsolationForest: -1 = anomalia, 1 = normal → converter para 0/1
    raw_pred = modelo.predict(X_s)
    pred_labels = np.where(raw_pred == -1, 1, 0)
    scores = modelo.decision_function(X_s)  # maior = mais normal

    n_anomalias = int(np.sum(pred_labels))
    taxa_alerta = round(n_anomalias / len(registros), 4)

    resultado: Dict[str, Any] = {
        "run_id": run_id,
        "created_at": now_iso,
        "modo": "A_ground_truth" if modo == "A" else "B_operational",
        "source": "isolation_forest",
        "dmc_id": dmc_id,
        "n_registros": len(registros),
        "n_anomalias_detectadas": n_anomalias,
        "taxa_alerta": taxa_alerta,
        "contamination": contamination,
        "random_state": random_state,
        "features": FEATURES_TELEMETRIA,
        "score_stats": {
            "mean": round(float(np.mean(scores)), 4),
            "min": round(float(np.min(scores)), 4),
            "max": round(float(np.max(scores)), 4),
        },
    }

    # Modo A — métricas com ground truth
    if modo == "A":
        gt_labels = np.array(
            [1 if r.get("ground_truth_anomaly") else 0 for r in registros]
        )
        resultado["metrics_snapshot"] = _classificacao_binaria(gt_labels, pred_labels)
        delay = _delay_deteccao(registros, pred_labels)
        resultado["delay_deteccao_medio_s"] = delay

    # Lista de registros detectados como anomalia
    anomalias_detectadas = []
    for i, reg in enumerate(registros):
        if pred_labels[i] == 1:
            entry = {
                "index": i,
                "dmc_id": reg.get("dmc_id"),
                "timestamp": reg.get("timestamp"),
                "pressure_bar": reg.get("pressure_bar"),
                "score": round(float(scores[i]), 4),
            }
            if modo == "A":
                entry["ground_truth"] = reg.get("ground_truth_anomaly")
            anomalias_detectadas.append(entry)

    resultado["anomalias"] = anomalias_detectadas

    # Persiste no MongoDB
    if mongo_db is not None:
        try:
            doc = {k: v for k, v in resultado.items() if k != "anomalias"}
            doc["webhook_dispatched"] = False
            mongo_db["anomalias_eventos"].insert_one(doc)
        except Exception as e:
            resultado["_registry_error"] = str(e)

    # Dispara webhooks para cada anomalia detectada
    if webhooks and anomalias_detectadas:
        try:
            from webhooks import deliver_webhooks
            event = {
                "type": "anomaly.isolation_forest",
                "run_id": run_id,
                "modo": resultado["modo"],
                "n_anomalias": n_anomalias,
                "taxa_alerta": taxa_alerta,
                "dmc_id": dmc_id,
            }
            wh_result = deliver_webhooks(webhooks, event)
            resultado["webhook_result"] = wh_result
            # Atualiza flag no MongoDB
            if mongo_db is not None:
                try:
                    mongo_db["anomalias_eventos"].update_one(
                        {"run_id": run_id},
                        {"$set": {"webhook_dispatched": True}},
                    )
                except Exception:
                    pass
        except Exception as e:
            resultado["webhook_error"] = str(e)

    return resultado


def listar_anomalias_eventos(
    mongo_db,
    dmc_id: Optional[str] = None,
    limit: int = 20,
) -> List[Dict]:
    """Retorna últimos registros de anomalias_eventos."""
    query = {}
    if dmc_id:
        query["dmc_id"] = dmc_id
    cursor = (
        mongo_db["anomalias_eventos"]
        .find(query, {"_id": 0})
        .sort("created_at", -1)
        .limit(limit)
    )
    return list(cursor)
