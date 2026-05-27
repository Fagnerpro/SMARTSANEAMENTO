# 🚀 Como Iniciar o Servidor Flask

## ⚠️ PROBLEMA IDENTIFICADO
A API Flask não está rodando! Por isso os gráficos não aparecem.

## ✅ SOLUÇÃO RÁPIDA

### Método 1: Script Batch (Mais Fácil)
1. **Clique duas vezes** no arquivo: `iniciar_servidor.bat`
2. Aguarde aparecer: `* Running on http://0.0.0.0:5000`
3. **Mantenha essa janela aberta**
4. Recarregue a página do frontend (Ctrl+F5)

### Método 2: PowerShell/CMD Manual
1. Abra um **novo terminal** (PowerShell ou CMD)
2. Execute:
   ```powershell
   cd C:\Users\PC\Desktop\SMART_SANEAMENTO\api
   python app.py
   ```
3. Aguarde: `* Running on http://0.0.0.0:5000`
4. **Mantenha essa janela aberta**
5. Recarregue a página do frontend

### Método 3: Script Python
```powershell
python iniciar_api.py
```

## 🔍 Verificar se Está Funcionando

Abra no navegador:
- http://localhost:5000/api/health

Deve retornar:
```json
{"status": "ok", "uptime_sec": 123, "telemetry_docs": 0}
```

## ⚠️ IMPORTANTE

- **Mantenha a janela do terminal aberta** enquanto usar o sistema
- Se fechar a janela, a API para de funcionar
- Para parar: Pressione `Ctrl+C` no terminal

## 🐛 Se Ainda Não Funcionar

1. **Verifique se Python está instalado:**
   ```powershell
   python --version
   ```

2. **Verifique se as dependências estão instaladas:**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Verifique se a porta 5000 está livre:**
   ```powershell
   netstat -ano | findstr :5000
   ```
   (Se retornar algo, algo já está usando a porta)

4. **Verifique os erros no terminal** onde o Flask está rodando

## 📝 Depois de Iniciar

1. ✅ API rodando na porta 5000
2. ✅ Recarregue a página do frontend (Ctrl+F5)
3. ✅ Os gráficos devem aparecer!

