# 💰 Gestão de Investimentos - Documentação

## 📋 Visão Geral

Sistema completo para gestão de investimentos que permite que **gestores públicos** tenham **autonomia e flexibilidade** para inserir investimentos por ano, seja manualmente ou via arquivo CSV. Estes investimentos são utilizados nas previsões futuras ao invés de valores estimados automaticamente.

---

## 🎯 Funcionalidades Implementadas

### 1. **Inserção Manual de Investimentos**
- Formulário simples para inserir/editar investimentos por ano
- Campos: Ano, Investimento em Água (R$), Investimento em Esgoto (R$)
- Validação de dados (valores não negativos)
- Atualização automática das previsões após inserção

### 2. **Importação via CSV**
- Upload de arquivo CSV com múltiplos investimentos
- Formato esperado: `ano,invest_agua,invest_esgoto,periodo`
- Validação e tratamento de erros
- Relatório de importação (inseridos, atualizados, erros)

### 3. **Visualização e Gestão**
- Tabela completa com todos os investimentos cadastrados
- Identificação da fonte (Manual, CSV, Sistema)
- Deletar investimentos individuais
- Atualização em tempo real

### 4. **Integração com Previsões**
- Investimentos inseridos manualmente têm **prioridade** sobre valores estimados
- Previsões futuras usam investimentos cadastrados quando disponíveis
- Fallback automático para estimativas quando não há investimentos cadastrados

---

## 🔌 Endpoints da API

### `POST /api/investimentos`
**Inserir ou atualizar investimento para um ano**

**Body JSON:**
```json
{
  "ano": 2025,
  "invest_agua": 1500000,
  "invest_esgoto": 1200000,
  "periodo": "12M"  // opcional
}
```

**Resposta:**
```json
{
  "message": "Investimentos para 2025 atualizados com sucesso.",
  "ano": 2025,
  "invest_agua": 1500000,
  "invest_esgoto": 1200000,
  "invest_total": 2700000
}
```

---

### `GET /api/investimentos`
**Listar todos os investimentos cadastrados**

**Query Params:**
- `ano_inicio` (opcional): Ano inicial
- `ano_fim` (opcional): Ano final
- `periodo` (opcional): Período (padrão: 12M)

**Resposta:**
```json
{
  "investimentos": [
    {
      "ano": 2025,
      "periodo": "12M",
      "invest_agua": 1500000,
      "invest_esgoto": 1200000,
      "invest_total": 2700000,
      "fonte": "manual",
      "atualizado_em": "2025-01-27T10:30:00"
    }
  ],
  "total": 1
}
```

---

### `DELETE /api/investimentos/<ano>`
**Deletar investimentos de um ano específico**

**Query Params:**
- `periodo` (opcional): Período (padrão: 12M)

**Resposta:**
```json
{
  "message": "Investimentos de 2025 deletados com sucesso."
}
```

---

### `POST /api/investimentos/importar_csv`
**Importar investimentos de arquivo CSV**

**Formato do CSV:**
```csv
ano,invest_agua,invest_esgoto,periodo
2025,1500000,1200000,12M
2026,1600000,1300000,12M
2027,1700000,1400000,12M
```

**Ou sem período (usa padrão 12M):**
```csv
ano,invest_agua,invest_esgoto
2025,1500000,1200000
2026,1600000,1300000
```

**Resposta:**
```json
{
  "message": "Importação concluída",
  "inseridos": 2,
  "atualizados": 1,
  "erros": null
}
```

---

## 🖥️ Interface no Frontend

### Seção: "Gestão de Investimentos"

Localizada no dashboard, entre "Evolução e Previsões" e "Telemetria".

#### 1. **Formulário de Inserção Manual**
- Campo: Ano (2020-2100)
- Campo: Investimento em Água (R$)
- Campo: Investimento em Esgoto (R$)
- Botão: Salvar

