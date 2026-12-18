import hmac
import os, secrets, time
from datetime import timedelta
from urllib.parse import urlparse
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, verify_jwt_in_request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import PyMongoError
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression

from telemetria_integration import processar_dados_telemetria
from webhooks import deliver_webhooks
from gerar_relatorio_mensal import gerar_relatorio_mensal
from simulacao_multipla_v2 import SimuladorSaneamento as SimuladorSaneamentoV2
from gerar_telemetria_simulada import gerar_dados_simulados
from analise_sensibilidade import AnalisadorSensibilidade
from api_keys import GerenciadorAPIKeys, validar_api_key_header
from processamento_paralelo_dmcs import ProcessadorParaleloDMCs
from gerar_relatorio_comparativo import GeradorRelatorioComparativo
from ml_supervisionado_avancado import treinar_com_validacao_temporal, listar_model_registry, treinar_com_dados_reais
from ml_nao_supervisionado import detectar_anomalias, listar_anomalias_eventos
from ml_clusterizacao import (
    gerar_unidades_sinteticas, treinar_kmeans, listar_clusters_resultados
)
from visao_hidrometro import (
    ler_hidrometro, avaliar_lote, listar_visao_leituras, TESSERACT_AVAILABLE
)

load_dotenv()

app = Flask(__name__)

APP_ENV = os.getenv("APP_ENV", os.getenv("FLASK_ENV", "development")).lower()
IS_DEVELOPMENT = APP_ENV == "development"
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5000,http://127.0.0.1:5000").split(",")
_cors_origins = [origin.strip() for origin in CORS_ORIGINS if origin.strip()]
if IS_DEVELOPMENT:
    # Em dev permite qualquer origem — inclui file:// (origin=null) e localhost
    cors_resources = {
        r"/api/*": {
            "origins": ["*", "null"],
            "allow_headers": ["Content-Type", "Authorization", "X-API-Key"],
            "methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            "supports_credentials": False,
        }
    }
else:
    cors_resources = {
        r"/api/*": {
            "origins": _cors_origins,
            "allow_headers": ["Content-Type", "Authorization", "X-API-Key"],
            "methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        }
    }
CORS(app, resources=cors_resources)

@app.before_request
def handle_options_preflight():
    """Responde imediatamente a OPTIONS (preflight CORS) em desenvolvimento.
    Necessário para origin=null (file://) que browsers tratam como origem única."""
    if IS_DEVELOPMENT and request.method == "OPTIONS":
        resp = app.make_default_options_response()
        resp.headers["Access-Control-Allow-Origin"] = "*"
        resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-API-Key"
        resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        resp.headers["Access-Control-Max-Age"] = "3600"
        return resp

@app.after_request
def add_cors_headers(response):
    """Garante headers CORS corretos — cobre origin=null (file://) em desenvolvimento."""
    if IS_DEVELOPMENT:
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers.setdefault("Access-Control-Allow-Headers", "Content-Type, Authorization, X-API-Key")
        response.headers.setdefault("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
    return response

_SEGREDOS_FRACOS = {
    "dev_secret", "admin", "admin123", "change_me_in_production",
    "change_this_to_a_32_char_min_secret", "troque_para_senha_segura",
}
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")
if not IS_DEVELOPMENT:
    if not JWT_SECRET_KEY or JWT_SECRET_KEY in _SEGREDOS_FRACOS or len(JWT_SECRET_KEY) < 32:
        raise RuntimeError("JWT_SECRET_KEY com 32+ caracteres é obrigatório fora do ambiente de desenvolvimento.")
    if not ADMIN_PASSWORD or ADMIN_PASSWORD in _SEGREDOS_FRACOS or len(ADMIN_PASSWORD) < 12:
        raise RuntimeError("ADMIN_PASSWORD com 12+ caracteres é obrigatório fora do ambiente de desenvolvimento.")
else:
    # Em desenvolvimento não existe senha padrão: sem variável de ambiente,
    # gera valores aleatórios a cada início e mostra a senha só no terminal local.
    if not JWT_SECRET_KEY:
        JWT_SECRET_KEY = secrets.token_urlsafe(48)
    if not ADMIN_PASSWORD:
        ADMIN_PASSWORD = secrets.token_urlsafe(12)
        print(f"[DEV] ADMIN_PASSWORD não definida - senha temporária desta execução: {ADMIN_PASSWORD}")

app.config['JWT_SECRET_KEY'] = JWT_SECRET_KEY
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=8)
jwt = JWTManager(app)

limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=[],
    storage_uri="memory://",
)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "saneamento")
MONGO_TIMEOUT_MS = int(os.getenv("MONGO_TIMEOUT_MS", "3000"))

_SEED_DADOS_OPERACIONAIS = [
    {"ano": 2019, "periodo": "12M2019", "agua": {"indice_atendimento_percentual": 0.9717}, "esgoto": {"indice_atendimento_percentual": 0.6268}, "indice_perda_agua": 28.5, "populacao": 5738000},
    {"ano": 2020, "periodo": "12M2020", "agua": {"indice_atendimento_percentual": 0.9745}, "esgoto": {"indice_atendimento_percentual": 0.6471}, "indice_perda_agua": 27.9, "populacao": 5829000},
    {"ano": 2021, "periodo": "12M2021", "agua": {"indice_atendimento_percentual": 0.9771}, "esgoto": {"indice_atendimento_percentual": 0.6709}, "indice_perda_agua": 27.2, "populacao": 5921000},
    {"ano": 2022, "periodo": "12M2022", "agua": {"indice_atendimento_percentual": 0.9783}, "esgoto": {"indice_atendimento_percentual": 0.7073}, "indice_perda_agua": 26.4, "populacao": 5972000},
    {"ano": 2023, "periodo": "12M2023", "agua": {"indice_atendimento_percentual": 0.9804}, "esgoto": {"indice_atendimento_percentual": 0.7333}, "indice_perda_agua": 25.9, "populacao": 6058000},
    {"ano": 2024, "periodo": "12M2024", "agua": {"indice_atendimento_percentual": 0.9819}, "esgoto": {"indice_atendimento_percentual": 0.7399}, "indice_perda_agua": 25.2, "populacao": 6145000},
]


def _init_db():
    """Conecta ao MongoDB real; se indisponível usa mongomock em memória com seed."""
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=MONGO_TIMEOUT_MS)
        client.admin.command("ping")
        print("MongoDB conectado.")
        return client[MONGO_DB]
    except Exception as exc:
        print(f"[AVISO] MongoDB indisponivel ({exc.__class__.__name__}) - modo offline (mongomock + seed).")
        import mongomock as _mm  # já instalado como dep de teste
        _db = _mm.MongoClient()[MONGO_DB]
        _db["dados_operacionais"].insert_many(_SEED_DADOS_OPERACIONAIS)
        return _db


db = _init_db()

START_TS = time.time()

# -------------------- CACHE DE MODELOS ML --------------------
_ML_CACHE_TTL = int(os.getenv("ML_CACHE_TTL_SEC", "600"))  # 10 minutos padrão

_simulador_cache: dict = {"simulador": None, "ts": 0.0}


_MIN_PONTOS_ML = 10  # abaixo disso os modelos têm baixíssima validade estatística

def _obter_simulador_treinado(modelos=None):
    """Retorna simulador com modelos já treinados, usando cache por TTL."""
    agora = time.time()
    if _simulador_cache["simulador"] is None or (agora - _simulador_cache["ts"]) > _ML_CACHE_TTL:
        simulador = SimuladorSaneamentoV2(db, usar_paralelo=True)
        df = simulador.carregar_dados_historicos()
        simulador.treinar_modelos(df, modelos=modelos)
        _simulador_cache["simulador"] = simulador
        _simulador_cache["ts"] = agora
        _simulador_cache["df"] = df
        _simulador_cache["n_pontos"] = len(df)
    return _simulador_cache["simulador"], _simulador_cache.get("df")


