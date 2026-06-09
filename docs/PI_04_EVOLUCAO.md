# Smart Saneamento — Plano de Evolução v2.0 (PI 04)

Documento de referência para implementação contínua. Consolida os objetivos do Projeto Integrador 04, a arquitetura alvo e **orientações técnicas** alinhadas ao código atual (`api/`, MongoDB, `simulacao_multipla_v2`, telemetria simulada).

**Estado:** planejado (endpoints e coleções descritos abaixo passam a existir conforme cada fase for implementada).  
**Versão do doc:** 1.0 · Março 2025

---

## 1. Uso do termo “multimodal” neste projeto

Neste trabalho, **multimodal** designa a integração de **várias fontes e tipos de dados** na mesma plataforma (séries temporais operacionais, telemetria, eventos de anomalia, imagens de hidrômetro), expostos por **API REST** e persistidos no MongoDB — **não** se refere a modelos multimodais do tipo LLM (texto+imagem genérico).

---

## 2. Objetivo geral (PI 04)

Expandir o Smart Saneamento para integrar **múltiplas técnicas de IA** (supervisionadas avançadas, não supervisionadas e visão computacional), mantendo **arquitetura distribuída**, **dados simulados reprodutíveis** e **validação metodológica documentada**.

### 2.1 Objetivos específicos (rastreáveis)

| # | Objetivo | Notas de implementação |
|---|----------|-------------------------|
| O1 | Validação **temporal** e **explicabilidade** nos modelos supervisionados | `TimeSeriesSplit`, `permutation_importance` (sklearn); refatorar treino em `simulacao_multipla_v2` ou módulo dedicado |
| O2 | Clusterização operacional (**K-Means** + **PCA** para visualização) | Exige **features por unidade operacional** (ver §5); pode ser 100% simulado no PI |
| O3 | Detecção de anomalias com **Isolation Forest** | Dois modos (§6); integrar com `anomalias_eventos` e webhooks existentes |
| O4 | Módulo de **visão computacional** (OCR de hidrômetro) | OpenCV + Tesseract; conjunto de avaliação rotulado ou sintético (§7) |
| O5 | **Rastreabilidade e reprodutibilidade** da simulação | Seed fixa, versão do gerador e parâmetros persistidos em documento de execução |
| O6 | Integração via **API REST** já existente | Novos blueprints/módulos registrados em `app.py` |

---

## 3. Ordem de implementação recomendada

Reduz dependências e risco; cada etapa deve fechar com **testes** e **atualização mínima** deste documento (marcar “implementado”).

1. ✅ **Reprodutibilidade da telemetria simulada** — `gerar_telemetria_simulada.py`: `seed`, `PIPELINE_VERSION`, `inject_anomaly_rate` (Modo A ground truth), campo `metadata` na resposta. **Implementado 09/06/2026.**
2. ✅ **`model_registry` + diagnóstico supervisionado** — `api/ml_supervisionado_avancado.py`: `TimeSeriesSplit`, `permutation_importance`, coleção `model_registry`. Endpoints: `POST /api/modelos/treinar_temporal`, `GET /api/modelos/diagnostico`. **Implementado 09/06/2026.**
3. ✅ **Isolation Forest + `anomalias_eventos`** — `api/ml_nao_supervisionado.py`: Modo A (Precision/Recall/F1/delay) e Modo B (taxa de alerta/scores). Webhook `anomaly.isolation_forest`. Endpoints: `POST /api/anomalias/detectar`, `GET /api/anomalias/eventos`. **Implementado 09/06/2026.**
4. ✅ **Clusterização + `clusters_resultados`** — `api/ml_clusterizacao.py`: K-Means + PCA 2D, Silhouette, gerador de unidades sintéticas com 4 perfis. Endpoints: `POST /api/clusterizacao/treinar`, `GET /api/clusterizacao/resultados`. **Implementado 09/06/2026.**
5. ✅ **OCR (`visao_leituras`)** — `api/visao_hidrometro.py`: pipeline OpenCV (binarização adaptativa + upscale 2×) + Tesseract psm7, validação numérica, avaliação com ground truth, gerador de imagens sintéticas, `avaliar_lote`. Endpoints: `POST /api/visao/ler_hidrometro`, `GET /api/visao/leituras`, `GET /api/visao/status`. **Implementado 09/06/2026.**

---

## 4. Arquitetura evoluída (v2.0)

A arquitetura **v1.2** (IoT → Flask → MongoDB → ML → dashboards) **mantém-se**. As extensões abaixo são **aditivas**.

### 4.1 Camadas (resumo)

