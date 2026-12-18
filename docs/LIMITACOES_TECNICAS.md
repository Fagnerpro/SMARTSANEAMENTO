# ⚠️ Limitações Técnicas do Sistema
## Smart Saneamento v1.2

**Data:** 27/01/2025

---

## 📋 Visão Geral

Este documento descreve as limitações técnicas conhecidas do sistema Smart Saneamento v1.2, incluindo dependências, restrições e áreas que requerem melhorias futuras.

---

## 🔴 Limitações Críticas

### 1. **Dependência de Dados Históricos**
- **Descrição:** O sistema requer dados históricos suficientes para treinamento dos modelos de ML.
- **Impacto:** Sem dados históricos, os modelos não podem ser treinados e as predições não funcionam.
- **Solução Temporária:** Sistema de seed automático com dados de exemplo.
- **Solução Futura:** Implementar modelos pré-treinados ou transfer learning.

### 2. **MongoDB Obrigatório**
- **Descrição:** O sistema depende completamente do MongoDB rodando.
- **Impacto:** Se o MongoDB não estiver disponível, o sistema não funciona.
- **Solução Temporária:** Mensagens de erro claras.
- **Solução Futura:** Implementar fallback para SQLite ou sistema de cache.

### 3. **Sensores Reais Não Implementados**
- **Descrição:** Atualmente o sistema usa apenas dados simulados de telemetria.
- **Impacto:** Não há integração com sensores IoT reais.
- **Solução Temporária:** Gerador de dados simulados robusto.
- **Solução Futura:** Integração com MQTT e sensores reais.

---

## 🟡 Limitações de Performance

### 4. **Paralelismo Limitado a CPU**
- **Descrição:** A paralelização atual usa apenas CPU (joblib).
- **Impacto:** Não aproveita GPUs para treinamento de modelos mais complexos.
- **Solução Atual:** Paralelização eficiente com joblib (até 2.5x speedup).
- **Solução Futura:** Suporte a GPU/CUDA para LSTM e modelos maiores.

### 5. **Processamento Sequencial de Algumas Operações**
- **Descrição:** Algumas operações ainda são sequenciais (ex: geração de relatórios PDF).
- **Impacto:** Pode ser lento para grandes volumes de dados.
- **Solução Futura:** Paralelizar geração de relatórios e outras operações.

### 6. **Sem Cache de Resultados**
- **Descrição:** Resultados de consultas não são cacheados.
- **Impacto:** Consultas repetidas são mais lentas.
- **Solução Futura:** Implementar Redis ou cache em memória.

---

## 🟠 Limitações de Escalabilidade

### 7. **MongoDB Single-Node**
- **Descrição:** Configuração atual usa MongoDB single-node.
- **Impacto:** Sem replicação real, sem sharding, limitado a um servidor.
- **Solução Atual:** Documentação conceitual de replicação.
- **Solução Futura:** Implementar MongoDB Replica Set e Sharding.

### 8. **API Flask Monolítica**
- **Descrição:** API Flask roda em modo single-threaded (desenvolvimento).
- **Impacto:** Não escala horizontalmente sem load balancer.
- **Solução Atual:** Funciona bem para desenvolvimento e testes.
- **Solução Futura:** Deploy com Gunicorn/uWSGI e load balancer.

### 9. **Sem Message Queue**
- **Descrição:** Processamento assíncrono limitado (apenas webhooks).
- **Impacto:** Operações longas bloqueiam requisições.
- **Solução Futura:** Implementar RabbitMQ ou Redis Queue.

---

## 🔵 Limitações de Segurança

### 10. **HTTPS/TLS Não Configurado**
- **Descrição:** Sistema roda em HTTP (modo desenvolvimento).
- **Impacto:** Dados trafegam sem criptografia.
- **Solução Atual:** Adequado para desenvolvimento local.
- **Solução Futura:** Configurar HTTPS/TLS em produção.

### 11. **Credenciais Padrão**
- **Descrição:** Resolvido em 17/12/2026: não há mais senha padrão no código.
- **Impacto:** Em produção a API não inicia sem `ADMIN_PASSWORD` (12+ caracteres) e `JWT_SECRET_KEY` (32+ caracteres). Em desenvolvimento, sem essas variáveis, a API gera valores aleatórios a cada início.
- **Solução Atual:** Variáveis de ambiente (.env); comparação de senha em tempo constante.
- **Solução Futura:** Forçar mudança de senha no primeiro login.

### 12. **JWT Opcional em Muitos Endpoints**
- **Descrição:** Muitos endpoints usam `@jwt_required(optional=True)`.
- **Impacto:** Funcionalidades disponíveis sem autenticação.
- **Solução Atual:** Adequado para desenvolvimento.
- **Solução Futura:** Tornar autenticação obrigatória em produção.

---

## 🟢 Limitações de Funcionalidades

