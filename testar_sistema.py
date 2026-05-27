#!/usr/bin/env python3
"""
Script rápido para testar se o sistema está funcionando corretamente.
"""

import sys
import os

print("=" * 50)
print("TESTE DO SISTEMA SMART SANEAMENTO v1.2")
print("=" * 50)
print()

# Teste 1: Verificar imports
print("[1/5] Verificando imports...")
try:
    # Import from api package (root directory is already in sys.path)
    from api.simulacao_multipla_v2 import SimuladorSaneamento
    from api.telemetria_integration import processar_dados_telemetria
    from api.webhooks import deliver_webhooks
    print("✓ Imports OK")
except Exception as e:
    print(f"✗ Erro nos imports: {e}")
    sys.exit(1)

# Teste 2: Verificar Flask
print("\n[2/5] Verificando Flask...")
try:
    from flask import Flask
    print("✓ Flask OK")
except Exception as e:
    print(f"✗ Flask não encontrado: {e}")
    sys.exit(1)

# Teste 3: Verificar MongoDB
print("\n[3/5] Verificando conexão MongoDB...")
try:
    from pymongo import MongoClient
    client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=2000)
    client.server_info()
    print("✓ MongoDB conectado")
except Exception as e:
    print(f"⚠ MongoDB não disponível: {e}")
    print("  (Isso é OK se você não tiver MongoDB rodando ainda)")

# Teste 4: Verificar Dash
print("\n[4/5] Verificando Dash...")
try:
    import dash
    import dash_bootstrap_components as dbc
    print("✓ Dash OK")
except Exception as e:
    print(f"✗ Dash não encontrado: {e}")
    sys.exit(1)

# Teste 5: Verificar scikit-learn
print("\n[5/5] Verificando scikit-learn...")
try:
    from sklearn.linear_model import LinearRegression
    from sklearn.preprocessing import StandardScaler
    print("✓ scikit-learn OK")
except Exception as e:
    print(f"✗ scikit-learn não encontrado: {e}")
    sys.exit(1)

print("\n" + "=" * 50)
print("✅ TODOS OS TESTES PASSARAM!")
print("=" * 50)
print("\nPara iniciar o sistema:")
print("  1. Execute: powershell -ExecutionPolicy Bypass -File iniciar_projeto.ps1")
print("  2. Ou inicie manualmente:")
print("     - Backend: cd api && python app.py")
print("     - Dashboard: cd frontend && python dashboard_app.py")
print("     - Frontend HTML: abra frontend/index.html no navegador")
print()