def _aviso_dados_insuficientes() -> str | None:
    n = _simulador_cache.get("n_pontos", 0)
    if n < _MIN_PONTOS_ML:
        return (
            f"Modelos treinados com apenas {n} ponto(s) histórico(s). "
            f"Recomenda-se no mínimo {_MIN_PONTOS_ML} para previsões confiáveis. "
            "Insira dados reais via /api/inserir_dados ou /api/investimentos."
        )
    return None


def _invalidar_cache_ml():
    """Invalida o cache de modelos (chamar após inserção de novos dados)."""
    _simulador_cache["simulador"] = None
    _simulador_cache["ts"] = 0.0


# -------------------- AUTH --------------------
def validar_jwt_ou_api_key():
    """Exige JWT administrativo ou API Key de dispositivo para ingestão de telemetria."""
    api_key_info = validar_api_key_header(request, db['api_keys'])
    if api_key_info:
        return api_key_info

    verify_jwt_in_request()
    return None

# -------------------- WEBHOOKS --------------------
def _validar_url_webhook(url: str) -> bool:
    """Aceita apenas URLs http/https com host público."""
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        host = parsed.hostname or ""
        if not host:
            return False
        # Rejeita loopback, link-local e IPs privados
        blocked = ("localhost", "127.", "0.0.0.0", "169.254.", "10.", "192.168.", "::1")
        if any(host == b or host.startswith(b) for b in blocked):
            return False
        # Rejeita ranges 172.16–172.31
        if host.startswith("172."):
            parts = host.split(".")
            if len(parts) >= 2 and parts[1].isdigit() and 16 <= int(parts[1]) <= 31:
                return False
        return True
    except Exception:
        return False


@app.post("/api/webhooks")
@jwt_required()
def register_webhook():
    data = request.get_json() or {}
    url = data.get("url")
    secret = data.get("secret", "")
    if not url:
        return jsonify({"message": "Campo 'url' é obrigatório."}), 400
    if not _validar_url_webhook(url):
        return jsonify({"message": "URL inválida. Use uma URL http/https pública."}), 400
    db['webhooks'].insert_one({"url": url, "secret": secret})
    return jsonify({"message":"Webhook registrado.", "url": url})

@app.get("/api/webhooks")
@jwt_required()
def list_webhooks():
    items = [{"url": d["url"]} for d in db['webhooks'].find({}, {"_id":0, "url":1})]
    return jsonify({"webhooks": items})

@app.delete("/api/webhooks")
@jwt_required()
def delete_webhook():
    data = request.get_json() or {}
    url = data.get("url")
    if not url:
        return jsonify({"message":"Informe 'url'."}), 400
    res = db['webhooks'].delete_one({"url": url})
    return jsonify({"message": f"{res.deleted_count} registro(s) removido(s)."})

@app.post("/api/login")
@limiter.limit("10 per minute; 50 per hour")
def login():
    data = request.get_json() or {}
    user = data.get("username")
    pw = data.get("password")
    admin_user = os.getenv("ADMIN_USER", "admin")
    admin_email = os.getenv("ADMIN_EMAIL", "")
    usuario_ok = bool(user) and user in (admin_user, admin_email)
    senha_ok = isinstance(pw, str) and hmac.compare_digest(pw.encode(), ADMIN_PASSWORD.encode())
    if usuario_ok and senha_ok:
        token = create_access_token(identity=admin_user)
        return jsonify({"access_token": token})
    return jsonify({"message": "Credenciais inválidas"}), 401

# -------------------- HEALTH --------------------
@app.get("/api/health")
def health():
    up = time.time() - START_TS
    try:
        devices = db['telemetria_pressao'].count_documents({})
        mongo_status = "ok"
    except PyMongoError as exc:
        devices = None
        mongo_status = f"unavailable: {exc.__class__.__name__}"
    return jsonify({
        "status": "ok",
        "uptime_sec": int(up),
        "telemetry_docs": devices,
        "mongo_status": mongo_status
    })

# -------------------- DADOS HISTÓRICOS --------------------
@app.get("/api/dados_historicos")
def dados_historicos():
    # periodo param mantido por compatibilidade de URL, mas não filtra —
    # dados reais usam "12M{ano}" (ex: "12M2019"), não "12M".
    periodo = request.args.get("periodo", "12M")
    coll = db["dados_operacionais"]
    docs = list(coll.find({}).sort("ano", 1))
    if not docs:
        # fallback simples (seed) — só usado se o banco estiver vazio
        seed = [
            {"ano": 2019, "periodo": "12M2019", "agua":{"indice_atendimento_percentual":0.9717}, "esgoto":{"indice_atendimento_percentual":0.6268}, "indice_perda_agua":28.5, "populacao":5738000},
            {"ano": 2020, "periodo": "12M2020", "agua":{"indice_atendimento_percentual":0.9745}, "esgoto":{"indice_atendimento_percentual":0.6471}, "indice_perda_agua":27.9, "populacao":5829000},
            {"ano": 2021, "periodo": "12M2021", "agua":{"indice_atendimento_percentual":0.9771}, "esgoto":{"indice_atendimento_percentual":0.6709}, "indice_perda_agua":27.2, "populacao":5921000},
            {"ano": 2022, "periodo": "12M2022", "agua":{"indice_atendimento_percentual":0.9783}, "esgoto":{"indice_atendimento_percentual":0.7073}, "indice_perda_agua":26.4, "populacao":5972000},
            {"ano": 2023, "periodo": "12M2023", "agua":{"indice_atendimento_percentual":0.9804}, "esgoto":{"indice_atendimento_percentual":0.7333}, "indice_perda_agua":25.9, "populacao":6058000},
            {"ano": 2024, "periodo": "12M2024", "agua":{"indice_atendimento_percentual":0.9819}, "esgoto":{"indice_atendimento_percentual":0.7399}, "indice_perda_agua":25.2, "populacao":6145000},
        ]
        coll.insert_many(seed)
        docs = list(coll.find({}).sort("ano", 1))

    anos = [d["ano"] for d in docs]
    agua_cov = [round(float(d["agua"]["indice_atendimento_percentual"])*100, 2) for d in docs]
    esg_cov = [round(float(d["esgoto"]["indice_atendimento_percentual"])*100, 2) for d in docs]
    perdas = [float(d.get("indice_perda_agua", 0)) for d in docs]
    periodos = [d["periodo"] for d in docs]
    pop = [int(d.get("populacao", 0)) for d in docs]
    return jsonify({
        "anos": anos, "agua_cobertura": agua_cov, "esgoto_cobertura": esg_cov,
        "perdas": perdas, "periodos": periodos, "populacao": pop
    })

