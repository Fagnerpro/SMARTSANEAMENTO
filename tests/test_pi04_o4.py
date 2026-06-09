"""
Testes PI 04 — O4: OCR de Hidrômetro

Usa imagens sintéticas geradas pelo módulo (sem dataset real).
OCR em imagens sintéticas tende a ter alta confiança; testes validam
pipeline e estrutura de resposta, não acurácia em campo.
"""
import sys
import os
import base64

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))

import cv2
import numpy as np
import pytest

from visao_hidrometro import (
    gerar_imagem_sintetica,
    preprocessar,
    validar_leitura,
    ler_hidrometro,
    avaliar_lote,
    TESSERACT_AVAILABLE,
)


# ---------------------------------------------------------------------------
# Pré-processamento (não requer Tesseract)
# ---------------------------------------------------------------------------

def test_preprocessar_retorna_binario():
    img = gerar_imagem_sintetica(1234.5)
    proc = preprocessar(img)
    assert proc.ndim == 2
    unicos = set(proc.flatten().tolist())
    assert unicos.issubset({0, 255}), "Imagem binarizada deve ter apenas 0 e 255"


def test_preprocessar_upscale_2x():
    img = gerar_imagem_sintetica(100.0)
    h, w = img.shape[:2]
    proc = preprocessar(img)
    assert proc.shape[0] == h * 2
    assert proc.shape[1] == w * 2


# ---------------------------------------------------------------------------
# Validação numérica (não requer Tesseract)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("texto,esperado_valido,esperado_valor", [
    ("1234",    True,  1234.0),
    ("1234.5",  True,  1234.5),
    ("1234,5",  True,  1234.5),
    ("0",       True,  0.0),
    ("999999",  True,  999999.0),
    ("abc",     False, None),
    ("",        False, None),
    ("1000000", False, None),   # acima do máximo
    ("-10",     False, None),
    ("12.34.5", False, None),
])
def test_validar_leitura(texto, esperado_valido, esperado_valor):
    res = validar_leitura(texto)
    assert res["valido"] == esperado_valido
    if esperado_valido:
        assert res["valor"] == esperado_valor


# ---------------------------------------------------------------------------
# Gerador de imagens sintéticas
# ---------------------------------------------------------------------------

def test_gerar_imagem_sintetica_shape():
    img = gerar_imagem_sintetica(123.4)
    assert img.ndim == 3
    assert img.shape[2] == 3


def test_gerar_imagem_sintetica_bytes():
    img = gerar_imagem_sintetica(42.0)
    _, buf = cv2.imencode(".png", img)
    assert len(buf) > 0


def test_gerar_imagem_sintetica_reproducivel():
    img1 = gerar_imagem_sintetica(100.0, ruido=0.1, seed=7)
    img2 = gerar_imagem_sintetica(100.0, ruido=0.1, seed=7)
    assert np.array_equal(img1, img2)


# ---------------------------------------------------------------------------
# Pipeline OCR (requer Tesseract)
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not TESSERACT_AVAILABLE, reason="Tesseract não disponível")
def test_ler_hidrometro_retorna_run_id():
    img = gerar_imagem_sintetica(1234.0)
    _, buf = cv2.imencode(".png", img)
    res = ler_hidrometro(buf.tobytes(), sensor_id="S-001")
    assert "run_id" in res
    assert len(res["run_id"]) == 36


@pytest.mark.skipif(not TESSERACT_AVAILABLE, reason="Tesseract não disponível")
def test_ler_hidrometro_campos_obrigatorios():
    img = gerar_imagem_sintetica(500.0)
    _, buf = cv2.imencode(".png", img)
    res = ler_hidrometro(buf.tobytes())
    for campo in ["valor_lido", "confianca_ocr", "leitura_valida", "texto_bruto", "pipeline_version"]:
        assert campo in res, f"Campo '{campo}' ausente"


@pytest.mark.skipif(not TESSERACT_AVAILABLE, reason="Tesseract não disponível")
def test_ler_hidrometro_base64():
    img = gerar_imagem_sintetica(888.0)
    _, buf = cv2.imencode(".png", img)
    b64 = base64.b64encode(buf.tobytes()).decode()
    res = ler_hidrometro(b64)
    assert "run_id" in res
    assert "error" not in res


@pytest.mark.skipif(not TESSERACT_AVAILABLE, reason="Tesseract não disponível")
def test_ler_hidrometro_com_ground_truth():
    img = gerar_imagem_sintetica(1234.0)
    _, buf = cv2.imencode(".png", img)
    res = ler_hidrometro(buf.tobytes(), ground_truth=1234.0)
    assert "ground_truth" in res
    assert "avaliacao" in res
    assert "correto" in res["avaliacao"]


@pytest.mark.skipif(not TESSERACT_AVAILABLE, reason="Tesseract não disponível")
def test_ler_hidrometro_confianca_entre_0_e_1():
    img = gerar_imagem_sintetica(42.0)
    _, buf = cv2.imencode(".png", img)
    res = ler_hidrometro(buf.tobytes())
    assert 0.0 <= res["confianca_ocr"] <= 1.0


@pytest.mark.skipif(not TESSERACT_AVAILABLE, reason="Tesseract não disponível")
def test_ler_hidrometro_sem_mongo_nao_crasha():
    img = gerar_imagem_sintetica(99.9)
    _, buf = cv2.imencode(".png", img)
    res = ler_hidrometro(buf.tobytes(), mongo_db=None)
    assert "run_id" in res


# ---------------------------------------------------------------------------
# Entrada inválida
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not TESSERACT_AVAILABLE, reason="Tesseract não disponível")
def test_ler_hidrometro_bytes_invalidos():
    res = ler_hidrometro(b"not_an_image")
    assert "error" in res


# ---------------------------------------------------------------------------
# Avaliação em lote
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not TESSERACT_AVAILABLE, reason="Tesseract não disponível")
def test_avaliar_lote_estrutura():
    amostras = []
    for v in [100.0, 200.0, 300.0]:
        img = gerar_imagem_sintetica(v)
        _, buf = cv2.imencode(".png", img)
        amostras.append({"fonte": buf.tobytes(), "ground_truth": v})

    res = avaliar_lote(amostras)
    assert res["n_amostras"] == 3
    assert "accuracy" in res
    assert "confianca_media" in res
    assert len(res["resultados"]) == 3
    assert 0.0 <= res["accuracy"] <= 1.0
