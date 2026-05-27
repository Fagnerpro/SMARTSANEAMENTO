# Smart Saneamento v1.2

Plataforma analítica para indicadores de saneamento com integração de **telemetria de pressão** (DMCs), **APIs REST com JWT**, **relatórios mensais (PDF)** e **dashboards** (Dash/Chart.js).

**Utilizadores (visão funcional):** ver **[GUIA_FUNCIONALIDADES_USUARIOS.md](./GUIA_FUNCIONALIDADES_USUARIOS.md)** — mapa por perfil (gestor, analista, IoT, integrador) e descrição de cada área.

## 🚀 Novidades v1.2

### **Computação Paralela**
- ✅ **Paralelização com joblib** para treinamento de modelos
- ✅ **Benchmark sequencial vs. paralelo** demonstrando ganhos de performance
- ✅ **Processamento otimizado** usando múltiplos núcleos de CPU

### **Múltiplos Modelos de Machine Learning**
- ✅ **Regressão Linear Múltipla** (baseline)
- ✅ **Random Forest** (ensemble)
- ✅ **XGBoost** (gradient boosting)
- ✅ **Comparação automática** de modelos
- ✅ **Seleção do melhor modelo** baseado em métricas

### **Métricas Avançadas**
- ✅ **R² Score** (coeficiente de determinação)
- ✅ **RMSE** (Root Mean Squared Error)
- ✅ **MAE** (Mean Absolute Error)
- ✅ **MAPE** (Mean Absolute Percentage Error)
- ✅ **Tempo de execução** para análise de performance

### **Arquitetura Distribuída**
- ✅ **Diagrama de arquitetura** documentado
- ✅ **Protocolos de comunicação** (HTTP REST, JSON, JWT)
- ✅ **Documentação de sistemas distribuídos**

## Evolução v2.0 — PI 04 (planejamento)

O roadmap acadêmico e técnico para **validação temporal**, **explicabilidade** (permutation importance), **K-Means + PCA**, **Isolation Forest**, **OCR de hidrômetro**, novas coleções MongoDB e novos endpoints REST está consolidado em:

**[PI_04_EVOLUCAO.md](./PI_04_EVOLUCAO.md)**

Inclui ordem sugerida de implementação, esquema das coleções (`model_registry`, `anomalias_eventos`, `clusters_resultados`, `visao_leituras`), modos A/B de anomalias, requisitos de reprodutibilidade da simulação e notas de testes.

### MCP (Model Context Protocol)

Servidor opcional que expõe **ferramentas** para assistentes chamarem a API REST: ver **[MCP_SERVIDOR.md](./MCP_SERVIDOR.md)** e `mcp_server/server.py`.

## Estrutura

```
SmartSaneamento_v1_2/
  ├─ api/
  │   ├─ app.py
  │   ├─ simulacao_multipla_v2.py (ML paralelizado)
  │   ├─ analise_sensibilidade.py
  │   ├─ api_keys.py
  │   ├─ processamento_paralelo_dmcs.py
  │   ├─ gerar_relatorio_comparativo.py
  │   ├─ inserir_investimentos_historicos.py
  │   ├─ telemetria_integration.py
  │   ├─ gerar_relatorio_mensal.py
  │   ├─ gerar_telemetria_simulada.py
  │   └─ webhooks.py
  ├─ analytics/
  │   ├─ analise_metodologia.py
  │   └─ modelos_lstm.py
  ├─ frontend/
  │   ├─ index.html
  │   └─ dashboard_app.py
  ├─ docs/
  │   ├─ README_v1.2.md
  │   ├─ ARQUITETURA_DISTRIBUIDA.md
  │   ├─ PI_04_EVOLUCAO.md   ← plano v2.0 / PI 04
  │   ├─ MCP_SERVIDOR.md     ← Cursor / MCP
  │   ├─ GUIA_FUNCIONALIDADES_USUARIOS.md  ← potenciais utilizadores
  │   ├─ LIMITACOES_TECNICAS.md
  │   └─ RESUMOS_TECNICOS.md
  ├─ tests/
  │   └─ test_api.py
  ├─ benchmark_paralelo.py
  ├─ requirements.txt
  └─ .env.example
```

## Instalação

```bash
python -m venv .venv && source .venv/bin/activate  # (Windows: .venv\Scripts\activate)
pip install -r requirements.txt
cp .env.example .env
# edite .env com credenciais e URI do Mongo
```