# -------------------- GESTÃO DE INVESTIMENTOS --------------------
@app.post("/api/investimentos/calcular_historicos")
@jwt_required()
def calcular_e_inserir_investimentos_historicos():
    """
    Calcula e insere investimentos históricos (2019-2024) baseados na evolução dos indicadores.
    Útil para melhorar a base de treinamento do modelo.
    """
    try:
        # Carrega dados históricos
        coll = db["dados_operacionais"]
        docs = list(coll.find().sort("ano", 1))
        
        if not docs:
            return jsonify({"message": "Nenhum dado histórico encontrado."}), 404
        
        # Converte para DataFrame
        df = pd.DataFrame(docs)
        
        if df.empty:
            return jsonify({"message": "DataFrame vazio após conversão."}), 404
        
        # Extrai indicadores
        df['agua_pct'] = df['agua'].apply(
            lambda x: x.get('indice_atendimento_percentual', 0) * 100 if isinstance(x, dict) else 0
        )
        df['esgoto_pct'] = df['esgoto'].apply(
            lambda x: x.get('indice_atendimento_percentual', 0) * 100 if isinstance(x, dict) else 0
        )
        
        # Garante que temos anos válidos
        df['ano'] = pd.to_numeric(df['ano'], errors='coerce')
        df = df.dropna(subset=['ano'])
        df = df.sort_values('ano').reset_index(drop=True)
        
        if df.empty:
            return jsonify({"message": "Nenhum ano válido encontrado."}), 404
        
        # Calcula investimentos baseados na evolução
        base_invest_agua = 800000
        base_invest_esgoto = 600000
        fator_agua = 100000
        fator_esgoto = 120000
        
        investimentos = []
        coll_inv = db["investimentos"]
        
        for idx in range(len(df)):
            row = df.iloc[idx]
            ano = int(row['ano'])
            periodo = str(row.get('periodo', '12M'))
            
            # Calcula melhorias
            if idx == 0:
                melhoria_agua = 0
                melhoria_esgoto = 0
            else:
                prev_row = df.iloc[idx - 1]
                melhoria_agua = float(row['agua_pct']) - float(prev_row['agua_pct'])
                melhoria_esgoto = float(row['esgoto_pct']) - float(prev_row['esgoto_pct'])
            
            # Calcula investimentos
            invest_agua = base_invest_agua + (melhoria_agua * fator_agua)
            invest_esgoto = base_invest_esgoto + (melhoria_esgoto * fator_esgoto)
            
            # Aplica crescimento temporal e garante valores mínimos
            invest_agua = max(int(invest_agua * (1 + idx * 0.05)), 500000)
            invest_esgoto = max(int(invest_esgoto * (1 + idx * 0.05)), 400000)
            
            inv_data = {
                'ano': ano,
                'periodo': periodo,
                'invest_agua': invest_agua,
                'invest_esgoto': invest_esgoto,
                'invest_total': invest_agua + invest_esgoto,
                'fonte': 'historico_calculado',
                'atualizado_em': pd.Timestamp.now().isoformat()
            }
            
            # Insere ou atualiza (apenas se não for manual/CSV)
            existing = coll_inv.find_one({"ano": ano, "periodo": periodo})
            if existing:
                if existing.get('fonte') not in ['manual', 'csv']:
                    coll_inv.update_one(
                        {"ano": ano, "periodo": periodo},
                        {"$set": inv_data}
                    )
                    investimentos.append({**inv_data, 'acao': 'atualizado'})
                else:
                    investimentos.append({**inv_data, 'acao': 'ignorado (manual/csv)'})
            else:
                coll_inv.insert_one(inv_data)
                investimentos.append({**inv_data, 'acao': 'inserido'})
        
        return jsonify({
            "message": f"Investimentos históricos processados: {len(investimentos)}",
            "investimentos": investimentos
        })
        
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"Erro ao calcular investimentos históricos: {error_trace}")
        return jsonify({
            "message": f"Erro ao calcular investimentos históricos: {str(e)}",
            "error_type": type(e).__name__
        }), 500

@app.post("/api/investimentos")
@jwt_required()
def inserir_investimento():
    """
    Insere ou atualiza investimentos para um ano específico.
    Permite que gestores definam cenários de investimento manualmente.
    
    Body JSON:
    {
        "ano": 2025,
        "invest_agua": 1500000,
        "invest_esgoto": 1200000,
        "periodo": "12M"  # opcional
    }
    """
    data = request.get_json() or {}
    ano = data.get("ano")
    invest_agua = data.get("invest_agua")
    invest_esgoto = data.get("invest_esgoto")
    periodo = data.get("periodo", "12M")
    
    if not ano:
        return jsonify({"message": "Campo 'ano' é obrigatório."}), 400
    
    if invest_agua is None or invest_esgoto is None:
        return jsonify({"message": "Campos 'invest_agua' e 'invest_esgoto' são obrigatórios."}), 400
    
    try:
        invest_agua = float(invest_agua)
        invest_esgoto = float(invest_esgoto)
        
        if invest_agua < 0 or invest_esgoto < 0:
            return jsonify({"message": "Investimentos não podem ser negativos."}), 400
        
        coll = db["investimentos"]
        
        # Atualiza ou insere
        coll.update_one(
            {"ano": ano, "periodo": periodo},
            {
                "$set": {
                    "ano": ano,
                    "periodo": periodo,
                    "invest_agua": invest_agua,
                    "invest_esgoto": invest_esgoto,
                    "invest_total": invest_agua + invest_esgoto,
                    "atualizado_em": pd.Timestamp.now().isoformat(),
                    "fonte": "manual"
                }
            },
            upsert=True
        )
        
        return jsonify({
            "message": f"Investimentos para {ano} atualizados com sucesso.",
            "ano": ano,
            "invest_agua": invest_agua,
            "invest_esgoto": invest_esgoto,
            "invest_total": invest_agua + invest_esgoto
        })
        
    except ValueError:
        return jsonify({"message": "Valores de investimento inválidos."}), 400
    except Exception as e:
        return jsonify({"message": f"Erro ao inserir investimento: {str(e)}"}), 500

@app.get("/api/investimentos")
def listar_investimentos():
    """
    Lista todos os investimentos cadastrados.
    Query params:
    - ano_inicio: ano inicial (opcional)
    - ano_fim: ano final (opcional)
    - periodo: período (opcional, padrão: 12M)
    """
    ano_inicio = request.args.get("ano_inicio", type=int)
    ano_fim = request.args.get("ano_fim", type=int)
    periodo = request.args.get("periodo", "12M")
    
    coll = db["investimentos"]
    query = {"periodo": periodo}
    
    if ano_inicio or ano_fim:
        query["ano"] = {}
        if ano_inicio:
            query["ano"]["$gte"] = ano_inicio
        if ano_fim:
            query["ano"]["$lte"] = ano_fim
    
    investimentos = list(coll.find(query, {"_id": 0}).sort("ano", 1))
    
    return jsonify({
        "investimentos": investimentos,
        "total": len(investimentos)
    })

@app.delete("/api/investimentos/<int:ano>")
@jwt_required()
def deletar_investimento(ano):
    """Deleta investimentos de um ano específico."""
    periodo = request.args.get("periodo", "12M")
    
    coll = db["investimentos"]
    result = coll.delete_one({"ano": ano, "periodo": periodo})
    
    if result.deleted_count > 0:
        return jsonify({"message": f"Investimentos de {ano} deletados com sucesso."})
    else:
        return jsonify({"message": f"Nenhum investimento encontrado para {ano}."}), 404

@app.post("/api/investimentos/importar_csv")
@jwt_required()
def importar_investimentos_csv():
    """
    Importa investimentos de um arquivo CSV.
    
    Formato esperado do CSV:
    ano,invest_agua,invest_esgoto,periodo
    2025,1500000,1200000,12M
    2026,1600000,1300000,12M
    
    Ou:
    ano,invest_agua,invest_esgoto
    2025,1500000,1200000
    """
    if 'file' not in request.files:
        return jsonify({"message": "Nenhum arquivo enviado."}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"message": "Nenhum arquivo selecionado."}), 400
    
    if not file.filename.endswith('.csv'):
        return jsonify({"message": "Apenas arquivos CSV são aceitos."}), 400
    
    try:
        # Lê CSV
        df = pd.read_csv(file)
        
        # Valida colunas obrigatórias
        required_cols = ['ano', 'invest_agua', 'invest_esgoto']
        if not all(col in df.columns for col in required_cols):
            return jsonify({
                "message": f"CSV deve conter as colunas: {', '.join(required_cols)}"
            }), 400
        
        # Processa cada linha
        coll = db["investimentos"]
        inseridos = 0
        atualizados = 0
        erros = []
        
        for idx, row in df.iterrows():
            try:
                ano = int(row['ano'])
                invest_agua = float(row['invest_agua'])
                invest_esgoto = float(row['invest_esgoto'])
                periodo = str(row.get('periodo', '12M'))
                
                if invest_agua < 0 or invest_esgoto < 0:
                    erros.append(f"Linha {idx + 2}: Investimentos negativos não permitidos")
                    continue
                
                # Verifica se já existe
                existing = coll.find_one({"ano": ano, "periodo": periodo})
                
                coll.update_one(
                    {"ano": ano, "periodo": periodo},
                    {
                        "$set": {
                            "ano": ano,
                            "periodo": periodo,
                            "invest_agua": invest_agua,
                            "invest_esgoto": invest_esgoto,
                            "invest_total": invest_agua + invest_esgoto,
                            "atualizado_em": pd.Timestamp.now().isoformat(),
                            "fonte": "csv"
                        }
                    },
                    upsert=True
                )
                
                if existing:
                    atualizados += 1
                else:
                    inseridos += 1
                    
            except (ValueError, KeyError) as e:
                erros.append(f"Linha {idx + 2}: {str(e)}")
                continue
        
        return jsonify({
            "message": "Importação concluída",
            "inseridos": inseridos,
            "atualizados": atualizados,
            "erros": erros if erros else None
        })
        
    except Exception as e:
        return jsonify({"message": f"Erro ao processar CSV: {str(e)}"}), 500

