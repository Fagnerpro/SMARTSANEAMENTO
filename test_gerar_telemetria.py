#!/usr/bin/env python3
"""
Script de teste para o gerador de dados simulados de telemetria.
"""

import sys
import os

# Adiciona o diretório api ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'api'))

from gerar_telemetria_simulada import gerar_dados_simulados, GeradorTelemetriaSimulada

def test_gerador_basico():
    """Testa geração básica de dados."""
    print("=" * 60)
    print("TESTE: Geração Básica de Dados Simulados")
    print("=" * 60)
    
    resultado = gerar_dados_simulados(
        quantidade=10,
        periodo_dias=1,
        incluir_anomalias=True
    )
    
    registros = resultado["registros"]
    stats = resultado["estatisticas"]
    
    print(f"\n✅ Registros gerados: {len(registros)}")
    print(f"📊 Estatísticas:")
    print(f"   - DMCs únicos: {stats.get('dmcs_unicos', 0)}")
    print(f"   - Pressão média: {stats.get('pressao_media', 0)} bar")
    print(f"   - Pressão min/max: {stats.get('pressao_min', 0)} - {stats.get('pressao_max', 0)} bar")
    print(f"   - Bateria média: {stats.get('bateria_media', 0)}%")
    print(f"   - Anomalias: {stats.get('anomalias', 0)} ({stats.get('percentual_anomalias', 0)}%)")
    
    print(f"\n📋 Primeiros 3 registros:")
    for i, reg in enumerate(registros[:3], 1):
        print(f"   {i}. DMC: {reg['dmc_id']}, Pressão: {reg['pressure_bar']} bar, "
              f"Bateria: {reg['battery_pct']}%, Status: {reg['status']}")
    
    assert len(registros) == 10, "Deveria gerar 10 registros"
    assert stats.get('dmcs_unicos', 0) > 0, "Deveria ter pelo menos 1 DMC"
    print("\n✅ Teste básico passou!")

def test_gerador_periodo_longo():
    """Testa geração com período longo."""
    print("\n" + "=" * 60)
    print("TESTE: Geração com Período Longo (30 dias)")
    print("=" * 60)
    
    resultado = gerar_dados_simulados(
        quantidade=100,
        periodo_dias=30,
        intervalo_minutos=240,  # 4 horas
        incluir_anomalias=True
    )
    
    registros = resultado["registros"]
    stats = resultado["estatisticas"]
    
    print(f"\n✅ Registros gerados: {len(registros)}")
    print(f"📊 Estatísticas:")
    print(f"   - DMCs únicos: {stats.get('dmcs_unicos', 0)}")
    print(f"   - Anomalias: {stats.get('anomalias', 0)} ({stats.get('percentual_anomalias', 0)}%)")
    
    # Verifica que os timestamps estão distribuídos
    timestamps = [r['timestamp'] for r in registros]
    periodo_gerado = max(timestamps) - min(timestamps)
    periodo_esperado = 30 * 86400  # 30 dias em segundos
    
    print(f"   - Período coberto: {periodo_gerado / 86400:.1f} dias")
    
    assert len(registros) == 100, "Deveria gerar 100 registros"
    print("\n✅ Teste de período longo passou!")

def test_gerador_dmcs_especificos():
    """Testa geração com DMCs específicos."""
    print("\n" + "=" * 60)
    print("TESTE: Geração com DMCs Específicos")
    print("=" * 60)
    
    dmcs_especificos = ["DMC-TRD-001", "DMC-TRD-002", "DMC-TRD-003"]
    
    resultado = gerar_dados_simulados(
        quantidade=15,
        periodo_dias=1,
        dmcs_ids=dmcs_especificos,
        incluir_anomalias=False
    )
    
    registros = resultado["registros"]
    dmcs_gerados = set(r['dmc_id'] for r in registros)
    
    print(f"\n✅ Registros gerados: {len(registros)}")
    print(f"📡 DMCs solicitados: {dmcs_especificos}")
    print(f"📡 DMCs gerados: {sorted(dmcs_gerados)}")
    
    assert all(dmc in dmcs_gerados for dmc in dmcs_especificos), "Deveria gerar apenas os DMCs solicitados"
    print("\n✅ Teste de DMCs específicos passou!")

