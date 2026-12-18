import json
import types
import builtins
import importlib
import os
import sys

import pytest
import mongomock

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "api")))
# Credenciais só de teste, definidas antes de importar a API (não existe senha padrão).
os.environ.setdefault("ADMIN_PASSWORD", "senha-de-teste-local")
os.environ.setdefault("JWT_SECRET_KEY", "chave-jwt-de-teste-com-mais-de-32-bytes")
import app as api_app
SENHA_TESTE = os.environ["ADMIN_PASSWORD"]

def seed_dados_operacionais(db):
    db["dados_operacionais"].delete_many({})
    db["dados_operacionais"].insert_many([
        {"ano": 2019, "periodo": "12M", "agua":{"indice_atendimento_percentual":0.97}, "esgoto":{"indice_atendimento_percentual":0.82}, "indice_perda_agua":28.5, "populacao":6000000},
        {"ano": 2020, "periodo": "12M", "agua":{"indice_atendimento_percentual":0.975}, "esgoto":{"indice_atendimento_percentual":0.835}, "indice_perda_agua":27.9, "populacao":6050000},
        {"ano": 2021, "periodo": "12M", "agua":{"indice_atendimento_percentual":0.98}, "esgoto":{"indice_atendimento_percentual":0.85}, "indice_perda_agua":27.2, "populacao":6100000},
        {"ano": 2022, "periodo": "12M", "agua":{"indice_atendimento_percentual":0.985}, "esgoto":{"indice_atendimento_percentual":0.865}, "indice_perda_agua":26.4, "populacao":6150000},
        {"ano": 2023, "periodo": "12M", "agua":{"indice_atendimento_percentual":0.988}, "esgoto":{"indice_atendimento_percentual":0.875}, "indice_perda_agua":25.9, "populacao":6200000},
        {"ano": 2024, "periodo": "12M", "agua":{"indice_atendimento_percentual":0.99}, "esgoto":{"indice_atendimento_percentual":0.885}, "indice_perda_agua":25.2, "populacao":6250000},
    ])

@pytest.fixture(scope="session")
def client():
    api_app.db = mongomock.MongoClient()["saneamento_test"]
    seed_dados_operacionais(api_app.db)
    # RATELIMIT_ENABLED=False desativa flask-limiter em testes
    api_app.app.config.update(TESTING=True, RATELIMIT_ENABLED=False)
    with api_app.app.test_client() as c:
        yield c

@pytest.fixture(scope="session")
def auth_headers(client):
    r = client.post("/api/login", json={"username":"admin","password":SENHA_TESTE})
    assert r.status_code == 200, f"Login falhou: {r.data}"
    token = r.get_json().get("access_token")
    assert token, "Token não retornado"
    return {"Authorization": f"Bearer {token}"}

def test_health_ok(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.get_json()
    assert data["status"] == "ok"
    assert "uptime_sec" in data

def test_login_ok(client):
    r = client.post("/api/login", json={"username":"admin","password":SENHA_TESTE})
    assert r.status_code == 200
    token = r.get_json().get("access_token")
    assert token

_WEBHOOK_TEST_URL = "https://webhook.example.com/test"

def test_rota_protegida_exige_token(client):
    r = client.post("/api/webhooks", json={"url": _WEBHOOK_TEST_URL, "secret":"abc"})
    assert r.status_code == 401

def test_importar_telemetria_e_insercao(client, auth_headers, monkeypatch):
    # mock de requests.post para evitar chamadas externas
    import webhooks as wh

    calls = []
    def fake_post(url, json=None, headers=None, timeout=None):
        calls.append((url, json))
        class R: status_code = 200
        return R()

    monkeypatch.setattr("webhooks.requests.post", fake_post)

    # registra webhook de teste (URL externa válida)
    r_wh = client.post("/api/webhooks", json={"url": _WEBHOOK_TEST_URL, "secret":"abc"}, headers=auth_headers)
    assert r_wh.status_code == 200

    payload = {
        "registros":[
            {"timestamp": 1730937600, "dmc_id":"DMC-TEST-01","pressure_bar":0.3,"battery_pct":80,"rssi_dbm":-110,"snr_db":6.1,"fw_ver":"1.0","status":"OK"},
            {"timestamp": 1730937600, "dmc_id":"DMC-TEST-02","pressure_bar":3.5,"battery_pct":85,"rssi_dbm":-108,"snr_db":7.0,"fw_ver":"1.0","status":"OK"}
        ]
    }
    r = client.post("/api/importar_telemetria", json=payload, headers=auth_headers)
    assert r.status_code == 200
    data = r.get_json()
    assert data["inseridos"] == 2
    # deve ter disparado 1 webhook (anomalia em 0.3 bar)
    assert len(calls) == 1
    assert calls[0][0] == _WEBHOOK_TEST_URL

def test_dados_historicos_seed(client):
    r = client.get("/api/dados_historicos?periodo=12M")
    assert r.status_code == 200
    j = r.get_json()
    assert "anos" in j and len(j["anos"]) >= 1


# ──────────────────────────────────────────────────────────────────────────────
# Webhook – validação de URL (SSRF)
# ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("bad_url", [
    "http://localhost/hook",
    "http://127.0.0.1/hook",
    "http://192.168.1.1/hook",
    "http://10.0.0.1/hook",
    "http://172.20.0.5/hook",
    "http://169.254.169.254/latest/meta-data/",
    "ftp://evil.com/hook",
])
def test_webhook_rejeita_urls_internas(client, auth_headers, bad_url):
    r = client.post("/api/webhooks", json={"url": bad_url}, headers=auth_headers)
    assert r.status_code == 400, f"URL indevida aceita: {bad_url}"