# -------------------- DADOS HISTÓRICOS + PREVISÕES FUTURAS --------------------
@app.get("/api/previsoes_futuras")
def previsoes_futuras():
    """
    Retorna dados históricos + previsões futuras usando modelos de ML.
    Útil para dashboard com gráficos preditivos.
    """
    periodo = request.args.get("periodo", "12M")
    anos_futuros = max(1, min(int(request.args.get("anos_futuros", 6)), 30))
    
    try:
        # Carrega dados históricos
        # NOTA: dados reais inseridos por inserir_dados_saneago.py usam "12M{ano}" (ex: "12M2019").
        # A query por periodo="12M" nunca encontraria esses registros.
        # Correção: buscar TODOS os registros anuais (sem filtro de periodo) e ordenar por ano.
        coll = db["dados_operacionais"]
        docs = list(coll.find({}).sort("ano", 1))
        if not docs:
            # fallback com dados reais Saneago — só usado se o banco estiver vazio
            seed = [
                {"ano": 2019, "periodo": "12M2019", "agua":{"indice_atendimento_percentual":0.9717}, "esgoto":{"indice_atendimento_percentual":0.6268}, "indice_perda_agua":28.5, "populacao":5738000},
                {"ano": 2020, "periodo": "12M2020", "agua":{"indice_atendimento_percentual":0.9745}, "esgoto":{"indice_atendimento_percentual":0.6471}, "indice_perda_agua":27.9, "populacao":5829000},
                {"ano": 2021, "periodo": "12M2021", "agua":{"indice_atendimento_percentual":0.9771}, "esgoto":{"indice_atendimento_percentual":0.6709}, "indice_perda_agua":27.2, "populacao":5921000},
                {"ano": 2022, "periodo": "12M2022", "agua":{"indice_atendimento_percentual":0.9783}, "esgoto":{"indice_atendimento_percentual":0.7073}, "indice_perda_agua":26.4, "populacao":5972000},
                {"ano": 2023, "periodo": "12M2023", "agua":{"indice_atendimento_percentual":0.9804}, "esgoto":{"indice_atendimento_percentual":0.7333}, "indice_perda_agua":25.9, "populacao":6058000},
                {"ano": 2024, "periodo": "12M2024", "agua":{"indice_atendimento_percentual":0.9819}, "esgoto":{"indice_atendimento_percentual":0.7399}, "indice_perda_agua":25.2, "populacao":6145000},
            ]
            coll.insert_many(seed)
            docs = list(coll.find({}).sort("ano", 1))
        
        # Extrai dados históricos (acesso defensivo — campos podem estar ausentes)
        anos_historico = [d["ano"] for d in docs]
        agua_historico = [
            round(float((d.get("agua") or {}).get("indice_atendimento_percentual", 0)) * 100, 2)
            for d in docs
        ]
        esgoto_historico = [
            round(float((d.get("esgoto") or {}).get("indice_atendimento_percentual", 0)) * 100, 2)
            for d in docs
        ]
        perdas_historico = [float(d.get("indice_perda_agua", 0)) for d in docs]
        populacao_historico = [int(d.get("populacao", 0)) for d in docs]
        
        # Calcula último ano histórico
        ultimo_ano = max(anos_historico) if anos_historico else 2024
        
        # Gera anos futuros
        anos_futuros_list = list(range(ultimo_ano + 1, ultimo_ano + 1 + anos_futuros))
        
        # REGRESSÃO LINEAR SIMPLES: Apenas baseada nos anos históricos (2019-2024)
        # Sem considerar investimentos ou outras variáveis complexas
        # Prepara dados para regressão linear simples (apenas ano como variável)
        X_historico = np.array(anos_historico).reshape(-1, 1)
        y_agua = np.array(agua_historico)
        y_esgoto = np.array(esgoto_historico)
        y_perdas = np.array(perdas_historico)
        
        # Treina modelos de regressão linear simples
        modelo_agua = LinearRegression().fit(X_historico, y_agua)
        modelo_esgoto = LinearRegression().fit(X_historico, y_esgoto)
        modelo_perdas = LinearRegression().fit(X_historico, y_perdas)
        
        # Faz previsões para anos futuros
        X_futuro = np.array(anos_futuros_list).reshape(-1, 1)
        agua_previsoes = modelo_agua.predict(X_futuro)
        esgoto_previsoes = modelo_esgoto.predict(X_futuro)
        perdas_previsoes = modelo_perdas.predict(X_futuro)
        
        # Aplica restrições realistas
        agua_previsoes = np.maximum(agua_previsoes, 0)  # Não pode ser negativo
        agua_previsoes = np.minimum(agua_previsoes, 100)  # Máximo 100%
        esgoto_previsoes = np.maximum(esgoto_previsoes, 0)
        esgoto_previsoes = np.minimum(esgoto_previsoes, 100)
        perdas_previsoes = np.maximum(perdas_previsoes, 5)  # Mínimo 5% de perda
        perdas_previsoes = np.minimum(perdas_previsoes, 50)  # Máximo 50% de perda
        
        # Arredonda para 2 casas decimais
        agua_previsoes = np.round(agua_previsoes, 2)
        esgoto_previsoes = np.round(esgoto_previsoes, 2)
        perdas_previsoes = np.round(perdas_previsoes, 2)
        
        # Projeta população usando regressão linear simples também
        if populacao_historico and any(p > 0 for p in populacao_historico):
            y_populacao = np.array(populacao_historico)
            modelo_populacao = LinearRegression().fit(X_historico, y_populacao)
            populacao_previsoes = modelo_populacao.predict(X_futuro)
            populacao_previsoes = np.maximum(populacao_previsoes, 0)  # Não pode ser negativo
            populacao_previsoes = np.round(populacao_previsoes, 0).astype(int).tolist()
        else:
            populacao_previsoes = [0] * len(anos_futuros_list)
        
        # Combina histórico + previsões
        return jsonify({
            "historico": {
                "anos": anos_historico,
                "agua_cobertura": agua_historico,
                "esgoto_cobertura": esgoto_historico,
                "perdas": perdas_historico,
                "populacao": populacao_historico
            },
            "previsoes": {
                "anos": anos_futuros_list,
                "agua_cobertura": agua_previsoes.tolist(),
                "esgoto_cobertura": esgoto_previsoes.tolist(),
                "perdas": perdas_previsoes.tolist(),
                "populacao": populacao_previsoes
            },
            "modelo_info": {
                "modelos_utilizados": {
                    "agua_pct": "linear_simples",
                    "esgoto_pct": "linear_simples",
                    "perda_pct": "linear_simples"
                },
                "ano_limite_historico": ultimo_ano,
                "metodo": "Regressão Linear Simples (apenas baseada em anos históricos)"
            }
        })
        
    except Exception as e:
        return jsonify({
            "message": f"Erro ao gerar previsões: {str(e)}",
            "historico": {
                "anos": [],
                "agua_cobertura": [],
                "esgoto_cobertura": [],
                "perdas": [],
                "populacao": []
            },
            "previsoes": {
                "anos": [],
                "agua_cobertura": [],
                "esgoto_cobertura": [],
                "perdas": [],
                "populacao": []
            }
        }), 500