| Camada | Conteúdo atual | Evolução PI 04 |
|--------|------------------|----------------|
| Coleta / simulação | `gerar_telemetria_simulada`, importação REST | Seed fixa, injeção controlada de anomalias, metadados de versão |
| Armazenamento | `dados_operacionais`, `telemetria_pressao`, `investimentos`, `webhooks`, … | Novas coleções §4.2 |
| Processamento | `simulacao_multipla_v2`, regras em `telemetria_integration` | Módulos A/B/C §4.3 |
| API | Endpoints atuais | Novos endpoints §8 |
| Dashboard | HTML / Dash | PCA 2D, painel anomalias, histórico OCR §9 |

### 4.2 Coleções MongoDB (novas)

Nomes sugeridos (database padrão: `saneamento`, configurável via `MONGO_DB`):

#### `model_registry`

Registro de cada treino / artefato lógico.

Campos sugeridos:

- `run_id` (UUID), `created_at` (ISODate)
- `model_family` (ex.: `supervised_regression`)
- `model_name` (ex.: `random_forest`, `xgboost`)
- `features` (lista de strings), `params` (documento)
- `metrics` (R², RMSE, MAE, MAPE, folds se houver)
- `importance` (resultado de permutation importance, opcional)
- `validation` (ex.: `time_series_split`, `n_splits`, `purge` se aplicável)
- `artifact_hash` (hash de pickle/joblib se existir arquivo), `notes`

**Índices:** `{ "created_at": -1 }`, `{ "model_name": 1, "created_at": -1 }`

#### `anomalias_eventos`

Um documento por detecção ou por lote auditável.

- `detected_at`, `mode` (`ground_truth` | `operational`)
- `source` (`isolation_forest` | `rule_engine` | …)
- `dmc_id` ou `unidade_id`, `payload` (scores, features)
- `ground_truth` (opcional, Modo A), `metrics_snapshot` (Precision/Recall/F1 quando aplicável)
- `webhook_dispatched` (bool)

**Índices:** `{ "detected_at": -1 }`, `{ "dmc_id": 1, "detected_at": -1 }`

#### `clusters_resultados`

- `run_id`, `created_at`, `algorithm` (`kmeans`)
- `n_clusters`, `k` (hiperparâmetro), `silhouette` (se calculado)
- `pca_components` (ex.: 2 para plot 2D), `labels` por `unidade_id`
- `feature_names`, `params` (random_state, seed)

**Índice:** `{ "created_at": -1 }`

#### `visao_leituras`

- `created_at`, `sensor_id` / `unidade_id`
- `valor_lido`, `confianca_ocr`, `imagem_ref` (path ou GridFS id futuro)
- `ground_truth` (avaliação), `pipeline_version`

**Índice:** `{ "created_at": -1 }`

> **Volume:** para demos, considerar TTL ou política de limpeza em coleções de eventos; documentar no relatório acadêmico.

### 4.3 Módulos de processamento (código)

| Módulo | Responsabilidade | Ficheiros sugeridos (a criar) |
|--------|------------------|-------------------------------|
| **A — Supervisionado avançado** | TimeSeriesSplit, treino RF/XGB/Linear, permutation importance, escrita em `model_registry` | `api/ml_supervisionado_avancado.py` (ou evolução de `simulacao_multipla_v2.py`) |
| **B — Não supervisionado** | K-Means, PCA, Isolation Forest, leitura de features agregadas | `api/ml_nao_supervisionado.py` |
| **C — Visão** | OpenCV pré-processamento, Tesseract, validação de padrão numérico | `api/visao_hidrometro.py` |

Integração: funções puras + chamadas a partir de rotas Flask (facilita testes).

---

## 5. Dados para clusterização (extensão de modelo)

O seed atual de `dados_operacionais` é **agregado anual** e **não** inclui, por exemplo, volume produzido/faturado por unidade.

Para K-Means operacional conforme o PI:

- **Opção A (recomendada no acadêmico):** coleção `unidades_operacionais` (ou documentos simulados) com campos: `unidade_id`, `volume_produzido`, `volume_faturado`, `indice_perdas`, `investimento_agua`, `investimento_esgoto`, `pressao_media` (agregada da telemetria por janela).
- **Opção B:** gerador de cenários que cria N unidades com **perfis** distintos (para Silhouette e “coerência por cenário”).

Documentar no relatório qual opção foi adotada.

---

## 6. Anomalias — Isolation Forest: Modo A e Modo B

| Modo | Descrição | Métricas |
|------|-----------|----------|
| **A — Com ground truth** | Anomalias **injetadas** no gerador com flag/`label` conhecido | Precision, Recall, F1; **delay de detecção** = tempo entre `timestamp` do início do evento anômalo (conhecido na simulação) e primeiro alerta — só é bem definido neste modo |
| **B — Operacional** | Sem rótulos | Taxa de alerta, distribuição de scores; **não** afirmar F1 sem conjunto rotulado |

