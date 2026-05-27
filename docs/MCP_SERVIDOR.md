# Servidor MCP — Smart Saneamento

O **Model Context Protocol** expõe ferramentas para assistentes (ex.: Cursor) chamarem a **API REST** já existente, sem substituir o Flask nem o frontend.

## Pré-requisitos

1. MongoDB acessível e API em execução, por exemplo:
   ```bash
   cd api
   python app.py
   ```
2. Python com pacote `mcp` instalado:
   ```bash
   pip install -r mcp_server/requirements-mcp.txt
   ```

## Variáveis de ambiente

| Variável | Descrição |
|----------|-----------|
| `SMART_SANEAMENTO_API_URL` | URL base (padrão: `http://127.0.0.1:5000`) |
| `SMART_SANEAMENTO_JWT_TOKEN` | Opcional: token JWT para endpoints com `Authorization: Bearer` |

O servidor carrega também o `.env` na raiz do projeto (`python-dotenv`), se existir.

## Ferramentas expostas

### Geral e séries

| Ferramenta | Endpoint |
|------------|----------|
| `api_health` | `GET /api/health` |
| `api_info` | `GET /` |
| `api_login` | `POST /api/login` |
| `api_dados_historicos` | `GET /api/dados_historicos` |
| `api_previsoes_futuras` | `GET /api/previsoes_futuras` |

### Investimentos

| Ferramenta | Endpoint |
|------------|----------|
| `api_listar_investimentos` | `GET /api/investimentos` |
| `api_inserir_investimento` | `POST /api/investimentos` |
| `api_calcular_investimentos_historicos` | `POST /api/investimentos/calcular_historicos` |
| `api_deletar_investimento` | `DELETE /api/investimentos/<ano>` |

### ML e relatórios

| Ferramenta | Endpoint |
|------------|----------|
| `api_simular_investimento` | `POST /api/simulacao_investimento` |
| `api_analise_impacto` | `GET /api/analise_impacto` |
| `api_comparar_modelos` | `GET /api/comparar_modelos` |
| `api_analise_sensibilidade` | `POST /api/analise_sensibilidade` |
| `api_relatorio_comparativo_modelos` | `GET /api/relatorios/comparativo` (pesado) |
| `api_relatorio_mensal_telemetria` | `POST /api/relatorios/mensal` |

### Telemetria

| Ferramenta | Endpoint |
|------------|----------|
| `api_gerar_telemetria_simulada` | `POST /api/gerar_telemetria_simulada` |
| `api_importar_telemetria` | `POST /api/importar_telemetria` |

Novos endpoints do **PI 04** podem ser acrescentados em `mcp_server/server.py` seguindo o mesmo padrão.

## Exemplos de payloads (strings JSON onde aplicável)

**`api_importar_telemetria(payload_json)`** — cada registo precisa dos campos exigidos pela API:

```json
{
  "registros": [
    {
      "timestamp": 1730937600,
      "dmc_id": "DMC-TEST-01",
      "pressure_bar": 1.2,
      "battery_pct": 80,
      "rssi_dbm": -110,
      "snr_db": 6.0,
      "fw_ver": "1.0",
      "status": "OK"
    }
  ]
}
```

**`api_simular_investimento`** — listas como strings JSON, mesmo comprimento:

- `anos_futuros`: `"[2025, 2026, 2027]"`
- `invest_agua_reais_json` / `invest_esgoto_reais_json`: arrays de reais na mesma ordem.

**`api_analise_sensibilidade(body_json)`** — mínimo `{}` usa defaults da API; exemplo:

```json
{"ano_base": 2025, "invest_agua_base": 1000000, "invest_esgoto_base": 800000, "tipo_analise": "completa"}
```

**`api_gerar_telemetria_simulada`** — `dmcs_ids_json` opcional: `"[\"DMC-TRD-001\",\"DMC-TRD-002\"]"` ou vazio.

## Cursor — registo do servidor

Em **Cursor Settings → MCP**, adicione um servidor com **stdio**:

- **Command:** caminho absoluto para o `python` do ambiente onde instalou o `mcp`
- **Args:** caminho absoluto para `mcp_server/server.py`

Exemplo (ajuste os caminhos):

```json
{
  "mcpServers": {
    "smart-saneamento": {
      "command": "C:\\Users\\Novou\\Desktop\\SMART_SANEAMENTO\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Users\\Novou\\Desktop\\SMART_SANEAMENTO\\mcp_server\\server.py"],
      "env": {
        "SMART_SANEAMENTO_API_URL": "http://127.0.0.1:5000"
      }
    }
  }
}
```

> A localização exata do ficheiro de configuração MCP no Cursor pode variar por versão; use a UI **MCP** nas definições.

## Execução manual (teste)

```bash
python mcp_server/server.py
```

Em modo stdio o processo fica à espera do cliente; para depuração rápida use o assistente com MCP ligado.

## Segurança

- Não exponha este servidor à rede: o transporte típico é **stdio** no Cursor.
- Não commite tokens JWT; use `SMART_SANEAMENTO_JWT_TOKEN` só no ambiente local.
- `api_login` com credenciais padrão é apenas para desenvolvimento; alinhe com `.env`.