#### 2. **Importação via CSV**
- Upload de arquivo CSV
- Botão: Importar CSV
- Botão: Baixar Template CSV (gera arquivo exemplo)

#### 3. **Tabela de Investimentos**
- Colunas: Ano, Invest. Água, Invest. Esgoto, Total, Fonte, Ações
- Badges coloridos para fonte (Manual/CSV/Sistema)
- Botão deletar para cada registro
- Botão atualizar para recarregar lista

---

## 🔄 Fluxo de Funcionamento

### 1. **Inserção de Investimentos**
```
Gestor insere investimentos → API salva no MongoDB → Previsões são atualizadas
```

### 2. **Uso nas Previsões**
```
Endpoint /api/previsoes_futuras:
1. Busca investimentos cadastrados manualmente
2. Se encontrados → usa valores cadastrados
3. Se não encontrados → projeta baseado na tendência histórica
```

### 3. **Prioridade de Dados**
```
Investimentos Manuais > Investimentos CSV > Estimativas Automáticas
```

---

## 📊 Exemplo de Uso

### Cenário 1: Inserção Manual
1. Gestor acessa dashboard
2. Vai em "Gestão de Investimentos"
3. Preenche formulário:
   - Ano: 2025
   - Invest. Água: R$ 1.500.000
   - Invest. Esgoto: R$ 1.200.000
4. Clica em "Salvar"
5. Investimento é salvo e previsões são atualizadas automaticamente

### Cenário 2: Importação CSV
1. Gestor prepara arquivo CSV com investimentos planejados
2. Faz upload do arquivo
3. Sistema valida e importa
4. Tabela é atualizada com novos investimentos
5. Previsões são recalculadas usando os novos valores

### Cenário 3: Simulação de Cenários
1. Gestor insere investimentos para cenário otimista (2025-2030)
2. Visualiza previsões no gráfico
3. Deleta investimentos
4. Insere novos valores para cenário pessimista
5. Compara resultados

---

## 🎯 Benefícios

### Para Gestores Públicos:
- ✅ **Autonomia**: Controle total sobre valores de investimento
- ✅ **Flexibilidade**: Pode simular diferentes cenários
- ✅ **Planejamento**: Facilita planejamento orçamentário
- ✅ **Transparência**: Valores inseridos ficam registrados

### Para o Sistema:
- ✅ **Precisão**: Previsões baseadas em dados reais de planejamento
- ✅ **Realismo**: Cenários mais próximos da realidade
- ✅ **Rastreabilidade**: Histórico de investimentos cadastrados
- ✅ **Escalabilidade**: Suporta múltiplos anos e cenários

---

## 🔧 Estrutura no MongoDB

**Coleção:** `investimentos`

**Documento:**
```json
{
  "ano": 2025,
  "periodo": "12M",
  "invest_agua": 1500000,
  "invest_esgoto": 1200000,
  "invest_total": 2700000,
  "fonte": "manual",  // ou "csv" ou "sistema"
  "atualizado_em": "2025-01-27T10:30:00"
}
```

**Índices:**
- `{ano: 1, periodo: 1}` (único)

---

## 📝 Notas Técnicas

1. **Validação**: Investimentos não podem ser negativos
2. **Upsert**: Inserção atualiza se já existir (mesmo ano + período)
3. **Fallback**: Se não houver investimentos cadastrados, usa estimativas automáticas
4. **Formato CSV**: Aceita com ou sem coluna `periodo`
5. **Autenticação**: Endpoints de escrita requerem JWT (opcional, mas recomendado)

---

## 🚀 Próximos Passos (Opcional)

- [ ] Exportar investimentos para CSV
- [ ] Histórico de alterações (auditoria)
- [ ] Comparação de cenários lado a lado
- [ ] Validação de limites orçamentários
- [ ] Notificações quando investimentos são alterados

---

**Versão:** 1.2  
**Data:** 27/01/2025  
**Status:** ✅ **IMPLEMENTADO E FUNCIONAL**

