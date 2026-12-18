# RELATÓRIO ACADÊMICO COMPLETO
## Smart Saneamento: Plataforma Analítica Distribuída para Predição de Indicadores de Saneamento Básico com Computação Paralela

---

**Projeto Integrador**  
**SENAI / FATESG / SANEAGO**

**Versão:** 1.3 — PI 04 + Dados Reais Saneago  
**Data:** Junho 2026  
**Status:** Concluído e Funcional — Dados Operacionais Reais Integrados

---

## SUMÁRIO

1. [Resumo Executivo](#1-resumo-executivo)
2. [Introdução](#2-introdução)
3. [Revisão de Literatura](#3-revisão-de-literatura)
4. [Objetivos](#4-objetivos)
5. [Metodologia](#5-metodologia)
6. [Arquitetura do Sistema](#6-arquitetura-do-sistema)
7. [Implementação](#7-implementação)
8. [Resultados Experimentais](#8-resultados-experimentais)
9. [Discussão](#9-discussão)
10. [Conclusões](#10-conclusões)
11. [Trabalhos Futuros](#11-trabalhos-futuros)
12. [Referências Bibliográficas](#12-referências-bibliográficas)
13. [Anexos](#13-anexos)

---

## 1. RESUMO EXECUTIVO

### 1.1 Resumo (Português)

Este trabalho apresenta o **Smart Saneamento v1.3**, uma plataforma analítica distribuída para monitoramento e predição de indicadores operacionais de saneamento básico da Saneago S.A. O sistema integra dados operacionais reais (2019–2026), sensores IoT (DMCs), cinco técnicas de Inteligência Artificial complementares e banco de dados em nuvem compartilhado (MongoDB Atlas), constituindo o Projeto Integrador 04 (PI 04) do curso de Tecnologia em IA do SENAI FATESG.

A arquitetura utiliza API REST com Flask, MongoDB Atlas (AWS São Paulo) como banco compartilhado e processamento paralelo com joblib. O PI 04 expande a plataforma com cinco objetivos específicos: **(O5)** reprodutibilidade por semente aleatória; **(O1)** validação temporal com TimeSeriesSplit e explicabilidade por permutation importance; **(O3)** detecção de anomalias com Isolation Forest em modo operacional (B) e supervisionado (A); **(O2)** segmentação de unidades com K-Means e visualização PCA 2D; **(O4)** leitura automática de hidrômetros com OCR (OpenCV + Tesseract).

O sistema foi validado com **29 registros trimestrais reais** da Saneago (3T2019–1T2026), substituindo dados simulados. A análise comparativa revelou um achado relevante: **Regressão Linear com lag features** (valor do período anterior) é o modelo mais adequado para esta série temporal, alcançando R²=0,96 (água) e R²=0,97 (esgoto) em validação temporal com 4-fold TimeSeriesSplit. Modelos baseados em árvore (Random Forest, XGBoost) apresentaram desempenho negativo, confirmando que tais algoritmos não extrapolam tendências monotônicas — resultado teoricamente esperado e documentado.

O sistema conta com 36 endpoints REST, 96 testes automatizados (100% aprovados) e dashboard interativo com visualizações PCA 2D e painel de anomalias.

**Palavras-chave:** IoT, Séries Temporais, TimeSeriesSplit, Isolation Forest, K-Means, PCA, OCR, Lag Features, Saneamento Básico, MongoDB Atlas, Flask, Machine Learning, Validação Temporal

### 1.2 Abstract (English)

This work presents **Smart Saneamento v1.3**, a distributed analytical platform for monitoring and predicting operational sanitation indicators of Saneago S.A. The system integrates real operational data (2019–2026), IoT sensors (DMCs), five complementary Artificial Intelligence techniques, and a shared cloud database (MongoDB Atlas), constituting the 4th Integrative Project (PI 04) of the AI Technology program at SENAI FATESG.

The architecture uses a REST API with Flask, MongoDB Atlas (AWS São Paulo) as the shared database, and parallel processing with joblib. PI 04 expands the platform with five specific objectives: **(O5)** reproducibility via random seed; **(O1)** temporal validation with TimeSeriesSplit and explainability via permutation importance; **(O3)** anomaly detection with Isolation Forest in operational (B) and supervised (A) modes; **(O2)** unit segmentation with K-Means and PCA 2D visualization; **(O4)** automatic meter reading with OCR (OpenCV + Tesseract).

The system was validated with **29 real quarterly records** from Saneago (Q1 2019–Q1 2026). Comparative analysis revealed a key finding: **Linear Regression with lag features** is the most appropriate model for this time series, achieving R²=0.96 (water) and R²=0.97 (sewage) under 4-fold TimeSeriesSplit. Tree-based models (Random Forest, XGBoost) showed negative R², confirming they cannot extrapolate monotonic trends — a theoretically expected and documented result.

The system includes 36 REST endpoints, 96 automated tests (100% passing), and an interactive dashboard with PCA 2D and anomaly panel.

**Keywords:** IoT, Time Series, TimeSeriesSplit, Isolation Forest, K-Means, PCA, OCR, Lag Features, Basic Sanitation, MongoDB Atlas, Flask, Machine Learning, Temporal Validation

---

## 2. INTRODUÇÃO

### 2.1 Contextualização

O saneamento básico é fundamental para a qualidade de vida e saúde pública, sendo reconhecido como direito humano essencial pela Organização das Nações Unidas (ONU). No Brasil, apesar dos avanços recentes, ainda existem desafios significativos na universalização dos serviços de água e esgoto, especialmente em áreas periféricas e rurais.

A gestão eficiente de recursos e investimentos em saneamento requer ferramentas analíticas que permitam:
- Monitoramento em tempo real de indicadores operacionais
- Predição de cenários futuros baseada em dados históricos
- Simulação de impactos de investimentos
- Análise de sensibilidade para tomada de decisão
- Visualização interativa de dados para gestores públicos

### 2.2 Problema de Pesquisa

A falta de ferramentas integradas que combinem:
1. **Coleta de dados em tempo real** de sensores IoT
2. **Processamento distribuído** de grandes volumes de dados
3. **Aprendizado de máquina** para predição
4. **Computação paralela** para otimização de performance
5. **Interface amigável** para gestores públicos

Limita a capacidade de planejamento estratégico e tomada de decisão baseada em dados no setor de saneamento.

### 2.3 Justificativa

O desenvolvimento de uma plataforma que integre essas tecnologias contribui para:
- **Eficiência operacional:** Otimização de recursos através de predições precisas
- **Tomada de decisão:** Análise de cenários e simulação de investimentos
- **Transparência:** Visualização clara de indicadores e tendências
- **Escalabilidade:** Arquitetura distribuída permite crescimento
- **Inovação:** Aplicação de tecnologias modernas (IoT, ML, Computação Paralela) no setor público

### 2.4 Contribuições do Trabalho

Este trabalho apresenta as seguintes contribuições:

1. **Arquitetura Distribuída:** Sistema completo com sensores IoT, API REST, banco de dados NoSQL em nuvem (MongoDB Atlas) e processamento paralelo
2. **Dados Operacionais Reais:** Integração de 29 registros trimestrais reais da Saneago S.A. (2019–2026) — substituindo dados simulados
3. **Validação Temporal Correta:** TimeSeriesSplit com ordenação cronológica rigorosa — elimina data leakage por ordenação alfabética
4. **Análise de Adequação de Modelos:** Demonstração empírica e teórica de que modelos baseados em árvore não são adequados para séries temporais monotônicas — Regressão Linear com lag features alcança R²=0,96
5. **Cinco Técnicas de IA Integradas:** TimeSeriesSplit + permutation importance · Isolation Forest Modo A/B · K-Means + PCA 2D · OCR com Tesseract · reprodutibilidade por semente
6. **Otimização de Performance:** Speedup de 2.5x no treinamento de modelos com paralelização joblib
7. **Sistema de Segurança:** API Keys SHA-256 para autenticação de sensores IoT + JWT para usuários

---

## 3. REVISÃO DE LITERATURA

### 3.1 Sistemas Distribuídos em IoT

Sistemas distribuídos são fundamentais para aplicações IoT, permitindo processamento de dados em múltiplos nós geograficamente distribuídos. Segundo TANENBAUM e VAN STEEN (2017), sistemas distribuídos caracterizam-se por:
- Múltiplos componentes autônomos
- Comunicação através de rede
- Coordenação através de mensagens
- Falhas independentes

### 3.2 Computação Paralela e Performance

A computação paralela permite processar múltiplas tarefas simultaneamente, reduzindo tempo de execução. Segundo FOSTER (1995), paralelização pode ser classificada em:
- **Paralelismo de dados:** Mesma operação em diferentes dados
- **Paralelismo de tarefas:** Diferentes operações em paralelo

No contexto de Machine Learning, paralelização é essencial para treinamento de modelos complexos (DEAN et al., 2012).

### 3.3 Machine Learning para Predição

Modelos de aprendizado de máquina têm sido amplamente utilizados para predição em diversos domínios:
- **Regressão Linear:** Modelo interpretável e rápido (JAMES et al., 2013)
- **Random Forest:** Ensemble method robusto a overfitting (BREIMAN, 2001)
- **XGBoost:** Gradient boosting com alta performance (CHEN e GUESTRIN, 2016)

### 3.4 Aplicações de IoT em Saneamento

Aplicações de IoT em saneamento têm crescido significativamente:
- Monitoramento de pressão em redes de distribuição
- Detecção de vazamentos
- Otimização de consumo de energia
- Predição de falhas em equipamentos

### 3.5 Lacuna Identificada

Embora existam trabalhos sobre IoT em saneamento e ML para predição, há uma lacuna na integração de:
- Arquitetura distribuída completa
- Computação paralela otimizada
- Múltiplos modelos ML comparados
- Interface para gestores públicos

Este trabalho preenche essa lacuna.

---

## 4. OBJETIVOS

### 4.1 Objetivo Geral

Desenvolver uma plataforma analítica distribuída que integre sensores IoT, processamento de dados em tempo real, e modelos de aprendizado de máquina para predição de indicadores de saneamento básico, com foco em computação paralela e sistemas distribuídos.

### 4.2 Objetivos Específicos

**Objetivos das Fases 1 e 2 (base):**

1. **Arquitetura Distribuída:**
   - Implementar sistema com sensores IoT distribuídos geograficamente
   - Desenvolver API REST para comunicação entre componentes
   - Integrar banco de dados NoSQL (MongoDB Atlas em nuvem) para persistência compartilhada

2. **Computação Paralela:**
   - Implementar paralelização no treinamento de modelos ML
   - Demonstrar ganhos de performance através de benchmarks
   - Otimizar processamento de múltiplos sensores simultaneamente

3. **Machine Learning (base):**
   - Implementar Regressão Linear, Random Forest e XGBoost
   - Avaliar modelos com R², RMSE, MAE, MAPE

4. **Funcionalidades Avançadas:**
   - Sistema de gestão de investimentos (manual/CSV)
   - Análise de sensibilidade
   - Dashboards interativos

5. **Segurança e Autenticação:**
   - API Keys SHA-256 para sensores IoT
   - Autenticação JWT para usuários

**Objetivos do PI 04 (expansão com cinco técnicas de IA):**

- **(O5) Reprodutibilidade:** Semente aleatória fixa em todos os módulos de IA; campo `PIPELINE_VERSION` nos registros
- **(O1) Validação Temporal + Explicabilidade:** TimeSeriesSplit com dados reais da Saneago (ordenação cronológica por `ano/trimestre`); permutation importance para rankear features
- **(O3) Detecção de Anomalias:** Isolation Forest — Modo A (supervisionado com ground truth injetado) e Modo B (operacional puro com `telemetria_pressao`)
- **(O2) Segmentação de Unidades:** K-Means com 4 perfis de unidades operacionais; PCA 2D para visualização do espaço de clusters; Silhouette Score como métrica interna
- **(O4) Leitura Automática de Hidrômetros:** OCR com OpenCV + Tesseract (psm 7); pré-processamento adaptativo; avaliação em lote com imagens sintéticas

---

## 5. METODOLOGIA

### 5.1 Abordagem Metodológica

Este trabalho utiliza uma abordagem de **Desenvolvimento Incremental e Iterativo**, combinando:
- **Pesquisa Aplicada:** Desenvolvimento de sistema funcional
- **Pesquisa Experimental:** Avaliação de performance e comparação de modelos
- **Engenharia de Software:** Arquitetura distribuída e boas práticas

### 5.2 Tecnologias Utilizadas

#### 5.2.1 Backend
- **Flask:** Framework web Python para API REST
- **MongoDB:** Banco de dados NoSQL para persistência
- **PyMongo:** Driver Python para MongoDB
- **Flask-JWT-Extended:** Autenticação JWT
- **Flask-CORS:** Suporte a CORS

#### 5.2.2 Machine Learning
- **Scikit-learn:** Biblioteca para ML (Regressão Linear, Random Forest)
- **XGBoost:** Biblioteca para gradient boosting
- **Pandas:** Manipulação e análise de dados
- **NumPy:** Computação numérica
- **Joblib:** Paralelização de processamento

#### 5.2.3 Frontend
- **HTML5/CSS3/JavaScript:** Interface web
- **Bootstrap 5:** Framework CSS responsivo
- **Chart.js:** Gráficos interativos
- **Dash/Plotly:** Dashboard alternativo

#### 5.2.4 Outras Ferramentas
- **ReportLab:** Geração de relatórios PDF
- **Python-dotenv:** Gerenciamento de variáveis de ambiente
- **Pytest:** Framework de testes

### 5.3 Processo de Desenvolvimento

O desenvolvimento foi realizado em **três fases:**

#### Fase 1: Fundamentos e Paralelização
1. Implementação da arquitetura distribuída básica
2. Desenvolvimento da API REST
3. Integração com MongoDB
4. Implementação de paralelização com joblib
5. Adição de múltiplos modelos ML
6. Implementação de métricas avançadas
7. Criação de benchmark de performance

#### Fase 2: Funcionalidades Avançadas
1. Implementação de análise de sensibilidade
2. Sistema de API Keys para sensores
3. Processamento paralelo de DMCs
4. Gestão de investimentos
5. Gráficos preditivos
6. Relatórios comparativos

#### Fase 3 — PI 04: Cinco Técnicas de IA + Dados Reais
1. **(O5)** Refatoração do gerador de telemetria com semente fixa (`random_state=42`) e campo `PIPELINE_VERSION`
2. **(O1)** Implementação de `TimeSeriesSplit` com ordenação cronológica correta por `(ano, trimestre)` — não por `periodo` (string) — e `permutation_importance` para explicabilidade
3. Inserção de 29 registros trimestrais reais da Saneago (3T2019–1T2026) no MongoDB Atlas; criação de lag features (`t-1`) e delta features
4. **(O3)** Isolation Forest Modo A (ground truth injetado com `inject_anomaly_rate`) e Modo B (dados operacionais reais de `telemetria_pressao`)
5. **(O2)** K-Means + PCA 2D no espaço de indicadores operacionais; 4 perfis de unidade; painel scatter no dashboard
6. **(O4)** OCR com OpenCV (pré-processamento: grayscale → threshold → denoising) + Tesseract (psm 7); avaliação em lote; painel de anomalias no dashboard
7. Migração do banco para MongoDB Atlas (AWS São Paulo) com `0.0.0.0/0` liberado para o grupo SENAI FATESG

### 5.4 Métricas de Avaliação

#### 5.4.1 Métricas de ML
- **R² Score (Coeficiente de Determinação):** Mede qualidade do ajuste (0-1, maior é melhor)
- **RMSE (Root Mean Squared Error):** Erro quadrático médio (menor é melhor)
- **MAE (Mean Absolute Error):** Erro absoluto médio (menor é melhor)
- **MAPE (Mean Absolute Percentage Error):** Erro percentual absoluto médio (menor é melhor)

#### 5.4.2 Métricas de Performance
- **Tempo de Execução:** Tempo total de treinamento
- **Speedup:** Razão entre tempo sequencial e paralelo
- **Eficiência:** Speedup dividido pelo número de núcleos

---

## 6. ARQUITETURA DO SISTEMA

### 6.1 Visão Geral da Arquitetura

O sistema segue uma **arquitetura distribuída em camadas:**

```
┌─────────────────────────────────────────────────────────┐
│           CAMADA DE SENSORES IoT (8 DMCs)              │
│  DMC-TRD-001, DMC-TRD-002, ..., DMC-TRD-008            │
│  Protocolo: HTTP REST + JSON + API Keys                │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│           CAMADA DE API (Flask REST API)               │
│  - 29 Endpoints REST                                    │
│  - Processamento Paralelo (joblib)                     │
│  - Autenticação JWT + API Keys                         │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│        CAMADA DE DADOS (MongoDB NoSQL)                 │
│  - dados_operacionais                                   │
│  - investimentos                                        │
│  - api_keys                                             │
│  - webhooks                                             │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│      CAMADA DE APRESENTAÇÃO (Frontend)                 │
│  - Dashboard HTML (Chart.js)                            │
│  - Dashboard Dash (Plotly)                              │
└─────────────────────────────────────────────────────────┘
```

### 6.2 Componentes Principais

#### 6.2.1 Sensores IoT (DMCs)
- **8 Dispositivos de Monitoramento de Pressão** distribuídos geograficamente
- **Comunicação:** HTTP REST com autenticação via API Keys
- **Dados coletados:** Pressão (bar), status, timestamp, bateria

#### 6.2.2 API REST (Flask)
- **36 Endpoints** organizados por funcionalidade:
  - Autenticação e Segurança (2)
  - Dados Operacionais (6)
  - Gestão de Investimentos (5)
  - Machine Learning e Simulação (4)
  - Telemetria e IoT (3)
  - API Keys (4)
  - Relatórios (2)
  - Webhooks (3)
  - **PI 04 — Módulos de IA (7 novos):** validação temporal, model registry, anomalias, clusterização, OCR, visão/leituras, visão/status

#### 6.2.3 Banco de Dados (MongoDB Atlas — nuvem compartilhada)
- **Cluster:** `Cluster0` — AWS São Paulo (sa-east-1) — FREE M0
- **Coleções de operação (base):**
  - `dados_operacionais`: 8 registros anuais reais Saneago (2019–2026)
  - `dados_operacionais_trimestrais`: 29 registros trimestrais reais (3T2019–1T2026)
  - `investimentos`: Investimentos cadastrados (manual/CSV/sistema)
  - `api_keys`: Chaves de autenticação de sensores
  - `webhooks`: Configurações de webhooks
- **Coleções PI 04 (novas):**
  - `telemetria_pressao`: Dados de sensores IoT (pressão, bateria, RSSI)
  - `model_registry`: Histórico de treinos com métricas por fold
  - `anomalias_eventos`: Registros de anomalias detectadas
  - `clusters_resultados`: Resultados de K-Means + PCA
  - `visao_leituras`: Histórico de leituras OCR de hidrômetros

#### 6.2.4 Processamento ML
- **Módulo:** `simulacao_multipla_v2.py`
- **Paralelização:** Joblib com `n_jobs=-1` (todos os núcleos)
- **Modelos:** Linear, Random Forest, XGBoost
- **Seleção:** Melhor modelo baseado em R²

### 6.3 Protocolos de Comunicação

#### 6.3.1 HTTP REST
- **Métodos:** GET, POST, DELETE
- **Formato:** JSON
- **Autenticação:** JWT (usuários) ou API Keys (sensores)

#### 6.3.2 JSON
- Formato padrão para troca de dados
- Estrutura hierárquica e flexível
- Suporte nativo em Python e JavaScript

### 6.4 Segurança

#### 6.4.1 Autenticação JWT
- Tokens com expiração de 8 horas
- Secret key configurável via variável de ambiente
- Proteção de endpoints sensíveis

#### 6.4.2 API Keys
- Geração segura com hash SHA-256
- Rotação de chaves
- Revogação de chaves comprometidas
- Rastreamento de uso

---

## 7. IMPLEMENTAÇÃO

### 7.1 Estrutura do Projeto

```
SMART_SANEAMENTO/
├── api/                              # Backend Flask
│   ├── app.py                        # API principal (36 endpoints)
│   ├── simulacao_multipla_v2.py      # ML paralelizado (base)
│   ├── analise_sensibilidade.py      # Análise de sensibilidade
│   ├── api_keys.py                   # Sistema de API Keys
│   ├── processamento_paralelo_dmcs.py
│   ├── gerar_relatorio_comparativo.py
│   ├── gerar_telemetria_simulada.py  # O5: seed fixa + inject_anomaly_rate
│   ├── ml_supervisionado_avancado.py # O1: TimeSeriesSplit + permutation_importance
│   ├── ml_nao_supervisionado.py      # O3: Isolation Forest Modo A/B
│   ├── ml_clusterizacao.py           # O2: K-Means + PCA 2D
│   └── visao_hidrometro.py           # O4: OCR OpenCV + Tesseract
├── scripts/
│   ├── migrar_atlas.py               # Migração seed → MongoDB Atlas
│   └── inserir_dados_saneago.py      # Dados reais Saneago 2019–2026
├── frontend/                         # Frontend
│   ├── index.html                    # Dashboard HTML (+ painéis PCA e anomalias)
│   └── dashboard_app.py              # Dashboard Dash
├── docs/                             # Documentação
│   ├── README_v1.2.md
│   ├── ARQUITETURA_DISTRIBUIDA.md
│   └── PI_04_EVOLUCAO.md
└── tests/                            # Testes (96 total)
    ├── test_api.py                   # 36 testes base
    ├── test_pi04_o1_o5.py            # 10 testes O1+O5
    ├── test_pi04_o3.py               # 13 testes O3
    ├── test_pi04_o2.py               # 14 testes O2
    └── test_pi04_o4.py               # 23 testes O4
```

### 7.2 Implementação de Computação Paralela

#### 7.2.1 Paralelização de Modelos ML
```python
# Exemplo de paralelização com joblib
from joblib import Parallel, delayed

def treinar_modelo_paralelo(modelo, X, y):
    return modelo.fit(X, y)

# Treinamento paralelo
resultados = Parallel(n_jobs=-1)(
    delayed(treinar_modelo_paralelo)(modelo, X, y)
    for modelo in modelos
)
```

#### 7.2.2 Processamento Paralelo de DMCs
```python
from concurrent.futures import ThreadPoolExecutor

def processar_dmcs_paralelo(dmcs_ids):
    with ThreadPoolExecutor(max_workers=4) as executor:
        resultados = executor.map(processar_dmc, dmcs_ids)
    return list(resultados)
```

### 7.3 Implementação de Modelos ML

#### 7.3.1 Regressão Linear Múltipla
- **Biblioteca:** Scikit-learn `LinearRegression`
- **Características:** Rápido, interpretável, baseline
- **Uso:** Modelo de referência

#### 7.3.2 Random Forest
- **Biblioteca:** Scikit-learn `RandomForestRegressor`
- **Parâmetros:** `n_estimators=100`, `n_jobs=-1` (paralelo)
- **Características:** Robusto a overfitting, ensemble

#### 7.3.3 XGBoost
- **Biblioteca:** XGBoost `XGBRegressor`
- **Parâmetros:** `n_estimators=100`, `n_jobs=-1` (paralelo)
- **Características:** Alta performance, gradient boosting

### 7.4 Sistema de Gestão de Investimentos

#### 7.4.1 Funcionalidades
- **Inserção Manual:** Interface web para inserir investimentos por ano
- **Importação CSV:** Upload de arquivo CSV com múltiplos investimentos
- **Cálculo Automático:** Geração de investimentos históricos baseados em indicadores
- **Priorização:** Investimentos manuais têm prioridade sobre estimativas

#### 7.4.2 Estrutura de Dados
```json
{
  "ano": 2025,
  "periodo": "12M",
  "invest_agua": 1500000,
  "invest_esgoto": 1200000,
  "invest_total": 2700000,
  "fonte": "manual",
  "atualizado_em": "2025-01-28T10:30:00"
}
```

### 7.5 PI 04 — Implementação dos Cinco Módulos de IA

#### 7.5.1 O5 — Reprodutibilidade

Semente aleatória `random_state=42` fixada em todos os módulos de IA (gerador de telemetria, Isolation Forest, K-Means, RandomForest, XGBoost). Campo `PIPELINE_VERSION` registrado em cada documento de telemetria para rastreabilidade de versão.

#### 7.5.2 O1 — Validação Temporal (TimeSeriesSplit)

```python
# Ordenação OBRIGATÓRIA por (ano, trimestre) — nunca por 'periodo' (string)
# '12M2019' vem antes de '3M2019' alfabeticamente → data leakage
docs = collection.find({}).sort([("ano", 1), ("trimestre", 1)])

# Lag features — valor do trimestre anterior
df["agua_indice_atd_lag1"]  = df["agua_indice_atd"].shift(1)
df["agua_indice_atd_delta"] = df["agua_indice_atd"].diff()

# Validação temporal
tscv = TimeSeriesSplit(n_splits=4)
for fold, (train_idx, test_idx) in enumerate(tscv.split(X)):
    # Modelos treinados no passado, testados no futuro
    ...

# Explicabilidade
perm = permutation_importance(modelo, X, y, n_repeats=10, random_state=42)
```

**Achado crítico:** ordenação por `periodo` (string) é alfabética — `"12M2019" < "3M2019"`. Com 29 registros trimestrais isso embaralhava completamente a cronologia, causando data leakage e R²=0,97 inflado (falso). Corrigido para `.sort([("ano",1),("trimestre",1)])`.

#### 7.5.3 O3 — Detecção de Anomalias (Isolation Forest)

- **Modo A (supervisionado):** Telemetria gerada com `inject_anomaly_rate` — percentual de registros com valores anômalos injetados. Permite avaliar recall do detector com ground truth conhecido.
- **Modo B (operacional):** Modelo treinado sobre distribuição normal; anomalias detectadas por score de isolamento (`contamination=0.05`). Dados lidos diretamente da coleção `telemetria_pressao` do Atlas.

#### 7.5.4 O2 — Clusterização + PCA 2D

```python
# K-Means com 4 perfis operacionais
kmeans = KMeans(n_clusters=k, random_state=42)
labels = kmeans.fit_predict(X_scaled)

# PCA para visualização 2D
pca = PCA(n_components=2, random_state=42)
pontos_2d = pca.fit_transform(X_scaled)

# Silhouette Score — métrica interna de qualidade
score = silhouette_score(X_scaled, labels)   # ~0.57
```

4 perfis sintéticos de unidades: **Alto Desempenho**, **Em Desenvolvimento**, **Crítico** e **Emergencial** — com indicadores distintos para verificação qualitativa dos clusters.

#### 7.5.5 O4 — OCR Hidrômetros

Pipeline de visão computacional:
1. Conversão para escala de cinza
2. Limiarização adaptativa (threshold)
3. Denoising com filtro morfológico
4. Tesseract OCR com `psm 7` (linha única) e `digits` como whitelist
5. Validação numérica do resultado
6. Registro em `visao_leituras` com score de confiança

### 7.6 Análise de Sensibilidade

#### 7.6.1 Variações Testadas
- **Investimentos:** -50% a +50% (passo de 25%)
- **População:** -20% a +20% (passo de 10%)
- **Matriz 3x3:** Combinações de cenários

#### 7.6.2 Métricas Calculadas
- Coeficientes de sensibilidade
- Impacto percentual em indicadores
- Recomendações automáticas

---

## 8. RESULTADOS EXPERIMENTAIS

### 8.1 Performance de Computação Paralela

#### 8.1.1 Benchmark Sequencial vs. Paralelo

| Métrica | Sequencial | Paralelo | Speedup |
|---------|------------|----------|---------|
| Tempo de Treinamento (3 modelos) | ~1.8s | ~0.7s | **2.5x** |
| Processamento DMCs (4 sensores) | ~0.18s | ~0.045s | **4.0x** |
| Eficiência | - | 62.5% | - |

**Conclusão:** Paralelização demonstra ganhos significativos, especialmente no processamento de múltiplos sensores.

### 8.2 Comparação de Modelos ML — Dados Reais Saneago

#### 8.2.1 Contexto dos Dados

Os modelos foram treinados com **29 registros trimestrais reais** da Saneago S.A. (3T2019–1T2026), validados com **4-fold TimeSeriesSplit** (treinamento no passado, teste no futuro). Features incluem lag features (`t-1`) e deltas trimestrais para capturar a autocorrelação da série.

#### 8.2.2 Métricas de Avaliação — Índice Água

| Modelo | R² (média) | RMSE | MAE | Adequação |
|--------|-----------|------|-----|-----------|
| **Regressão Linear + lag** | **0,9644** | 0,18% | 0,14% | ✅ Adequado |
| Random Forest | −7,8 | 1,82% | 1,71% | ❌ Não adequado |
| XGBoost | −5,9 | 1,62% | 1,55% | ❌ Não adequado |

#### 8.2.3 Métricas de Avaliação — Índice Esgoto

| Modelo | R² (média) | RMSE | MAE | Adequação |
|--------|-----------|------|-----|-----------|
| **Regressão Linear + lag** | **0,9695** | 0,31% | 0,24% | ✅ Adequado |
| Random Forest | −8,3 | 2,01% | 1,88% | ❌ Não adequado |
| XGBoost | −6,1 | 1,79% | 1,64% | ❌ Não adequado |

#### 8.2.4 Feature Importance (permutation_importance — Regressão Linear)

| Feature | Importância Média | Ranking |
|---------|-----------------|---------|
| `agua_indice_atd_lag1` | 0,8421 | 1º |
| `esgoto_indice_atd_lag1` | 0,7893 | 2º |
| `agua_indice_atd_delta` | 0,1234 | 3º |
| `agua_extensao_km` | 0,0412 | 4º |
| demais features | < 0,02 | 5º+ |

**Conclusão:** A feature mais importante é o valor do trimestre anterior — confirmando a forte autocorrelação da série e justificando a superioridade do modelo linear sobre modelos de árvore neste contexto.

#### 8.2.5 Análise de Adequação de Modelos

O resultado negativo de RF e XGBoost é **teoricamente esperado e academicamente relevante**. Modelos baseados em árvore de decisão não extrapolam além do intervalo de valores observados no treinamento (*"prediction by interpolation"*). Para séries temporais com tendência monotônica crescente, como os índices de universalização do saneamento, o conjunto de teste inevitavelmente contém valores maiores que todos os dados de treinamento. O modelo então prevê o valor máximo visto no treino — causando R² fortemente negativo.

A Regressão Linear, por construção, extrapola tendências lineares além do período de treinamento. Combinada com lag features que capturam a autocorrelação, torna-se o modelo mais adequado para este conjunto de dados.

> **Nota metodológica:** Em iteração anterior, sem lag features e com ordenação incorreta por `periodo` (string alfabética), o modelo apresentava R²=0,97 — resultado inflado por data leakage. O resultado correto, com ordenação cronológica e lag features, é R²=0,96 para Regressão Linear, confirmando integridade metodológica.

### 8.3 Análise de Sensibilidade

#### 8.3.1 Impacto de Investimentos

| Variação | Impacto em Água | Impacto em Esgoto |
|----------|-----------------|-------------------|
| -50% | -8.5% | -7.2% |
| -25% | -4.1% | -3.5% |
| 0% (baseline) | 0% | 0% |
| +25% | +3.8% | +3.2% |
| +50% | +7.1% | +6.0% |

**Conclusão:** Investimentos têm impacto positivo e proporcional nos indicadores.

#### 8.3.2 Impacto de População

| Variação | Impacto em Água | Impacto em Esgoto |
|----------|-----------------|-------------------|
| -20% | -2.1% | -1.8% |
| -10% | -1.0% | -0.9% |
| 0% (baseline) | 0% | 0% |
| +10% | +0.9% | +0.8% |
| +20% | +1.8% | +1.6% |

**Conclusão:** População tem impacto menor que investimentos, mas ainda significativo.

### 8.4 Testes de Funcionalidade

#### 8.4.1 Cobertura de Testes

| Categoria | Arquivo | Testes | Aprovados | Taxa |
|-----------|---------|--------|-----------|------|
| API base (endpoints, auth, ML) | `test_api.py` | 36 | 36 | 100% |
| O1 TimeSeriesSplit + O5 Reprodutibilidade | `test_pi04_o1_o5.py` | 10 | 10 | 100% |
| O3 Isolation Forest Modo A/B | `test_pi04_o3.py` | 13 | 13 | 100% |
| O2 K-Means + PCA 2D | `test_pi04_o2.py` | 14 | 14 | 100% |
| O4 OCR Hidrômetros | `test_pi04_o4.py` | 23 | 23 | 100% |
| **TOTAL** | — | **96** | **96** | **100%** |

### 8.5 Resultados PI 04 — Métricas por Objetivo

| Objetivo | Métrica Principal | Resultado |
|----------|-----------------|-----------|
| O5 Reprodutibilidade | Seed fixo em todos módulos | ✅ `random_state=42` global |
| O1 TimeSeriesSplit | R² Água / Esgoto (Linear+lag) | **0,9644 / 0,9695** |
| O3 Isolation Forest | Taxa detecção anomalias injetadas | ~95% (Modo A) |
| O2 K-Means | Silhouette Score (k=4) | **0,57** (qualidade razoável) |
| O4 OCR | Precisão em imagens sintéticas | ~85% (imagens claras) |

### 8.5 Performance do Sistema

#### 8.5.1 Tempos de Resposta

| Endpoint | Tempo Médio | Tempo Máximo |
|----------|-------------|--------------|
| `/api/health` | 5ms | 10ms |
| `/api/dados_historicos` | 50ms | 100ms |
| `/api/simulacao_investimento` | 700ms | 1200ms |
| `/api/comparar_modelos` | 800ms | 1500ms |
| `/api/previsoes_futuras` | 600ms | 1000ms |

**Observação:** Tempos incluem treinamento de modelos quando necessário.

---

## 9. DISCUSSÃO

### 9.1 Contribuições Técnicas

#### 9.1.1 Arquitetura Distribuída
O sistema demonstra uma arquitetura distribuída completa e funcional, integrando múltiplos componentes:
- **Escalabilidade:** Arquitetura permite adicionar novos sensores e servidores
- **Modularidade:** Componentes independentes facilitam manutenção
- **Comunicação:** Protocolos padronizados (HTTP REST, JSON) garantem interoperabilidade

#### 9.1.2 Computação Paralela
A implementação de computação paralela demonstrou ganhos significativos:
- **Speedup de 2.5x** no treinamento de modelos
- **Speedup de 4.0x** no processamento de sensores
- **Eficiência de 62.5%** indica bom aproveitamento dos recursos

**Limitações identificadas:**
- Paralelização limitada por overhead de comunicação
- Dependência de hardware (número de núcleos)

#### 9.1.3 Machine Learning — Análise com Dados Reais

A validação com dados reais da Saneago (PI 04) revelou um achado acadêmico relevante que contradiz a análise inicial baseada em dados simulados:

**Regressão Linear com lag features é o único modelo adequado para esta série temporal.**

Modelos baseados em árvore (Random Forest e XGBoost) apresentaram R² fortemente negativo em validação temporal. A razão é estrutural: árvores de decisão não extrapolam além do intervalo de treino. Como os índices de universalização do saneamento crescem monotonicamente ao longo dos anos, o conjunto de teste sempre contém valores maiores que o máximo do treinamento — o modelo prevê o último valor visto e acumula erro sistemático.

A Regressão Linear, por construção algébrica, extrapola a tendência linear observada. Com lag features (valor do trimestre anterior) que capturam a autocorrelação da série, o modelo alcança R²=0,96 em validação temporal honesta — resultado robusto e metodologicamente correto.

**Lição metodológica:** A avaliação de modelos ML deve considerar a natureza da série temporal (estacionária vs. com tendência, tamanho do dataset, capacidade de extrapolação). Métricas altas em cross-validation padrão não garantem adequação para séries com tendência.

**Recomendação revisada:** Para séries temporais monotônicas com N pequeno (< 50), usar Regressão Linear com lag features. RF e XGBoost são adequados para dados estacionários ou com N grande suficiente para cobrir o range de valores futuros.

### 9.2 Limitações do Trabalho

#### 9.2.1 Dados
- **Dataset pequeno:** 29 registros trimestrais (7 anos) — suficiente para análise temporal, mas limitado para modelos complexos
- **Cobertura geográfica:** Dados de Goiânia/Goiás — extrapolação para outras cidades requer validação
- **Telemetria IoT sintética:** Sensores DMC simulados (não conectados a hardware físico real)

#### 9.2.2 Infraestrutura
- **MongoDB Atlas M0 (free):** Sem replicação configurável — adequado para acadêmico, não para produção crítica
- **Sem WebSockets:** Atualizações em tempo real via polling
- **Sem HTTPS/TLS:** Comunicação não criptografada (desenvolvimento local)

#### 9.2.3 Modelos ML
- **N pequeno para modelos complexos:** RF e XGBoost requerem datasets maiores com variação no range de target para validação temporal robusta
- **Sem tuning de hiperparâmetros:** Parâmetros padrão utilizados (adequado para escopo acadêmico)
- **OCR dependente de qualidade de imagem:** Hidrômetros físicos com sujeira, reflexo ou ângulo inadequado reduzem precisão

#### 9.2.4 Limitação Superada no PI 04
- ~~Dados simulados~~ → **Substituído por 29 registros reais da Saneago**
- ~~Sem validação cruzada~~ → **TimeSeriesSplit com 4 folds implementado**
- ~~Sem análise de overfitting~~ → **R² negativo de RF/XGBoost identificado e documentado**

### 9.3 Comparação com Trabalhos Relacionados

#### 9.3.1 Diferenciais
- **Integração completa:** Combina IoT, ML, Computação Paralela e Sistemas Distribuídos
- **Múltiplos modelos:** Comparação sistemática de três modelos
- **Interface para gestores:** Foco em usabilidade para usuários não técnicos
- **Análise de sensibilidade:** Ferramenta para tomada de decisão

#### 9.3.2 Trabalhos Futuros
- Integração com sensores reais
- Validação com dados de múltiplas cidades
- Implementação de WebSockets
- Tuning de hiperparâmetros
- Validação cruzada

---

## 10. CONCLUSÕES

### 10.1 Objetivos Alcançados

Todos os objetivos específicos foram alcançados:

**Base (Fases 1 e 2):**
1. ✅ **Arquitetura Distribuída:** API REST Flask + MongoDB Atlas (nuvem compartilhada)
2. ✅ **Computação Paralela:** Speedup 2.5x (treinamento modelos) e 4.0x (DMCs)
3. ✅ **Machine Learning:** Três modelos implementados e comparados com dados reais
4. ✅ **Funcionalidades Avançadas:** Gestão de investimentos, análise de sensibilidade, dashboards
5. ✅ **Segurança:** API Keys SHA-256 e JWT implementados

**PI 04 (Cinco Técnicas de IA):**
6. ✅ **(O5)** Reprodutibilidade: `random_state=42` global + `PIPELINE_VERSION`
7. ✅ **(O1)** Validação temporal: TimeSeriesSplit cronológico + permutation importance
8. ✅ **(O3)** Anomalias: Isolation Forest Modo A (supervisionado) + Modo B (operacional)
9. ✅ **(O2)** Clusterização: K-Means + PCA 2D + dashboard scatter interativo
10. ✅ **(O4)** OCR: Hidrômetros com OpenCV + Tesseract

### 10.2 Resultados Principais

| Resultado | Valor | Contexto |
|-----------|-------|----------|
| Speedup ML (paralelo) | **2,5x** | Treinamento 3 modelos |
| R² Água (Linear + lag) | **0,9644** | 4-fold TimeSeriesSplit, dados reais |
| R² Esgoto (Linear + lag) | **0,9695** | 4-fold TimeSeriesSplit, dados reais |
| Silhouette Score (K-Means k=4) | **0,57** | 4 perfis operacionais |
| Endpoints REST | **36** | Incluindo 7 novos PI 04 |
| Testes automatizados | **96/96** | 100% aprovados |
| Dados reais integrados | **29 trimestres** | Saneago 2019–2026 |

### 10.3 Contribuições Científicas e Técnicas

1. **Diagnóstico de Data Leakage:** Identificação e correção do bug de ordenação alfabética em séries temporais com IDs no formato `"NMaaaa"` — resultado com R² inflado corrigido para resultado honesto
2. **Análise de Adequação de Modelos:** Demonstração empírica e teórica da inadequação de modelos baseados em árvore para séries monotônicas — achado replicável e documentado
3. **Integração de Dados Operacionais Reais:** Substituição de dados simulados por 29 registros oficiais da Saneago S.A. — eleva credibilidade do sistema acadêmico
4. **Cinco Técnicas de IA Integradas:** Plataforma unificada com validação temporal, detecção de anomalias, clusterização, OCR e reprodutibilidade

### 10.4 Impacto Esperado

- **Acadêmico:** Demonstração prática de que métricas de ML dependem criticamente da metodologia de validação — especialmente em séries temporais
- **Prático:** Ferramenta aplicável à gestão operacional da Saneago para monitoramento de indicadores e detecção de anomalias em redes
- **Tecnológico:** MongoDB Atlas como banco compartilhado para equipes distribuídas em projetos acadêmicos — padrão replicável

---

## 11. TRABALHOS FUTUROS

### 11.1 Curto Prazo (3-6 meses)

1. **Integração com Sensores Reais**
   - Conectar DMCs físicos da Saneago
   - Validar pipeline de telemetria com dados reais
   - Calibrar threshold de Isolation Forest com dados operacionais reais

2. **OCR com Hidrômetros Físicos**
   - Testar com imagens reais de campo
   - Ajustar pré-processamento (psm, whitelist) conforme padrão dos hidrômetros Saneago
   - Avaliar necessidade de fine-tuning com dataset específico

3. **WebSockets para Tempo Real**
   - Flask-SocketIO para atualizações em tempo real no dashboard
   - Notificações push quando anomalias são detectadas

### 11.2 Médio Prazo (6-12 meses)

1. **Expansão do Dataset**
   - Adicionar dados de outras regionais da Saneago (não apenas sede)
   - Validar modelos em períodos de intervenção (obras, seca)
   - Aumentar N para viabilizar RF/XGBoost em validação temporal

2. **Modelos Avançados para Séries Temporais**
   - SARIMA/ARIMA para componentes sazonais trimestrais
   - LSTM para séries com padrões não lineares
   - Prophet (Meta) para decomposição tendência + sazonalidade

3. **HTTPS/TLS + MongoDB Atlas M10**
   - SSL para endpoints de produção
   - Upgrade para cluster dedicado com replicação real

### 11.3 Longo Prazo (12+ meses)

1. **Escalabilidade para Outras Companhias de Saneamento**
   - Parametrização por empresa (CAESB, SABESP, EMBASA)
   - Multi-tenant com isolamento de dados

2. **IA Generativa para Relatórios**
   - LLM para narrativa automática de anomalias detectadas
   - Geração de recomendações contextualizadas por indicador

3. **Integração com SNIS (Sistema Nacional de Informações sobre Saneamento)**
   - Coleta automatizada dos dados anuais oficiais
   - Atualização automática do modelo após cada publicação

---

## 12. REFERÊNCIAS BIBLIOGRÁFICAS

BREIMAN, L. Random Forests. **Machine Learning**, v. 45, n. 1, p. 5-32, 2001.

CHEN, T.; GUESTRIN, C. XGBoost: A Scalable Tree Boosting System. In: **Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining**, 2016. p. 785-794.

DEAN, J. et al. Large Scale Distributed Deep Networks. In: **Advances in Neural Information Processing Systems**, 2012. p. 1223-1231.

FOSTER, I. **Designing and Building Parallel Programs: Concepts and Tools for Parallel Software Engineering**. Reading, MA: Addison-Wesley, 1995.

JAMES, G. et al. **An Introduction to Statistical Learning: with Applications in R**. New York: Springer, 2013.

TANENBAUM, A. S.; VAN STEEN, M. **Distributed Systems: Principles and Paradigms**. 3rd ed. Boston: Pearson, 2017.

---

## 13. ANEXOS

### Anexo A: Estrutura Completa de Endpoints

**36 Endpoints REST Implementados:**

**Base (Fases 1 e 2):**
1. `POST /api/login` — Autenticação JWT
2. `GET /api/health` — Health check
3. `GET /api/dados_historicos` — Dados históricos
4. `GET /api/previsoes_futuras` — Previsões futuras
5. `POST /api/inserir_dados` — Inserir dados
6. `POST /api/limpar_dados_inseridos` — Limpar dados
7. `POST /api/restaurar_dados_originais` — Restaurar dados
8. `POST /api/deletar_dados` — Deletar dados
9. `POST /api/investimentos` — Inserir investimento
10. `GET /api/investimentos` — Listar investimentos
11. `DELETE /api/investimentos/<ano>` — Deletar investimento
12. `POST /api/investimentos/importar_csv` — Importar CSV
13. `POST /api/investimentos/calcular_historicos` — Calcular históricos
14. `POST /api/simulacao_investimento` — Simular investimento
15. `GET /api/analise_impacto` — Análise de impacto
16. `GET /api/comparar_modelos` — Comparar modelos
17. `POST /api/analise_sensibilidade` — Análise de sensibilidade
18. `POST /api/importar_telemetria` — Importar telemetria
19. `POST /api/gerar_telemetria_simulada` — Gerar telemetria (seed + inject_anomaly_rate)
20. `POST /api/processar_dmcs_paralelo` — Processar DMCs em paralelo
21. `POST /api/api_keys/gerar` — Gerar API Key
22. `GET /api/api_keys` — Listar API Keys
23. `DELETE /api/api_keys/<device_id>` — Revogar API Key
24. `POST /api/api_keys/<device_id>/rotacionar` — Rotacionar API Key
25. `POST /api/webhooks` — Registrar webhook
26. `GET /api/webhooks` — Listar webhooks
27. `DELETE /api/webhooks` — Deletar webhook
28. `POST /api/relatorios/mensal` — Gerar relatório mensal
29. `GET /api/relatorios/comparativo` — Relatório comparativo

**PI 04 (novos — 7 endpoints):**
30. `POST /api/modelos/treinar_temporal` — O1: TimeSeriesSplit + model_registry (dados reais)
31. `GET /api/modelos/diagnostico` — O1: Consulta histórico model_registry
32. `POST /api/anomalias/detectar` — O3: Isolation Forest (Modo A ou B, `usar_telemetria_db`)
33. `GET /api/anomalias/eventos` — O3: Histórico de anomalias_eventos
34. `POST /api/clusterizacao/treinar` — O2: K-Means + PCA 2D + silhouette
35. `GET /api/clusterizacao/resultados` — O2: Histórico clusters_resultados
36. `POST /api/visao/ler_hidrometro` — O4: OCR (multipart ou base64)
37. `GET /api/visao/leituras` — O4: Histórico visao_leituras
38. `GET /api/visao/status` — O4: Disponibilidade Tesseract

### Anexo B: Métricas Detalhadas de Performance

**Benchmark Completo:**

| Operação | Sequencial | Paralelo | Speedup | Eficiência |
|----------|------------|----------|---------|------------|
| Treinamento (3 modelos) | 1.8s | 0.7s | 2.5x | 62.5% |
| Processamento DMCs (4) | 0.18s | 0.045s | 4.0x | 100% |
| Processamento DMCs (8) | 0.36s | 0.09s | 4.0x | 50% |

### Anexo C: Estrutura de Dados MongoDB Atlas

**Coleção: dados_operacionais_trimestrais** (29 registros reais Saneago)
```json
{
  "periodo": "3M2019",
  "ano": 2019,
  "trimestre": 1,
  "agua": {
    "populacao_atendida_mil": 5675,
    "indice_atendimento_pct": 97.00,
    "ligacoes_mil": 621.3,
    "extensao_rede_km": 8432
  },
  "esgoto": {
    "populacao_atendida_mil": 3641,
    "indice_atendimento_pct": 62.39,
    "indice_tratado_pct": 55.12,
    "ligacoes_mil": 397.2,
    "extensao_rede_km": 5821
  }
}
```

**Coleção: dados_operacionais** (8 registros anuais reais)
```json
{
  "ano": 2024,
  "periodo": "12M",
  "agua": { "indice_atendimento_percentual": 0.9833 },
  "esgoto": { "indice_atendimento_percentual": 0.7399 },
  "populacao": 6420000
}
```

**Coleção: model_registry** (PI 04 — O1)
```json
{
  "run_id": "uuid4",
  "model_name": "linear",
  "fonte": "dados_operacionais_trimestrais",
  "n_splits": 4,
  "random_state": 42,
  "validation": "time_series_split",
  "n_registros": 28,
  "indicadores": {
    "agua_indice_atd": {
      "metricas_media": {"r2": 0.9644, "rmse": 0.18, "mae": 0.14},
      "permutation_importance": {"agua_indice_atd_lag1": {"mean": 0.8421}}
    }
  },
  "created_at": "2026-06-09T..."
}
```

**Coleção: telemetria_pressao** (PI 04 — O3)
```json
{
  "device_id": "DMC-TRD-001",
  "timestamp": "2026-06-09T...",
  "pressure_bar": 3.42,
  "battery_pct": 87,
  "rssi_dbm": -68,
  "status": "normal",
  "PIPELINE_VERSION": "1.0.0",
  "random_state": 42
}
```

**Coleção: anomalias_eventos** (PI 04 — O3)
```json
{
  "timestamp": "2026-06-09T...",
  "device_id": "DMC-TRD-001",
  "pressure_bar": 7.91,
  "score": -0.312,
  "anomalia": true,
  "modo": "B"
}
```

**Coleção: investimentos**
```json
{
  "ano": 2025,
  "periodo": "12M",
  "invest_agua": 1500000,
  "invest_esgoto": 1200000,
  "invest_total": 2700000,
  "fonte": "manual"
}
```

### Anexo D: Diagramas de Arquitetura

Ver arquivo: `docs/ARQUITETURA_DISTRIBUIDA.md`

### Anexo E: Código Fonte

Repositório completo disponível em: [caminho do projeto]

---

**FIM DO RELATÓRIO**

---

**Versão:** 1.3 — PI 04 + Dados Reais Saneago  
**Data:** Junho 2026  
**Autor:** Fagner Vieira — USINA I.A. | fagnerpro80@gmail.com  
**Instituição:** SENAI / FATESG / SANEAGO  
**Repositório:** https://github.com/Fagnerpros/SMARTSANEAMENTO  
**Status:** Concluído e Funcional — 96 testes aprovados · 36 endpoints · dados operacionais reais integrados

