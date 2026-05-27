import hmac, hashlib, json, requests
from typing import Dict, Any, List

def _make_signature(secret: str, payload: Dict[str, Any]) -> str:
    body = json.dumps(payload, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return hmac.new(secret.encode('utf-8'), body, hashlib.sha256).hexdigest()

def deliver_webhooks(webhooks: List[Dict[str, Any]], event: Dict[str, Any], timeout: float = 2.5) -> Dict[str, Any]:
    """Entrega síncrona e simples. Em produção, use fila/worker.
    Retorna sumário de sucesso/falhas.
    """
    ok = 0
    fail = 0
    results = []
    for wh in webhooks:
        url = wh.get("url")
        secret = wh.get("secret", "")
        headers = {"Content-Type": "application/json"}
        if secret:
            sig = _make_signature(secret, event)
            headers["X-Webhook-Signature"] = sig
        try:
            r = requests.post(url, json=event, headers=headers, timeout=timeout)
            results.append({"url": url, "status": r.status_code})
            if 200 <= r.status_code < 300:
                ok += 1
            else:
                fail += 1
        except Exception as e:
            fail += 1
            results.append({"url": url, "error": str(e)})
    return {"delivered": ok, "failed": fail, "results": results}
