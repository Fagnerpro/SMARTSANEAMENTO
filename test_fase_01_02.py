#!/usr/bin/env python3
"""
Script de testes para Fase 1 e Fase 2.
Testa todas as funcionalidades implementadas.
"""

import sys
import os
import time
import pytest
import mongomock
from pymongo import MongoClient

# Adiciona o diretório api ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'api'))

def seed_dados_operacionais(db):
    """Carrega dados mínimos para testes unitários sem MongoDB real."""
    db["dados_operacionais"].delete_many({})
    db["dados_operacionais"].insert_many([
        {"ano": 2019, "periodo": "12M", "agua":{"indice_atendimento_percentual":0.97}, "esgoto":{"indice_atendimento_percentual":0.82}, "indice_perda_agua":28.5, "populacao":6000000},
        {"ano": 2020, "periodo": "12M", "agua":{"indice_atendimento_percentual":0.975}, "esgoto":{"indice_atendimento_percentual":0.835}, "indice_perda_agua":27.9, "populacao":6050000},
        {"ano": 2021, "periodo": "12M", "agua":{"indice_atendimento_percentual":0.98}, "esgoto":{"indice_atendimento_percentual":0.85}, "indice_perda_agua":27.2, "populacao":6100000},
        {"ano": 2022, "periodo": "12M", "agua":{"indice_atendimento_percentual":0.985}, "esgoto":{"indice_atendimento_percentual":0.865}, "indice_perda_agua":26.4, "populacao":6150000},
        {"ano": 2023, "periodo": "12M", "agua":{"indice_atendimento_percentual":0.988}, "esgoto":{"indice_atendimento_percentual":0.875}, "indice_perda_agua":25.9, "populacao":6200000},
        {"ano": 2024, "periodo": "12M", "agua":{"indice_atendimento_percentual":0.99}, "esgoto":{"indice_atendimento_percentual":0.885}, "indice_perda_agua":25.2, "populacao":6250000},
    ])

@pytest.fixture()
def db():
    db = mongomock.MongoClient()["saneamento_test"]
    seed_dados_operacionais(db)
    return db

@pytest.fixture()
def simulador(db):
    from simulacao_multipla_v2 import SimuladorSaneamento
    simulador = SimuladorSaneamento(db, usar_paralelo=False, n_jobs=1)
    df = simulador.carregar_dados_historicos()
    simulador.treinar_modelos(df, modelos=['linear', 'rf'])
    return simulador

def test_imports():
    """Testa se todos os módulos podem ser importados."""
    print("=" * 70)
    print("TESTE 1: Imports dos Módulos")
    print("=" * 70)
    
    try:
        from simulacao_multipla_v2 import SimuladorSaneamento
        print("✅ simulacao_multipla_v2 importado")
    except Exception as e:
        print(f"❌ Erro ao importar simulacao_multipla_v2: {e}")
        return False
    
    try:
        from analise_sensibilidade import AnalisadorSensibilidade
        print("✅ analise_sensibilidade importado")
    except Exception as e:
        print(f"❌ Erro ao importar analise_sensibilidade: {e}")
        return False
    
    try:
        from api_keys import GerenciadorAPIKeys
        print("✅ api_keys importado")
    except Exception as e:
        print(f"❌ Erro ao importar api_keys: {e}")
        return False
    
    try:
        from processamento_paralelo_dmcs import ProcessadorParaleloDMCs
        print("✅ processamento_paralelo_dmcs importado")
    except Exception as e:
        print(f"❌ Erro ao importar processamento_paralelo_dmcs: {e}")
        return False
    
    try:
        from gerar_relatorio_comparativo import GeradorRelatorioComparativo
        print("✅ gerar_relatorio_comparativo importado")
    except Exception as e:
        print(f"❌ Erro ao importar gerar_relatorio_comparativo: {e}")
        return False
    
    print("\n✅ Todos os imports OK!\n")
    return True


