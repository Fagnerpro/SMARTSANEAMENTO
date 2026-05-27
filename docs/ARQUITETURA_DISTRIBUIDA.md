# 🏗️ Arquitetura Distribuída - Smart Saneamento v1.2

## 📊 Diagrama de Arquitetura

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        CAMADA DE SENSORES IoT                           │
│                                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                │
│  │  DMC-TRD-001 │  │  DMC-TRD-002 │  │  DMC-TRD-003 │  ... (8 DMCs)  │
│  │  (Zona Norte)│  │  (Zona Sul)  │  │  (Zona Leste)│                │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘                │
│         │                 │                 │                          │
│         └─────────────────┴─────────────────┘                          │
│                           │                                             │
│                    [Protocolo HTTP REST]                                │
│                    [JSON Payload]                                       │
│                    [Autenticação: JWT/API Key]                          │
└───────────────────────────┼─────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    CAMADA DE API (Backend Flask)                        │
│                                                                         │
│  ┌──────────────────────────────────────────────────────────────┐     │
│  │  Flask REST API (Porta 5000)                                 │     │
│  │  ┌────────────────────────────────────────────────────────┐  │     │
│  │  │  Endpoints:                                            │  │     │
│  │  │  • POST /api/importar_telemetria                       │  │     │
│  │  │  • POST /api/gerar_telemetria_simulada                 │  │     │
│  │  │  • POST /api/simulacao_investimento                    │  │     │
│  │  │  • GET  /api/dados_historicos                          │  │     │
│  │  │  • POST /api/webhooks                                  │  │     │
│  │  └────────────────────────────────────────────────────────┘  │     │
│  │                                                              │     │
│  │  ┌────────────────────────────────────────────────────────┐  │     │
│  │  │  Módulos de Processamento:                             │  │     │
│  │  │  • telemetria_integration.py                           │  │     │
│  │  │  • simulacao_multipla_v2.py (ML paralelizado)         │  │     │
│  │  │  • gerar_relatorio_mensal.py                           │  │     │
│  │  │  • webhooks.py                                         │  │     │
│  │  │  [PI 04:] ml_supervisionado_avancado · ml_nao_superv.  │  │     │
│  │  │           visao_hidrometro (a criar)                   │  │     │
│  │  └────────────────────────────────────────────────────────┘  │     │
│  └──────────────────────────────────────────────────────────────┘     │
│                           │                                             │
│                    [PyMongo Driver]                                     │
│                    [Connection Pool]                                    │
└───────────────────────────┼─────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────────────┐
│              CAMADA DE PERSISTÊNCIA (MongoDB)                           │
│                                                                         │
│  ┌──────────────────────────────────────────────────────────────┐     │
│  │  MongoDB (Porta 27017)                                       │     │
│  │  Database: saneamento                                        │     │
│  │  ┌────────────────────────────────────────────────────────┐  │     │
│  │  │  Collections:                                          │  │     │
│  │  │  • telemetria_pressao (dados de sensores)             │  │     │
│  │  │  • dados_operacionais (indicadores históricos)        │  │     │
│  │  │  • webhooks (configurações de alertas)                │  │     │
│  │  │  • investimentos, api_keys (conforme implementação)    │  │     │
│  │  └────────────────────────────────────────────────────────┘  │     │
│  │                                                              │     │
│  │  [PI 04 / v2.0 — coleções planejadas:]                      │     │
│  │  • model_registry · anomalias_eventos                      │     │
│  │  • clusters_resultados · visao_leituras                  │     │
│  │  (ver docs/PI_04_EVOLUCAO.md)                              │     │
│  │                                                              │     │
│  │  [Replicação: Conceitual - MongoDB Replica Set]            │     │
│  │  [Sharding: Futuro - para escalabilidade]                  │     │
│  └──────────────────────────────────────────────────────────────┘     │
└───────────────────────────┼─────────────────────────────────────────────┘
                            │
                            │ [Queries Agregadas]
                            │ [Índices Otimizados]
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────────────┐
│          CAMADA DE PROCESSAMENTO E ANÁLISE (ML Paralelo)                │
│                                                                         │
│  ┌──────────────────────────────────────────────────────────────┐     │
│  │  SimuladorSaneamento (Paralelizado com joblib)              │     │
│  │  ┌────────────────────────────────────────────────────────┐  │     │
│  │  │  Modelos de ML:                                        │  │     │
│  │  │  • Regressão Linear Múltipla (joblib n_jobs=-1)       │  │     │
│  │  │  • Random Forest (n_jobs=-1)                           │  │     │
│  │  │  • XGBoost (n_jobs=-1)                                 │  │     │
│  │  │  • LSTM (TensorFlow - GPU opcional)                    │  │     │
│  │  └────────────────────────────────────────────────────────┘  │     │
│  │                                                              │     │
│  │  ┌────────────────────────────────────────────────────────┐  │     │
│  │  │  Processamento Paralelo:                               │  │     │
│  │  │  • Treinamento de múltiplos modelos simultaneamente    │  │     │
│  │  │  • Validação cruzada paralela                          │  │     │
│  │  │  • Predições em batch paralelo                         │  │     │
│  │  └────────────────────────────────────────────────────────┘  │     │
│  └──────────────────────────────────────────────────────────────┘     │
└───────────────────────────┼─────────────────────────────────────────────┘
                            │
                            │ [Resultados JSON]
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    CAMADA DE APRESENTAÇÃO (Frontend)                    │
│                                                                         │
│  ┌──────────────────────────────────────────────────────────────┐     │
│  │  Dashboard HTML (Chart.js)                                   │     │
│  │  • Visualização de dados históricos                         │     │
│  │  • Simulação de investimentos                               │     │
│  │  • Gráficos interativos                                     │     │
│  └──────────────────────────────────────────────────────────────┘     │
│                                                                         │
│  ┌──────────────────────────────────────────────────────────────┐     │
│  │  Dashboard Dash (Plotly) - Porta 8050                       │     │
│  │  • Visualizações em tempo real                              │     │
│  │  • Análise de telemetria                                    │     │
│  │  • Gráficos interativos avançados                           │     │
│  └──────────────────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────────────────┘
```

## 🔄 Fluxo de Dados

### 1. **Coleta de Telemetria**
```
Sensores IoT → HTTP REST → API Flask → Validação → MongoDB
```

### 2. **Processamento e Análise**
```
MongoDB → Carregamento de Dados → Treinamento ML (Paralelo) → Predições
```

### 3. **Visualização**
```
MongoDB → API Flask → Frontend → Dashboards Interativos
```

### 4. **Alertas e Webhooks**
```
Telemetria → Detecção de Anomalias → Webhooks → Sistemas Externos
```

## 🔐 Protocolos e Padrões de Comunicação

### **HTTP REST**
- **Protocolo:** HTTP/1.1
- **Formato de Dados:** JSON
- **Autenticação:** JWT (JSON Web Tokens)
- **Endpoints:** RESTful API design

### **Autenticação Distribuída**
- **JWT:** Para usuários e aplicações
- **API Keys:** Para sensores IoT (futuro)
- **HMAC-SHA256:** Para assinatura de webhooks

### **Comunicação com MongoDB**
- **Driver:** PyMongo
- **Protocolo:** MongoDB Wire Protocol
- **Connection Pool:** Gerenciamento eficiente de conexões

## 📡 Componentes Distribuídos

### **1. Sensores IoT (DMCs)**
- **8 Dispositivos** distribuídos geograficamente
- **Comunicação:** HTTP REST com API
- **Frequência:** Configurável (padrão: 1 hora)
- **Dados:** Pressão, bateria, sinal (RSSI, SNR)

### **2. API Flask (Backend)**
- **Arquitetura:** Monolítica modular
- **Escalabilidade:** Horizontal (múltiplas instâncias)
- **Processamento:** Síncrono e assíncrono (webhooks)

### **3. MongoDB (Banco de Dados)**
- **Tipo:** NoSQL Document Store
- **Replicação:** Conceitual (MongoDB Replica Set)
- **Sharding:** Futuro para escalabilidade
- **Índices:** Otimizados para consultas frequentes

### **4. Processamento ML (Paralelo)**
- **Framework:** scikit-learn, XGBoost, TensorFlow
- **Paralelização:** joblib (múltiplos núcleos CPU)
- **GPU:** Opcional para LSTM (TensorFlow)

### **5. Frontend (Dashboards)**
- **HTML Dashboard:** Chart.js (estático)
- **Dash Dashboard:** Plotly (interativo, tempo real)

## 🔄 Políticas de Replicação e Sincronização

### **MongoDB Replica Set (Conceitual)**
```
Primary Node (Escrita)
    ↓
