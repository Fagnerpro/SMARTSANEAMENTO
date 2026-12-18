"""
Servidor MCP (stdio) que expÃµe ferramentas para a API REST Smart Saneamento.

Uso tÃ­pico no Cursor: apontar o comando para este ficheiro com Python ativo
onde `mcp` estÃ¡ instalado (ver requirements-mcp.txt).

VariÃ¡veis de ambiente:
  SMART_SANEAMENTO_API_URL  Base URL (default: http://127.0.0.1:5000)
  SMART_SANEAMENTO_JWT_TOKEN  Opcional: Bearer para endpoints que aceitam JWT
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Optional

from dotenv import load_dotenv

load_dotenv()

try:
    from mcp.server.fastmcp import FastMCP
except ImportError as e:
    raise SystemExit(
        "Pacote 'mcp' nÃ£o encontrado. Instale: pip install -r mcp_server/requirements-mcp.txt"
    ) from e

BASE_URL = os.getenv("SMART_SANEAMENTO_API_URL", "http://127.0.0.1:5000").rstrip("/")
JWT_TOKEN = os.getenv("SMART_SANEAMENTO_JWT_TOKEN", "").strip()

mcp = FastMCP(
    "Smart Saneamento",
    instructions=(
        "Ferramentas para consultar e operar a API Flask Smart Saneamento (saneamento, ML, telemetria). "
        "A API deve estar a correr (ex.: python app.py na pasta api/). "
        "URL base: "
        + BASE_URL
    ),
)


def _headers() -> dict[str, str]:
    h = {"Accept": "application/json", "User-Agent": "smart-saneamento-mcp/1.0"}
    if JWT_TOKEN:
        h["Authorization"] = f"Bearer {JWT_TOKEN}"
    return h


def _http_json(method: str, path: str, query: Optional[dict[str, Any]] = None, body: Any = None) -> str:
    url = BASE_URL + path
    if query:
        q = {k: v for k, v in query.items() if v is not None}
        if q:
            url += "?" + urllib.parse.urlencode(q)
    data = None
    headers = _headers()
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method.upper())
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                return json.dumps(json.loads(raw), indent=2, ensure_ascii=False)
            except json.JSONDecodeError:
                return raw
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        return json.dumps(
            {"error": True, "status": e.code, "reason": e.reason, "body": err_body},
            indent=2,
            ensure_ascii=False,
        )
    except urllib.error.URLError as e:
        return json.dumps(
            {
                "error": True,
                "message": str(e.reason),
                "hint": "Confirme se a API estÃ¡ em execuÃ§Ã£o e SMART_SANEAMENTO_API_URL estÃ¡ correto.",
                "base_url": BASE_URL,
            },
            indent=2,
            ensure_ascii=False,
        )


@mcp.tool()
def api_health() -> str:
    """Estado da API Flask: status, uptime e contagem de documentos de telemetria no MongoDB."""
    return _http_json("GET", "/api/health")


@mcp.tool()
def api_info() -> str:
    """InformaÃ§Ã£o resumida exposta na raiz GET / da API."""
    return _http_json("GET", "/")


@mcp.tool()
def api_dados_historicos(periodo: str = "12M") -> str:
    """Indicadores histÃ³ricos (Ã¡gua, esgoto, perdas, populaÃ§Ã£o). Se a coleÃ§Ã£o estiver vazia, a API faz seed automÃ¡tico."""
    return _http_json("GET", "/api/dados_historicos", query={"periodo": periodo})


@mcp.tool()
def api_previsoes_futuras(periodo: str = "12M", anos_futuros: int = 6) -> str:
    """SÃ©ries histÃ³ricas mais previsÃµes por regressÃ£o linear simples (anos futuros)."""
    return _http_json(
        "GET",
        "/api/previsoes_futuras",
        query={"periodo": periodo, "anos_futuros": anos_futuros},
    )


@mcp.tool()
def api_analise_impacto() -> str:
    """AnÃ¡lise de impacto de investimentos e comparaÃ§Ã£o de modelos ML (requer dados no MongoDB)."""
    return _http_json("GET", "/api/analise_impacto")


@mcp.tool()
def api_comparar_modelos() -> str:
    """Compara Random Forest, XGBoost e linear apÃ³s treino nos dados histÃ³ricos."""
    return _http_json("GET", "/api/comparar_modelos")


@mcp.tool()
def api_relatorio_comparativo_modelos(formato: str = "json") -> str:
    """
    RelatÃ³rio comparativo completo dos modelos. formato=json devolve JSON; csv grava ficheiro na API.
    OperaÃ§Ã£o pesada: treina modelos antes de gerar.
    """
    return _http_json("GET", "/api/relatorios/comparativo", query={"formato": formato})


@mcp.tool()
def api_simular_investimento(
    anos_futuros: str = "[2025, 2026, 2027, 2028, 2029]",
    invest_agua_reais_json: str = "[2000000, 2200000, 2400000, 2600000, 2800000]",
    invest_esgoto_reais_json: str = "[1500000, 1700000, 1900000, 2100000, 2300000]",
    usar_paralelo: bool = True,
) -> str:
    """
    Executa POST /api/simulacao_investimento. ParÃ¢metros JSON em string (listas de nÃºmeros).
    Ajuste os JSONs para igualar o comprimento das listas.
    """
    try:
        anos = json.loads(anos_futuros)
        inv_a = json.loads(invest_agua_reais_json)
        inv_e = json.loads(invest_esgoto_reais_json)
    except json.JSONDecodeError as e:
        return json.dumps({"error": True, "message": f"JSON invÃ¡lido: {e}"}, indent=2)
    body = {
        "anos_futuros": anos,
        "invest_agua": inv_a,
        "invest_esgoto": inv_e,
        "usar_paralelo": usar_paralelo,
    }
    return _http_json("POST", "/api/simulacao_investimento", body=body)


@mcp.tool()
def api_login(username: str = "admin", password: str = "") -> str:
    """
    ObtÃ©m JWT (access_token). Use credenciais do .env (ADMIN_USER / ADMIN_PASSWORD) em produÃ§Ã£o.
    Copie o token para SMART_SANEAMENTO_JWT_TOKEN no ambiente do servidor MCP para chamadas autenticadas opcionais.
    """
    password = password or os.getenv("ADMIN_PASSWORD", "")
    return _http_json("POST", "/api/login", body={"username": username, "password": password})


# --- Investimentos ---


@mcp.tool()
def api_listar_investimentos(
    periodo: str = "12M",
    ano_inicio: Optional[int] = None,
    ano_fim: Optional[int] = None,
) -> str:
    """
    GET /api/investimentos â€” lista investimentos. Filtros opcionais: ano_inicio, ano_fim, periodo (ex.: 12M).
    """
    q: dict[str, Any] = {"periodo": periodo}
    if ano_inicio is not None:
        q["ano_inicio"] = ano_inicio
    if ano_fim is not None:
        q["ano_fim"] = ano_fim
    return _http_json("GET", "/api/investimentos", query=q)


@mcp.tool()
def api_inserir_investimento(
    ano: int,
    invest_agua: float,
    invest_esgoto: float,
    periodo: str = "12M",
) -> str:
    """
    POST /api/investimentos â€” insere ou atualiza investimento manual (fonte: manual). Valores em reais.
    """
    body = {
        "ano": ano,
        "invest_agua": invest_agua,
        "invest_esgoto": invest_esgoto,
        "periodo": periodo,
    }
    return _http_json("POST", "/api/investimentos", body=body)


@mcp.tool()
def api_calcular_investimentos_historicos() -> str:
    """
    POST /api/investimentos/calcular_historicos â€” calcula e grava investimentos a partir da evoluÃ§Ã£o dos indicadores
    (requer dados_operacionais). NÃ£o sobrescreve registros com fonte manual/csv.
    """
    return _http_json("POST", "/api/investimentos/calcular_historicos", body={})


@mcp.tool()
def api_deletar_investimento(ano: int, periodo: str = "12M") -> str:
    """DELETE /api/investimentos/<ano> â€” remove investimento do ano/perÃ­odo."""
    path = f"/api/investimentos/{int(ano)}"
    return _http_json("DELETE", path, query={"periodo": periodo})


# --- Telemetria ---


@mcp.tool()
def api_gerar_telemetria_simulada(
    quantidade: int = 50,
    periodo_dias: int = 7,
    incluir_anomalias: bool = True,
    intervalo_minutos: int = 60,
    tempo_real: bool = False,
    inserir_banco: bool = True,
    dmcs_ids_json: str = "",
) -> str:
    """
    POST /api/gerar_telemetria_simulada â€” gera leituras simuladas e, por defeito, insere em telemetria_pressao.
    dmcs_ids_json: opcional, string JSON com lista de ids, ex.: ["DMC-TRD-001","DMC-TRD-002"]. Vazio = usa padrÃ£o do gerador.
    """
    body: dict[str, Any] = {
        "quantidade": quantidade,
        "periodo_dias": periodo_dias,
        "incluir_anomalias": incluir_anomalias,
        "intervalo_minutos": intervalo_minutos,
        "tempo_real": tempo_real,
        "inserir_banco": inserir_banco,
    }
    s = (dmcs_ids_json or "").strip()
    if s:
        try:
            parsed = json.loads(s)
            if isinstance(parsed, list):
                body["dmcs_ids"] = parsed
            else:
                return json.dumps(
                    {"error": True, "message": "dmcs_ids_json deve ser um array JSON de strings."},
                    indent=2,
                )
        except json.JSONDecodeError as e:
            return json.dumps({"error": True, "message": f"dmcs_ids_json invÃ¡lido: {e}"}, indent=2)
    return _http_json("POST", "/api/gerar_telemetria_simulada", body=body)


@mcp.tool()
def api_importar_telemetria(payload_json: str) -> str:
    """
    POST /api/importar_telemetria â€” corpo JSON com chave 'registros' (lista de objetos com timestamp, dmc_id,
    pressure_bar, battery_pct, rssi_dbm, snr_db, fw_ver, status). Exemplo de payload_json:
    {"registros":[{"timestamp":1730937600,"dmc_id":"DMC-TEST-01","pressure_bar":1.2,"battery_pct":80,
    "rssi_dbm":-110,"snr_db":6.0,"fw_ver":"1.0","status":"OK"}]}
    """
    try:
        body = json.loads(payload_json)
    except json.JSONDecodeError as e:
        return json.dumps({"error": True, "message": f"JSON invÃ¡lido: {e}"}, indent=2)
    return _http_json("POST", "/api/importar_telemetria", body=body)


# --- RelatÃ³rios e anÃ¡lise ---


@mcp.tool()
def api_relatorio_mensal_telemetria() -> str:
    """POST /api/relatorios/mensal â€” gera PDF de telemetria do mÃªs corrente (pasta relatorios relativa ao cwd da API)."""
    return _http_json("POST", "/api/relatorios/mensal", body={})


@mcp.tool()
def api_analise_sensibilidade(body_json: str = "{}") -> str:
    """
    POST /api/analise_sensibilidade â€” objeto JSON opcional: ano_base, invest_agua_base, invest_esgoto_base,
    populacao_base, tipo_analise ('investimentos' | 'populacao' | 'completa'), variacoes_invest, variacoes_pop (listas).
    Ex.: {"ano_base":2025,"invest_agua_base":1000000,"invest_esgoto_base":800000,"tipo_analise":"completa"}
    """
    try:
        body = json.loads(body_json) if body_json.strip() else {}
    except json.JSONDecodeError as e:
        return json.dumps({"error": True, "message": f"JSON invÃ¡lido: {e}"}, indent=2)
    return _http_json("POST", "/api/analise_sensibilidade", body=body)


if __name__ == "__main__":
    mcp.run()
