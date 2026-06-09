"""
Módulo O4 — Visão computacional: OCR de leitura de hidrômetro.

Pipeline:
  1. Receber imagem (bytes, base64 ou path)
  2. Pré-processamento OpenCV (escala de cinza → binarização adaptativa)
  3. OCR via Tesseract (configuração numérica)
  4. Validação de padrão numérico + faixa plausível
  5. Persistência em coleção ``visao_leituras`` (MongoDB)

Avaliação (quando ground_truth fornecido):
  - Accuracy, Precision, Recall, F1 por dígito / por leitura
  - Confiança média do OCR

Dependências:
  - opencv-python
  - pytesseract  (+ binário Tesseract instalado no sistema)
  - Pillow
"""

import base64
import io
import os
import re
import uuid
from datetime import timezone, datetime
from typing import Any, Dict, List, Optional

import cv2
import numpy as np

try:
    import pytesseract
    from PIL import Image

    # Caminho padrão Windows; pode ser sobrescrito via env TESSERACT_CMD
    _tess_cmd = os.getenv(
        "TESSERACT_CMD",
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    )
    if os.path.exists(_tess_cmd):
        pytesseract.pytesseract.tesseract_cmd = _tess_cmd

    TESSERACT_AVAILABLE = True
except Exception:
    TESSERACT_AVAILABLE = False

PIPELINE_VERSION = "1.0.0"

# Faixa plausível de leitura de hidrômetro (m³)
LEITURA_MIN = 0.0
LEITURA_MAX = 999_999.9
# Padrão: 1-8 dígitos opcionais com ponto/vírgula decimal
_PATTERN_NUMERO = re.compile(r"^\d{1,8}([.,]\d{1,3})?$")


# ---------------------------------------------------------------------------
# helpers de imagem
# ---------------------------------------------------------------------------

def _decodificar_imagem(fonte: Any) -> np.ndarray:
    """
    Aceita:
    - numpy array (já decodificado)
    - bytes (JPEG/PNG raw)
    - str base64 (data:image/...;base64,... ou só a parte base64)
    - str caminho de arquivo
    """
    if isinstance(fonte, np.ndarray):
        return fonte

    if isinstance(fonte, bytes):
        arr = np.frombuffer(fonte, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Não foi possível decodificar os bytes como imagem")
        return img

    if isinstance(fonte, str):
        # base64
        if fonte.startswith("data:"):
            _, data = fonte.split(",", 1)
            fonte = data
        try:
            raw = base64.b64decode(fonte)
            return _decodificar_imagem(raw)
        except Exception:
            pass
        # path
        img = cv2.imread(fonte)
        if img is None:
            raise ValueError(f"Arquivo não encontrado ou formato inválido: {fonte}")
        return img

    raise TypeError(f"Tipo de fonte inválido: {type(fonte)}")


def preprocessar(img: np.ndarray) -> np.ndarray:
    """
    Pré-processamento padrão para OCR de hidrômetro:
    1. Escala de cinza
    2. Upscale 2× (melhora OCR em imagens pequenas)
    3. Desfoque Gaussian leve
    4. Binarização adaptativa (Gaussian thresholding)
    5. Inversão se fundo escuro
    """
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Upscale 2×
    h, w = gray.shape
    gray = cv2.resize(gray, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)

    # Desfoque leve
    gray = cv2.GaussianBlur(gray, (3, 3), 0)

    # Binarização adaptativa
    binary = cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        blockSize=31,
        C=10,
    )

    # Inverte se fundo majoritariamente escuro
    if np.mean(binary) < 127:
        binary = cv2.bitwise_not(binary)

    return binary


def _imagem_para_pil(img_gray: np.ndarray) -> "Image.Image":
    return Image.fromarray(img_gray)


# ---------------------------------------------------------------------------
# OCR
# ---------------------------------------------------------------------------

