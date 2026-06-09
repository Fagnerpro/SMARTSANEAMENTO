# Smart Saneamento

Plataforma analítica para saneamento básico com API Flask, MongoDB, telemetria IoT, simulação de investimentos, modelos de machine learning, OCR e dashboards.

Desenvolvido como Projeto Integrador (SENAI FATESG) com aplicação prática na **Saneago S.A.** — P-GFM.

---

## Stack

- **Backend:** Python 3.12 · Flask · MongoDB (local ou Atlas)
- **ML / IA:** Scikit-learn · XGBoost · OpenCV · Tesseract OCR
- **Frontend:** HTML5 · Bootstrap 5 · Chart.js · Dash / Plotly
- **Infra:** Docker Compose · JWT · API Keys · Webhooks

---

## Estrutura

```
api/               Backend Flask — 36 endpoints REST
  app.py           Ponto de entrada + todos os blueprints
  simulacao_multipla_v2.py     ML: Linear / RF / XGBoost
  ml_supervisionado_avancado.py  PI04-O1: TimeSeriesSplit + permutation_importance
  ml_nao_supervisionado.py       PI04-O3: Isolation Forest Modo A/B
  ml_clusterizacao.py            PI04-O2: K-Means + PCA 2D
  visao_hidrometro.py            PI04-O4: OCR OpenCV + Tesseract
  gerar_telemetria_simulada.py   Gerador com seed + Modo A ground truth
  ...

frontend/          Dashboard HTML e Dash/Plotly
tests/             96 testes pytest
scripts/           Utilitários: migração Atlas, benchmark, limpeza cache
docs/              Arquitetura, limitações, PI 04 roadmap
```

---

## Configuração

```bash
# 1. Instalar dependências
pip install -r requirements.txt

# 2. Copiar e preencher variáveis de ambiente
cp .env.example .env

# 3. (Opcional) Instalar Tesseract OCR para módulo de visão
# Windows: https://github.com/UB-Mannheim/tesseract/wiki
# Linux:   sudo apt install tesseract-ocr

# 4. Iniciar API
python iniciar_api.py
```

Com Docker:
```bash
docker-compose up -d
```

---

## MongoDB Atlas (compartilhado)

Para conectar ao banco em nuvem (grupo de trabalho):

1. Obtenha a `MONGO_URI_ATLAS` com o administrador do projeto
2. No `.env`, substitua `MONGO_URI` pela URI do Atlas:
   ```
   MONGO_URI=mongodb+srv://usuario:senha@cluster.mongodb.net/
   ```
3. Para migrar dados da máquina local para o Atlas:
   ```bash
   # Usando dados de seed embutidos (2019-2024)
   python scripts/migrar_atlas.py --seed

   # A partir de um arquivo exportado (mongoexport)
   python scripts/migrar_atlas.py --arquivo exports/dados_operacionais.json

   # Migração completa de outro MongoDB local
   python scripts/migrar_atlas.py --origem mongodb://outra-maquina:27017
   ```

---

## Testes

```bash
python -m pytest -q -p no:cacheprovider \
  --ignore=pytest-cache-files-34msz3vx \
  --ignore=pytest-cache-files-gf_42e79
```

Resultado esperado: **96 passed**

---

## Endpoints principais

| Grupo | Rotas |
|---|---|
| Auth | `POST /api/login` |
| Dados | `GET /api/dados_historicos` · `GET /api/previsoes_futuras` |
| ML | `POST /api/simulacao_investimento` · `POST /api/modelos/treinar_temporal` · `GET /api/modelos/diagnostico` |
| Anomalias | `POST /api/anomalias/detectar` · `GET /api/anomalias/eventos` |
| Clusters | `POST /api/clusterizacao/treinar` · `GET /api/clusterizacao/resultados` |
| OCR | `POST /api/visao/ler_hidrometro` · `GET /api/visao/leituras` · `GET /api/visao/status` |
| Telemetria | `POST /api/gerar_telemetria_simulada` · `POST /api/importar_telemetria` |
| Investimentos | `GET/POST /api/investimentos` · `POST /api/investimentos/importar_csv` |
| Relatórios | `POST /api/relatorios/mensal` · `GET /api/relatorios/comparativo` |

---

## Fases de implementação

| Fase | Conteúdo | Status |
|---|---|---|
| v1.0 | API base, ML, Telemetria | ✅ |
| v1.2 | Paralelização, RF/XGBoost, API Keys, Relatórios | ✅ |
| PI 04 | TimeSeriesSplit, Isolation Forest, K-Means+PCA, OCR | ✅ |

---

*USINA I.A. · Fagner Vieira · Goiânia-GO*
