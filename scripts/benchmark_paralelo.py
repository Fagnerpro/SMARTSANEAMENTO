#!/usr/bin/env python3
"""
Script de benchmark para comparar execução sequencial vs. paralela.
Demonstra ganhos de performance com paralelização.
"""

import sys
import os
import time
from pymongo import MongoClient

# Adiciona o diretório api ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'api'))

from simulacao_multipla_v2 import SimuladorSaneamento

def benchmark_treinamento(mongo_db, df, modelos=['linear', 'rf']):
    """Compara treinamento sequencial vs. paralelo."""
    
    print("=" * 70)
    print("BENCHMARK: Treinamento Sequencial vs. Paralelo")
    print("=" * 70)
    print(f"\nModelos: {', '.join(modelos)}")
    print(f"Tamanho do dataset: {len(df)} registros")
    print(f"Features: {len(df.columns)} colunas\n")
    
    # Teste 1: Sequencial
    print("🔄 Teste 1: Treinamento SEQUENCIAL")
    print("-" * 70)
    simulador_seq = SimuladorSaneamento(mongo_db, usar_paralelo=False, n_jobs=1)
    tempo_inicio = time.time()
    resultados_seq = simulador_seq.treinar_modelos(df.copy(), modelos=modelos)
    tempo_seq = time.time() - tempo_inicio
    
    print(f"⏱️  Tempo total: {tempo_seq:.4f} segundos")
    print(f"📊 Modelos treinados: {len(resultados_seq) - 2} indicadores")
    
    # Teste 2: Paralelo
    print("\n⚡ Teste 2: Treinamento PARALELO")
    print("-" * 70)
    simulador_par = SimuladorSaneamento(mongo_db, usar_paralelo=True, n_jobs=-1)
    tempo_inicio = time.time()
    resultados_par = simulador_par.treinar_modelos(df.copy(), modelos=modelos)
    tempo_par = time.time() - tempo_inicio
    
    print(f"⏱️  Tempo total: {tempo_par:.4f} segundos")
    print(f"📊 Modelos treinados: {len(resultados_par) - 2} indicadores")
    
    # Comparação
    print("\n" + "=" * 70)
    print("📈 RESULTADOS DA COMPARAÇÃO")
    print("=" * 70)
    
    speedup = tempo_seq / tempo_par if tempo_par > 0 else 0
    reducao_tempo = ((tempo_seq - tempo_par) / tempo_seq) * 100 if tempo_seq > 0 else 0
    
    print(f"\n⏱️  Tempo Sequencial:  {tempo_seq:.4f}s")
    print(f"⏱️  Tempo Paralelo:    {tempo_par:.4f}s")
    print(f"🚀 Speedup:            {speedup:.2f}x")
    print(f"📉 Redução de tempo:   {reducao_tempo:.1f}%")
    
    if speedup > 1:
        print(f"\n✅ Paralelização MELHOROU o desempenho em {speedup:.2f}x")
    elif speedup < 1:
        print(f"\n⚠️  Paralelização PIOROU o desempenho (overhead maior que ganho)")
    else:
        print(f"\n➡️  Desempenho similar (dataset pequeno ou overhead)")
    
    # Métricas dos modelos
    print("\n" + "=" * 70)
    print("📊 MÉTRICAS DOS MODELOS (Paralelo)")
    print("=" * 70)
    
    for indicador in ['agua_pct', 'esgoto_pct', 'perda_pct']:
        if indicador in resultados_par and 'metricas' in resultados_par[indicador]:
            print(f"\n📈 {indicador.upper()}:")
            metricas = resultados_par[indicador]['metricas']
            modelo_sel = resultados_par[indicador]['modelo_selecionado']
            
            for modelo_tipo, metr in metricas.items():
                marcador = "⭐" if modelo_tipo == modelo_sel else "  "
                print(f"  {marcador} {modelo_tipo.upper()}:")
                print(f"     R²:  {metr['r2_score']:.4f}")
                print(f"     RMSE: {metr['rmse']:.4f}")
                print(f"     MAE:  {metr['mae']:.4f}")
                print(f"     MAPE: {metr['mape']:.2f}%")
    
    return {
        'tempo_sequencial': tempo_seq,
        'tempo_paralelo': tempo_par,
        'speedup': speedup,
        'reducao_tempo': reducao_tempo,
        'resultados_paralelo': resultados_par
    }


def main():
    """Função principal."""
    print("\n" + "=" * 70)
    print("🧪 BENCHMARK DE COMPUTAÇÃO PARALELA")
    print("   Smart Saneamento v1.2")
    print("=" * 70)
    
    # Conecta ao MongoDB
    try:
        mongo = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=2000)
        db = mongo["saneamento"]
        mongo.server_info()  # Testa conexão
        print("\n✅ MongoDB conectado")
    except Exception as e:
        print(f"\n❌ Erro ao conectar MongoDB: {e}")
        print("   Certifique-se de que o MongoDB está rodando")
        return
    
    # Carrega dados
    try:
        simulador = SimuladorSaneamento(db)
        print("📊 Carregando dados históricos...")
        df = simulador.carregar_dados_historicos()
        print(f"✅ {len(df)} registros carregados")
    except Exception as e:
        print(f"\n❌ Erro ao carregar dados: {e}")
        print("   Execute a API primeiro para popular o banco de dados")
        return
    
    # Executa benchmark
    try:
        modelos = ['linear', 'rf']
        
        # Tenta adicionar XGBoost se disponível
        try:
            import xgboost
            modelos.append('xgb')
            print(f"\n✅ XGBoost disponível - testando {len(modelos)} modelos")
        except ImportError:
            print(f"\n⚠️  XGBoost não disponível - testando {len(modelos)} modelos")
            print("   Instale com: pip install xgboost")
        
        resultados = benchmark_treinamento(db, df, modelos=modelos)
        
        print("\n" + "=" * 70)
        print("✅ BENCHMARK CONCLUÍDO")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n❌ Erro durante benchmark: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