> MongoDB local (alternativa em Docker):  
```bash
docker run -d -p 27017:27017 --name mongodb mongo:latest
```

## Execução

**Backend (Flask):**
```bash
cd api
python app.py
```

**Dashboard (Dash):**
```bash
cd frontend
python dashboard_app.py
```

**Frontend (HTML):** abra `frontend/index.html` no navegador.

**Benchmark de Performance:**
```bash
python benchmark_paralelo.py
```

## Endpoints principais (29 endpoints)

### Autenticação e Segurança
- `POST /api/login` -> JWT
- `GET /api/health` -> Health check

### Dados Operacionais
- `GET /api/dados_historicos?periodo=12M` -> Dados históricos
- `GET /api/previsoes_futuras?periodo=12M&anos_futuros=6` -> Dados históricos + previsões futuras
- `POST /api/inserir_dados` *(JWT opcional)*
- `POST /api/limpar_dados_inseridos` *(JWT opcional)*
- `POST /api/restaurar_dados_originais` *(JWT opcional)*
- `POST /api/deletar_dados` *(JWT opcional)*

### Gestão de Investimentos
- `POST /api/investimentos` -> Inserir/atualizar investimentos manualmente
- `GET /api/investimentos` -> Listar investimentos cadastrados
- `DELETE /api/investimentos/<ano>` -> Deletar investimentos de um ano
- `POST /api/investimentos/importar_csv` -> Importar investimentos via CSV
- `POST /api/investimentos/calcular_historicos` -> Calcular e inserir investimentos históricos

### Machine Learning e Simulação
- `POST /api/simulacao_investimento` *(MÚLTIPLOS MODELOS ML - PARALELIZADO)*
- `GET /api/analise_impacto` -> Análise de impacto dos investimentos
- `GET /api/comparar_modelos` -> Comparação de modelos ML
- `POST /api/analise_sensibilidade` -> Análise de sensibilidade completa

### Telemetria e IoT
- `POST /api/importar_telemetria` *(payload JSON com lista 'registros')*
- `POST /api/gerar_telemetria_simulada` -> Gera dados simulados realistas
- `POST /api/processar_dmcs_paralelo` -> Processamento paralelo de múltiplos DMCs

### API Keys para Sensores
- `POST /api/api_keys/gerar` -> Gerar nova API Key
- `GET /api/api_keys` -> Listar API Keys
- `DELETE /api/api_keys/<device_id>` -> Revogar API Key
- `POST /api/api_keys/<device_id>/rotacionar` -> Rotacionar API Key

### Relatórios
- `POST /api/relatorios/mensal` -> Gera PDF em `relatorios/`
- `GET /api/relatorios/comparativo?formato=json|csv` -> Relatório comparativo de modelos

### Webhooks
- `POST /api/webhooks` -> Registrar webhook
- `GET /api/webhooks` -> Listar webhooks
- `DELETE /api/webhooks` -> Deletar webhook

### Utilitários
- `GET /favicon.ico` -> Favicon (evita 404)
- `GET /` -> Informações da API

## Simulação Avançada de Investimentos

### **Modelos Disponíveis**
- **Regressão Linear Múltipla:** Modelo baseline, rápido e interpretável
- **Random Forest:** Ensemble de árvores, robusto a overfitting
- **XGBoost:** Gradient boosting, alta performance

### **Paralelização**
O treinamento de modelos é paralelizado usando `joblib`:
- Treinamento de múltiplos modelos simultaneamente
- Uso de todos os núcleos disponíveis (`n_jobs=-1`)
- Ganhos de performance demonstrados em benchmark

### **Métricas de Avaliação**
- **R² Score:** Qualidade do ajuste (0-1, maior é melhor)
- **RMSE:** Erro quadrático médio (menor é melhor)
- **MAE:** Erro absoluto médio (menor é melhor)
- **MAPE:** Erro percentual absoluto médio (menor é melhor)

### **Como Usar**
1. Acesse o frontend HTML
2. Configure anos e investimentos no formato JSON
3. Execute simulação para ver projeções
4. Use "Análise de Impacto" para entender eficiência dos investimentos
5. Use "Comparar Modelos" para ver performance de cada modelo

## Arquitetura Distribuída

O sistema segue uma arquitetura distribuída com os seguintes componentes:

1. **Sensores IoT (DMCs):** Dispositivos distribuídos geograficamente
2. **API Flask:** Backend REST com processamento paralelo
3. **MongoDB:** Banco de dados NoSQL distribuído
4. **Processamento ML:** Paralelizado com joblib
5. **Dashboards:** Frontend HTML e Dash

