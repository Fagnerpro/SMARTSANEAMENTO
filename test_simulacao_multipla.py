#!/usr/bin/env python3
"""
Teste da nova simulação com regressão linear múltipla.
Execute este script para testar a funcionalidade localmente.
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'api'))

from simulacao_multipla_v2 import SimuladorSaneamento
from pymongo import MongoClient
import json

def test_simulacao():
    """Testa a simulação múltipla com dados de exemplo."""
    
    # Conecta ao MongoDB
    MONGO_URI = "mongodb://localhost:27017/"
    MONGO_DB = "saneamento"
    client = MongoClient(MONGO_URI)
    db = client[MONGO_DB]
    
    try:
        # Inicializa simulador
        print("🔧 Inicializando simulador...")
        simulador = SimuladorSaneamento(db, usar_paralelo=True)
        
        # Carrega dados históricos
        print("📊 Carregando dados históricos...")
        df_historico = simulador.carregar_dados_historicos()
        print(f"   Dados carregados: {len(df_historico)} registros")
        print(f"   Colunas: {list(df_historico.columns)}")
        
        # Treina modelos
        print("🤖 Treinando modelos de regressão múltipla...")
        resultados_treinamento = simulador.treinar_modelos(df_historico)
        
        print("📈 Qualidade dos modelos (melhor R² por indicador):")
        for indicador, info in resultados_treinamento.items():
            if indicador in ("tempo_treinamento", "paralelizado"):
                continue
            if isinstance(info, dict) and "melhor_r2" in info:
                print(f"   {indicador}: {info['melhor_r2']:.3f} ({info.get('modelo_selecionado', '?')})")
        
        # Testa simulação
        print("\n🎯 Testando simulação...")
        anos_futuros = [2025, 2026, 2027, 2028, 2029]
        invest_agua = [2000000, 2500000, 3000000, 3500000, 4000000]
        invest_esgoto = [1500000, 2000000, 2500000, 3000000, 3500000]
        
        resultado = simulador.simular_cenario(
            anos_futuros=anos_futuros,
            invest_agua=invest_agua,
            invest_esgoto=invest_esgoto
        )
        
        print("📋 Resultados da simulação:")
        print(f"   Anos: {resultado['anos']}")
        print(f"   População: {[f'{p:,.0f}' for p in resultado['populacao']]}")
        print(f"   Água (%): {[f'{a:.2f}' for a in resultado['proj_agua_cobertura']]}")
        print(f"   Esgoto (%): {[f'{e:.2f}' for e in resultado['proj_esgoto_cobertura']]}")
        print(f"   Perdas (%): {[f'{p:.2f}' for p in resultado['perdas_previstas']]}")
        
        # Testa análise de impacto
        print("\n💡 Análise de impacto dos investimentos:")
        impacto = simulador.calcular_impacto_investimentos(df_historico)
        for indicador, info in impacto.items():
            print(f"   {indicador}:")
            print(f"     Impacto água (R$ 1M): {info['impacto_agua_por_milhao']:.4f}%")
            print(f"     Impacto esgoto (R$ 1M): {info['impacto_esgoto_por_milhao']:.4f}%")
        
        print("\n✅ Teste concluído com sucesso!")
        
    except Exception as e:
        print(f"❌ Erro no teste: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        client.close()

if __name__ == "__main__":
    test_simulacao()

