# Script para iniciar o projeto Smart Saneamento v1.2
# Com design modernizado!

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  SMART SANEAMENTO v1.2" -ForegroundColor Yellow
Write-Host "  Dashboard Inteligente" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Verifica se Python está instalado
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✓ Python encontrado: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Python não encontrado! Instale Python primeiro." -ForegroundColor Red
    exit 1
}

# Verifica se as dependências estão instaladas
Write-Host "`nVerificando dependências..." -ForegroundColor Yellow
try {
    python -c "import flask, dash, pymongo, pandas" 2>&1 | Out-Null
    Write-Host "✓ Dependências OK" -ForegroundColor Green
} catch {
    Write-Host "✗ Instalando dependências..." -ForegroundColor Yellow
    pip install -r requirements.txt
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  Iniciando Servidores..." -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Backend Flask (API)
Write-Host "[1/2] Iniciando Backend Flask (API)..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot\api'; Write-Host '🚀 Backend Flask iniciando...' -ForegroundColor Green; python app.py"

# Aguarda um pouco antes de iniciar o dashboard
Start-Sleep -Seconds 3

# Dashboard Dash
Write-Host "[2/2] Iniciando Dashboard Dash..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot\frontend'; Write-Host '📊 Dashboard Dash iniciando...' -ForegroundColor Green; python dashboard_app.py"

# Aguarda um pouco
Start-Sleep -Seconds 2

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  ✅ Serviços Iniciados!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "📍 Acesse os serviços:" -ForegroundColor Yellow
Write-Host "   • Backend API:    http://localhost:5000" -ForegroundColor Cyan
Write-Host "   • Dashboard Dash: http://localhost:8050" -ForegroundColor Cyan
Write-Host "   • Frontend HTML:  Abra 'frontend/index.html' no navegador" -ForegroundColor Cyan
Write-Host ""
Write-Host "💡 Dica: Mantenha as janelas do PowerShell abertas!" -ForegroundColor Magenta
Write-Host ""
Write-Host "Pressione qualquer tecla para abrir o frontend HTML no navegador..." -ForegroundColor Gray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

# Abre o frontend HTML no navegador padrão
$htmlPath = Join-Path $PSScriptRoot "frontend\index.html"
if (Test-Path $htmlPath) {
    Start-Process $htmlPath
    Write-Host "✓ Frontend HTML aberto no navegador!" -ForegroundColor Green
} else {
    Write-Host "✗ Arquivo frontend/index.html não encontrado!" -ForegroundColor Red
}