Compatibilidade com webhook atual: estender `type` (ex.: `telemetry.anomaly` mantido para regras; `anomaly.isolation_forest` para o novo detector).

---

## 7. Visão computacional (OCR)

### 7.1 Pipeline (referência)

1. Receber imagem (multipart ou base64 na API).  
2. Escala de cinza → binarização adaptativa (OpenCV).  
3. OCR (Tesseract); idioma/números conforme configuração.  
4. Validação de padrão numérico (regex / faixa plausível).  
5. Persistir em `visao_leituras`.

### 7.2 Dependências de ambiente

- Python: `opencv-python`, `pytesseract`  
- Sistema: binário **Tesseract** instalado e caminho configurado (documentar para Windows/Linux).

### 7.3 Avaliação (Accuracy, Precision, Recall, matriz de confusão)

Exige **conjunto rotulado**: imagens + leitura verdadeira. Para o PI:

- conjunto **sintético** (renderização de dígitos / templates) ou  
- conjunto real pequeno, explicitamente dimensionado no relatório.

Sem isso, limitar-se a **confiança média do OCR** e exemplos qualitativos.

---

## 8. Novos endpoints REST (planejados)

Prefixo comum: autenticação alinhada à política atual (`jwt_required(optional=True)` em desenvolvimento).

| Método | Rota | Função |
|--------|------|--------|
| POST | `/api/clusterizacao/treinar` | Treina K-Means (e PCA), persiste em `clusters_resultados` |
| GET | `/api/clusterizacao/resultados` | Último run ou por `run_id` |
| POST | `/api/anomalias/detectar` | Executa Isolation Forest (body: modo, janela, ids) |
| GET | `/api/modelos/diagnostico` | Últimos registros de `model_registry` + importâncias se disponíveis |
| POST | `/api/visao/ler_hidrometro` | Upload imagem → OCR → `visao_leituras` |

Contratos JSON detalhados devem ser adicionados neste documento na primeira implementação de cada rota.

---

## 9. Dashboard (evolução)

- **Clusters:** scatter PCA 2D (cores = cluster).  
- **Anomalias:** série ou tabela de eventos recentes (`anomalias_eventos`).  
- **Visão:** histórico `valor_lido`, confiança, thumbnail/link se aplicável.

Pode reutilizar Chart.js (HTML) ou Plotly (Dash), conforme padrão já usado no projeto.

---

## 10. Métricas de avaliação do PI 04 (consolidado)

| Área | Métricas |
|------|----------|
| Supervisionado | R², RMSE, MAE, MAPE; importância por permutação; estabilidade entre folds (`TimeSeriesSplit`) |
| Clusterização | Silhouette (com cautela se N pequeno); coerência qualitativa por cenário simulado |
| Anomalias | Modo A: P, R, F1, atraso até alerta; Modo B: taxa de alerta, scores |
| Visão | Accuracy/P/R/F1 **se** houver rotulos; sempre confiança média OCR quando aplicável |

### 10.1 Limitação conhecida — poucos pontos temporais

O seed anual (2019–2024) tem **poucos pontos** para `TimeSeriesSplit`. Mitigações: dados simulados mensais fictícios; ou declarar no relatório **limitação** do número de folds.

---

## 11. Testes e qualidade

- Para cada novo endpoint: pelo menos um teste em `tests/` com **Mongo mockado** ou test client Flask (padrão atual em `test_api.py`).  
- Testes de ML: fixar `random_state` e `seed` nos testes.  
- Evitar dependência de Tesseract nos testes unitários básicos (mock da saída do OCR).

---

## 12. Dependências Python (previstas)

Acrescentar gradualmente a `requirements.txt` quando implementar:

```
opencv-python
pytesseract
# numpy/pandas/scikit-learn já presentes
```

Tesseract OCR: instalação **fora** do pip.

---

## 13. MCP (assistência via Cursor)

Ferramentas MCP que encapsulam a API REST atual: `mcp_server/server.py` e `docs/MCP_SERVIDOR.md`. À medida que novos endpoints do PI 04 forem implementados, podem ser registados como `@mcp.tool()` no mesmo padrão.

---

## 14. Referências cruzadas

- Arquitetura base: `docs/ARQUITETURA_DISTRIBUIDA.md`  
- Manual operacional: `docs/README_v1.2.md`  
- Limitações atuais e evolução: `docs/LIMITACOES_TECNICAS.md`  
- Relatório acadêmico: `RELATORIO_ACADEMICO_COMPLETO.md` (sincronizar após implementações)

---

**Manutenção:** após cada fase implementada, atualizar §3 (marcar fase), §8 (exemplo de payload se estável), o README principal e, se aplicável, novas ferramentas em §13 (MCP).
