@echo off
chcp 65001 >nul
title SMART SANEAMENTO - Iniciando Servidor Flask
color 0A

echo.
echo ═══════════════════════════════════════════════════════════
echo   🚀 SMART SANEAMENTO v1.2
echo   📡 Iniciando API Flask na porta 5000
echo ═══════════════════════════════════════════════════════════
echo.
echo ⏳ Aguarde enquanto o servidor inicia...
echo.
echo ⚠️  IMPORTANTE: Mantenha esta janela aberta!
echo    Para parar o servidor, pressione Ctrl+C
echo.
echo ═══════════════════════════════════════════════════════════
echo.

cd /d "%~dp0api"

python app.py

if errorlevel 1 (
    echo.
    echo ❌ Erro ao iniciar o servidor!
    echo.
    echo Verifique se:
    echo   1. Python está instalado
    echo   2. Dependências estão instaladas: pip install -r requirements.txt
    echo   3. MongoDB está rodando
    echo.
    pause
)
