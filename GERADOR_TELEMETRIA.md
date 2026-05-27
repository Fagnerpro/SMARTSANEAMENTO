# 🚀 Gerador de Dados Simulados de Telemetria

## 📋 Visão Geral

Foi implementado um sistema completo para geração de dados simulados de telemetria de pressão com padrões realistas. O sistema permite gerar grandes volumes de dados para testes, demonstrações e desenvolvimento.

## ✨ Funcionalidades Implementadas

### 1. **Módulo de Geração** (`api/gerar_telemetria_simulada.py`)

#### Características:
- ✅ **8 DMCs pré-configurados** com características distintas
- ✅ **Variações de pressão realistas**:
  - Padrões diurnos (maior pressão durante o dia)
  - Variações sazonais
  - Ruído aleatório
  - Anomalias ocasionais (quedas súbitas)
- ✅ **Degradação gradual de bateria** ao longo do tempo
- ✅ **Variações de sinal** (RSSI, SNR) realistas
- ✅ **Status inteligente** baseado em pressão e bateria
- ✅ **Timestamps sequenciais** distribuídos ao longo do período

#### DMCs Disponíveis:
- DMC-TRD-001 (Zona Norte) - Pressão base: 3.5 bar
- DMC-TRD-002 (Zona Sul) - Pressão base: 2.8 bar
- DMC-TRD-003 (Zona Leste) - Pressão base: 4.2 bar
- DMC-TRD-004 (Zona Oeste) - Pressão base: 3.0 bar
- DMC-TRD-005 (Centro) - Pressão base: 3.8 bar
- DMC-TRD-006 (Zona Industrial) - Pressão base: 2.5 bar
- DMC-TRD-007 (Zona Residencial) - Pressão base: 4.0 bar
- DMC-TRD-008 (Zona Comercial) - Pressão base: 3.2 bar

### 2. **Endpoint da API** (`POST /api/gerar_telemetria_simulada`)

#### Parâmetros:
```json
{
  "quantidade": 100,              // Número de registros (padrão: 100)
  "periodo_dias": 7,              // Período em dias (padrão: 7)
  "intervalo_minutos": 60,        // Intervalo entre leituras (padrão: 60)
  "incluir_anomalias": true,      // Incluir anomalias (padrão: true)
  "dmcs_ids": ["DMC-TRD-001"],    // DMCs específicos (opcional)
  "tempo_real": false,            // Gerar dados recentes (padrão: false)
  "inserir_banco": true           // Inserir automaticamente (padrão: true)
}
```

#### Resposta:
```json
{
  "message": "Dados simulados gerados com sucesso",
  "estatisticas": {
    "total_registros": 100,
    "dmcs_unicos": 8,
    "pressao_media": 3.45,
    "pressao_min": 0.3,
    "pressao_max": 4.8,
    "bateria_media": 95.2,
    "bateria_min": 85.0,
    "anomalias": 5,
    "percentual_anomalias": 5.0
  },
  "registros_gerados": 100,
  "inseridos_banco": 100,
  "erros_insercao": 0
}
```

### 3. **Interface Frontend**

#### Nova Seção no Dashboard:
- ✅ **Formulário de configuração** com campos:
  - Quantidade de registros
  - Período em dias
  - Intervalo entre leituras
  - Opção de incluir anomalias
- ✅ **Botão "Gerar e Inserir"** - Gera e salva no banco
- ✅ **Botão "Pré-visualizar"** - Gera amostra sem inserir
- ✅ **Estatísticas detalhadas** após geração
- ✅ **Amostra dos dados** na pré-visualização

## 🎯 Casos de Uso

### 1. **Testes e Desenvolvimento**
```python
# Gerar 100 registros para testes
resultado = gerar_dados_simulados(quantidade=100, periodo_dias=1)
```

### 2. **Demonstrações**
```python
# Gerar dados históricos de 30 dias
resultado = gerar_dados_simulados(
    quantidade=1000,
    periodo_dias=30,
    intervalo_minutos=240  # A cada 4 horas
)
```

### 3. **Análise de Anomalias**
```python
# Gerar dados com muitas anomalias
resultado = gerar_dados_simulados(
    quantidade=500,
    incluir_anomalias=True
)
```

### 4. **Dados em Tempo Real**
```python
# Gerar dados recentes (últimas 2 horas)
resultado = gerar_dados_simulados(
    quantidade=50,
    tempo_real=True
)
```

## 📊 Padrões Implementados

### Variação de Pressão:
- **Padrão Diurno**: Pressão maior durante o dia (6h-22h)
- **Variação Sazonal**: Simulada com base no timestamp
- **Ruído Aleatório**: Distribuição gaussiana
- **Anomalias**: Quedas súbitas para 0.2-0.5 bar (5% de chance)

### Degradação de Bateria:
- **Taxa**: ~0.5% por dia
- **Variação**: ±1% aleatória
- **Limites**: 20% - 100%

### Qualidade de Sinal:
- **RSSI**: -120 a -70 dBm (baseado no DMC)
- **SNR**: 2 a 15 dB (relacionado ao RSSI)

### Status:
- **ERROR**: Pressão < 0.5 bar
- **WARN**: Pressão < 1.0 bar OU bateria < 30%
- **MAINTENANCE**: 1% de chance aleatória
- **OK**: Caso contrário

## 🧪 Testes

Execute o script de teste:
```bash
python test_gerar_telemetria.py
```

Testes incluídos:
- ✅ Geração básica
- ✅ Período longo (30 dias)
- ✅ DMCs específicos
- ✅ Tempo real
- ✅ Validação da classe

## 📝 Exemplo de Uso via API

### Via cURL:
```bash
curl -X POST http://localhost:5000/api/gerar_telemetria_simulada \
  -H "Content-Type: application/json" \
  -d '{
    "quantidade": 200,
    "periodo_dias": 7,
    "intervalo_minutos": 60,
    "incluir_anomalias": true,
    "inserir_banco": true
  }'
```

### Via JavaScript (Frontend):
```javascript
const payload = {
    quantidade: 100,
    periodo_dias: 7,
    intervalo_minutos: 60,
    incluir_anomalias: true,
    inserir_banco: true
};

const response = await fetch('http://localhost:5000/api/gerar_telemetria_simulada', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
});

const data = await response.json();
console.log(data);
```

## 🔧 Configuração Avançada

### Personalizar DMCs:
Edite `api/gerar_telemetria_simulada.py` e modifique a lista `self.dmcs`:

```python
self.dmcs = [
    {"id": "DMC-CUSTOM-001", "pressao_base": 3.0, "variacao": 0.4, "zona": "Minha Zona"},
    # ... adicione mais DMCs
]
```

### Ajustar Padrões:
- **Taxa de degradação de bateria**: Modifique `0.5` em `gerar_bateria_realista()`
- **Probabilidade de anomalia**: Modifique `0.05` em `gerar_pressao_realista()`
- **Limites de pressão**: Modifique `max(0.1, min(6.0, pressao))`

## ✅ Status

- ✅ Módulo de geração implementado
- ✅ Endpoint da API criado
- ✅ Interface frontend atualizada
- ✅ Testes automatizados
- ✅ Documentação completa

## 🚀 Próximos Passos Sugeridos

1. **Exportar dados gerados** para CSV/JSON
2. **Gráficos de visualização** dos dados simulados
3. **Templates de cenários** pré-configurados
4. **Geração contínua** (streaming)
5. **Integração com dashboards** em tempo real

---

**Versão:** 1.0  
**Data:** 2025-01-27  
**Autor:** Sistema Smart Saneamento