Secondary Node 1 (Leitura)
    ↓
Secondary Node 2 (Leitura)
```

**Benefícios:**
- Alta disponibilidade
- Tolerância a falhas
- Distribuição de carga de leitura

### **Sincronização de Dados**
- **Write Concern:** Maioria dos nós
- **Read Preference:** Secondary preferido (leitura)
- **Consistência:** Eventual consistency

## 🛡️ Segurança Distribuída

### **Autenticação**
- **JWT:** Tokens com expiração (8 horas)
- **API Keys:** Para sensores (futuro)
- **HMAC:** Assinatura de webhooks

### **Comunicação Segura**
- **HTTPS/TLS:** Configurável (futuro)
- **CORS:** Configurado para desenvolvimento
- **Validação:** Input validation em todos os endpoints

### **Autorização**
- **JWT Required:** Endpoints sensíveis
- **Optional JWT:** Endpoints públicos com funcionalidades limitadas

## ⚡ Computação Paralela

### **Treinamento de Modelos**
- **joblib:** Paralelização de treinamento
- **n_jobs=-1:** Usa todos os núcleos disponíveis
- **Benchmark:** Comparação sequencial vs. paralelo

### **Processamento de Dados**
- **Pandas:** Operações vetorizadas
- **NumPy:** Computação numérica otimizada
- **Batch Processing:** Processamento em lotes

## 📊 Métricas de Performance

### **Tempo de Resposta**
- API: < 200ms (média)
- Treinamento ML: Variável (depende do tamanho dos dados)
- Consultas MongoDB: < 50ms (com índices)

### **Throughput**
- Telemetria: 100+ registros/segundo
- Predições: 1000+ predições/segundo (paralelo)

## 🚀 Escalabilidade Futura

### **Horizontal Scaling**
- Múltiplas instâncias da API Flask
- Load balancer (Nginx/Apache)
- MongoDB Sharding

### **Vertical Scaling**
- GPU para LSTM
- Mais RAM para processamento
- SSD para MongoDB

### **Melhorias Planejadas**
- WebSockets para tempo real
- MQTT para sensores IoT
- Cache (Redis) para consultas frequentes
- Message Queue (RabbitMQ) para processamento assíncrono

## 📌 Evolução v2.0 (PI 04) — referência

O detalhamento das novas **coleções**, **módulos de ML** (supervisionado avançado, K-Means/PCA, Isolation Forest, OCR), **endpoints REST** e **ordem de implementação** está em **[PI_04_EVOLUCAO.md](./PI_04_EVOLUCAO.md)**. O diagrama acima permanece válido; as caixas entre parênteses `[PI 04]` indicam extensões aditivas sobre a v1.2.

---

**Versão:** 1.2 (+ notas PI 04, março/2025)  
**Data:** 27/01/2025  
**Autor:** Smart Saneamento Team

