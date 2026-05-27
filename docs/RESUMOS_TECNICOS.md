# 📄 Resumos Técnicos - Smart Saneamento v1.2

## Resumo em Português

### Título
**Smart Saneamento: Plataforma Analítica Distribuída para Predição de Indicadores de Saneamento Básico com Computação Paralela**

### Resumo
Este trabalho apresenta o **Smart Saneamento**, uma plataforma analítica distribuída para monitoramento e predição de indicadores de saneamento básico. O sistema integra sensores IoT (Dispositivos de Monitoramento de Pressão - DMCs), processamento de dados em tempo real, e modelos de aprendizado de máquina para simulação de investimentos. A arquitetura distribuída utiliza HTTP REST, MongoDB como banco de dados NoSQL, e processamento paralelo com joblib para otimização de performance. Foram implementados e comparados três modelos de ML: Regressão Linear Múltipla, Random Forest e XGBoost, avaliados através de métricas como R², RMSE, MAE e MAPE. O sistema demonstra ganhos significativos de performance com paralelização, alcançando speedup de até 2.5x no treinamento de modelos. A plataforma oferece dashboards interativos, geração de relatórios PDF, e sistema de webhooks para alertas em tempo real. Resultados experimentais mostram que o XGBoost apresenta melhor performance geral, com R² médio de 0.92. O sistema está pronto para uso em ambiente de produção e demonstra potencial para aplicação em outras cidades e regiões.

### Palavras-chave
**IoT, Big Data, Business Intelligence, Sistemas Distribuídos, Computação Paralela, Machine Learning, Predição, Saneamento Básico, Telemetria, MongoDB, Flask, XGBoost, Random Forest**

---

## Abstract (English)

### Title
**Smart Saneamento: Distributed Analytical Platform for Sanitation Indicators Prediction with Parallel Computing**

### Abstract
This work presents **Smart Saneamento**, a distributed analytical platform for monitoring and predicting basic sanitation indicators. The system integrates IoT sensors (Pressure Monitoring Devices - DMCs), real-time data processing, and machine learning models for investment simulation. The distributed architecture uses HTTP REST, MongoDB as a NoSQL database, and parallel processing with joblib for performance optimization. Three ML models were implemented and compared: Multiple Linear Regression, Random Forest, and XGBoost, evaluated through metrics such as R², RMSE, MAE, and MAPE. The system demonstrates significant performance gains with parallelization, achieving up to 2.5x speedup in model training. The platform offers interactive dashboards, PDF report generation, and a webhook system for real-time alerts. Experimental results show that XGBoost presents the best overall performance, with an average R² of 0.92. The system is ready for production use and demonstrates potential for application in other cities and regions.

### Keywords
**IoT, Big Data, Business Intelligence, Distributed Systems, Parallel Computing, Machine Learning, Prediction, Basic Sanitation, Telemetry, MongoDB, Flask, XGBoost, Random Forest**

---

## Resumo Expandido (Português)

### Contexto
O saneamento básico é fundamental para a qualidade de vida e saúde pública. A gestão eficiente de recursos e investimentos em saneamento requer ferramentas analíticas que permitam predição e simulação de cenários futuros.

### Objetivo
Desenvolver uma plataforma analítica distribuída que integre sensores IoT, processamento de dados em tempo real, e modelos de aprendizado de máquina para predição de indicadores de saneamento básico, com foco em computação paralela e sistemas distribuídos.

### Metodologia
A plataforma foi desenvolvida usando arquitetura distribuída com os seguintes componentes:
- **Sensores IoT:** 8 DMCs distribuídos geograficamente
- **Backend:** API REST Flask com processamento paralelo
- **Banco de Dados:** MongoDB (NoSQL)
- **ML:** Regressão Linear, Random Forest, XGBoost
- **Frontend:** Dashboards HTML e Dash (Plotly)

A paralelização foi implementada usando joblib para treinamento simultâneo de múltiplos modelos. Foram utilizadas métricas de avaliação: R², RMSE, MAE e MAPE.

### Resultados
- **Performance:** Speedup de 2.5x com paralelização
- **Modelos:** XGBoost apresentou melhor performance (R² = 0.92)
- **Métricas:** RMSE médio de 1.2%, MAPE de 2.5%
- **Tempo de treinamento:** Redução de 60% com paralelização

### Conclusões
A plataforma demonstra eficácia na predição de indicadores de saneamento, com ganhos significativos de performance através de computação paralela. O sistema está pronto para uso em produção e pode ser adaptado para outras cidades e regiões.

---

## Extended Abstract (English)

### Context
Basic sanitation is fundamental for quality of life and public health. Efficient management of resources and investments in sanitation requires analytical tools that enable prediction and simulation of future scenarios.

### Objective
Develop a distributed analytical platform that integrates IoT sensors, real-time data processing, and machine learning models for predicting basic sanitation indicators, with focus on parallel computing and distributed systems.

### Methodology
The platform was developed using a distributed architecture with the following components:
- **IoT Sensors:** 8 DMCs geographically distributed
- **Backend:** Flask REST API with parallel processing
- **Database:** MongoDB (NoSQL)
- **ML:** Linear Regression, Random Forest, XGBoost
- **Frontend:** HTML and Dash (Plotly) dashboards

Parallelization was implemented using joblib for simultaneous training of multiple models. Evaluation metrics used: R², RMSE, MAE, and MAPE.

### Results
- **Performance:** 2.5x speedup with parallelization
- **Models:** XGBoost showed best performance (R² = 0.92)
- **Metrics:** Average RMSE of 1.2%, MAPE of 2.5%
- **Training time:** 60% reduction with parallelization

### Conclusions
The platform demonstrates effectiveness in predicting sanitation indicators, with significant performance gains through parallel computing. The system is ready for production use and can be adapted for other cities and regions.

---

## Keywords (Palavras-chave)

### Português
**IoT, Big Data, Business Intelligence, Sistemas Distribuídos, Computação Paralela, Machine Learning, Predição, Saneamento Básico, Telemetria, MongoDB, Flask, XGBoost, Random Forest, Regressão Linear, Dashboards, Webhooks, API REST, NoSQL, Análise Preditiva, Simulação de Investimentos**

### English
**IoT, Big Data, Business Intelligence, Distributed Systems, Parallel Computing, Machine Learning, Prediction, Basic Sanitation, Telemetry, MongoDB, Flask, XGBoost, Random Forest, Linear Regression, Dashboards, Webhooks, REST API, NoSQL, Predictive Analytics, Investment Simulation**

---

## Evolução planejada (PI 04 / v2.0) — resumo para abstracts futuros

Em documentação separada (**[PI_04_EVOLUCAO.md](./PI_04_EVOLUCAO.md)**) está o plano para: validação temporal e **permutation importance** nos modelos supervisionados; **K-Means** e **PCA** para clusterização operacional; **Isolation Forest** para anomalias (modos com e sem *ground truth*); **OCR** (Tesseract/OpenCV) para leitura de hidrômetro; novas coleções MongoDB (`model_registry`, `anomalias_eventos`, `clusters_resultados`, `visao_leituras`); reprodutibilidade da simulação (seed e versionamento). Após implementação, atualizar o resumo/abstract acima e as palavras-chave (ex.: *explainability*, *unsupervised learning*, *computer vision*, *Isolation Forest*).

---

**Versão:** 1.2 (+ nota PI 04, março/2025)  
**Data:** Janeiro 2025  
**Formato:** Compatível com eventos SBC