def test_gerador_tempo_real():
    """Testa geração em tempo real."""
    print("\n" + "=" * 60)
    print("TESTE: Geração em Tempo Real")
    print("=" * 60)
    
    resultado = gerar_dados_simulados(
        quantidade=20,
        tempo_real=True
    )
    
    registros = resultado["registros"]
    stats = resultado["estatisticas"]
    
    print(f"\n✅ Registros gerados: {len(registros)}")
    print(f"📊 Estatísticas:")
    print(f"   - DMCs únicos: {stats.get('dmcs_unicos', 0)}")
    print(f"   - Pressão média: {stats.get('pressao_media', 0)} bar")
    
    # Verifica que os timestamps são recentes
    from datetime import UTC, datetime
    agora = datetime.now(UTC).timestamp()
    timestamps = [r['timestamp'] for r in registros]
    max_timestamp = max(timestamps)
    
    diferenca_horas = (agora - max_timestamp) / 3600
    print(f"   - Timestamp mais recente: {diferenca_horas:.1f} horas atrás")
    
    assert len(registros) == 20, "Deveria gerar 20 registros"
    assert diferenca_horas < 3, "Dados deveriam ser recentes (últimas 3 horas)"
    print("\n✅ Teste de tempo real passou!")

def test_gerador_classe():
    """Testa a classe GeradorTelemetriaSimulada diretamente."""
    print("\n" + "=" * 60)
    print("TESTE: Classe GeradorTelemetriaSimulada")
    print("=" * 60)
    
    gerador = GeradorTelemetriaSimulada()
    
    # Testa geração de pressão
    pressao = gerador.gerar_pressao_realista(3.5, 0.3, 1609459200, 12, False)
    print(f"\n💧 Pressão gerada: {pressao} bar")
    assert 0.1 <= pressao <= 6.0, "Pressão deveria estar em limites físicos"
    
    # Testa geração de bateria
    bateria = gerador.gerar_bateria_realista(1609459200, 1609372800, 100.0)
    print(f"🔋 Bateria gerada: {bateria}%")
    assert 20.0 <= bateria <= 100.0, "Bateria deveria estar em limites razoáveis"
    
    # Testa geração de sinal
    rssi, snr = gerador.gerar_sinal_realista("DMC-TRD-001")
    print(f"📡 Sinal gerado: RSSI={rssi} dBm, SNR={snr} dB")
    assert -120 <= rssi <= -70, "RSSI deveria estar em faixa válida"
    assert 2.0 <= snr <= 15.0, "SNR deveria estar em faixa válida"
    
    # Testa determinação de status
    status1 = gerador.determinar_status(0.3, 50.0)  # Pressão baixa
    status2 = gerador.determinar_status(3.5, 50.0)  # Normal
    print(f"⚠️ Status (pressão baixa): {status1}")
    print(f"✅ Status (normal): {status2}")
    assert status1 in ["ERROR", "WARN"], "Pressão baixa deveria gerar alerta"
    
    print("\n✅ Teste da classe passou!")

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("🧪 TESTES DO GERADOR DE TELEMETRIA SIMULADA")
    print("=" * 60)
    
    try:
        test_gerador_basico()
        test_gerador_periodo_longo()
        test_gerador_dmcs_especificos()
        test_gerador_tempo_real()
        test_gerador_classe()
        
        print("\n" + "=" * 60)
        print("✅ TODOS OS TESTES PASSARAM!")
        print("=" * 60)
        print("\nO gerador de dados simulados está funcionando corretamente.")
        print("Você pode usar o endpoint /api/gerar_telemetria_simulada na API.")
        
    except AssertionError as e:
        print(f"\n❌ ERRO NO TESTE: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ ERRO INESPERADO: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

