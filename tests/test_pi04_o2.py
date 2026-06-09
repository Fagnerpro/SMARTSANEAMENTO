"""
Testes PI 04 — O2: K-Means + PCA
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))

from ml_clusterizacao import gerar_unidades_sinteticas, treinar_kmeans, FEATURES_UNIDADES


# ---------------------------------------------------------------------------
# Gerador de unidades sintéticas
# ---------------------------------------------------------------------------

def test_gerador_retorna_quantidade_correta():
    uns = gerar_unidades_sinteticas(n_unidades=40, seed=42)
    assert len(uns) == 40


def test_gerador_campos_obrigatorios():
    uns = gerar_unidades_sinteticas(n_unidades=8, seed=1)
    for u in uns:
        for f in FEATURES_UNIDADES:
            assert f in u, f"Campo '{f}' ausente"
        assert "unidade_id" in u
        assert "perfil" in u


def test_gerador_perfis_distintos():
    uns = gerar_unidades_sinteticas(n_unidades=20, seed=99)
    perfis = set(u["perfil"] for u in uns)
    assert len(perfis) >= 2, "Deve haver pelo menos 2 perfis distintos"


def test_gerador_reproducivel():
    uns1 = gerar_unidades_sinteticas(n_unidades=16, seed=7)
    uns2 = gerar_unidades_sinteticas(n_unidades=16, seed=7)
    ids1 = [u["unidade_id"] for u in uns1]
    ids2 = [u["unidade_id"] for u in uns2]
    vals1 = [u["volume_produzido"] for u in uns1]
    vals2 = [u["volume_produzido"] for u in uns2]
    assert ids1 == ids2 and vals1 == vals2


def test_gerador_valores_nao_negativos():
    uns = gerar_unidades_sinteticas(n_unidades=40, seed=0)
    for u in uns:
        for f in FEATURES_UNIDADES:
            assert u[f] >= 0.0, f"{f} negativo: {u[f]}"


# ---------------------------------------------------------------------------
# K-Means
# ---------------------------------------------------------------------------

def test_kmeans_run_id():
    uns = gerar_unidades_sinteticas(n_unidades=40, seed=42)
    res = treinar_kmeans(uns, k=4)
    assert "run_id" in res
    assert len(res["run_id"]) == 36


def test_kmeans_numero_pontos():
    uns = gerar_unidades_sinteticas(n_unidades=40, seed=42)
    res = treinar_kmeans(uns, k=4)
    assert res["n_unidades"] == 40
    assert len(res["pontos"]) == 40


def test_kmeans_labels_validos():
    uns = gerar_unidades_sinteticas(n_unidades=40, seed=42)
    res = treinar_kmeans(uns, k=4)
    for p in res["pontos"]:
        assert 0 <= p["cluster"] < 4


def test_kmeans_pca_2d():
    uns = gerar_unidades_sinteticas(n_unidades=40, seed=42)
    res = treinar_kmeans(uns, k=4, pca_components=2)
    for p in res["pontos"]:
        assert len(p["pca"]) == 2


def test_kmeans_silhouette_valido():
    uns = gerar_unidades_sinteticas(n_unidades=40, seed=42)
    res = treinar_kmeans(uns, k=4)
    if res["silhouette"] is not None:
        assert -1.0 <= res["silhouette"] <= 1.0


def test_kmeans_explained_variance():
    uns = gerar_unidades_sinteticas(n_unidades=40, seed=42)
    res = treinar_kmeans(uns, k=4, pca_components=2)
    ev = res["explained_variance_ratio"]
    assert len(ev) == 2
    assert all(0.0 <= v <= 1.0 for v in ev)
    assert sum(ev) <= 1.01  # tolerância float


def test_kmeans_reproducivel():
    uns = gerar_unidades_sinteticas(n_unidades=40, seed=99)
    r1 = treinar_kmeans(uns, k=3, random_state=0)
    r2 = treinar_kmeans(uns, k=3, random_state=0)
    labs1 = [p["cluster"] for p in r1["pontos"]]
    labs2 = [p["cluster"] for p in r2["pontos"]]
    assert labs1 == labs2


def test_kmeans_erro_se_k_maior_que_n():
    uns = gerar_unidades_sinteticas(n_unidades=3, seed=1)
    res = treinar_kmeans(uns, k=5)
    assert "error" in res


def test_kmeans_sem_mongo_nao_crasha():
    uns = gerar_unidades_sinteticas(n_unidades=20, seed=10)
    res = treinar_kmeans(uns, k=3, mongo_db=None)
    assert "run_id" in res
