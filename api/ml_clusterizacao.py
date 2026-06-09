"""
Módulo O2 — Clusterização operacional.

K-Means + PCA 2D para visualização de unidades operacionais.
Persiste resultados em coleção ``clusters_resultados`` (MongoDB).

Gerador de unidades sintéticas (Opção A do PI 04):
    Cria N unidades com perfis distintos para validar coerência dos clusters.
"""

import uuid
from datetime import timezone, datetime
from typing import Any, Dict, List, Optional

import numpy as np
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

FEATURES_UNIDADES = [
    "volume_produzido",
    "volume_faturado",
    "indice_perdas",
    "investimento_agua",
    "investimento_esgoto",
    "pressao_media",
]


# ---------------------------------------------------------------------------
# Gerador de unidades sintéticas
# ---------------------------------------------------------------------------

def gerar_unidades_sinteticas(
    n_unidades: int = 40,
    seed: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    Gera N unidades operacionais sintéticas com perfis distintos.

    Perfis:
        - alta_eficiencia: alto volume, baixas perdas, alto investimento
        - media_eficiencia: valores intermediários
        - baixa_eficiencia: alto índice de perdas, baixo investimento
        - critica: perdas extremas, pressão baixa

    Args:
        n_unidades: Total de unidades (distribuídas entre perfis).
        seed: Semente para reprodutibilidade.

    Returns:
        Lista de dicts com campos de ``FEATURES_UNIDADES`` + metadados.
    """
    rng = np.random.default_rng(seed)

    perfis = {
        "alta_eficiencia": {
            "volume_produzido":  (9000, 1000),
            "volume_faturado":   (8500, 800),
            "indice_perdas":     (8,    2),
            "investimento_agua": (2_500_000, 300_000),
            "investimento_esgoto": (2_000_000, 250_000),
            "pressao_media":     (4.2, 0.3),
        },
        "media_eficiencia": {
            "volume_produzido":  (6000, 800),
            "volume_faturado":   (4800, 700),
            "indice_perdas":     (22,   4),
            "investimento_agua": (1_200_000, 200_000),
            "investimento_esgoto": (900_000,  150_000),
            "pressao_media":     (3.2, 0.4),
        },
        "baixa_eficiencia": {
            "volume_produzido":  (4000, 600),
            "volume_faturado":   (2600, 500),
            "indice_perdas":     (38,   5),
            "investimento_agua": (500_000, 100_000),
            "investimento_esgoto": (300_000,  80_000),
            "pressao_media":     (2.5, 0.5),
        },
        "critica": {
            "volume_produzido":  (3000, 500),
            "volume_faturado":   (1500, 400),
            "indice_perdas":     (52,   6),
            "investimento_agua": (200_000, 50_000),
            "investimento_esgoto": (100_000, 30_000),
            "pressao_media":     (1.4, 0.4),
        },
    }

    n_per_perfil = max(1, n_unidades // len(perfis))
    resto = n_unidades - n_per_perfil * len(perfis)

    unidades = []
    uid = 1
    for i, (nome_perfil, params) in enumerate(perfis.items()):
        count = n_per_perfil + (1 if i < resto else 0)
        for _ in range(count):
            u: Dict[str, Any] = {"unidade_id": f"UOP-{uid:03d}", "perfil": nome_perfil}
            for feat, (mu, sigma) in params.items():
                val = float(rng.normal(mu, sigma))
                u[feat] = round(max(0.0, val), 2)
            unidades.append(u)
            uid += 1

    return unidades


# ---------------------------------------------------------------------------
# Clusterização
# ---------------------------------------------------------------------------

def treinar_kmeans(
    unidades: List[Dict],
    k: int = 4,
    pca_components: int = 2,
    random_state: int = 42,
    mongo_db=None,
) -> Dict[str, Any]:
    """
    Treina K-Means nas unidades operacionais e reduz para PCA 2D.

    Args:
        unidades: Lista de dicts (campos em FEATURES_UNIDADES + unidade_id).
        k: Número de clusters.
        pca_components: Componentes PCA para visualização (2 ou 3).
        random_state: Seed para reprodutibilidade.
        mongo_db: MongoDB para persistir em clusters_resultados.

    Returns:
        Dict com labels, coordenadas PCA, silhouette e metadados.
    """
    if len(unidades) < k:
        return {"error": f"Número de unidades ({len(unidades)}) menor que k ({k})"}

    run_id = str(uuid.uuid4())
    now_iso = datetime.now(timezone.utc).isoformat()

    X = np.array(
        [[float(u.get(f, 0) or 0) for f in FEATURES_UNIDADES] for u in unidades],
        dtype=float,
    )

    scaler = StandardScaler()
    X_s = scaler.fit_transform(X)

    km = KMeans(n_clusters=k, random_state=random_state, n_init="auto")
    labels = km.fit_predict(X_s)

    silhouette = None
    if len(set(labels)) > 1:
        silhouette = round(float(silhouette_score(X_s, labels)), 4)

    pca = PCA(n_components=min(pca_components, X_s.shape[1]), random_state=random_state)
    coords = pca.fit_transform(X_s).tolist()

    pontos = []
    for i, u in enumerate(unidades):
        pontos.append({
            "unidade_id": u.get("unidade_id", str(i)),
            "cluster": int(labels[i]),
            "pca": coords[i],
            "perfil": u.get("perfil"),
        })

    resultado: Dict[str, Any] = {
        "run_id": run_id,
        "created_at": now_iso,
        "algorithm": "kmeans",
        "k": k,
        "n_clusters": k,
        "n_unidades": len(unidades),
        "silhouette": silhouette,
        "pca_components": pca_components,
        "explained_variance_ratio": [round(v, 4) for v in pca.explained_variance_ratio_],
        "feature_names": FEATURES_UNIDADES,
        "random_state": random_state,
        "pontos": pontos,
    }

    if mongo_db is not None:
        try:
            doc = {k: v for k, v in resultado.items()}
            mongo_db["clusters_resultados"].insert_one(doc)
        except Exception as e:
            resultado["_registry_error"] = str(e)

    return resultado


def listar_clusters_resultados(
    mongo_db,
    limit: int = 10,
) -> List[Dict]:
    """Retorna últimos registros de clusters_resultados."""
    cursor = (
        mongo_db["clusters_resultados"]
        .find({}, {"_id": 0})
        .sort("created_at", -1)
        .limit(limit)
    )
    return list(cursor)