### 13. **WebSockets Não Implementados**
- **Descrição:** Atualizações em tempo real requerem polling.
- **Impacto:** Dashboards não atualizam automaticamente.
- **Solução Futura:** Implementar WebSockets para tempo real.

### 14. **Análise de Sensibilidade Básica**
- **Descrição:** Análise de sensibilidade implementada mas pode ser expandida.
- **Impacto:** Análises mais complexas não disponíveis.
- **Solução Futura:** Adicionar mais variáveis e análises estatísticas.

### 15. **Relatórios PDF Limitados**
- **Descrição:** Relatórios PDF têm formato fixo.
- **Impacto:** Personalização limitada.
- **Solução Futura:** Templates customizáveis.

---

## 📊 Limitações de Dados

### 16. **Dados Abertos Dependentes**
- **Descrição:** Sistema depende de dados abertos ou simulados.
- **Impacto:** Qualidade dos dados pode variar.
- **Solução:** Validação de dados implementada.

### 17. **Sem Validação de Dados Externos**
- **Descrição:** Dados importados não são validados extensivamente.
- **Impacto:** Dados inválidos podem causar erros.
- **Solução Futura:** Schema validation e sanitização.

---

## 🔧 Limitações de Infraestrutura

### 18. **Sem Containerização**
- **Descrição:** Sistema não está containerizado (Docker).
- **Impacto:** Deploy mais complexo.
- **Solução Futura:** Criar Dockerfile e docker-compose.

### 19. **Sem CI/CD**
- **Descrição:** Sem pipeline de integração contínua.
- **Impacto:** Testes e deploy manuais.
- **Solução Futura:** Implementar GitHub Actions ou similar.

### 20. **Sem Monitoramento**
- **Descrição:** Sem sistema de monitoramento e alertas.
- **Impacto:** Problemas podem passar despercebidos.
- **Solução Futura:** Integrar Prometheus, Grafana ou similar.

---

## 📈 Limitações de Modelos ML

### 21. **Modelos Limitados**
- **Descrição:** Apenas 3 modelos implementados (Linear, RF, XGBoost).
- **Impacto:** Outros modelos podem ter melhor performance.
- **Solução Futura:** Adicionar mais modelos (SVM, Neural Networks, etc.).

### 22. **Sem Validação Cruzada Automática**
- **Descrição:** Validação cruzada não é automática.
- **Impacto:** Pode haver overfitting.
- **Solução Futura:** Implementar k-fold cross-validation.

### 23. **Sem Tuning de Hiperparâmetros**
- **Descrição:** Hiperparâmetros são fixos.
- **Impacto:** Performance pode não ser ótima.
- **Solução Futura:** Implementar GridSearch ou RandomSearch.

---

## 🔮 Planejamento PI 04 (v2.0) — mitigações previstas

Documento mestre: **[PI_04_EVOLUCAO.md](./PI_04_EVOLUCAO.md)**.

| Limitação atual (esta lista) | Como o PI 04 endereça (quando implementado) |
|------------------------------|---------------------------------------------|
| §21 Modelos “limitados” no sentido de pipeline | Expansão supervisionada + não supervisionado + visão; registo em `model_registry` |
| §22 Sem validação cruzada automática | **TimeSeriesSplit** e métricas por fold (adequado a séries; ver ressalva de poucos pontos no PI_04) |
| §16–17 Dados simulados | Seed fixa, versão do gerador, injeção controlada de anomalias (reprodutibilidade e avaliação Modo A) |
| Anomalias só por regras simples | **Isolation Forest** + coleção `anomalias_eventos` + webhooks com novos `type` |

**Nota:** Até a implementação ser concluída, as limitações acima permanecem válidas para a **v1.2 em produção de laboratório**.

---

## 🎯 Resumo de Prioridades

### **Alta Prioridade (Produção)**
1. Configurar HTTPS/TLS
2. Remover credenciais padrão
3. Implementar MongoDB Replica Set
4. Adicionar cache (Redis)

### **Média Prioridade (Melhorias)**
5. WebSockets para tempo real
6. Integração com sensores reais (MQTT)
7. Containerização (Docker)
8. Monitoramento

### **Baixa Prioridade (Opcional)**
9. GPU/CUDA para ML
10. Mais modelos ML
11. CI/CD pipeline
12. Validação cruzada automática

---

## 📝 Notas Finais

- **Status Atual:** Sistema funcional para desenvolvimento e demonstração.
- **Pronto para Produção:** Não, requer melhorias de segurança e escalabilidade.
- **Uso Recomendado:** Desenvolvimento, testes, demonstrações acadêmicas.
- **Próximos Passos:** Ver seção "Trabalhos Futuros" no README.

---

**Versão:** 1.2 (+ PI 04 documentado, março/2025)  
**Última Atualização:** 27/01/2025

