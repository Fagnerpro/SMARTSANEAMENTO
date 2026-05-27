"""
Processamento paralelo de múltiplos DMCs usando threads.
Permite processar dados de vários sensores simultaneamente.

Versão 1.0 - Fase 2:
- Processamento paralelo com ThreadPoolExecutor
- Processamento de múltiplos DMCs simultaneamente
- Agregação de resultados
"""

import concurrent.futures
from typing import List, Dict, Any, Callable
from datetime import timedelta
import time
from time_utils import utc_now, isoformat_z


class ProcessadorParaleloDMCs:
    """
    Processa dados de múltiplos DMCs em paralelo usando threads.
    """
    
    def __init__(self, max_workers: int = None):
        """
        Inicializa o processador paralelo.
        
        Args:
            max_workers: Número máximo de threads (None = automático)
        """
        self.max_workers = max_workers
    
    def processar_dmcs_paralelo(
        self,
        dmcs_ids: List[str],
        funcao_processamento: Callable[[str], Dict[str, Any]],
        timeout: float = 30.0
    ) -> Dict[str, Any]:
        """
        Processa múltiplos DMCs em paralelo.
        
        Args:
            dmcs_ids: Lista de IDs dos DMCs
            funcao_processamento: Função que processa um DMC (recebe device_id, retorna dict)
            timeout: Timeout em segundos para cada processamento
        
        Returns:
            Dicionário com resultados agregados
        """
        resultados = {
            'total_dmcs': len(dmcs_ids),
            'processados': 0,
            'erros': 0,
            'tempo_total': 0,
            'resultados': {},
            'erros_detalhes': []
        }
        
        inicio = time.time()
        
        # Usa ThreadPoolExecutor para processamento paralelo
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submete todas as tarefas
            future_to_dmc = {
                executor.submit(funcao_processamento, dmc_id): dmc_id
                for dmc_id in dmcs_ids
            }
            
            # Coleta resultados conforme completam
            for future in concurrent.futures.as_completed(future_to_dmc, timeout=timeout * len(dmcs_ids)):
                dmc_id = future_to_dmc[future]
                try:
                    resultado = future.result(timeout=timeout)
                    resultados['resultados'][dmc_id] = resultado
                    resultados['processados'] += 1
                except concurrent.futures.TimeoutError:
                    resultados['erros'] += 1
                    resultados['erros_detalhes'].append({
                        'dmc_id': dmc_id,
                        'erro': 'Timeout'
                    })
                except Exception as e:
                    resultados['erros'] += 1
                    resultados['erros_detalhes'].append({
                        'dmc_id': dmc_id,
                        'erro': str(e)
                    })
        
        resultados['tempo_total'] = time.time() - inicio
        resultados['tempo_medio_por_dmc'] = resultados['tempo_total'] / len(dmcs_ids) if dmcs_ids else 0
        
        return resultados
    
    def processar_telemetria_paralelo(
        self,
        dmcs_ids: List[str],
        mongo_db,
        periodo_dias: int = 7
    ) -> Dict[str, Any]:
        """
        Processa telemetria de múltiplos DMCs em paralelo.
        
        Args:
            dmcs_ids: Lista de IDs dos DMCs
            mongo_db: Conexão MongoDB
            periodo_dias: Período em dias para análise
        
        Returns:
            Resultados agregados
        """
        def processar_dmc(dmc_id: str) -> Dict[str, Any]:
            """Processa telemetria de um DMC."""
            coll = mongo_db['telemetria_pressao']
            
            # Busca dados do DMC
            desde = utc_now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=periodo_dias)
            desde_iso = isoformat_z(desde)

            docs = list(coll.find({
                "dmc_id": dmc_id,
                "timestamp": {"$gte": desde_iso}
            }).sort("timestamp", -1))
            
            if not docs:
                return {
                    'dmc_id': dmc_id,
                    'registros': 0,
                    'pressao_media': 0,
                    'anomalias': 0
                }
            
            # Calcula estatísticas
            pressoes = [float(d.get('pressure_bar', 0)) for d in docs]
            anomalias = sum(1 for d in docs if d.get('anomaly_flag', False))
            
            return {
                'dmc_id': dmc_id,
                'registros': len(docs),
                'pressao_media': sum(pressoes) / len(pressoes) if pressoes else 0,
                'pressao_min': min(pressoes) if pressoes else 0,
                'pressao_max': max(pressoes) if pressoes else 0,
                'anomalias': anomalias,
                'percentual_anomalias': (anomalias / len(docs)) * 100 if docs else 0
            }
        
        return self.processar_dmcs_paralelo(dmcs_ids, processar_dmc)
    
    def processar_agregacao_paralelo(
        self,
        dmcs_ids: List[str],
        funcao_agregacao: Callable[[List[str]], Dict[str, Any]],
        chunk_size: int = 5
    ) -> Dict[str, Any]:
        """
        Processa agregação de DMCs em chunks paralelos.
        
        Args:
            dmcs_ids: Lista de IDs dos DMCs
            funcao_agregacao: Função que agrega um grupo de DMCs
            chunk_size: Tamanho de cada chunk
        
        Returns:
            Resultados agregados
        """
        # Divide em chunks
        chunks = [
            dmcs_ids[i:i + chunk_size]
            for i in range(0, len(dmcs_ids), chunk_size)
        ]
        
        def processar_chunk(chunk: List[str]) -> Dict[str, Any]:
            return funcao_agregacao(chunk)
        
        resultados = self.processar_dmcs_paralelo(
            chunks,
            processar_chunk,
            timeout=60.0
        )
        
        return resultados