# -------------------- INSERIR / LIMPAR / RESTAURAR / DELETAR --------------------
_CAMPOS_DADOS_OPERACIONAIS = frozenset(
    ["ano", "periodo", "agua", "esgoto", "indice_perda_agua", "populacao"]
)

@app.post("/api/inserir_dados")
@jwt_required()
def inserir_dados():
    data = request.get_json() or {}
    coll = db["dados_operacionais"]
    ano = data.get("ano")
    periodo = data.get("periodo", "12M")
    if not ano:
        return jsonify({"message": "Campo 'ano' é obrigatório."}), 400
    payload = {k: v for k, v in data.items() if k in _CAMPOS_DADOS_OPERACIONAIS}
    coll.update_one({"ano": ano, "periodo": periodo}, {"$set": payload}, upsert=True)
    _invalidar_cache_ml()
    return jsonify({"message": "Dados inseridos/atualizados com sucesso."})

@app.post("/api/limpar_dados_inseridos")
@jwt_required()
def limpar_dados_inseridos():
    coll = db["dados_operacionais"]
    res = coll.delete_many({"ano": {"$gte": 2025}})
    _invalidar_cache_ml()
    return jsonify({"message": f"{res.deleted_count} registro(s) removido(s)."})

@app.post("/api/restaurar_dados_originais")
@jwt_required()
def restaurar_dados_originais():
    payload = request.get_json() or {}
    periodo = payload.get("periodo", "12M")
    coll = db["dados_operacionais"]
    coll.delete_many({"periodo": periodo})
    _invalidar_cache_ml()
    return jsonify({"message": "Dados originais restaurados para o período informado."})

@app.post("/api/deletar_dados")
@jwt_required()
def deletar_dados():
    data = request.get_json() or {}
    ano = data.get("ano")
    periodo = data.get("periodo")
    if not ano or not periodo:
        return jsonify({"message": "Informe 'ano' e 'periodo'."}), 400
    res = db["dados_operacionais"].delete_one({"ano": ano, "periodo": periodo})
    return jsonify({"message": f"{res.deleted_count} registro(s) removido(s)."})

# -------------------- SIMULAÇÃO DE INVESTIMENTOS (MÚLTIPLOS MODELOS ML) --------------------
@app.post("/api/simulacao_investimento")
def simulacao_investimento():
    """
    Simula investimentos usando múltiplos modelos de ML (Linear, RF, XGBoost).
    Usa paralelização para treinamento rápido.
    """
    data = request.get_json() or {}
    anos = data.get("anos_futuros", [])
    invest_agua = data.get("invest_agua", [None]*len(anos))
    invest_esgoto = data.get("invest_esgoto", [None]*len(anos))
    populacao_proj = data.get("populacao_proj", None)
    usar_paralelo = data.get("usar_paralelo", True)
    modelos = data.get("modelos", None)  # ['linear', 'rf', 'xgb'] ou None para todos

    if not anos:
        return jsonify({"message": "Anos futuros não informados."}), 400

    try:
        simulador, df_historico = _obter_simulador_treinado(modelos=modelos)
        resultados_treinamento = simulador.metricas_modelos and {
            k: {
                "modelos_treinados": list(simulador.modelos.get(k, {}).keys()),
                "modelo_selecionado": simulador.modelo_selecionado.get(k),
                "metricas": v,
                "melhor_r2": max(m["r2_score"] for m in v.values()) if v else 0,
            }
            for k, v in simulador.metricas_modelos.items()
        } or {}
        resultados_treinamento["tempo_treinamento"] = 0
        resultados_treinamento["paralelizado"] = simulador.usar_paralelo
        
        # Preenche investimentos None com 0
        invest_agua = [float(x) if x is not None else 0 for x in invest_agua]
        invest_esgoto = [float(x) if x is not None else 0 for x in invest_esgoto]
        
        # Simula cenário
        resultado = simulador.simular_cenario(
            anos_futuros=anos,
            invest_agua=invest_agua,
            invest_esgoto=invest_esgoto,
            populacao_proj=populacao_proj
        )
        
        # Adiciona informações detalhadas dos modelos
        comparacao = simulador.comparar_modelos()
        impacto = simulador.calcular_impacto_investimentos(df_historico)
        
        resultado['modelos_info'] = {
            'resultados_treinamento': resultados_treinamento,
            'comparacao_modelos': comparacao,
            'impacto_investimentos': impacto,
            'paralelizado': usar_paralelo,
            'tempo_treinamento': resultados_treinamento.get('tempo_treinamento', 0)
        }
        aviso = _aviso_dados_insuficientes()
        if aviso:
            resultado['aviso_qualidade'] = aviso

        return jsonify(resultado)
        
    except Exception as e:
        return jsonify({"message": f"Erro na simulação: {str(e)}"}), 500

# -------------------- ENDPOINT PARA ANÁLISE DE IMPACTO --------------------
@app.get("/api/analise_impacto")
def analise_impacto():
    """Retorna análise de impacto dos investimentos nos indicadores."""
    try:
        simulador, df_historico = _obter_simulador_treinado()
        impacto = simulador.calcular_impacto_investimentos(df_historico)
        comparacao = simulador.comparar_modelos()

        return jsonify({
            "impacto_investimentos": impacto,
            "comparacao_modelos": comparacao,
            "interpretacao": {
                "agua_pct": "Impacto na cobertura de água (%)",
                "esgoto_pct": "Impacto na cobertura de esgoto (%)",
                "perda_pct": "Impacto nas perdas de água (%)"
            },
            "aviso_qualidade": _aviso_dados_insuficientes(),
        })

    except Exception as e:
        return jsonify({"message": f"Erro na análise: {str(e)}"}), 500

# -------------------- ENDPOINT PARA COMPARAÇÃO DE MODELOS --------------------
@app.get("/api/comparar_modelos")
def comparar_modelos():
    """Compara performance de todos os modelos treinados."""
    try:
        simulador, _ = _obter_simulador_treinado()
        comparacao = simulador.comparar_modelos()

        return jsonify({
            "comparacao": comparacao,
            "modelos_disponiveis": list(
                {m for mods in simulador.modelos.values() for m in mods}
            ),
            "aviso_qualidade": _aviso_dados_insuficientes(),
        })

    except Exception as e:
        return jsonify({"message": f"Erro na comparação: {str(e)}"}), 500

