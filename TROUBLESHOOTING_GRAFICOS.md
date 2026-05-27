# 🔧 Troubleshooting - Gráficos Não Aparecem

## Problemas Comuns e Soluções

### 1. **Chart.js não está carregando**

**Sintomas:**
- Gráficos não aparecem
- Mensagem de erro no console: "Chart.js não está disponível"
- Alerta vermelho na página

**Soluções:**
- Verifique sua conexão com a internet (Chart.js é carregado de um CDN)
- Abra o Console do navegador (F12) e verifique erros de rede
- Tente recarregar a página (Ctrl+F5 para forçar recarregamento)

### 2. **API não está rodando**

**Sintomas:**
- Gráfico mostra "Carregando..." mas nunca aparece
- Erro no console: "Failed to fetch" ou "Network error"
- Mensagem: "Verifique se a API está rodando em http://localhost:5000"

**Soluções:**
1. Verifique se o backend está rodando:
   ```powershell
   cd api
   python app.py
   ```
2. Teste a API manualmente:
   - Abra: http://localhost:5000/api/health
   - Deve retornar: `{"status": "ok", ...}`
3. Verifique se a porta 5000 está livre

### 3. **Dados não estão sendo retornados**

**Sintomas:**
- Gráfico não aparece
- Mensagem: "Nenhum dado histórico encontrado"
- Tabela vazia

**Soluções:**
1. Verifique se há dados no MongoDB:
   - A API cria dados de exemplo automaticamente na primeira chamada
   - Acesse: http://localhost:5000/api/dados_historicos?periodo=12M
2. Se não houver dados, a API criará automaticamente na primeira requisição

### 4. **Canvas não está visível**

**Sintomas:**
- Gráfico criado mas não aparece visualmente
- Canvas existe no DOM mas está escondido

**Soluções:**
- Abra o Console (F12) e verifique se há erros JavaScript
- Verifique se o elemento canvas tem altura definida
- Tente recarregar a página

### 5. **Problemas de CORS**

**Sintomas:**
- Erro no console: "CORS policy" ou "Access-Control-Allow-Origin"
- Requisições falhando

**Soluções:**
- Verifique se o Flask tem CORS habilitado (já está configurado no código)
- Se estiver usando um servidor local diferente, ajuste a URL no código

## 🔍 Como Diagnosticar

### Passo 1: Abra o Console do Navegador
1. Pressione **F12** ou **Ctrl+Shift+I**
2. Vá para a aba **Console**
3. Procure por erros em vermelho

### Passo 2: Verifique o Network
1. Na aba **Network** do DevTools
2. Recarregue a página
3. Verifique se:
   - `chart.umd.min.js` foi carregado (status 200)
   - Requisições para `/api/dados_historicos` estão funcionando

### Passo 3: Teste a API Manualmente
Abra no navegador:
- http://localhost:5000/api/health
- http://localhost:5000/api/dados_historicos?periodo=12M

### Passo 4: Verifique os Logs
No terminal onde o Flask está rodando, verifique se há erros.

## ✅ Checklist Rápido

- [ ] Backend Flask está rodando na porta 5000
- [ ] MongoDB está rodando (ou a API está configurada para criar dados de exemplo)
- [ ] Conexão com internet está funcionando (para carregar Chart.js)
- [ ] Console do navegador não mostra erros
- [ ] A URL da API está correta (http://localhost:5000)

## 🆘 Se Nada Funcionar

1. **Limpe o cache do navegador:**
   - Ctrl+Shift+Delete
   - Limpe cache e cookies

2. **Teste em outro navegador:**
   - Chrome, Firefox, Edge

3. **Verifique os logs:**
   - Terminal do Flask
   - Console do navegador (F12)

4. **Recarregue tudo:**
   - Pare o Flask (Ctrl+C)
   - Reinicie: `python app.py`
   - Recarregue a página (Ctrl+F5)

## 📞 Informações para Debug

Quando reportar um problema, inclua:
1. Mensagens de erro do Console (F12)
2. Status da API (http://localhost:5000/api/health)
3. Navegador e versão
4. Sistema operacional
5. Logs do terminal do Flask