Veja documentação completa em: `docs/ARQUITETURA_DISTRIBUIDA.md`

## Protocolos e Comunicação

- **HTTP REST:** Comunicação entre componentes
- **JSON:** Formato de dados
- **JWT:** Autenticação distribuída
- **MongoDB Wire Protocol:** Comunicação com banco de dados

## Computação Paralela

### **Implementação**
- **joblib:** Paralelização de treinamento de modelos
- **scikit-learn:** Suporte nativo a paralelização (`n_jobs`)
- **XGBoost:** Paralelização de gradient boosting

### **Benchmark**
Execute `python benchmark_paralelo.py` para ver:
- Tempo de execução sequencial vs. paralelo
- Speedup alcançado
- Redução percentual de tempo

## Observações

- O módulo `analytics/modelos_lstm.py` usa TensorFlow **opcional** (não incluído no `requirements.txt`).  
  Se desejar LSTM, instale `tensorflow` e ajuste conforme GPU/CPU.
- XGBoost é opcional mas recomendado para melhor performance.
- A paralelização funciona melhor com datasets maiores e múltiplos modelos.

## Funcionalidades Implementadas

### Gestão de Investimentos
- ✅ Inserção manual de investimentos por ano
- ✅ Importação via CSV
- ✅ Cálculo automático de investimentos históricos
- ✅ Integração com previsões futuras
- ✅ Priorização de investimentos manuais sobre estimativas

### Gráficos Preditivos
- ✅ Visualização de dados históricos (2019-2024)
- ✅ Previsões futuras usando modelos ML
- ✅ Diferenciação visual entre histórico e previsões
- ✅ Configuração de anos futuros a prever

## Limitações Técnicas

- **Dependência de dados:** Requer dados históricos para treinamento
- **Sensores reais:** Atualmente usa dados simulados
- **Paralelismo:** Limitado a CPU (GPU opcional para LSTM)
- **Escalabilidade:** MongoDB single-node (replicação conceitual)
- **WebSockets:** Não implementado (polling funciona bem)

## Trabalhos Futuros

### **Curto Prazo**
- [ ] **PI 04 / v2.0:** ver checklist em [PI_04_EVOLUCAO.md](./PI_04_EVOLUCAO.md) (supervisionado avançado, não supervisionado, OCR, novas coleções e endpoints)
- [ ] Implementar WebSockets para atualizações em tempo real
- [x] ~~Adicionar API Keys para autenticação de sensores~~ ✅ **IMPLEMENTADO**
- [x] ~~Implementar análise de sensibilidade~~ ✅ **IMPLEMENTADO**
- [ ] Configurar HTTPS/TLS

### **Médio Prazo**
- [ ] Integração com sensores IoT reais (MQTT)
- [ ] Replicação MongoDB real
- [ ] Cache (Redis) para consultas frequentes
- [ ] Message Queue (RabbitMQ) para processamento assíncrono

### **Longo Prazo**
- [ ] GPU/CUDA para treinamento LSTM
- [ ] Spark/Dask para Big Data
- [ ] Sharding MongoDB para escalabilidade
- [ ] Deploy em cloud (AWS/Azure/GCP)
- [ ] Integração com APIs ambientais
- [ ] Uso em outras cidades/regiões

## Testes Automatizados (Pytest)
Rode:
```bash
pytest -q
```
Cobertura: saúde da API, login, importação de telemetria (com **mock** de entrega de webhooks) e carga de dados históricos.

## Licença
Uso acadêmico/experimental.

## Webhooks de Alarmes

Endpoints:
- `POST /api/webhooks` { "url": "...", "secret": "opcional" } → registra
- `GET /api/webhooks` → lista
- `DELETE /api/webhooks` { "url": "..." } → remove

Evento entregue (JSON):
```json
{
  "type": "telemetry.anomaly",
  "dmc_id": "DMC-TRD-001",
  "pressure_bar": 0.3,
  "status": "OK"
}
```
Assinatura HMAC-SHA256 no cabeçalho: `X-Webhook-Signature` (se `secret` informado).

> Disparo automático ocorre ao importar telemetria com anomalia (p < 0.5 bar ou status != OK/WARN).

---

**Versão:** 1.2 (documentação ampliada com PI 04 em março/2025)  
**Data:** Janeiro 2025  
**Projeto Integrador:** SENAI/FATESG/SANEAGO