def test_webhook_aceita_url_valida(client, auth_headers):
    r = client.post(
        "/api/webhooks",
        json={"url": "https://hooks.example.org/notify", "secret": "x"},
        headers=auth_headers,
    )
    assert r.status_code == 200


# ──────────────────────────────────────────────────────────────────────────────
# Investimentos – CRUD completo
# ──────────────────────────────────────────────────────────────────────────────

def test_investimento_criar_e_listar(client, auth_headers):
    r = client.post(
        "/api/investimentos",
        json={"ano": 2030, "invest_agua": 1_000_000, "invest_esgoto": 800_000},
        headers=auth_headers,
    )
    assert r.status_code == 200
    data = r.get_json()
    assert data["invest_total"] == 1_800_000

    r2 = client.get("/api/investimentos?periodo=12M")
    assert r2.status_code == 200
    anos = [i["ano"] for i in r2.get_json()["investimentos"]]
    assert 2030 in anos


def test_investimento_negativo_rejeitado(client, auth_headers):
    r = client.post(
        "/api/investimentos",
        json={"ano": 2031, "invest_agua": -500, "invest_esgoto": 100},
        headers=auth_headers,
    )
    assert r.status_code == 400


def test_investimento_deletar(client, auth_headers):
    client.post(
        "/api/investimentos",
        json={"ano": 2099, "invest_agua": 1, "invest_esgoto": 1},
        headers=auth_headers,
    )
    r = client.delete("/api/investimentos/2099", headers=auth_headers)
    assert r.status_code == 200

    r2 = client.delete("/api/investimentos/2099", headers=auth_headers)
    assert r2.status_code == 404


# ──────────────────────────────────────────────────────────────────────────────
# inserir_dados – whitelist de campos
# ──────────────────────────────────────────────────────────────────────────────

def test_inserir_dados_campo_arbitrario_ignorado(client, auth_headers):
    # Usa ano fora do range de seed para não contaminar outros testes
    r = client.post(
        "/api/inserir_dados",
        json={
            "ano": 2088,
            "periodo": "12M",
            "agua": {"indice_atendimento_percentual": 0.995},
            "esgoto": {"indice_atendimento_percentual": 0.90},
            "campo_malicioso": "injecao",
        },
        headers=auth_headers,
    )
    assert r.status_code == 200
    # Verifica no banco que o campo arbitrário não foi salvo
    doc = api_app.db["dados_operacionais"].find_one({"ano": 2088, "periodo": "12M"})
    assert doc is not None
    assert "campo_malicioso" not in doc


def test_inserir_dados_sem_ano_retorna_400(client, auth_headers):
    r = client.post("/api/inserir_dados", json={"periodo": "12M"}, headers=auth_headers)
    assert r.status_code == 400


# ──────────────────────────────────────────────────────────────────────────────
# Previsões futuras – estrutura da resposta
# ──────────────────────────────────────────────────────────────────────────────

def test_previsoes_futuras_estrutura(client):
    r = client.get("/api/previsoes_futuras?periodo=12M&anos_futuros=3")
    assert r.status_code == 200
    j = r.get_json()
    assert "historico" in j and "previsoes" in j
    assert len(j["previsoes"]["anos"]) == 3
    assert len(j["previsoes"]["agua_cobertura"]) == 3


def test_previsoes_futuras_limite_anos(client):
    # 999 deve ser clampado para 30
    r = client.get("/api/previsoes_futuras?anos_futuros=999")
    assert r.status_code == 200
    j = r.get_json()
    assert len(j["previsoes"]["anos"]) <= 30


# ──────────────────────────────────────────────────────────────────────────────
# Previsão de pressão – endpoint LSTM / fallback
# ──────────────────────────────────────────────────────────────────────────────

def test_previsao_pressao_sem_dados_retorna_404(client):
    r = client.get("/api/previsao_pressao/DMC-INEXISTENTE")
    assert r.status_code == 404


def test_previsao_pressao_com_dados_retorna_previsoes(client, auth_headers, monkeypatch):
    # Bloqueia TensorFlow em testes: evita o access violation do TF+Windows no cleanup
    monkeypatch.setitem(sys.modules, "tensorflow", None)

    # Insere leituras de pressão para um DMC de teste
    from time_utils import isoformat_z, utc_now
    from datetime import timedelta

    registros = [
        {
            "timestamp": isoformat_z(utc_now() - timedelta(hours=i)),
            "dmc_id": "DMC-PRESS-TST",
            "pressure_bar": 3.0 + (i % 5) * 0.1,
            "battery_pct": 90,
            "rssi_dbm": -110,
            "snr_db": 6.0,
            "fw_ver": "1.0",
            "status": "OK",
            "anomaly_flag": False,
            "anomaly_reason": None,
        }
        for i in range(20)
    ]
    api_app.db["telemetria_pressao"].insert_many(registros)

    # Remove modelos_lstm do cache de módulos para que reimporte com TF bloqueado
    monkeypatch.delitem(sys.modules, "modelos_lstm", raising=False)

    r = client.get("/api/previsao_pressao/DMC-PRESS-TST?passos=3&janela=5")
    assert r.status_code == 200
    j = r.get_json()
    assert j["n_passos"] == 3
    assert len(j["previsoes"]) == 3
    assert j["metodo"] in ("lstm", "media_movel")
    assert all(p >= 0 for p in j["previsoes"])


def test_login_rejeita_senha_padrao_antiga(client):
    """admin123 não pode mais funcionar como senha padrão."""
    r = client.post("/api/login", json={"username": "admin", "password": "admin123"})
    assert r.status_code == 401


def test_login_rejeita_senha_nao_texto(client):
    r = client.post("/api/login", json={"username": "admin", "password": 123})
    assert r.status_code == 401