# -------------------- ENDPOINT PARA ANÁLISE DE SENSIBILIDADE --------------------
@app.post("/api/analise_sensibilidade")
@jwt_required()
def analise_sensibilidade():
    """
    Realiza análise de sensibilidade dos modelos.
    
    Parâmetros (JSON):
    - ano_base: Ano base para análise
    - invest_agua_base: Investimento base em água (R$)
    - invest_esgoto_base: Investimento base em esgoto (R$)
    - populacao_base: População base (opcional)
    - tipo_analise: 'investimentos', 'populacao', 'completa' (padrão: 'completa')
    - variacoes_invest: Lista de variações percentuais para investimentos
    - variacoes_pop: Lista de variações percentuais para população
    """
    data = request.get_json() or {}
    
    ano_base = data.get("ano_base", 2025)
    invest_agua_base = data.get("invest_agua_base", 1000000)
    invest_esgoto_base = data.get("invest_esgoto_base", 1000000)
    populacao_base = data.get("populacao_base", None)
    tipo_analise = data.get("tipo_analise", "completa")
    variacoes_invest = data.get("variacoes_invest", None)
    variacoes_pop = data.get("variacoes_pop", None)
    
    try:
        # Inicializa simulador e treina modelos
        simulador = SimuladorSaneamentoV2(db, usar_paralelo=True)
        df_historico = simulador.carregar_dados_historicos()
        simulador.treinar_modelos(df_historico)
        
        # Inicializa analisador
        analisador = AnalisadorSensibilidade(simulador)
        
        if tipo_analise == "investimentos":
            resultado = analisador.analisar_variacao_investimentos(
                ano_base=ano_base,
                invest_agua_base=invest_agua_base,
                invest_esgoto_base=invest_esgoto_base,
                variacoes=variacoes_invest,
                populacao=populacao_base
            )
        elif tipo_analise == "populacao":
            if populacao_base is None:
                populacao_base = simulador._projetar_populacao([ano_base])[0]
            resultado = analisador.analisar_variacao_populacao(
                ano_base=ano_base,
                invest_agua=invest_agua_base,
                invest_esgoto=invest_esgoto_base,
                populacao_base=populacao_base,
                variacoes=variacoes_pop
            )
        else:  # completa
            resultado = analisador.analisar_sensibilidade_completa(
                ano_base=ano_base,
                invest_agua_base=invest_agua_base,
                invest_esgoto_base=invest_esgoto_base,
                populacao_base=populacao_base,
                variacoes_invest=variacoes_invest,
                variacoes_pop=variacoes_pop
            )
        
        return jsonify({
            "tipo_analise": tipo_analise,
            "resultado": resultado
        })
        
    except Exception as e:
        return jsonify({"message": f"Erro na análise de sensibilidade: {str(e)}"}), 500

# -------------------- IMPORTAR TELEMETRIA --------------------
@app.post("/api/importar_telemetria")
def importar_telemetria():
    """
    Importa dados de telemetria.
    Aceita autenticação via JWT ou API Key (header X-API-Key).
    """
    api_key_info = validar_jwt_ou_api_key()

    payload = request.get_json() or {}
    try:
        res = processar_dados_telemetria(payload, db)
        
        # Adiciona informação de autenticação usada
        if api_key_info:
            res['autenticado_via'] = 'api_key'
            res['device_id'] = api_key_info['device_id']
        else:
            res['autenticado_via'] = 'jwt_ou_publico'
        
        return jsonify(res)
    except Exception as e:
        return jsonify({"message": f"Erro ao importar telemetria: {e}"}), 400

# -------------------- GERENCIAMENTO DE API KEYS --------------------
@app.post("/api/api_keys/gerar")
@jwt_required()
def gerar_api_key():
    """
    Gera uma nova API Key para um dispositivo.
    
    Parâmetros (JSON):
    - device_id: ID do dispositivo (ex: "DMC-TRD-001")
    - descricao: Descrição opcional
    - expira_em_dias: Dias até expiração (opcional)
    """
    data = request.get_json() or {}
    device_id = data.get("device_id")
    descricao = data.get("descricao", "")
    expira_em_dias = data.get("expira_em_dias", None)
    
    if not device_id:
        return jsonify({"message": "device_id é obrigatório"}), 400
    
    try:
        gerenciador = GerenciadorAPIKeys(db['api_keys'])
        resultado = gerenciador.gerar_api_key(
            device_id=device_id,
            descricao=descricao,
            expira_em_dias=expira_em_dias
        )
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"message": f"Erro ao gerar API Key: {str(e)}"}), 500

@app.get("/api/api_keys")
@jwt_required()
def listar_api_keys():
    """Lista todas as API Keys (sem exibir as chaves)."""
    try:
        apenas_ativas = request.args.get("apenas_ativas", "true").lower() == "true"
        gerenciador = GerenciadorAPIKeys(db['api_keys'])
        keys = gerenciador.listar_api_keys(apenas_ativas=apenas_ativas)
        return jsonify({"api_keys": keys})
    except Exception as e:
        return jsonify({"message": f"Erro ao listar API Keys: {str(e)}"}), 500

@app.delete("/api/api_keys/<device_id>")
@jwt_required()
def revogar_api_key(device_id: str):
    """Revoga uma API Key."""
    try:
        gerenciador = GerenciadorAPIKeys(db['api_keys'])
        sucesso = gerenciador.revogar_api_key(device_id)
        if sucesso:
            return jsonify({"message": f"API Key revogada para {device_id}"})
        else:
            return jsonify({"message": "API Key não encontrada"}), 404
    except Exception as e:
        return jsonify({"message": f"Erro ao revogar API Key: {str(e)}"}), 500

@app.post("/api/api_keys/<device_id>/rotacionar")
@jwt_required()
def rotacionar_api_key(device_id: str):
    """Gera uma nova API Key para um dispositivo (rotação)."""
    data = request.get_json() or {}
    expira_em_dias = data.get("expira_em_dias", None)
    
    try:
        gerenciador = GerenciadorAPIKeys(db['api_keys'])
        resultado = gerenciador.rotacionar_api_key(device_id, expira_em_dias)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"message": f"Erro ao rotacionar API Key: {str(e)}"}), 500

# -------------------- PROCESSAMENTO PARALELO DE DMCS --------------------
@app.post("/api/processar_dmcs_paralelo")
@jwt_required()
def processar_dmcs_paralelo():
    """
    Processa dados de múltiplos DMCs em paralelo.
    
    Parâmetros (JSON):
    - dmcs_ids: Lista de IDs dos DMCs
    - periodo_dias: Período em dias para análise (padrão: 7)
    - max_workers: Número máximo de threads (opcional)
    """
    data = request.get_json() or {}
    dmcs_ids = data.get("dmcs_ids", [])
    periodo_dias = data.get("periodo_dias", 7)
    max_workers = data.get("max_workers", None)
    
    if not dmcs_ids:
        return jsonify({"message": "dmcs_ids é obrigatório"}), 400
    
    try:
        processador = ProcessadorParaleloDMCs(max_workers=max_workers)
        resultado = processador.processar_telemetria_paralelo(
            dmcs_ids=dmcs_ids,
            mongo_db=db,
            periodo_dias=periodo_dias
        )
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"message": f"Erro no processamento paralelo: {str(e)}"}), 500

# -------------------- RELATÓRIO COMPARATIVO DE MODELOS --------------------
@app.get("/api/relatorios/comparativo")
@jwt_required()
def gerar_relatorio_comparativo():
    """
    Gera relatório comparativo completo dos modelos.
    
    Parâmetros (query):
    - formato: 'json' ou 'csv' (padrão: 'json')
    """
    formato = request.args.get("formato", "json").lower()
    
    try:
        # Treina modelos
        simulador = SimuladorSaneamentoV2(db, usar_paralelo=True)
        df_historico = simulador.carregar_dados_historicos()
        simulador.treinar_modelos(df_historico)
        
        # Gera relatório
        gerador = GeradorRelatorioComparativo(simulador)
        
        if formato == 'csv':
            caminho = gerador.exportar_csv()
            return jsonify({
                "message": "Relatório comparativo gerado",
                "arquivo": caminho,
                "formato": "csv"
            })
        else:
            relatorio = gerador.gerar_relatorio_completo()
            return jsonify(relatorio)
        
    except Exception as e:
        return jsonify({"message": f"Erro ao gerar relatório: {str(e)}"}), 500

