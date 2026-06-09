# Guia: MongoDB Atlas — Configuração e Migração de Dados

## 1. Criar conta e cluster (você faz no browser)

1. Acesse **mongodb.com/atlas** → "Try Free"
2. Crie conta (pode usar Google)
3. Em "Deploy your cluster" → escolha **M0 Free** (512 MB, suficiente para o projeto)
4. Provedor: **AWS** · Região: **São Paulo (sa-east-1)** se disponível, senão US East
5. Nome do cluster: `smart-saneamento` (ou qualquer nome)
6. Clique **Create Deployment**

---

## 2. Configurar acesso

### Usuário de banco
1. Atlas → **Database Access** → Add New Database User
2. Método: Password
3. Username: `smart_user` (ou outro)
4. Password: gere uma senha forte (anote)
5. Role: **Atlas Admin** (simplifica para o grupo)

### IP Whitelist
1. Atlas → **Network Access** → Add IP Address
2. Para desenvolvimento: clique **Allow Access from Anywhere** (`0.0.0.0/0`)
   > ⚠️ Em produção, restrinja aos IPs do servidor

---

## 3. Obter a Connection String

1. Atlas → **Database** → Connect → **Drivers**
2. Driver: Python · Versão: 3.12 or later
3. Copie a URI no formato:
   ```
   mongodb+srv://smart_user:<password>@smart-saneamento.xxxxx.mongodb.net/
   ```
4. Substitua `<password>` pela senha criada no passo anterior

---

## 4. Configurar o projeto

No arquivo `.env` (esta máquina e de todos os membros do grupo):

```env
MONGO_URI=mongodb+srv://smart_user:SENHA@smart-saneamento.xxxxx.mongodb.net/
MONGO_DB=saneamento
```

---

## 5. Migrar os dados 2019-2024

### Opção A — Dados de seed embutidos (imediato, sem a outra máquina)
```bash
cd C:\Users\Novou\Desktop\USINA\SMART_SANEAMENTO
python scripts/migrar_atlas.py --seed
```
Insere os 6 registros de dados operacionais (2019–2024) diretamente no Atlas.

### Opção B — Exportar da máquina antiga e importar (dados reais)

**Na máquina antiga** (onde o Compass está com os dados):
```bash
# Instalar mongotools se não tiver: https://www.mongodb.com/try/download/database-tools
mongoexport --uri="mongodb://localhost:27017" --db=saneamento --collection=dados_operacionais --out=dados_operacionais.json
```
Ou pelo Compass:
1. Abrir a coleção `dados_operacionais`
2. Coleção → Export Collection → JSON
3. Salvar como `dados_operacionais.json`

**Transferir o arquivo** para esta máquina (pendrive, Google Drive, e-mail).

**Nesta máquina**, colocar o arquivo em `exports/` e rodar:
```bash
python scripts/migrar_atlas.py --arquivo exports/dados_operacionais.json
```

### Opção C — Migração completa (se a outra máquina estiver na mesma rede)
```bash
python scripts/migrar_atlas.py --origem mongodb://IP-DA-OUTRA-MAQUINA:27017
```

---

## 6. Verificar no Compass (opcional)

1. Abrir MongoDB Compass nesta máquina
2. New Connection → colar a URI do Atlas
3. Verificar `saneamento.dados_operacionais` — deve ter 6 documentos

---

## 7. Compartilhar com o grupo

Cada membro do grupo deve:
1. Receber a URI do Atlas (compartilhe pelo grupo de trabalho, nunca pelo repositório)
2. Criar seu `.env` local com a URI
3. Rodar `python iniciar_api.py` — a API conecta automaticamente ao Atlas

---

## Troubleshooting

| Erro | Causa | Solução |
|---|---|---|
| `ServerSelectionTimeoutError` | IP não autorizado | Network Access → Add IP Address |
| `Authentication failed` | Senha errada na URI | Verificar a senha do usuário Atlas |
| `SSL: CERTIFICATE_VERIFY_FAILED` | Cert desatualizado | `pip install certifi --upgrade` |
| Timeout no Atlas Free | Cluster em sleep (M0 dorme após inatividade) | Aguardar ~30s na primeira conexão |
