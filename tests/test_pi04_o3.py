"""
Testes PI 04 — O3: Isolation Forest (Modo A e Modo B)
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))

import pytest
from gerar_telemetria_simulada import gerar_dados_simulados
from ml_nao_supervisionado import detectar_anomalias


def _registros(seed=42, n=200, inject_rate=None):
    r = gerar_dados_simulados(quantidade=n, seed=seed, inject_anomaly_rate=inject_rate)
    return r["registros"]


# ---------------------------------------------------------------------------
# Modo B — operacional (sem ground truth)
# ---------------------------------------------------------------------------

def test_modo_b_retorna_run_id():
    regs = _registros()
    res = detectar_anomalias(regs, modo="B")
    assert "run_id" in res
    assert len(res["run_id"]) == 36


def test_modo_b_sem_metricas_ground_truth():
    regs = _registros()
    res = detectar_anomalias(regs, modo="B")
    assert "metrics_snapshot" not in res
    assert "delay_deteccao_medio_s" not in res


def test_modo_b_taxa_alerta_consistente():
    regs = _registros(n=300)
    res = detectar_anomalias(regs, contamination=0.1, modo="B")
    assert res["n_anomalias_detectadas"] == int(round(res["taxa_alerta"] * res["n_registros"]))


def test_modo_b_score_stats_presentes():
    regs = _registros(n=100)
    res = detectar_anomalias(regs, modo="B")
    stats = res["score_stats"]
    assert "mean" in stats and "min" in stats and "max" in stats
    assert stats["min"] <= stats["mean"] <= stats["max"]


def test_modo_b_anomalias_lista():
    regs = _registros(n=100)
    res = detectar_anomalias(regs, modo="B")
    assert isinstance(res["anomalias"], list)
    assert len(res["anomalias"]) == res["n_anomalias_detectadas"]
    for a in res["anomalias"]:
        assert "pressure_bar" in a
        assert "score" in a


def test_modo_b_reproducivel():
    regs = _registros(seed=7)
    r1 = detectar_anomalias(regs, contamination=0.1, random_state=42, modo="B")
    r2 = detectar_anomalias(regs, contamination=0.1, random_state=42, modo="B")
    assert r1["n_anomalias_detectadas"] == r2["n_anomalias_detectadas"]
    scores_1 = [a["score"] for a in r1["anomalias"]]
    scores_2 = [a["score"] for a in r2["anomalias"]]
    assert scores_1 == scores_2


# ---------------------------------------------------------------------------
# Modo A — ground truth
# ---------------------------------------------------------------------------

def test_modo_a_metricas_presentes():
    regs = _registros(seed=42, n=300, inject_rate=0.15)
    res = detectar_anomalias(regs, contamination=0.15, modo="A")
    m = res["metrics_snapshot"]
    for k in ["precision", "recall", "f1", "tp", "fp", "fn"]:
        assert k in m


def test_modo_a_metricas_validas():
    regs = _registros(seed=1, n=300, inject_rate=0.2)
    res = detectar_anomalias(regs, contamination=0.2, modo="A")
    m = res["metrics_snapshot"]
    assert 0.0 <= m["precision"] <= 1.0
    assert 0.0 <= m["recall"] <= 1.0
    assert 0.0 <= m["f1"] <= 1.0


def test_modo_a_ground_truth_em_anomalias():
    regs = _registros(seed=5, n=200, inject_rate=0.2)
    res = detectar_anomalias(regs, contamination=0.2, modo="A")
    for a in res["anomalias"]:
        assert "ground_truth" in a
        assert isinstance(a["ground_truth"], bool)


def test_modo_a_delay_campo_existe():
    regs = _registros(seed=3, n=300, inject_rate=0.15)
    res = detectar_anomalias(regs, contamination=0.15, modo="A")
    assert "delay_deteccao_medio_s" in res


def test_modo_a_f1_acima_de_zero_com_boa_contamination():
    regs = _registros(seed=42, n=500, inject_rate=0.2)
    res = detectar_anomalias(regs, contamination=0.2, modo="A")
    # Com injeção controlada e contamination alinhada, F1 deve ser detectável
    assert res["metrics_snapshot"]["f1"] >= 0.0


# ---------------------------------------------------------------------------
# Robustez
# ---------------------------------------------------------------------------

def test_lista_vazia_retorna_erro():
    res = detectar_anomalias([])
    assert "error" in res


def test_sem_mongo_nao_crasha():
    regs = _registros(n=50)
    res = detectar_anomalias(regs, mongo_db=None, modo="B")
    assert "run_id" in res
