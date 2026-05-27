from datetime import datetime
from typing import Any, Dict, List

from time_utils import isoformat_z, utc_from_timestamp, utc_now


def validar_registro(reg: Dict[str, Any]) -> bool:
    """Valida campos mínimos do payload de telemetria."""
    campos = [
        "timestamp",
        "dmc_id",
        "pressure_bar",
        "battery_pct",
        "rssi_dbm",
        "snr_db",
        "fw_ver",
        "status",
    ]
    return all(campo in reg for campo in campos)


def enriquecer_registro(reg: Dict[str, Any]) -> Dict[str, Any]:
    """Enriquece o registro com flags de anomalia e timestamp normalizado."""
    try:
        pressao = float(reg.get("pressure_bar", 0))
    except Exception:
        pressao = 0.0

    anomaly = False
    motivo = None
    if pressao < 0.5:
        anomaly = True
        motivo = "Queda súbita/baixa pressão"
    if reg.get("status") not in ("OK", "WARN"):
        anomaly = True
        motivo = motivo or "Status não-OK"

    reg["anomaly_flag"] = anomaly
    reg["anomaly_reason"] = motivo

    ts = reg.get("timestamp")
    if isinstance(ts, (int, float)):
        reg["timestamp"] = isoformat_z(utc_from_timestamp(ts))
    elif isinstance(ts, str):
        try:
            iso_candidate = ts.replace("Z", "+00:00") if ts.endswith("Z") else ts
            datetime.fromisoformat(iso_candidate)
        except Exception:
            reg["timestamp"] = isoformat_z(utc_now())
    else:
        reg["timestamp"] = isoformat_z(utc_now())

    return reg


def processar_dados_telemetria(payload: Dict[str, Any], mongo_db) -> Dict[str, Any]:
    """Processa e armazena dados de telemetria no MongoDB."""
    if not isinstance(payload, dict):
        raise ValueError("Payload inválido: esperado objeto JSON.")

    registros: List[Dict[str, Any]] = payload.get("registros", [])
    if not isinstance(registros, list) or not registros:
        raise ValueError("Lista 'registros' vazia ou ausente.")

    coll = mongo_db["telemetria_pressao"]
    webhooks_coll = mongo_db["webhooks"]
    webhooks = list(webhooks_coll.find({}))

    inseridos = 0
    erros = 0

    for reg in registros:
        try:
            if not validar_registro(reg):
                erros += 1
                continue

            doc = enriquecer_registro(reg)
            coll.insert_one(doc)
            inseridos += 1

            if doc.get("anomaly_flag") and webhooks:
                from webhooks import deliver_webhooks

                event = {
                    "type": "telemetry.anomaly",
                    "dmc_id": doc.get("dmc_id"),
                    "pressure_bar": doc.get("pressure_bar"),
                    "status": doc.get("status"),
                    "anomaly_reason": doc.get("anomaly_reason"),
                }
                deliver_webhooks(webhooks, event)
        except Exception:
            erros += 1

    return {"message": "Importação concluída", "inseridos": inseridos, "erros": erros}
