from datetime import datetime
from typing import List, Dict, Any

def validar_registro(reg: Dict[str, Any]) -> bool:
    """Valida campos mínimos do payload de telemetria."""
    campos = [
        'timestamp', 'dmc_id', 'pressure_bar', 'battery_pct',
        'rssi_dbm', 'snr_db', 'fw_ver', 'status'
    ]
    return all(k in reg for k in campos)

def enriquecer_registro(reg: Dict[str, Any]) -> Dict[str, Any]:
    """Enriquece com flags de anomalia simples (estatística rápida)."""
    try:
        p = float(reg.get('pressure_bar', 0))
    except Exception:
        p = 0.0
    anomaly = False
    motivo = None
    if p < 0.5:
        anomaly = True
        motivo = 'Queda súbita/baixa pressão'
    if reg.get('status') not in ('OK','WARN'):
        anomaly = True
        motivo = motivo or 'Status não-OK'
    reg['anomaly_flag'] = anomaly
    reg['anomaly_reason'] = motivo
    # Normaliza timestamp para ISO8601
    ts = reg.get('timestamp')
    if isinstance(ts, (int, float)):
        reg['timestamp'] = datetime.utcfromtimestamp(ts).isoformat() + 'Z'
    elif isinstance(ts, str):
        try:
            # tenta parsear; se já for ISO mantém
            datetime.fromisoformat(ts.replace('Z',''))
        except Exception:
            reg['timestamp'] = datetime.utcnow().isoformat() + 'Z'
    else:
        reg['timestamp'] = datetime.utcnow().isoformat() + 'Z'
    return reg

def processar_dados_telemetria(payload: Dict[str, Any], mongo_db) -> Dict[str, Any]:
    """Processa e armazena dados de telemetria no Mongo."""
    if not isinstance(payload, dict):
        raise ValueError("Payload inválido: esperado objeto JSON.")
    registros: List[Dict[str, Any]] = payload.get('registros', [])
    if not isinstance(registros, list) or not registros:
        raise ValueError("Lista 'registros' vazia ou ausente.")

    coll = mongo_db['telemetria_pressao']
    webhooks_coll = mongo_db['webhooks']
    ok = 0
    erros = 0
    
    # Busca webhooks registrados
    webhooks = list(webhooks_coll.find({}))
    
    for reg in registros:
        try:
            if not validar_registro(reg):
                erros += 1
                continue
            doc = enriquecer_registro(reg)
            coll.insert_one(doc)
            ok += 1
            
            # Dispara webhook se houver anomalia
            if doc.get('anomaly_flag'):
                from webhooks import deliver_webhooks
                event = {
                    "type": "telemetry.anomaly",
                    "dmc_id": doc.get('dmc_id'),
                    "pressure_bar": doc.get('pressure_bar'),
                    "status": doc.get('status'),
                    "anomaly_reason": doc.get('anomaly_reason')
                }
                if webhooks:
                    deliver_webhooks(webhooks, event)
        except Exception:
            erros += 1
    return {"message": "Importação concluída", "inseridos": ok, "erros": erros}
