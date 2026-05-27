"""
Script para inserir investimentos históricos (2019-2024) no banco de dados.
Baseado na evolução dos indicadores históricos para melhorar o treinamento do modelo.
"""

import os
import sys
from dotenv import load_dotenv
from pymongo import MongoClient
import pandas as pd

# Adiciona o diretório atual ao path para importar módulos
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from simulacao_multipla_v2 import SimuladorSaneamento

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "saneamento")

def calcular_investimentos_historicos():
    """
    Calcula investimentos históricos baseados na evolução dos indicadores.
    Retorna um dicionário com investimentos por ano.
    """
    mongo = MongoClient(MONGO_URI)
    db = mongo[MONGO_DB]
    
    # Carrega dados históricos
    coll = db["dados_operacionais"]
    docs = list(coll.find().sort("ano", 1))
    
    if not docs:
        print("⚠️ Nenhum dado histórico encontrado. Execute a API primeiro.")
        return {}
    
    # Converte para DataFrame
    df = pd.DataFrame(docs)
    
    # Extrai indicadores
    df['agua_pct'] = df['agua'].apply(
        lambda x: x.get('indice_atendimento_percentual', 0) * 100 if isinstance(x, dict) else 0
    )
    df['esgoto_pct'] = df['esgoto'].apply(
        lambda x: x.get('indice_atendimento_percentual', 0) * 100 if isinstance(x, dict) else 0
    )
    
    # Calcula investimentos baseados na evolução
    # Lógica: investimento base + (melhoria do indicador * fator)
    base_invest_agua = 800000  # Investimento base para água
    base_invest_esgoto = 600000  # Investimento base para esgoto
    fator_agua = 100000  # Fator de multiplicação por % de melhoria
    fator_esgoto = 120000  # Fator maior para esgoto (mais caro)
    
    investimentos = {}
    
    for idx, row in df.iterrows():
        ano = int(row['ano'])
        periodo = row.get('periodo', '12M')
        
        # Calcula melhorias em relação ao ano anterior
        if idx == 0:
            # Primeiro ano: usa investimento base
            melhoria_agua = 0
            melhoria_esgoto = 0
        else:
            melhoria_agua = row['agua_pct'] - df.iloc[idx - 1]['agua_pct']
            melhoria_esgoto = row['esgoto_pct'] - df.iloc[idx - 1]['esgoto_pct']
        
        # Calcula investimentos
        invest_agua = base_invest_agua + (melhoria_agua * fator_agua)
        invest_esgoto = base_invest_esgoto + (melhoria_esgoto * fator_esgoto)
        
        # Garante valores mínimos
        invest_agua = max(invest_agua, 500000)
        invest_esgoto = max(invest_esgoto, 400000)
        
        # Ajusta para refletir crescimento ao longo dos anos
        # Investimentos tendem a aumentar com o tempo
        fator_temporal = 1 + (idx * 0.05)  # 5% de aumento por ano
        
        invest_agua = int(invest_agua * fator_temporal)
        invest_esgoto = int(invest_esgoto * fator_temporal)
        
        investimentos[ano] = {
            'ano': ano,
            'periodo': periodo,
            'invest_agua': invest_agua,
            'invest_esgoto': invest_esgoto,
            'invest_total': invest_agua + invest_esgoto,
            'fonte': 'historico_calculado',
            'agua_pct': row['agua_pct'],
            'esgoto_pct': row['esgoto_pct']
        }
    
    return investimentos

def inserir_investimentos_historicos():
    """Insere investimentos históricos no banco de dados."""
    mongo = MongoClient(MONGO_URI)
    db = mongo[MONGO_DB]
    coll = db["investimentos"]
    
    print("📊 Calculando investimentos históricos baseados na evolução dos indicadores...")
    investimentos = calcular_investimentos_historicos()
    
    if not investimentos:
        print("❌ Nenhum investimento calculado.")
        return
    
    inseridos = 0
    atualizados = 0
    
    print("\n💰 Investimentos calculados:")
    print("-" * 80)
    print(f"{'Ano':<6} {'Água (R$)':<15} {'Esgoto (R$)':<15} {'Total (R$)':<15} {'Água %':<10} {'Esgoto %':<10}")
    print("-" * 80)
    
    for ano, inv in sorted(investimentos.items()):
        # Verifica se já existe
        existing = coll.find_one({"ano": inv['ano'], "periodo": inv['periodo']})
        
        if existing:
            # Atualiza apenas se for calculado automaticamente ou se não tiver fonte manual
            if existing.get('fonte') != 'manual' and existing.get('fonte') != 'csv':
                coll.update_one(
                    {"ano": inv['ano'], "periodo": inv['periodo']},
                    {"$set": inv}
                )
                atualizados += 1
                status = "🔄 Atualizado"
            else:
                status = "⏭️  Mantido (manual/CSV)"
        else:
            coll.insert_one(inv)
            inseridos += 1
            status = "✅ Inserido"
        
        print(f"{inv['ano']:<6} "
              f"R$ {inv['invest_agua']:>12,} "
              f"R$ {inv['invest_esgoto']:>12,} "
              f"R$ {inv['invest_total']:>12,} "
              f"{inv['agua_pct']:>6.2f}% "
              f"{inv['esgoto_pct']:>6.2f}% "
              f" {status}")
    
    print("-" * 80)
    print(f"\n✅ Concluído!")
    print(f"   Inseridos: {inseridos}")
    print(f"   Atualizados: {atualizados}")
    print(f"   Total processados: {len(investimentos)}")
    print("\n💡 Dica: Estes investimentos serão usados no treinamento do modelo e nas previsões futuras.")
    print("   Para alterar valores, use a interface de Gestão de Investimentos no dashboard.")

if __name__ == "__main__":
    try:
        inserir_investimentos_historicos()
    except Exception as e:
        print(f"❌ Erro: {str(e)}")
        import traceback
        traceback.print_exc()

