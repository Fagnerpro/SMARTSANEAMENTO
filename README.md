# SMART SANEAMENTO

Plataforma analitica para saneamento basico com API Flask, MongoDB, telemetria IoT, simulacao de investimentos, modelos de machine learning, relatorios e dashboards.

## Estrutura principal

- `api/`: backend Flask e modulos de negocio
- `frontend/`: interface HTML e dashboard Dash
- `analytics/`: estudos e scripts analiticos
- `mcp_server/`: servidor MCP para assistentes
- `tests/`: testes automatizados
- `docs/`: documentacao funcional e tecnica

## Requisitos

- Python 3.12+
- MongoDB

## Configuracao

Use `.env.example` como base para configurar:

- `APP_ENV`
- `MONGO_URI`
- `MONGO_DB`
- `JWT_SECRET_KEY`
- `ADMIN_USER`
- `ADMIN_PASSWORD`

## Como executar

1. Instale dependencias:

```bash
pip install -r requirements.txt
```

2. Configure o ambiente com base em `.env.example`.

3. Inicie a API:

```bash
python iniciar_api.py
```

4. Abra o frontend principal:

- `frontend/index.html`

## Testes

```bash
python -m pytest -q -p no:cacheprovider --ignore=pytest-cache-files-34msz3vx --ignore=pytest-cache-files-gf_42e79
```

## Documentacao

A documentacao mais completa esta em:

- `docs/README_v1.2.md`
- `docs/ARQUITETURA_DISTRIBUIDA.md`
- `docs/GUIA_FUNCIONALIDADES_USUARIOS.md`
- `docs/LIMITACOES_TECNICAS.md`