# -------------------- GERAR TELEMETRIA SIMULADA --------------------
@app.post("/api/gerar_telemetria_simulada")
@jwt_required()
def gerar_telemetria_simulada():
    """
    Gera dados simulados de telemetria e opcionalmente os insere no banco.
    
    Parâmetros (JSON):
    - quantidade: número de registros (padrão: 100)
    - periodo_dias: período em dias (padrão: 7)
    - dmcs_ids: lista de IDs de DMCs (opcional)
    - incluir_anomalias: incluir anomalias (padrão: true)
    - intervalo_minutos: intervalo entre leituras (padrão: 60)
    - tempo_real: gerar dados recentes (padrão: false)
    - inserir_banco: inserir automaticamente no banco (padrão: true)
    """
    data = request.get_json() or {}

    quantidade = max(1, min(int(data.get("quantidade", 100)), 10_000))
    periodo_dias = max(1, min(int(data.get("periodo_dias", 7)), 365))
    dmcs_ids = data.get("dmcs_ids", None)
    incluir_anomalias = bool(data.get("incluir_anomalias", True))
    intervalo_minutos = max(1, min(int(data.get("intervalo_minutos", 60)), 1440))
    tempo_real = bool(data.get("tempo_real", False))
    preview = bool(data.get("preview", False))
    inserir_banco = False if preview else bool(data.get("inserir_banco", True))
    # PI 04 — O5: reprodutibilidade
    seed = data.get("seed", None)
    if seed is not None:
        seed = int(seed)
    inject_anomaly_rate = data.get("inject_anomaly_rate", None)
    if inject_anomaly_rate is not None:
        inject_anomaly_rate = float(inject_anomaly_rate)

    try:
        resultado = gerar_dados_simulados(
            quantidade=quantidade,
            periodo_dias=periodo_dias,
            dmcs_ids=dmcs_ids,
            incluir_anomalias=incluir_anomalias,
            intervalo_minutos=intervalo_minutos,
            tempo_real=tempo_real,
            seed=seed,
            inject_anomaly_rate=inject_anomaly_rate,
        )
        
        registros = resultado["registros"]
        estatisticas = resultado["estatisticas"]
        
        # Insere no banco se solicitado
        inseridos = 0
        erros = 0
        if inserir_banco and registros:
            payload_import = {"registros": registros}
            try:
                res_import = processar_dados_telemetria(payload_import, db)
                inseridos = res_import.get("inseridos", 0)
                erros = res_import.get("erros", 0)
            except Exception as e:
                erros = len(registros)
        
        return jsonify({
            "message": "Dados simulados gerados com sucesso",
            "estatisticas": estatisticas,
            "registros_gerados": len(registros),
            "inseridos_banco": inseridos if inserir_banco else 0,
            "erros_insercao": erros if inserir_banco else 0,
            "metadata": resultado.get("metadata"),
            "registros": registros if (not inserir_banco or preview) else [],
        })
        
    except Exception as e:
        return jsonify({"message": f"Erro ao gerar dados simulados: {str(e)}"}), 500

# -------------------- PREVISÃO DE PRESSÃO (LSTM / MÉDIA MÓVEL) --------------------
@app.get("/api/previsao_pressao/<dmc_id>")
def previsao_pressao(dmc_id: str):
    """
    Prevê próximas leituras de pressão de um DMC.

    Usa LSTM quando TensorFlow está disponível e há dados suficientes;
    caso contrário usa média móvel como fallback.

    Query params:
    - passos: quantas leituras futuras prever (1–24, padrão 5)
    - janela: tamanho da janela de contexto (5–50, padrão 10)
    """
    n_passos = max(1, min(int(request.args.get("passos", 5)), 24))
    window = max(5, min(int(request.args.get("janela", 10)), 50))

    coll = db["telemetria_pressao"]
    docs = list(
        coll.find({"dmc_id": dmc_id}, {"pressure_bar": 1, "timestamp": 1, "_id": 0})
        .sort("timestamp", -1)
        .limit(200)
    )

    if not docs:
        return jsonify({"message": f"DMC '{dmc_id}' sem dados de telemetria."}), 404

    pressoes = [float(d.get("pressure_bar", 0)) for d in reversed(docs)]

    metodo = "media_movel"
    previsoes = []

    try:
        import sys as _sys
        _analytics = os.path.join(os.path.dirname(__file__), "..", "analytics")
        if _analytics not in _sys.path:
            _sys.path.insert(0, _analytics)

        from modelos_lstm import treinar_lstm, prever_lstm  # noqa: PLC0415

        if len(pressoes) >= window + 3:
            modelo = treinar_lstm(pressoes, window=window, epochs=40)
            janela = list(pressoes[-window:])
            for _ in range(n_passos):
                pred = prever_lstm(modelo, janela)
                pred = round(max(0.0, min(pred, 20.0)), 4)
                previsoes.append(pred)
                janela = janela[1:] + [pred]
            metodo = "lstm"
        else:
            raise ValueError("Dados insuficientes para LSTM")
    except Exception:
        media = sum(pressoes[-window:]) / min(window, len(pressoes))
        previsoes = [round(media, 4)] * n_passos

    return jsonify({
        "dmc_id": dmc_id,
        "total_leituras": len(pressoes),
        "pressoes_recentes": pressoes[-window:],
        "previsoes": previsoes,
        "n_passos": n_passos,
        "janela": window,
        "metodo": metodo,
        "aviso": (
            None if metodo == "lstm"
            else "TensorFlow indisponível ou dados insuficientes — usando média móvel."
        ),
    })


# -------------------- RELATÓRIO MENSAL --------------------
@app.post("/api/relatorios/mensal")
@jwt_required()
def relatorio_mensal():
    try:
        path = gerar_relatorio_mensal(db, os.path.join(os.getcwd(), "relatorios"))
        return jsonify({"message": "Relatório gerado", "arquivo": path})
    except Exception as e:
        return jsonify({"message": f"Erro ao gerar relatório: {e}"}), 500

# -------------------- FAVICON E RECURSOS ESTÁTICOS --------------------
@app.route('/favicon.ico')
def favicon():
    """Retorna resposta vazia para favicon (evita erro 404)."""
    return '', 204

@app.route('/dashboard')
def dashboard():
    """Serve o frontend HTML (elimina CORS — mesma origem da API)."""
    frontend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'frontend')
    return send_from_directory(frontend_dir, 'index.html')

@app.route('/')
def index():
    """Página inicial da API."""
    return jsonify({
        "message": "Smart Saneamento API v1.2",
        "status": "running",
        "endpoints": {
            "health": "/api/health",
            "dados_historicos": "/api/dados_historicos",
            "simulacao": "/api/simulacao_investimento",
            "telemetria": "/api/importar_telemetria",
            "docs": "Ver docs/README_v1.2.md para documentação completa"
        }
    })

# ---------------------------------------------------------------------------
# PI 04 — O1: Validação temporal + explicabilidade
# ---------------------------------------------------------------------------

@app.route('/api/modelos/treinar_temporal', methods=['POST'])
@jwt_required(optional=True)
def treinar_modelo_temporal():
    """
    Treina modelos com TimeSeriesSplit e permutation_importance.

    Body JSON (todos opcionais):
        model_name: 'linear' | 'rf' | 'xgb'  (default: 'rf')
        n_splits: int  (default: 3)
        random_state: int  (default: 42)
    """
    data = request.get_json(silent=True) or {}
    model_name = data.get("model_name", "rf")
    n_splits = int(data.get("n_splits", 5))
    random_state = int(data.get("random_state", 42))
    usar_dados_reais = data.get("usar_dados_reais", True)

    try:
        t0 = time.time()
        if usar_dados_reais:
            resultado = treinar_com_dados_reais(
                mongo_db=db,
                model_name=model_name,
                n_splits=n_splits,
                random_state=random_state,
            )
        else:
            simulador = SimuladorSaneamentoV2(db, usar_paralelo=True)
            df = simulador.carregar_dados_historicos()
            resultado = treinar_com_validacao_temporal(
                df=df,
                model_name=model_name,
                n_splits=n_splits,
                random_state=random_state,
                mongo_db=db,
            )
        resultado["tempo_execucao_s"] = round(time.time() - t0, 3)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify(resultado)


