# Guia de funcionalidades — Smart Saneamento v1.2

Documento para **potenciais utilizadores**: o que a plataforma faz, para quem serve e como as peças se relacionam. Não substitui o manual técnico (`README_v1.2.md`).

---

## 1. Para quem é esta plataforma

| Perfil | O que pode fazer |
|--------|------------------|
| **Gestor ou decisor público** | Acompanhar indicadores de cobertura (água/esgoto), perdas e população; ver previsões simplificadas; explorar simulações de investimento e relatórios. |
| **Analista ou engenheiro** | Carregar e limpar dados operacionais; gerir investimentos; correr modelos de ML comparativos; analisar sensibilidade; trabalhar telemetria e relatórios PDF. |
| **Equipa de operação / IoT** | Registar sensores com API Key; enviar leituras de pressão e estado; receber alertas por webhook quando há anomalias. |
| **Integrador ou programador** | Consumir a **API REST** para automatizar relatórios, ETL ou dashboards próprios; opcionalmente usar o **servidor MCP** com assistentes de IA. |
| **Estudante ou avaliador académico** | Reproduzir cenários com dados simulados; documentação de arquitetura, limitações e roadmap (PI 04). |

**Pré-requisito geral:** o **MongoDB** tem de estar acessível e a **API Flask** em execução (exceto leitura estática do HTML sem gráficos). O dashboard HTML fala com `http://localhost:5000` por defeito.

---

## 2. Visão por áreas funcionais

### 2.1 Indicadores históricos e previsões

**Objetivo:** Ver a evolução da cobertura de água e esgoto, perdas hídricas e população ao longo dos anos.

**O que o sistema faz**

- Carrega séries por período (ex.: `12M`).
- Se ainda não existirem dados na base, **cria automaticamente** um conjunto de exemplo (2019–2024) para demonstração.
- Gera **previsões para anos futuros** com modelo de regressão linear simples (tendência temporal), útil para gráficos de “histórico + futuro”.

**Onde usar:** secção **“Evolução e Previsões dos Indicadores”** no dashboard web; endpoints `GET /api/dados_historicos` e `GET /api/previsoes_futuras`.

**Quem beneficia:** gestores e analistas que precisam de uma linha de base visual rápida.

---

### 2.2 Gestão de dados operacionais

**Objetivo:** Manter a tabela de indicadores anuais (ou por período) alinhada à realidade ou a cenários de estudo.

**O que o sistema faz**

- **Inserir ou atualizar** um ano/período com estrutura JSON (água, esgoto, perdas, população).
- **Remover** dados futuros inseridos (limpeza de cenários).
- **Restaurar** o período (apaga documentos desse período para voltar a carregar seed ou novos dados).
- **Apagar** um ano específico.

**Quem beneficia:** analistas que montam cenários académicos ou de planeamento.

**Nota:** no dashboard HTML há ações ligadas a estes fluxos (incluindo eliminação por ano na tabela quando disponível).

---

### 2.3 Gestão de investimentos

**Objetivo:** Registar quanto se investe em água e esgoto por ano, para alimentar modelos de simulação e previsões mais realistas.

**O que o sistema faz**

- **Inserir manualmente** investimento em água e esgoto por ano e período.
- **Listar** investimentos, com filtro opcional por intervalo de anos.
- **Importar ficheiro CSV** com colunas `ano`, `invest_agua`, `invest_esgoto` (e opcionalmente `periodo`).
- **Calcular investimentos históricos** a partir da evolução dos indicadores já guardados (útil para preencher anos anteriores sem valores manuais).
- **Apagar** o registo de investimento de um ano.

**Onde usar:** secção **“Gestão de Investimentos”** no dashboard web.

**Quem beneficia:** gestores e analistas que ligam política de investimento aos indicadores.

---

### 2.4 Simulação de investimentos com machine learning

**Objetivo:** Projectar indicadores para anos futuros **à luz** de planos de investimento em água e esgoto, usando modelos estatísticos.

**O que o sistema faz**

- Treina **vários modelos** (regressão linear múltipla, Random Forest, XGBoost) com paralelismo quando disponível.
- Compara modelos por métricas (R², RMSE, MAE, MAPE) e escolhe o melhor por indicador.
- Devolve projeções de cobertura, perdas e população para os anos e investimentos que indicar (via JSON).
- Mostra **informação dos modelos** (desempenho, tempos) na interface.

**Funcionalidades de apoio (API / fluxos avançados)**

- **Análise de impacto:** resume a relação entre investimento e evolução dos indicadores nos dados históricos.
- **Comparar modelos:** relatório de desempenho dos modelos após treino.
- **Análise de sensibilidade:** varia investimentos ou população à volta de um cenário base e devolve efeitos nas projeções.

**Onde usar:** secção **“Simulador de Investimentos”** no dashboard web; botões de análise de impacto e comparativos onde estiverem ligados.

**Quem beneficia:** analistas e equipas de planeamento que precisam de cenários “e se investirmos X?”.

---

### 2.5 Telemetria de pressão (DMCs)

**Objetivo:** Simular ou integrar leituras de **dispositivos de monitorização** (pressão, bateria, sinal, firmware, estado).

**O que o sistema faz**

- **Gerar dados simulados** em volume configurável (quantidade, dias, intervalo entre leituras, com ou sem anomalias), e **gravar** na base (opcional).
- **Importar** lotes de registos no formato definido pela API (timestamp, id do DMC, pressão, etc.).
- **Marcar anomalias** por regras simples (ex.: pressão muito baixa, estado fora de OK/WARN).
- **Processar vários DMCs em paralelo** quando há volumes maiores de importação.