def _ocr_numerico(img_pil: "Image.Image") -> Dict[str, Any]:
    """
    Executa Tesseract configurado para dígitos numéricos.

    Retorna texto extraído, confiança média e dados brutos por caractere.
    """
    if not TESSERACT_AVAILABLE:
        return {"texto": "", "confianca_media": 0.0, "chars": []}

    # --psm 7 = trata a imagem como uma única linha de texto
    # -c tessedit_char_whitelist = restringe a dígitos e separadores
    config = r"--psm 7 -c tessedit_char_whitelist=0123456789.,"
    texto = pytesseract.image_to_string(img_pil, config=config).strip()

    try:
        dados = pytesseract.image_to_data(
            img_pil, config=config,
            output_type=pytesseract.Output.DICT,
        )
        confs = [int(c) for c in dados["conf"] if str(c).lstrip("-").isdigit() and int(c) >= 0]
        confianca = round(sum(confs) / len(confs) / 100, 4) if confs else 0.0
        chars = [
            {"char": dados["text"][i], "conf": int(dados["conf"][i])}
            for i in range(len(dados["text"]))
            if dados["text"][i].strip() and str(dados["conf"][i]).lstrip("-").isdigit()
        ]
    except Exception:
        confianca = 0.0
        chars = []

    return {"texto": texto, "confianca_media": confianca, "chars": chars}


def validar_leitura(texto: str) -> Dict[str, Any]:
    """
    Valida e normaliza a leitura extraída pelo OCR.

    Retorna:
        valido: bool
        valor: float ou None
        motivo: str descrevendo rejeição se inválido
    """
    limpo = texto.replace(",", ".").strip()

    if not _PATTERN_NUMERO.match(limpo):
        return {"valido": False, "valor": None, "motivo": f"Padrão inválido: '{texto}'"}

    try:
        valor = float(limpo)
    except ValueError:
        return {"valido": False, "valor": None, "motivo": "Conversão float falhou"}

    if not (LEITURA_MIN <= valor <= LEITURA_MAX):
        return {
            "valido": False, "valor": valor,
            "motivo": f"Fora da faixa [{LEITURA_MIN}, {LEITURA_MAX}]",
        }

    return {"valido": True, "valor": round(valor, 3), "motivo": None}


# ---------------------------------------------------------------------------
# Pipeline principal
# ---------------------------------------------------------------------------

def ler_hidrometro(
    fonte: Any,
    sensor_id: Optional[str] = None,
    unidade_id: Optional[str] = None,
    ground_truth: Optional[float] = None,
    mongo_db=None,
) -> Dict[str, Any]:
    """
    Pipeline completo de leitura de hidrômetro por OCR.

    Args:
        fonte: imagem (bytes, base64, path ou ndarray).
        sensor_id: identificador do sensor/medidor.
        unidade_id: identificador da unidade operacional.
        ground_truth: leitura real conhecida (para avaliação).
        mongo_db: MongoDB para persistir em visao_leituras.

    Returns:
        Dict com leitura extraída, confiança, validação e metadados.
    """
    resultado: Dict[str, Any] = {
        "run_id": str(uuid.uuid4()),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "sensor_id": sensor_id,
        "unidade_id": unidade_id,
        "pipeline_version": PIPELINE_VERSION,
        "tesseract_disponivel": TESSERACT_AVAILABLE,
    }

    if not TESSERACT_AVAILABLE:
        resultado["error"] = "Tesseract não disponível. Instale e configure TESSERACT_CMD."
        return resultado

    # 1. Decodificar
    try:
        img = _decodificar_imagem(fonte)
    except Exception as e:
        resultado["error"] = f"Falha ao decodificar imagem: {e}"
        return resultado

    resultado["imagem_shape"] = list(img.shape[:2])

    # 2. Pré-processar
    try:
        img_proc = preprocessar(img)
    except Exception as e:
        resultado["error"] = f"Falha no pré-processamento: {e}"
        return resultado

    # 3. OCR
    img_pil = _imagem_para_pil(img_proc)
    ocr = _ocr_numerico(img_pil)
    resultado["texto_bruto"] = ocr["texto"]
    resultado["confianca_ocr"] = ocr["confianca_media"]

    # 4. Validar
    val = validar_leitura(ocr["texto"])
    resultado["valor_lido"] = val["valor"]
    resultado["leitura_valida"] = val["valido"]
    resultado["motivo_rejeicao"] = val["motivo"]

    # 5. Avaliação com ground truth
    if ground_truth is not None:
        resultado["ground_truth"] = ground_truth
        if val["valido"] and val["valor"] is not None:
            erro_abs = round(abs(val["valor"] - ground_truth), 3)
            erro_rel = round(erro_abs / ground_truth, 4) if ground_truth != 0 else None
            resultado["avaliacao"] = {
                "correto": val["valor"] == ground_truth,
                "erro_absoluto": erro_abs,
                "erro_relativo": erro_rel,
            }
        else:
            resultado["avaliacao"] = {"correto": False, "leitura_invalida": True}

    # 6. Persistir
    if mongo_db is not None:
        try:
            doc = {k: v for k, v in resultado.items()}
            mongo_db["visao_leituras"].insert_one(doc)
        except Exception as e:
            resultado["_registry_error"] = str(e)

    return resultado