@app.route('/api/modelos/diagnostico', methods=['GET'])
@jwt_required(optional=True)
def diagnostico_modelos():
    """
    Retorna últimos registros do model_registry.

    Query params:
        model_name: filtro opcional
        limit: int (default 10)
    """
    model_name = request.args.get("model_name")
    limit = int(request.args.get("limit", 10))

    try:
        registros = listar_model_registry(db, model_name=model_name, limit=limit)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify({"total": len(registros), "registros": registros})


# ---------------------------------------------------------------------------
# PI 04 — O3: Isolation Forest
# ---------------------------------------------------------------------------

@app.route('/api/anomalias/detectar', methods=['POST'])
@jwt_required(optional=True)
def detectar_anomalias_endpoint():
    """
    Executa Isolation Forest nos dados de telemetria.

    Body JSON:
        registros: list  — registros de telemetria (obrigatório)
        contamination: float  — fração esperada de anomalias (default 0.1)
        random_state: int  (default 42)
        modo: 'A' | 'B'  — 'A' exige ground_truth_anomaly nos registros (default 'B')
        dmc_id: str  — filtro de DMC para metadata (opcional)
    """
    data = request.get_json(silent=True) or {}
    registros = data.get("registros")

    # Alternativa: buscar os últimos N registros do banco
    if not registros and data.get("usar_telemetria_db"):
        n = int(data.get("n_registros", 200))
        registros = list(db["telemetria_pressao"].find({}, {"_id": 0}).sort("timestamp", -1).limit(n))
        if not registros:
            return jsonify({"error": "Nenhum registro de telemetria no banco. Gere dados primeiro."}), 400

    if not registros or not isinstance(registros, list):
        return jsonify({"error": "'registros' é obrigatório e deve ser uma lista"}), 400

    contamination = float(data.get("contamination", 0.1))
    contamination = max(0.01, min(0.5, contamination))
    random_state = int(data.get("random_state", 42))
    modo = str(data.get("modo", "B")).upper()
    dmc_id = data.get("dmc_id")

    webhooks = list(db["webhooks"].find({})) if db is not None else []

    try:
        resultado = detectar_anomalias(
            registros=registros,
            contamination=contamination,
            random_state=random_state,
            modo=modo,
            mongo_db=db,
            webhooks=webhooks,
            dmc_id=dmc_id,
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify(resultado)


@app.route('/api/anomalias/eventos', methods=['GET'])
@jwt_required(optional=True)
def listar_anomalias_endpoint():
    """
    Retorna últimos registros de anomalias_eventos.

    Query params:
        dmc_id: filtro opcional
        limit: int (default 20)
    """
    dmc_id = request.args.get("dmc_id")
    limit = int(request.args.get("limit", 20))

    try:
        registros = listar_anomalias_eventos(db, dmc_id=dmc_id, limit=limit)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify({"total": len(registros), "registros": registros})


# ---------------------------------------------------------------------------
# PI 04 — O2: Clusterização K-Means + PCA
# ---------------------------------------------------------------------------

@app.route('/api/clusterizacao/treinar', methods=['POST'])
@jwt_required(optional=True)
def treinar_clusterizacao():
    """
    Treina K-Means nas unidades operacionais e persiste em clusters_resultados.

    Body JSON (todos opcionais):
        unidades: list  — lista de unidades (campos: volume_produzido, volume_faturado,
                          indice_perdas, investimento_agua, investimento_esgoto, pressao_media).
                          Se omitido, gera unidades sintéticas.
        k: int  — número de clusters (default 4)
        pca_components: int  — componentes PCA (default 2)
        random_state: int  (default 42)
        n_unidades_sinteticas: int  — qtd de unidades sintéticas se 'unidades' omitido (default 40)
        seed_sintetico: int  — seed do gerador sintético (default 42)
    """
    data = request.get_json(silent=True) or {}
    k = int(data.get("k", 4))
    pca_components = int(data.get("pca_components", 2))
    random_state = int(data.get("random_state", 42))

    unidades = data.get("unidades")
    if not unidades:
        n_sin = int(data.get("n_unidades_sinteticas", 40))
        seed_sin = data.get("seed_sintetico", 42)
        unidades = gerar_unidades_sinteticas(n_unidades=n_sin, seed=seed_sin)

    try:
        resultado = treinar_kmeans(
            unidades=unidades,
            k=k,
            pca_components=pca_components,
            random_state=random_state,
            mongo_db=db,
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    if "error" in resultado:
        return jsonify(resultado), 400

    return jsonify(resultado)


@app.route('/api/clusterizacao/resultados', methods=['GET'])
@jwt_required(optional=True)
def resultados_clusterizacao():
    """
    Retorna últimos registros de clusters_resultados.

    Query params:
        limit: int (default 10)
    """
    limit = int(request.args.get("limit", 10))
    try:
        registros = listar_clusters_resultados(db, limit=limit)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify({"total": len(registros), "registros": registros})


# ---------------------------------------------------------------------------
# PI 04 — O4: OCR Hidrômetro
# ---------------------------------------------------------------------------

@app.route('/api/visao/ler_hidrometro', methods=['POST'])
@jwt_required(optional=True)
def ler_hidrometro_endpoint():
    """
    Lê o valor de um hidrômetro via OCR.

    Aceita multipart/form-data (campo 'imagem') ou JSON:
        imagem_base64: str  — imagem em base64
        sensor_id: str  (opcional)
        unidade_id: str  (opcional)
        ground_truth: float  — leitura real para avaliação (opcional)

    Retorna valor_lido, confianca_ocr, leitura_valida e avaliação se ground_truth fornecido.
    """
    sensor_id = None
    unidade_id = None
    ground_truth = None
    fonte = None

    if request.content_type and "multipart" in request.content_type:
        if "imagem" not in request.files:
            return jsonify({"error": "Campo 'imagem' ausente no form-data"}), 400
        fonte = request.files["imagem"].read()
        sensor_id = request.form.get("sensor_id")
        unidade_id = request.form.get("unidade_id")
        gt_raw = request.form.get("ground_truth")
        if gt_raw is not None:
            try:
                ground_truth = float(gt_raw)
            except ValueError:
                pass
    else:
        data = request.get_json(silent=True) or {}
        if "imagem_base64" not in data:
            return jsonify({"error": "'imagem_base64' é obrigatório no body JSON"}), 400
        fonte = data["imagem_base64"]
        sensor_id = data.get("sensor_id")
        unidade_id = data.get("unidade_id")
        gt_raw = data.get("ground_truth")
        if gt_raw is not None:
            try:
                ground_truth = float(gt_raw)
            except (ValueError, TypeError):
                pass

    try:
        resultado = ler_hidrometro(
            fonte=fonte,
            sensor_id=sensor_id,
            unidade_id=unidade_id,
            ground_truth=ground_truth,
            mongo_db=db,
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify(resultado)


@app.route('/api/visao/leituras', methods=['GET'])
@jwt_required(optional=True)
def listar_leituras_visao():
    """
    Retorna histórico de leituras OCR persistidas.

    Query params:
        sensor_id: filtro opcional
        limit: int (default 20)
    """
    sensor_id = request.args.get("sensor_id")
    limit = int(request.args.get("limit", 20))
    try:
        registros = listar_visao_leituras(db, sensor_id=sensor_id, limit=limit)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    return jsonify({"total": len(registros), "registros": registros})


@app.route('/api/visao/status', methods=['GET'])
def visao_status():
    """Retorna se o módulo de visão está disponível."""
    return jsonify({
        "tesseract_disponivel": TESSERACT_AVAILABLE,
        "pipeline_version": "1.0.0",
    })


if __name__ == "__main__":
    host = os.getenv("FLASK_HOST", "127.0.0.1" if IS_DEVELOPMENT else "0.0.0.0")
    port = int(os.getenv("FLASK_PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "true" if IS_DEVELOPMENT else "false").lower() == "true"
    app.run(host=host, port=port, debug=debug, use_reloader=False)
