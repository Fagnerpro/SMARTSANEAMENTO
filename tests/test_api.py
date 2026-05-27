import json
import types
import builtins
import importlib
import os
import sys

import pytest
import mongomock

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "api")))
import app as api_app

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
    api_app.app.config.update(TESTING=True)
    with api_app.app.test_client() as c:
        yield c

@pytest.fixture()
def auth_headers(client):
    r = client.post("/api/login", json={"username":"admin","password":"admin123"})
    token = r.get_json().get("access_token")
    return {"Authorization": f"Bearer {token}"}

def test_health_ok(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.get_json()
    assert data["status"] == "ok"
    assert "uptime_sec" in data

def test_login_ok(client):
    r = client.post("/api/login", json={"username":"admin","password":"admin123"})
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
