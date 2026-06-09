"""
Script de migração: MongoDB local → MongoDB Atlas.

Usos:
  1. A partir de arquivo exportado pela máquina antiga:
        python scripts/migrar_atlas.py --arquivo exports/dados_operacionais.json

  2. Usando dados de seed embutidos (quando o arquivo não está disponível):
        python scripts/migrar_atlas.py --seed

  3. Migrar TODAS as coleções de um dump local:
        python scripts/migrar_atlas.py --origem mongodb://localhost:27017 --db saneamento

Pré-requisito: MONGO_URI_ATLAS no .env (ou variável de ambiente).
"""

import argparse
import json
import os
import sys

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import BulkWriteError

load_dotenv()

# ---------------------------------------------------------------------------
# Dados 2019-2024 embutidos como fallback (idênticos ao seed da API)
# ---------------------------------------------------------------------------
DADOS_OPERACIONAIS_SEED = [
    {"ano": 2019, "periodo": "12M", "agua": {"indice_atendimento_percentual": 0.970}, "esgoto": {"indice_atendimento_percentual": 0.820}, "indice_perda_agua": 28.5, "populacao": 6000000},
    {"ano": 2020, "periodo": "12M", "agua": {"indice_atendimento_percentual": 0.975}, "esgoto": {"indice_atendimento_percentual": 0.835}, "indice_perda_agua": 27.9, "populacao": 6050000},
    {"ano": 2021, "periodo": "12M", "agua": {"indice_atendimento_percentual": 0.980}, "esgoto": {"indice_atendimento_percentual": 0.850}, "indice_perda_agua": 27.2, "populacao": 6100000},
    {"ano": 2022, "periodo": "12M", "agua": {"indice_atendimento_percentual": 0.985}, "esgoto": {"indice_atendimento_percentual": 0.865}, "indice_perda_agua": 26.4, "populacao": 6150000},
    {"ano": 2023, "periodo": "12M", "agua": {"indice_atendimento_percentual": 0.988}, "esgoto": {"indice_atendimento_percentual": 0.878}, "indice_perda_agua": 25.8, "populacao": 6200000},
    {"ano": 2024, "periodo": "12M", "agua": {"indice_atendimento_percentual": 0.991}, "esgoto": {"indice_atendimento_percentual": 0.890}, "indice_perda_agua": 25.1, "populacao": 6255000},
]


def conectar(uri: str, db_name: str):
    client = MongoClient(uri, serverSelectionTimeoutMS=8000)
    client.server_info()  # dispara erro cedo se URI inválida
    return client[db_name]


def inserir_com_upsert(colecao, docs: list, chave: str = "ano") -> dict:
    """Insere documentos fazendo upsert pela chave especificada."""
    inseridos = atualizados = erros = 0
    for doc in docs:
        doc.pop("_id", None)
        try:
            res = colecao.update_one(
                {chave: doc[chave]},
                {"$setOnInsert": doc},
                upsert=True,
            )
            if res.upserted_id:
                inseridos += 1
            else:
                atualizados += 1
        except Exception as e:
            erros += 1
            print(f"  ⚠ Erro ao inserir {doc.get(chave)}: {e}")
    return {"inseridos": inseridos, "ja_existiam": atualizados, "erros": erros}


def migrar_seed(db_atlas):
    print("\n📦 Migrando dados de seed (2019–2024)...")
    res = inserir_com_upsert(db_atlas["dados_operacionais"], DADOS_OPERACIONAIS_SEED, chave="ano")
    print(f"  ✅ dados_operacionais: {res}")


def migrar_arquivo(db_atlas, caminho: str):
    print(f"\n📂 Migrando de arquivo: {caminho}")
    if not os.path.exists(caminho):
        print(f"  ❌ Arquivo não encontrado: {caminho}")
        sys.exit(1)

    with open(caminho, "r", encoding="utf-8") as f:
        conteudo = f.read().strip()

    # Suporta JSON array ou JSONL (uma linha por documento)
    if conteudo.startswith("["):
        docs = json.loads(conteudo)
    else:
        docs = [json.loads(linha) for linha in conteudo.splitlines() if linha.strip()]

    nome_colecao = os.path.splitext(os.path.basename(caminho))[0]
    colecao = db_atlas[nome_colecao]

    # Tenta detectar a chave de upsert
    chave = "ano" if "dados_operacionais" in nome_colecao else "_id"
    if chave == "_id":
        # Sem upsert — insert_many ignorando duplicados
        try:
            colecao.insert_many(docs, ordered=False)
            print(f"  ✅ {nome_colecao}: {len(docs)} documentos inseridos")
        except BulkWriteError as bwe:
            n_ok = bwe.details.get("nInserted", 0)
            print(f"  ⚠ {nome_colecao}: {n_ok} inseridos, {len(docs) - n_ok} duplicados ignorados")
    else:
        res = inserir_com_upsert(colecao, docs, chave=chave)
        print(f"  ✅ {nome_colecao}: {res}")


def migrar_local(db_origem, db_atlas):
    print("\n🔄 Migrando todas as coleções do MongoDB local...")
    colecoes = db_origem.list_collection_names()
    for nome in colecoes:
        docs = list(db_origem[nome].find())
        if not docs:
            continue
        try:
            db_atlas[nome].insert_many(docs, ordered=False)
            print(f"  ✅ {nome}: {len(docs)} documentos")
        except BulkWriteError as bwe:
            n_ok = bwe.details.get("nInserted", 0)
            print(f"  ⚠ {nome}: {n_ok} inseridos, duplicados ignorados")


def main():
    parser = argparse.ArgumentParser(description="Migrar dados para MongoDB Atlas")
    parser.add_argument("--atlas-uri", default=os.getenv("MONGO_URI_ATLAS"), help="URI do Atlas (ou MONGO_URI_ATLAS no .env)")
    parser.add_argument("--db", default=os.getenv("MONGO_DB", "saneamento"), help="Nome do banco (default: saneamento)")
    parser.add_argument("--seed", action="store_true", help="Inserir dados de seed 2019-2024")
    parser.add_argument("--arquivo", help="Caminho para JSON/JSONL exportado da outra máquina")
    parser.add_argument("--origem", help="URI do MongoDB local para migração completa")
    args = parser.parse_args()

    if not args.atlas_uri:
        print("❌ Forneça --atlas-uri ou defina MONGO_URI_ATLAS no .env")
        sys.exit(1)

    print(f"🔌 Conectando ao Atlas...")
    try:
        db_atlas = conectar(args.atlas_uri, args.db)
        print(f"  ✅ Conectado — banco: {args.db}")
    except Exception as e:
        print(f"  ❌ Falha na conexão: {e}")
        sys.exit(1)

    if args.seed:
        migrar_seed(db_atlas)

    if args.arquivo:
        migrar_arquivo(db_atlas, args.arquivo)

    if args.origem:
        try:
            db_local = conectar(args.origem, args.db)
            print(f"  ✅ Conectado ao local — banco: {args.db}")
        except Exception as e:
            print(f"  ❌ Falha no MongoDB local: {e}")
            sys.exit(1)
        migrar_local(db_local, db_atlas)

    if not args.seed and not args.arquivo and not args.origem:
        print("ℹ️  Nenhuma ação especificada. Use --seed, --arquivo ou --origem.")
        parser.print_help()

    print("\n✅ Migração concluída.")


if __name__ == "__main__":
    main()
