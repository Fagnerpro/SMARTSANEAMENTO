#!/usr/bin/env python3
"""
Script para limpar cache e arquivos obsoletos do projeto.
"""

import os
import shutil
import glob

def limpar_pycache():
    """Remove todas as pastas __pycache__."""
    print("🧹 Limpando __pycache__...")
    removidos = 0
    for root, dirs, files in os.walk('.'):
        if '__pycache__' in dirs:
            caminho = os.path.join(root, '__pycache__')
            try:
                shutil.rmtree(caminho)
                print(f"  ✅ Removido: {caminho}")
                removidos += 1
            except Exception as e:
                print(f"  ⚠️ Erro ao remover {caminho}: {e}")
    print(f"✅ {removidos} pasta(s) __pycache__ removida(s)\n")
    return removidos

def limpar_arquivos_pyc():
    """Remove arquivos .pyc e .pyo."""
    print("🧹 Limpando arquivos .pyc e .pyo...")
    removidos = 0
    for root, dirs, files in os.walk('.'):
        for file in files:
            if file.endswith(('.pyc', '.pyo')):
                caminho = os.path.join(root, file)
                try:
                    os.remove(caminho)
                    print(f"  ✅ Removido: {caminho}")
                    removidos += 1
                except Exception as e:
                    print(f"  ⚠️ Erro ao remover {caminho}: {e}")
    print(f"✅ {removidos} arquivo(s) .pyc/.pyo removido(s)\n")
    return removidos

def limpar_arquivos_temporarios():
    """Remove arquivos temporários."""
    print("🧹 Limpando arquivos temporários...")
    padroes = ['*.tmp', '*.bak', '*.swp', '*.~*', '*.log', '.DS_Store', 'Thumbs.db']
    removidos = 0
    
    for padrao in padroes:
        for caminho in glob.glob(padrao, recursive=True):
            try:
                if os.path.isfile(caminho):
                    os.remove(caminho)
                    print(f"  ✅ Removido: {caminho}")
                    removidos += 1
            except Exception as e:
                print(f"  ⚠️ Erro ao remover {caminho}: {e}")
    
    print(f"✅ {removidos} arquivo(s) temporário(s) removido(s)\n")
    return removidos

def limpar_relatorios_antigos():
    """Remove relatórios gerados antigos (opcional)."""
    print("🧹 Verificando relatórios antigos...")
    relatorios_dir = 'relatorios'
    api_relatorios_dir = 'api/relatorios'
    
    removidos = 0
    
    for dir_path in [relatorios_dir, api_relatorios_dir]:
        if os.path.exists(dir_path):
            arquivos = glob.glob(os.path.join(dir_path, '*.pdf'))
            arquivos += glob.glob(os.path.join(dir_path, '*.json'))
            arquivos += glob.glob(os.path.join(dir_path, '*.csv'))
            
            # Mantém apenas os 5 mais recentes
            if len(arquivos) > 5:
                arquivos.sort(key=os.path.getmtime)
                for arquivo in arquivos[:-5]:
                    try:
                        os.remove(arquivo)
                        print(f"  ✅ Removido (antigo): {arquivo}")
                        removidos += 1
                    except Exception as e:
                        print(f"  ⚠️ Erro ao remover {arquivo}: {e}")
    
    if removidos > 0:
        print(f"✅ {removidos} relatório(s) antigo(s) removido(s)\n")
    else:
        print("✅ Nenhum relatório antigo encontrado\n")
    
    return removidos

def main():
    """Função principal."""
    print("=" * 70)
    print("🧹 LIMPEZA DE CACHE E ARQUIVOS OBSOLETOS")
    print("   Smart Saneamento v1.2")
    print("=" * 70)
    print()
    
    total_removidos = 0
    
    # Limpa __pycache__
    total_removidos += limpar_pycache()
    
    # Limpa .pyc e .pyo
    total_removidos += limpar_arquivos_pyc()
    
    # Limpa arquivos temporários
    total_removidos += limpar_arquivos_temporarios()
    
    # Limpa relatórios antigos (mantém 5 mais recentes)
    limpar_relatorios_antigos()
    
    print("=" * 70)
    print("✅ LIMPEZA CONCLUÍDA")
    print("=" * 70)
    print(f"📊 Total de itens removidos: {total_removidos}")
    print()
    print("💡 Dica: Execute 'python limpar_cache.py' periodicamente para manter o projeto limpo.")
    print()

if __name__ == "__main__":
    main()