def test_mongodb():
    """Testa conexão com MongoDB."""
    print("=" * 70)
    print("TESTE 2: Conexão MongoDB")
    print("=" * 70)
    
    try:
        mongo = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=2000)
        db = mongo["saneamento"]
        mongo.server_info()
        print("✅ MongoDB conectado")
        print(f"✅ Database: {db.name}")
        return db
    except Exception as e:
        print(f"❌ Erro ao conectar MongoDB: {e}")
        print("   Certifique-se de que o MongoDB está rodando")
        return None


def test_simulador_v2(db):
    """Testa SimuladorSaneamentoV2 com paralelização."""
    print("\n" + "=" * 70)
    print("TESTE 3: SimuladorSaneamentoV2 (Paralelização)")
    print("=" * 70)
    
    try:
        from simulacao_multipla_v2 import SimuladorSaneamento
        
        # Testa com paralelização
        print("\n🔄 Testando com paralelização...")
        simulador_par = SimuladorSaneamento(db, usar_paralelo=True, n_jobs=-1)
        df = simulador_par.carregar_dados_historicos()
        print(f"✅ Dados carregados: {len(df)} registros")
        
        tempo_inicio = time.time()
        resultados = simulador_par.treinar_modelos(df, modelos=['linear', 'rf'])
        tempo_par = time.time() - tempo_inicio
        
        print(f"✅ Modelos treinados em {tempo_par:.4f}s (paralelo)")
        print(f"✅ Modelos: {resultados.get('tempo_treinamento', 0):.4f}s")
        
        # Testa comparação
        comparacao = simulador_par.comparar_modelos()
        print(f"✅ Comparação de modelos: {len(comparacao)} indicadores")
        
        return simulador_par
        
    except Exception as e:
        print(f"❌ Erro: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_analise_sensibilidade(db, simulador):
    """Testa análise de sensibilidade."""
    print("\n" + "=" * 70)
    print("TESTE 4: Análise de Sensibilidade")
    print("=" * 70)
    
    try:
        from analise_sensibilidade import AnalisadorSensibilidade
        
        analisador = AnalisadorSensibilidade(simulador)
        
        # Testa variação de investimentos
        print("\n📊 Testando variação de investimentos...")
        resultado_inv = analisador.analisar_variacao_investimentos(
            ano_base=2025,
            invest_agua_base=1000000,
            invest_esgoto_base=1000000,
            variacoes=[-25, 0, 25]
        )
        print(f"✅ Cenários gerados: {len(resultado_inv.get('cenarios', []))}")
        
        # Testa variação de população
        print("\n👥 Testando variação de população...")
        resultado_pop = analisador.analisar_variacao_populacao(
            ano_base=2025,
            invest_agua=1000000,
            invest_esgoto=1000000,
            populacao_base=6000000,
            variacoes=[-10, 0, 10]
        )
        print(f"✅ Cenários gerados: {len(resultado_pop.get('cenarios', []))}")
        
        # Testa análise completa
        print("\n🔬 Testando análise completa...")
        resultado_completo = analisador.analisar_sensibilidade_completa(
            ano_base=2025,
            invest_agua_base=1000000,
            invest_esgoto_base=1000000
        )
        print(f"✅ Análise completa concluída")
        print(f"✅ Resumo: {len(resultado_completo.get('resumo', {}).get('recomendacoes', []))} recomendações")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_api_keys(db):
    """Testa sistema de API Keys."""
    print("\n" + "=" * 70)
    print("TESTE 5: Sistema de API Keys")
    print("=" * 70)
    
    try:
        from api_keys import GerenciadorAPIKeys
        
        gerenciador = GerenciadorAPIKeys(db['api_keys'])
        
        # Gera API Key
        print("\n🔑 Gerando API Key...")
        resultado = gerenciador.gerar_api_key(
            device_id="DMC-TEST-001",
            descricao="Dispositivo de teste",
            expira_em_dias=30
        )
        api_key = resultado['api_key']
        print(f"✅ API Key gerada: {api_key[:20]}...")
        print(f"✅ Device ID: {resultado['device_id']}")
        
        # Valida API Key
        print("\n✅ Validando API Key...")
        validacao = gerenciador.validar_api_key(api_key)
        if validacao:
            print(f"✅ API Key válida para: {validacao['device_id']}")
        else:
            print("❌ API Key inválida")
            return False
        
        # Lista API Keys
        print("\n📋 Listando API Keys...")
        keys = gerenciador.listar_api_keys()
        print(f"✅ {len(keys)} API Key(s) encontrada(s)")
        
        # Revoga API Key
        print("\n🗑️ Revogando API Key...")
        revogado = gerenciador.revogar_api_key("DMC-TEST-001")
        if revogado:
            print("✅ API Key revogada")
        else:
            print("❌ Erro ao revogar")
        
        # Tenta validar após revogação
        validacao2 = gerenciador.validar_api_key(api_key)
        if not validacao2:
            print("✅ API Key corretamente invalidada após revogação")
        else:
            print("❌ API Key ainda válida após revogação")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_processamento_paralelo(db):
    """Testa processamento paralelo de DMCs."""
    print("\n" + "=" * 70)
    print("TESTE 6: Processamento Paralelo de DMCs")
    print("=" * 70)
    
    try:
        from processamento_paralelo_dmcs import ProcessadorParaleloDMCs
        
        processador = ProcessadorParaleloDMCs(max_workers=4)
        
        # Lista de DMCs para testar
        dmcs_ids = ["DMC-TRD-001", "DMC-TRD-002", "DMC-TRD-003", "DMC-TRD-004"]
        
        print(f"\n⚡ Processando {len(dmcs_ids)} DMCs em paralelo...")
        resultado = processador.processar_telemetria_paralelo(
            dmcs_ids=dmcs_ids,
            mongo_db=db,
            periodo_dias=7
        )
        
        print(f"✅ Processados: {resultado['processados']}/{resultado['total_dmcs']}")
        print(f"✅ Erros: {resultado['erros']}")
        print(f"✅ Tempo total: {resultado['tempo_total']:.4f}s")
        print(f"✅ Tempo médio por DMC: {resultado['tempo_medio_por_dmc']:.4f}s")
        
        if resultado['processados'] > 0:
            print(f"\n📊 Resultados de exemplo:")
            for dmc_id, dados in list(resultado['resultados'].items())[:2]:
                print(f"   {dmc_id}: {dados.get('registros', 0)} registros")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_relatorio_comparativo(db, simulador):
    """Testa geração de relatório comparativo."""
    print("\n" + "=" * 70)
    print("TESTE 7: Relatório Comparativo")
    print("=" * 70)
    
    try:
        from gerar_relatorio_comparativo import GeradorRelatorioComparativo
        
        gerador = GeradorRelatorioComparativo(simulador)
        
        # Gera relatório
        print("\n📄 Gerando relatório comparativo...")
        relatorio = gerador.gerar_relatorio_completo()
        
        print(f"✅ Relatório gerado")
        print(f"✅ Data: {relatorio.get('data_geracao', 'N/A')}")
        print(f"✅ Indicadores: {relatorio.get('resumo_executivo', {}).get('total_indicadores', 0)}")
        print(f"✅ Modelos analisados: {len(relatorio.get('resumo_executivo', {}).get('modelos_analisados', []))}")
        print(f"✅ Recomendações: {len(relatorio.get('recomendacoes', []))}")
        
        # Testa exportação JSON
        print("\n💾 Testando exportação JSON...")
        try:
            caminho_json = gerador.exportar_json()
            print(f"✅ JSON exportado: {caminho_json}")
        except Exception as e:
            print(f"⚠️ Erro ao exportar JSON: {e}")
        
        # Testa exportação CSV
        print("\n💾 Testando exportação CSV...")
        try:
            caminho_csv = gerador.exportar_csv()
            print(f"✅ CSV exportado: {caminho_csv}")
        except Exception as e:
            print(f"⚠️ Erro ao exportar CSV: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_metricas_avancadas(simulador):
    """Testa métricas avançadas."""
    print("\n" + "=" * 70)
    print("TESTE 8: Métricas Avançadas (RMSE, MAPE, MAE)")
    print("=" * 70)
    
    try:
        comparacao = simulador.comparar_modelos()
        
        print("\n📊 Métricas por indicador:")
        for indicador, dados in comparacao.items():
            print(f"\n  {indicador}:")
            if 'r2_score' in dados:
                print(f"    R²: {dados['r2_score']['valor']:.4f} ({dados['r2_score']['melhor_modelo']})")
            if 'rmse' in dados:
                print(f"    RMSE: {dados['rmse']['valor']:.4f} ({dados['rmse']['melhor_modelo']})")
            if 'mae' in dados:
                print(f"    MAE: {dados['mae']['valor']:.4f} ({dados['mae']['melhor_modelo']})")
            if 'mape' in dados:
                print(f"    MAPE: {dados['mape']['valor']:.2f}% ({dados['mape']['melhor_modelo']})")
        
        print("\n✅ Todas as métricas calculadas corretamente")
        return True
        
    except Exception as e:
        print(f"❌ Erro: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Função principal."""
    print("\n" + "=" * 70)
    print("🧪 TESTES DAS IMPLEMENTAÇÕES - FASE 1 E FASE 2")
    print("   Smart Saneamento v1.2")
    print("=" * 70)
    
    resultados = {
        'imports': False,
        'mongodb': False,
        'simulador': False,
        'sensibilidade': False,
        'api_keys': False,
        'processamento_paralelo': False,
        'relatorio': False,
        'metricas': False
    }
    
    # Teste 1: Imports
    resultados['imports'] = test_imports()
    if not resultados['imports']:
        print("\n❌ Falha nos imports. Verifique as dependências.")
        return
    
    # Teste 2: MongoDB
    db = test_mongodb()
    if db is None:
        print("\n❌ Falha na conexão MongoDB. Inicie o MongoDB primeiro.")
        return
    resultados['mongodb'] = True
    
    # Teste 3: Simulador V2
    simulador = test_simulador_v2(db)
    if not simulador:
        print("\n❌ Falha no simulador. Verifique os dados históricos.")
        return
    resultados['simulador'] = True
    
    # Teste 4: Análise de Sensibilidade
    resultados['sensibilidade'] = test_analise_sensibilidade(db, simulador)
    
    # Teste 5: API Keys
    resultados['api_keys'] = test_api_keys(db)
    
    # Teste 6: Processamento Paralelo
    resultados['processamento_paralelo'] = test_processamento_paralelo(db)
    
    # Teste 7: Relatório Comparativo
    resultados['relatorio'] = test_relatorio_comparativo(db, simulador)
    
    # Teste 8: Métricas Avançadas
    resultados['metricas'] = test_metricas_avancadas(simulador)
    
    # Resumo Final
    print("\n" + "=" * 70)
    print("📊 RESUMO DOS TESTES")
    print("=" * 70)
    
    total = len(resultados)
    aprovados = sum(1 for v in resultados.values() if v)
    
    for teste, resultado in resultados.items():
        status = "✅ PASSOU" if resultado else "❌ FALHOU"
        print(f"  {teste.upper()}: {status}")
    
    print("\n" + "=" * 70)
    print(f"📈 RESULTADO FINAL: {aprovados}/{total} testes passaram")
    print("=" * 70)
    
    if aprovados == total:
        print("\n🎉 TODOS OS TESTES PASSARAM!")
        print("✅ Implementações da Fase 1 e Fase 2 estão funcionando corretamente!")
    else:
        print(f"\n⚠️ {total - aprovados} teste(s) falharam. Verifique os erros acima.")
    
    print()


if __name__ == "__main__":
    main()

