"""
Gera relatórios comparativos de modelos de ML.
Cria relatórios detalhados comparando performance dos modelos.

Versão 1.0 - Fase 2:
- Comparação de modelos
- Métricas detalhadas
- Recomendações
- Exportação para JSON/CSV
"""

import json
from datetime import datetime
from typing import Dict, Any, List
import pandas as pd


class GeradorRelatorioComparativo:
    """
    Gera relatórios comparativos de modelos de ML.
    """
    
    def __init__(self, simulador):
        """
        Inicializa o gerador de relatórios.
        
        Args:
            simulador: Instância de SimuladorSaneamentoV2 já treinada
        """
        self.simulador = simulador
    
    def gerar_relatorio_completo(self) -> Dict[str, Any]:
        """
        Gera relatório comparativo completo.
        
        Returns:
            Dicionário com relatório completo
        """
        comparacao = self.simulador.comparar_modelos()
        
        relatorio = {
            'data_geracao': datetime.utcnow().isoformat(),
            'versao': '1.2',
            'resumo_executivo': self._gerar_resumo_executivo(comparacao),
            'comparacao_detalhada': comparacao,
            'recomendacoes': self._gerar_recomendacoes(comparacao),
            'metricas_globais': self._calcular_metricas_globais(comparacao)
        }
        
        return relatorio
    
    def _gerar_resumo_executivo(self, comparacao: Dict) -> Dict[str, Any]:
        """Gera resumo executivo do relatório."""
        resumo = {
            'total_indicadores': len(comparacao),
            'modelos_analisados': set(),
            'melhor_modelo_geral': None,
            'performance_media': {}
        }
        
        # Coleta informações
        contagem_modelos = {}
        soma_r2 = {}
        
        for indicador, dados in comparacao.items():
            if 'modelo_recomendado' in dados:
                modelo = dados['modelo_recomendado']
                resumo['modelos_analisados'].add(modelo)
                contagem_modelos[modelo] = contagem_modelos.get(modelo, 0) + 1
                
                # Coleta R² scores
                if 'r2_score' in dados and 'melhor_modelo' in dados['r2_score']:
                    modelo_r2 = dados['r2_score']['melhor_modelo']
                    valor_r2 = dados['r2_score']['valor']
                    if modelo_r2 not in soma_r2:
                        soma_r2[modelo_r2] = []
                    soma_r2[modelo_r2].append(valor_r2)
        
        # Determina melhor modelo geral
        if contagem_modelos:
            resumo['melhor_modelo_geral'] = max(contagem_modelos.items(), key=lambda x: x[1])[0]
        
        # Calcula performance média
        for modelo, valores_r2 in soma_r2.items():
            resumo['performance_media'][modelo] = {
                'r2_medio': sum(valores_r2) / len(valores_r2) if valores_r2 else 0,
                'total_indicadores': len(valores_r2)
            }
        
        resumo['modelos_analisados'] = list(resumo['modelos_analisados'])
        
        return resumo
    
    def _gerar_recomendacoes(self, comparacao: Dict) -> List[str]:
        """Gera recomendações baseadas na comparação."""
        recomendacoes = []
        
        # Analisa cada indicador
        for indicador, dados in comparacao.items():
            if 'r2_score' in dados:
                r2 = dados['r2_score']['valor']
                modelo = dados['r2_score']['melhor_modelo']
                
                if r2 > 0.9:
                    recomendacoes.append(
                        f"✅ {indicador}: Modelo {modelo} apresenta excelente performance (R²={r2:.3f})"
                    )
                elif r2 > 0.7:
                    recomendacoes.append(
                        f"⚠️ {indicador}: Modelo {modelo} apresenta boa performance (R²={r2:.3f}), "
                        "mas pode ser melhorado com mais dados"
                    )
                else:
                    recomendacoes.append(
                        f"❌ {indicador}: Modelo {modelo} apresenta performance baixa (R²={r2:.3f}), "
                        "recomenda-se coletar mais dados ou ajustar features"
                    )
        
        # Recomendação geral
        if recomendacoes:
            melhor_modelo = max(
                [r for r in recomendacoes if '✅' in r],
                key=lambda x: float(x.split('R²=')[1].split(')')[0]) if 'R²=' in x else 0,
                default=None
            )
            if melhor_modelo:
                recomendacoes.insert(0, f"🎯 Recomendação Geral: {melhor_modelo}")
        
        return recomendacoes
    
    def _calcular_metricas_globais(self, comparacao: Dict) -> Dict[str, Any]:
        """Calcula métricas globais."""
        metricas = {
            'r2_scores': [],
            'rmse_scores': [],
            'mae_scores': [],
            'mape_scores': []
        }
        
        for indicador, dados in comparacao.items():
            for metrica_nome in ['r2_score', 'rmse', 'mae', 'mape']:
                if metrica_nome in dados and 'valor' in dados[metrica_nome]:
                    valor = dados[metrica_nome]['valor']
                    if metrica_nome == 'r2_score':
                        metricas['r2_scores'].append(valor)
                    elif metrica_nome == 'rmse':
                        metricas['rmse_scores'].append(valor)
                    elif metrica_nome == 'mae':
                        metricas['mae_scores'].append(valor)
                    elif metrica_nome == 'mape':
                        metricas['mape_scores'].append(valor)
        
        # Calcula estatísticas
        resultado = {}
        for metrica, valores in metricas.items():
            if valores:
                resultado[metrica] = {
                    'media': sum(valores) / len(valores),
                    'min': min(valores),
                    'max': max(valores),
                    'total': len(valores)
                }
        
        return resultado
    
    def exportar_json(self, caminho: str = None) -> str:
        """
        Exporta relatório para JSON.
        
        Args:
            caminho: Caminho do arquivo (None = gera automaticamente)
        
        Returns:
            Caminho do arquivo gerado
        """
        relatorio = self.gerar_relatorio_completo()
        
        if caminho is None:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            caminho = f"relatorios/comparativo_modelos_{timestamp}.json"
        
        import os
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        
        with open(caminho, 'w', encoding='utf-8') as f:
            json.dump(relatorio, f, indent=2, ensure_ascii=False)
        
        return caminho
    
    def exportar_csv(self, caminho: str = None) -> str:
        """
        Exporta comparação para CSV.
        
        Args:
            caminho: Caminho do arquivo
        
        Returns:
            Caminho do arquivo gerado
        """
        comparacao = self.simulador.comparar_modelos()
        
        # Prepara dados para DataFrame
        dados = []
        for indicador, dados_indicador in comparacao.items():
            linha = {'indicador': indicador}
            
            for metrica in ['r2_score', 'rmse', 'mae', 'mape']:
                if metrica in dados_indicador:
                    linha[f'{metrica}_modelo'] = dados_indicador[metrica].get('melhor_modelo', '')
                    linha[f'{metrica}_valor'] = dados_indicador[metrica].get('valor', 0)
            
            linha['modelo_recomendado'] = dados_indicador.get('modelo_recomendado', '')
            dados.append(linha)
        
        df = pd.DataFrame(dados)
        
        if caminho is None:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            caminho = f"relatorios/comparativo_modelos_{timestamp}.csv"
        
        import os
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        
        df.to_csv(caminho, index=False, encoding='utf-8-sig')
        
        return caminho

