"""
Sistema de API Keys para autenticação de sensores IoT.
Permite autenticação distribuída de dispositivos.

Versão 1.0 - Fase 2:
- Geração de API Keys
- Validação de chaves
- Gerenciamento de chaves no MongoDB
- Rotação de chaves
"""

import secrets
import hashlib
from datetime import timedelta
from typing import Dict, Optional, List
from pymongo.collection import Collection
from pymongo.errors import DuplicateKeyError
from time_utils import utc_now


class GerenciadorAPIKeys:
    """
    Gerencia API Keys para autenticação de sensores IoT.
    """
    
    def __init__(self, mongo_collection: Collection):
        """
        Inicializa o gerenciador de API Keys.
        
        Args:
            mongo_collection: Coleção MongoDB para armazenar as chaves
        """
        self.collection = mongo_collection
        self.collection.create_index("api_key_hash", unique=True)
        self.collection.create_index("device_id", unique=True)
    
    def gerar_api_key(
        self,
        device_id: str,
        descricao: str = "",
        expira_em_dias: Optional[int] = None
    ) -> Dict[str, str]:
        """
        Gera uma nova API Key para um dispositivo.
        
        Args:
            device_id: ID único do dispositivo (ex: "DMC-TRD-001")
            descricao: Descrição opcional do dispositivo
            expira_em_dias: Dias até expiração (None = nunca expira)
        
        Returns:
            Dicionário com api_key e informações
        """
        # Gera chave aleatória
        api_key = f"sk_{secrets.token_urlsafe(32)}"
        
        # Hash da chave para armazenamento seguro
        api_key_hash = hashlib.sha256(api_key.encode()).hexdigest()
        
        # Data de criação e expiração
        criado_em = utc_now()
        expira_em = None
        if expira_em_dias:
            expira_em = criado_em + timedelta(days=expira_em_dias)
        
        # Documento no MongoDB
        doc = {
            "device_id": device_id,
            "api_key_hash": api_key_hash,
            "descricao": descricao,
            "criado_em": criado_em,
            "expira_em": expira_em,
            "ativo": True,
            "ultimo_uso": None,
            "uso_count": 0
        }
        
        # Insere no banco
        try:
            self.collection.insert_one(doc)
        except DuplicateKeyError:
            self.collection.update_one(
                {"device_id": device_id},
                {"$set": {
                    "api_key_hash": api_key_hash,
                    "criado_em": criado_em,
                    "expira_em": expira_em,
                    "ativo": True
                }}
            )
        
        return {
            "api_key": api_key,  # Retorna apenas uma vez!
            "device_id": device_id,
            "criado_em": criado_em.isoformat(),
            "expira_em": expira_em.isoformat() if expira_em else None,
            "aviso": "⚠️ GUARDE ESTA CHAVE! Ela não será exibida novamente."
        }
    
    def validar_api_key(self, api_key: str) -> Optional[Dict]:
        """
        Valida uma API Key.
        
        Args:
            api_key: API Key a validar
        
        Returns:
            Dicionário com informações do dispositivo se válida, None caso contrário
        """
        # Calcula hash da chave fornecida
        api_key_hash = hashlib.sha256(api_key.encode()).hexdigest()
        
        # Busca no banco
        doc = self.collection.find_one({"api_key_hash": api_key_hash})
        
        if not doc:
            return None
        
        # Verifica se está ativa
        if not doc.get("ativo", False):
            return None
        
        # Verifica expiração
        if doc.get("expira_em"):
            if utc_now() > doc["expira_em"]:
                return None
        
        # Atualiza último uso
        ultimo_uso = utc_now()
        self.collection.update_one(
            {"_id": doc["_id"]},
            {
                "$set": {"ultimo_uso": ultimo_uso},
                "$inc": {"uso_count": 1}
            }
        )
        
        return {
            "device_id": doc["device_id"],
            "descricao": doc.get("descricao", ""),
            "criado_em": doc["criado_em"],
            "ultimo_uso": ultimo_uso,
            "uso_count": doc.get("uso_count", 0) + 1
        }
    
    def revogar_api_key(self, device_id: str) -> bool:
        """
        Revoga uma API Key.
        
        Args:
            device_id: ID do dispositivo
        
        Returns:
            True se revogada com sucesso
        """
        result = self.collection.update_one(
            {"device_id": device_id},
            {"$set": {"ativo": False}}
        )
        return result.modified_count > 0
    
    def listar_api_keys(self, apenas_ativas: bool = True) -> List[Dict]:
        """
        Lista todas as API Keys.
        
        Args:
            apenas_ativas: Se deve retornar apenas chaves ativas
        
        Returns:
            Lista de informações das chaves (sem a chave em si)
        """
        query = {}
        if apenas_ativas:
            query["ativo"] = True
        
        docs = list(self.collection.find(query, {"api_key_hash": 0}))
        
        # Converte para formato legível
        resultado = []
        for doc in docs:
            resultado.append({
                "device_id": doc["device_id"],
                "descricao": doc.get("descricao", ""),
                "criado_em": doc["criado_em"].isoformat() if doc.get("criado_em") else None,
                "expira_em": doc["expira_em"].isoformat() if doc.get("expira_em") else None,
                "ativo": doc.get("ativo", False),
                "ultimo_uso": doc["ultimo_uso"].isoformat() if doc.get("ultimo_uso") else None,
                "uso_count": doc.get("uso_count", 0)
            })
        
        return resultado
    
    def rotacionar_api_key(
        self,
        device_id: str,
        expira_em_dias: Optional[int] = None
    ) -> Dict[str, str]:
        """
        Gera uma nova API Key para um dispositivo existente (rotação).
        
        Args:
            device_id: ID do dispositivo
            expira_em_dias: Dias até expiração
        
        Returns:
            Nova API Key
        """
        # Revoga a antiga
        self.revogar_api_key(device_id)
        
        # Gera nova
        return self.gerar_api_key(device_id, expira_em_dias=expira_em_dias)


def validar_api_key_header(request, mongo_collection: Collection) -> Optional[Dict]:
    """
    Valida API Key do cabeçalho HTTP.
    
    Args:
        request: Objeto request do Flask
        mongo_collection: Coleção MongoDB
    
    Returns:
        Informações do dispositivo se válida, None caso contrário
    """
    api_key = request.headers.get("X-API-Key")
    if not api_key:
        # Aceita Authorization: Bearer sk_... apenas se claramente for uma API key
        bearer = request.headers.get("Authorization", "")
        if bearer.startswith("Bearer sk_"):
            api_key = bearer[len("Bearer "):].strip()
    
    if not api_key:
        return None
    
    gerenciador = GerenciadorAPIKeys(mongo_collection)
    return gerenciador.validar_api_key(api_key)