# ---------------------------------------------------------------------------
# Avaliação em lote (conjunto rotulado)
# ---------------------------------------------------------------------------

def avaliar_lote(
    amostras: List[Dict],
    mongo_db=None,
) -> Dict[str, Any]:
    """
    Avalia o pipeline OCR em um conjunto rotulado.

    Args:
        amostras: lista de dicts com 'fonte' e 'ground_truth' (float).
        mongo_db: MongoDB para persistir cada leitura.

    Returns:
        Dict com accuracy, confiança média e lista de resultados.
    """
    resultados = []
    corretos = 0
    invalidos = 0
    confs = []

    for amostra in amostras:
        res = ler_hidrometro(
            fonte=amostra["fonte"],
            sensor_id=amostra.get("sensor_id"),
            unidade_id=amostra.get("unidade_id"),
            ground_truth=amostra.get("ground_truth"),
            mongo_db=mongo_db,
        )
        resultados.append(res)
        if res.get("leitura_valida"):
            av = res.get("avaliacao", {})
            if av.get("correto"):
                corretos += 1
        else:
            invalidos += 1
        if res.get("confianca_ocr") is not None:
            confs.append(res["confianca_ocr"])

    n = len(amostras)
    return {
        "n_amostras": n,
        "corretos": corretos,
        "invalidos": invalidos,
        "accuracy": round(corretos / n, 4) if n > 0 else 0.0,
        "confianca_media": round(sum(confs) / len(confs), 4) if confs else 0.0,
        "resultados": resultados,
    }


def listar_visao_leituras(
    mongo_db,
    sensor_id: Optional[str] = None,
    limit: int = 20,
) -> List[Dict]:
    """Retorna últimas leituras OCR persistidas."""
    query = {}
    if sensor_id:
        query["sensor_id"] = sensor_id
    cursor = (
        mongo_db["visao_leituras"]
        .find(query, {"_id": 0})
        .sort("created_at", -1)
        .limit(limit)
    )
    return list(cursor)


# ---------------------------------------------------------------------------
# Gerador de imagens sintéticas para testes sem dataset real
# ---------------------------------------------------------------------------

def gerar_imagem_sintetica(
    valor: float,
    ruido: float = 0.0,
    seed: Optional[int] = None,
) -> np.ndarray:
    """
    Gera imagem sintética de hidrômetro com o valor especificado.
    Usada para testes e avaliação sem imagens reais.

    Args:
        valor: leitura a renderizar (ex: 1234.5)
        ruido: 0–1, adiciona ruído à imagem (simula má qualidade)
        seed: seed para reprodutibilidade do ruído

    Returns:
        numpy array BGR (240×80)
    """
    h, w = 80, 240
    img = np.ones((h, w, 3), dtype=np.uint8) * 240  # fundo cinza claro

    texto = f"{valor:.1f}"
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 1.4
    thickness = 3
    color = (20, 20, 20)

    (tw, th), baseline = cv2.getTextSize(texto, font, font_scale, thickness)
    x = max(0, (w - tw) // 2)
    y = (h + th) // 2

    cv2.putText(img, texto, (x, y), font, font_scale, color, thickness, cv2.LINE_AA)

    if ruido > 0:
        rng = np.random.default_rng(seed)
        noise = (rng.random((h, w, 3)) * 255 * ruido).astype(np.uint8)
        img = cv2.add(img, noise)

    return img