**Onde usar:** secção **“Telemetria”** no dashboard web (geração simulada, importação, relatório mensal).

**Quem beneficia:** equipas de operação, laboratório de IoT e integradores que testam pipelines antes de campo.

---

### 2.6 Alertas e integrações (webhooks)

**Objetivo:** Avisar sistemas externos quando uma leitura é considerada anómala.

**O que o sistema faz**

- **Registar** URL (e segredo opcional para assinatura HMAC).
- **Listar** e **remover** webhooks.
- Ao importar telemetria com anomalia, **dispara** eventos JSON para as URLs registadas.

**Quem beneficia:** integradores que ligam a bilheteiras, SMS, Slack ou outras ferramentas de alarme.

---

### 2.7 Segurança de acesso (utilizadores e dispositivos)

**Objetivo:** Controlar quem acede à API e quais dispositivos podem enviar dados.

**O que o sistema faz**

- **Login** com utilizador e palavra-passe → recebe **token JWT** (sessão) para operações que o aceitam.
- **API Keys** por dispositivo: gerar, listar, revogar e **rodar** chave; validação no envio de telemetria (cabeçalho adequado).

**Quem beneficia:** administradores técnicos e integradores IoT.

**Nota:** em ambiente de desenvolvimento muitos endpoints aceitam JWT **opcional**; em produção deve endurecer-se a política (ver limitações técnicas).

---

### 2.8 Relatórios

**Objetivo:** Extrair informação para arquivo ou apresentação.

**O que o sistema faz**

- **Relatório mensal em PDF** com resumo da telemetria do mês corrente (quando há dados).
- **Relatório comparativo de modelos** em JSON (resposta direta) ou CSV (ficheiro gerado no servidor).

**Quem beneficia:** gestores e relatores académicos.

---

### 2.9 Monitorização rápida da API

**Objetivo:** Confirmar que o serviço e a base respondem.

**O que o sistema faz**

- **Health check** com tempo de atividade e contagem de documentos de telemetria.

**Quem beneficia:** operação e desenvolvimento.

---

### 2.10 Dashboards interativos

| Interface | Descrição para o utilizador |
|-----------|---------------------------|
| **Página web (`frontend/index.html`)** | Experiência principal: login, gráficos de indicadores e previsões, investimentos, telemetria, simulador ML, tabelas e ações de dados. Abrir no navegador com a API ligada. |
| **Aplicação Dash (`frontend/dashboard_app.py`)** | Dashboard alternativo em Python: lê diretamente o MongoDB e mostra gráficos Plotly (dados operacionais e telemetria). Corre em porta própria (ex.: 8050). |

---

### 2.11 Ferramentas para programadores e IA (opcional)

- **API REST:** todos os fluxos acima estão expostos como URLs HTTP; permitem integrar com Excel, Power BI, outro backend ou mobile.
- **Servidor MCP:** catálogo de “ferramentas” para assistentes (ex.: Cursor) chamarem a mesma API sem copiar URLs manualmente. Ver `docs/MCP_SERVIDOR.md`.

---

## 3. Mapa rápido — endpoints da API (referência)

| Área | Método | Caminho (resumo) |
|------|--------|------------------|
| Login | POST | `/api/login` |
| Saúde | GET | `/api/health` |
| Indicadores | GET | `/api/dados_historicos`, `/api/previsoes_futuras` |
| Dados operacionais | POST | `/api/inserir_dados`, `/api/limpar_dados_inseridos`, `/api/restaurar_dados_originais`, `/api/deletar_dados` |
| Investimentos | GET/POST/DELETE | `/api/investimentos`, `/api/investimentos/calcular_historicos`, `/api/investimentos/importar_csv` |
| ML | POST/GET | `/api/simulacao_investimento`, `/api/analise_impacto`, `/api/comparar_modelos`, `/api/analise_sensibilidade` |
| Telemetria | POST | `/api/importar_telemetria`, `/api/gerar_telemetria_simulada`, `/api/processar_dmcs_paralelo` |
| API Keys | POST/GET/DELETE | `/api/api_keys/...` |
| Webhooks | POST/GET/DELETE | `/api/webhooks` |
| Relatórios | GET/POST | `/api/relatorios/comparativo`, `/api/relatorios/mensal` |
| Informação | GET | `/` |

---

## 4. O que ainda não é (expectativas realistas)

- **Dados reais municipais** não vêm incluídos: usa os seus ou os gerados/simulados pela plataforma.
- **Sensores físicos** não são obrigatórios: o fluxo típico de demo usa **telemetria simulada**.
- **WebSockets e MQTT** não fazem parte da versão atual descrita aqui (podem constar como evolução na documentação técnica).
- **PI 04 (v2.0):** validação temporal avançada, clusterização, Isolation Forest formal, OCR de hidrômetro e novas coleções estão **planeados** em `docs/PI_04_EVOLUCAO.md`, não como funcionalidade já entregue na v1.2.

---

## 5. Documentos relacionados

- Manual técnico e instalação: `docs/README_v1.2.md`  
- Arquitetura: `docs/ARQUITETURA_DISTRIBUIDA.md`  
- Limitações: `docs/LIMITACOES_TECNICAS.md`  
- Roadmap PI 04: `docs/PI_04_EVOLUCAO.md`  
- MCP: `docs/MCP_SERVIDOR.md`  
- Estado detalhado do projeto: `STATUS_ATUAL_PROJETO.md`  

---

**Versão do guia:** 1.0 · alinhado ao Smart Saneamento v1.2
