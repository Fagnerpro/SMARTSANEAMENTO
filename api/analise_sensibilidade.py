"""
Módulo de Análise de Sensibilidade.
Analisa como mudanças em variáveis afetam os resultados preditos.

Versão 1.0 - Fase 2:
- Variação de investimentos
- Variação de população
- Análise de impacto em indicadores
- Gráficos de sensibilidade
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Any, Optional
from joblib import Parallel, delayed
import warnings

warnings.filterwarnings('ignore')


class AnalisadorSensibilidade:
    """
    Analisa sensibilidade dos modelos a variações em variáveis de entrada.
    
    Permite:
    - Variação de investimentos (±X%)
    - Variação de população (±X%)
    - Análise de impacto em indicadores
    - Identificação de variáveis mais sensíveis
    """
    
    def __init__(self, simulador):
        """
        Inicializa o analisador de sensibilidade.
        
        Args:
            simulador: Instância de SimuladorSaneamentoV2 já treinada
        """
        self.simulador = simulador
        self.resultados = {}
    
    def analisar_variacao_investimentos(
        self,
        ano_base: int,
        invest_agua_base: float,
        invest_esgoto_base: float,
        variacoes: List[float] = None,
        populacao: float = None
    ) -> Dict[str, Any]:
        """
        Analisa sensibilidade a variações nos investimentos.
        
        Args:
            ano_base: Ano base para análise
            invest_agua_base: Investimento base em água (R$)
            invest_esgoto_base: Investimento base em esgoto (R$)
            variacoes: Lista de variações percentuais (ex: [-50, -25, 0, 25, 50])
            populacao: População (opcional, usa projeção se None)
        
        Returns:
            Dicionário com resultados da análise
        """
        if variacoes is None:
            variacoes = [-50, -25, -10, 0, 10, 25, 50]  # Variações padrão
        
        if populacao is None:
            populacao = self.simulador._projetar_populacao([ano_base])[0]
        
        resultados = {
            'ano': ano_base,
            'invest_agua_base': invest_agua_base,
            'invest_esgoto_base': invest_esgoto_base,
            'populacao': populacao,
            'variacoes': variacoes,
            'cenarios': []
        }
        
        # Simula cada variação
        for variacao in variacoes:
            fator = 1 + (variacao / 100)
            invest_agua_var = invest_agua_base * fator
            invest_esgoto_var = invest_esgoto_base * fator
            
            # Simula cenário
            try:
                resultado = self.simulador.simular_cenario(
                    anos_futuros=[ano_base],
                    invest_agua=[invest_agua_var],
                    invest_esgoto=[invest_esgoto_var],
                    populacao_proj=[populacao]
                )
                
                cenario = {
                    'variacao_percentual': variacao,
                    'invest_agua': invest_agua_var,
                    'invest_esgoto': invest_esgoto_var,
                    'agua_cobertura': resultado.get('proj_agua_cobertura', [0])[0],
                    'esgoto_cobertura': resultado.get('proj_esgoto_cobertura', [0])[0],
                    'perdas': resultado.get('perdas_previstas', [0])[0]
                }
                
                resultados['cenarios'].append(cenario)
            except Exception as e:
                # Se houver erro, continua com próximo cenário
                continue
        
        # Calcula sensibilidade (derivada numérica)
        if len(resultados['cenarios']) > 1:
            resultados['sensibilidade'] = self._calcular_sensibilidade(resultados['cenarios'])
        
        return resultados
    
    def analisar_variacao_populacao(
        self,
        ano_base: int,
        invest_agua: float,
        invest_esgoto: float,
        populacao_base: float,
        variacoes: List[float] = None
    ) -> Dict[str, Any]:
        """
        Analisa sensibilidade a variações na população.
        
        Args:
            ano_base: Ano base para análise
            invest_agua: Investimento em água (R$)
            invest_esgoto: Investimento em esgoto (R$)
            populacao_base: População base
            variacoes: Lista de variações percentuais
        
        Returns:
            Dicionário com resultados da análise
        """
        if variacoes is None:
            variacoes = [-20, -10, -5, 0, 5, 10, 20]
        
        resultados = {
            'ano': ano_base,
            'invest_agua': invest_agua,
            'invest_esgoto': invest_esgoto,
            'populacao_base': populacao_base,
            'variacoes': variacoes,
            'cenarios': []
        }
        
        # Simula cada variação
        for variacao in variacoes:
            fator = 1 + (variacao / 100)
            populacao_var = populacao_base * fator
            
            try:
                resultado = self.simulador.simular_cenario(
                    anos_futuros=[ano_base],
                    invest_agua=[invest_agua],
                    invest_esgoto=[invest_esgoto],
                    populacao_proj=[populacao_var]
                )
                
                cenario = {
                    'variacao_percentual': variacao,
                    'populacao': populacao_var,
                    'agua_cobertura': resultado.get('proj_agua_cobertura', [0])[0],
                    'esgoto_cobertura': resultado.get('proj_esgoto_cobertura', [0])[0],
                    'perdas': resultado.get('perdas_previstas', [0])[0]
                }
                
                resultados['cenarios'].append(cenario)
            except Exception:
                continue
        
        if len(resultados['cenarios']) > 1:
            resultados['sensibilidade'] = self._calcular_sensibilidade(resultados['cenarios'], 'populacao')
        
        return resultados
    
    def analisar_sensibilidade_completa(
        self,
        ano_base: int,
        invest_agua_base: float,
        invest_esgoto_base: float,
        populacao_base: float = None,
        variacoes_invest: List[float] = None,
        variacoes_pop: List[float] = None,
        usar_paralelo: bool = True
    ) -> Dict[str, Any]:
        """
        Realiza análise completa de sensibilidade.
        
        Args:
            ano_base: Ano base
            invest_agua_base: Investimento base em água
            invest_esgoto_base: Investimento base em esgoto
            populacao_base: População base (opcional)
            variacoes_invest: Variações de investimento
            variacoes_pop: Variações de população
            usar_paralelo: Se deve usar paralelização
        
        Returns:
            Dicionário com análise completa
        """
        if populacao_base is None:
            populacao_base = self.simulador._projetar_populacao([ano_base])[0]
        
        # Análise de investimentos
        analise_invest = self.analisar_variacao_investimentos(
            ano_base=ano_base,
            invest_agua_base=invest_agua_base,
            invest_esgoto_base=invest_esgoto_base,
            variacoes=variacoes_invest,
            populacao=populacao_base
        )
        
        # Análise de população
        analise_pop = self.analisar_variacao_populacao(
            ano_base=ano_base,
            invest_agua=invest_agua_base,
            invest_esgoto=invest_esgoto_base,
            populacao_base=populacao_base,
            variacoes=variacoes_pop
        )
        
        # Análise combinada (matriz de sensibilidade)
        analise_combinada = self._analisar_combinacao(
            ano_base, invest_agua_base, invest_esgoto_base, populacao_base
        )
        
        return {
            'ano_base': ano_base,
            'parametros_base': {
                'invest_agua': invest_agua_base,
                'invest_esgoto': invest_esgoto_base,
                'populacao': populacao_base
            },
            'analise_investimentos': analise_invest,
            'analise_populacao': analise_pop,
            'analise_combinada': analise_combinada,
            'resumo': self._gerar_resumo(analise_invest, analise_pop)
        }
    
    def _calcular_sensibilidade(
        self,
        cenarios: List[Dict],
        variavel: str = 'investimento'
    ) -> Dict[str, float]:
        """Calcula coeficientes de sensibilidade."""
        if len(cenarios) < 2:
            return {}
        
        # Encontra cenário base (variação = 0)
        cenario_base = next((c for c in cenarios if c['variacao_percentual'] == 0), cenarios[len(cenarios)//2])
        
        sensibilidade = {}
        
        for indicador in ['agua_cobertura', 'esgoto_cobertura', 'perdas']:
            valores = [c[indicador] for c in cenarios]
            variacoes = [c['variacao_percentual'] for c in cenarios]
            
            # Calcula derivada numérica (sensibilidade)
            if len(valores) > 1:
                # Usa diferenças finitas
                mudanca_indicador = np.array(valores) - cenario_base[indicador]
                mudanca_variavel = np.array(variacoes)
                
                # Remove zeros
                mask = mudanca_variavel != 0
                if mask.any():
                    sensibilidade[indicador] = float(
                        np.mean(mudanca_indicador[mask] / mudanca_variavel[mask])
                    )
                else:
                    sensibilidade[indicador] = 0.0
            else:
                sensibilidade[indicador] = 0.0
        
        return sensibilidade
    
    def _analisar_combinacao(
        self,
        ano_base: int,
        invest_agua_base: float,
        invest_esgoto_base: float,
        populacao_base: float
    ) -> Dict[str, Any]:
        """Analisa combinação de variações (matriz de sensibilidade)."""
        variacoes = [-25, 0, 25]  # 3x3 = 9 cenários
        
        matriz = []
        
        for var_inv in variacoes:
            for var_pop in variacoes:
                fator_inv = 1 + (var_inv / 100)
                fator_pop = 1 + (var_pop / 100)
                
                invest_agua = invest_agua_base * fator_inv
                invest_esgoto = invest_esgoto_base * fator_inv
                populacao = populacao_base * fator_pop
                
                try:
                    resultado = self.simulador.simular_cenario(
                        anos_futuros=[ano_base],
                        invest_agua=[invest_agua],
                        invest_esgoto=[invest_esgoto],
                        populacao_proj=[populacao]
                    )
                    
                    matriz.append({
                        'variacao_investimento': var_inv,
                        'variacao_populacao': var_pop,
                        'agua_cobertura': resultado.get('proj_agua_cobertura', [0])[0],
                        'esgoto_cobertura': resultado.get('proj_esgoto_cobertura', [0])[0],
                        'perdas': resultado.get('perdas_previstas', [0])[0]
                    })
                except Exception:
                    continue
        
        return {
            'matriz': matriz,
            'variacoes_investimento': variacoes,
            'variacoes_populacao': variacoes
        }
    
    def _gerar_resumo(
        self,
        analise_invest: Dict,
        analise_pop: Dict
    ) -> Dict[str, Any]:
        """Gera resumo executivo da análise."""
        resumo = {
            'variavel_mais_sensivel': None,
            'indicador_mais_sensivel': None,
            'recomendacoes': []
        }
        
        # Analisa sensibilidade de investimentos
        if 'sensibilidade' in analise_invest:
            sens_inv = analise_invest['sensibilidade']
            if sens_inv:
                maior_sens = max(sens_inv.items(), key=lambda x: abs(x[1]))
                resumo['indicador_mais_sensivel_investimento'] = maior_sens[0]
                resumo['coeficiente_sensibilidade_investimento'] = maior_sens[1]
        
        # Analisa sensibilidade de população
        if 'sensibilidade' in analise_pop:
            sens_pop = analise_pop['sensibilidade']
            if sens_pop:
                maior_sens = max(sens_pop.items(), key=lambda x: abs(x[1]))
                resumo['indicador_mais_sensivel_populacao'] = maior_sens[0]
                resumo['coeficiente_sensibilidade_populacao'] = maior_sens[1]
        
        # Gera recomendações
        if resumo.get('coeficiente_sensibilidade_investimento', 0) > 0.5:
            resumo['recomendacoes'].append(
                "Investimentos têm alto impacto nos indicadores. "
                "Aumentos de investimento resultam em melhorias significativas."
            )
        
        if resumo.get('coeficiente_sensibilidade_populacao', 0) > 0.3:
            resumo['recomendacoes'].append(
                "População tem impacto moderado. "
                "Crescimento populacional requer investimentos proporcionais."
            )
        
        return resumo

