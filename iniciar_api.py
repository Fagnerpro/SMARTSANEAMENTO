#!/usr/bin/env python3
"""
Script para iniciar a API Flask do Smart Saneamento
"""
import os
import sys
import webbrowser
import time
import requests
from threading import Timer
from dotenv import load_dotenv

load_dotenv()

def check_api():
    """Verifica se a API está rodando"""
    try:
        response = requests.get("http://localhost:5000/api/health", timeout=2)
        if response.status_code == 200:
            print("API está rodando!")
            return True
    except:
        return False
    return False

def open_browser():
    """Abre o navegador após 3 segundos"""
    time.sleep(3)
    if check_api():
        print("\nAbrindo frontend no navegador...")
        html_path = os.path.join(os.path.dirname(__file__), "frontend", "index.html")
        if os.path.exists(html_path):
            webbrowser.open(f"file:///{html_path.replace(os.sep, '/')}")
        else:
            print("Arquivo frontend/index.html não encontrado!")

if __name__ == "__main__":
    print("=" * 60)
    print("  SMART SANEAMENTO v1.2 - Iniciando API Flask")
    print("=" * 60)
    print()
    
    # Verifica se já está rodando
    if check_api():
        print("API já está rodando na porta 5000!")
        print("   Acesse: http://localhost:5000/api/health")
        sys.exit(0)
    
    # Muda para o diretório da API
    api_dir = os.path.join(os.path.dirname(__file__), "api")
    if not os.path.exists(api_dir):
        print("Diretório 'api' não encontrado!")
        sys.exit(1)
    
    os.chdir(api_dir)
    sys.path.insert(0, api_dir)
    
    print("Iniciando servidor Flask...")
    print("API estará disponível em: http://localhost:5000")
    print("Frontend HTML: frontend/index.html")
    print()
    print("Pressione Ctrl+C para parar o servidor")
    print("=" * 60)
    print()
    
    # Agenda abertura do navegador
    Timer(3.0, open_browser).start()
    
    # Importa e roda a aplicação
    try:
        from app import app
        host = os.getenv("FLASK_HOST", "127.0.0.1")
        port = int(os.getenv("FLASK_PORT", "5000"))
        debug = os.getenv("FLASK_DEBUG", "true").lower() == "true"
        app.run(host=host, port=port, debug=debug, use_reloader=False)
    except KeyboardInterrupt:
        print("\n\nServidor encerrado pelo usuario.")
    except Exception as e:
        print(f"\nErro ao iniciar servidor: {e}")
        print("\nVerifique se:")
        print("  1. Todas as dependências estão instaladas: pip install -r requirements.txt")
        print("  2. MongoDB está rodando (ou configure para usar sem MongoDB)")
        print("  3. A porta 5000 está livre")
        sys.exit(1)

