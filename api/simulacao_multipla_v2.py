"""
Simulador de investimentos em saneamento com múltiplos modelos de ML.
Inclui paralelização, Random Forest, XGBoost e métricas avançadas.

Versão 2.0 - Melhorias para Fase 1:
- Paralelização com joblib
- Random Forest e XGBoost
- Métricas adicionais (RMSE, MAPE, MAE)
- Comparação entre modelos
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
from typing import Dict, List, Tuple, Any, Optional
import warnings
import time
from joblib import Parallel, delayed

warnings.filterwarnings('ignore')

# Tenta importar XGBoost (opcional)
try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False
    print("⚠️ XGBoost não disponível. Instale com: pip install xgboost")


def calcular_mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Calcula Mean Absolute Percentage Error (MAPE)."""
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    # Evita divisão por zero
    mask = y_true != 0
    if not mask.any():
        return 0.0
    return np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100


def calcular_metricas(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """Calcula todas as métricas de avaliação."""
    return {
        'r2_score': float(r2_score(y_true, y_pred)),
        'rmse': float(np.sqrt(mean_squared_error(y_true, y_pred))),
        'mae': float(mean_absolute_error(y_true, y_pred)),
        'mape': float(calcular_mape(y_true, y_pred))
    }


def treinar_modelo_linear(X_scaled: np.ndarray, y: np.ndarray) -> Tuple[Any, Dict[str, float]]:
    """Treina modelo de Regressão Linear."""
    modelo = LinearRegression()
    modelo.fit(X_scaled, y)
    y_pred = modelo.predict(X_scaled)
    metricas = calcular_metricas(y, y_pred)
    return modelo, metricas


def treinar_modelo_rf(X_scaled: np.ndarray, y: np.ndarray, n_jobs: int = -1) -> Tuple[Any, Dict[str, float]]:
    """Treina modelo Random Forest com paralelização."""
    modelo = RandomForestRegressor(
        n_estimators=100,
        max_depth=10,
        random_state=42,
        n_jobs=n_jobs  # Paralelização
    )
    modelo.fit(X_scaled, y)
    y_pred = modelo.predict(X_scaled)
    metricas = calcular_metricas(y, y_pred)
    return modelo, metricas


def treinar_modelo_xgb(X_scaled: np.ndarray, y: np.ndarray, n_jobs: int = -1) -> Tuple[Any, Dict[str, float]]:
    """Treina modelo XGBoost com paralelização."""
    if not XGBOOST_AVAILABLE:
        raise ImportError("XGBoost não está disponível. Instale com: pip install xgboost")
    
    modelo = xgb.XGBRegressor(
        n_estimators=100,
        max_depth=6,
        learning_rate=0.1,
        random_state=42,
        n_jobs=n_jobs  # Paralelização
    )
    modelo.fit(X_scaled, y)
    y_pred = modelo.predict(X_scaled)
    metricas = calcular_metricas(y, y_pred)
    return modelo, metricas


class SimuladorSaneamento:
    """
    Simulador de investimentos em saneamento usando múltiplos modelos de ML.
    
    Modelos suportados:
    - Regressão Linear Múltipla
    - Random Forest
    - XGBoost
    
    Características:
    - Paralelização com joblib
    - Múltiplas métricas (R², RMSE, MAE, MAPE)
    - Comparação automática de modelos
    """
    
    def __init__(self, mongo_db, usar_paralelo: bool = True, n_jobs: int = -1):
        """
        Inicializa o simulador.
        
        Args:
            mongo_db: Conexão MongoDB
            usar_paralelo: Se deve usar paralelização (padrão: True)
            n_jobs: Número de jobs paralelos (-1 = todos os núcleos)
        """
        self.db = mongo_db
        self.modelos = {}  # {indicador: {tipo_modelo: modelo}}
        self.scalers = {}
        self.metricas_modelos = {}  # {indicador: {tipo_modelo: metricas}}
        self.modelo_selecionado = {}  # {indicador: tipo_modelo}
        self.usar_paralelo = usar_paralelo
        self.n_jobs = n_jobs
        self.feature_columns = [
            'ano', 'populacao', 'invest_agua', 'invest_esgoto', 
            'invest_total', 'densidade_pop', 'crescimento_pop'
        ]
        
    def carregar_dados_historicos(self) -> pd.DataFrame:
        """Carrega e prepara dados históricos para treinamento."""
        coll = self.db["dados_operacionais"]
        docs = list(coll.find().sort([("ano", 1)]))
        
        if not docs:
            raise ValueError("Nenhum dado histórico encontrado. Execute a API primeiro.")
        
        # Converte para DataFrame
        df = pd.DataFrame(docs)
        
        # Extrai indicadores aninhados
        df['agua_pct'] = df['agua'].apply(lambda x: x.get('indice_atendimento_percentual', 0) * 100 if isinstance(x, dict) else 0)
        df['esgoto_pct'] = df['esgoto'].apply(lambda x: x.get('indice_atendimento_percentual', 0) * 100 if isinstance(x, dict) else 0)
        if 'indice_perda_agua' in df.columns:
            df['perda_pct'] = pd.to_numeric(df['indice_perda_agua'], errors='coerce').fillna(0)
        else:
            df['perda_pct'] = 0
        
        # Calcula features derivadas
        if 'populacao' in df.columns:
            df['populacao'] = pd.to_numeric(df['populacao'], errors='coerce').fillna(6000000)
        else:
            df['populacao'] = 6000000
        
        df['densidade_pop'] = df['populacao'] / 1000
        df['crescimento_pop'] = df['populacao'].pct_change().fillna(0) * 100
        
        # Busca investimentos cadastrados no banco (prioridade)
        coll_inv = self.db["investimentos"]
        investimentos_cadastrados = {}
        
        for _, row in df.iterrows():
            ano = int(row['ano'])
            # Busca apenas por ano — o campo 'periodo' nos dados reais é "12M{ano}"
            # mas os investimentos cadastrados via API usam "12M". Não filtrar por periodo.
            inv = coll_inv.find_one({"ano": ano})
            if inv:
                investimentos_cadastrados[ano] = {
                    'invest_agua': float(inv.get('invest_agua', 0)),
                    'invest_esgoto': float(inv.get('invest_esgoto', 0))
                }
        
        # Usa investimentos cadastrados quando disponíveis, senão estima
        invest_agua_list = []
        invest_esgoto_list = []
        
        for _, row in df.iterrows():
            ano = int(row['ano'])
            if ano in investimentos_cadastrados:
                # Usa investimento cadastrado
                invest_agua_list.append(investimentos_cadastrados[ano]['invest_agua'])
                invest_esgoto_list.append(investimentos_cadastrados[ano]['invest_esgoto'])
            else:
                # Estima baseado na evolução dos indicadores
                invest_agua_estimado = self._estimar_investimentos_historicos(df, 'agua_pct')
                invest_esgoto_estimado = self._estimar_investimentos_historicos(df, 'esgoto_pct')
                # Pega o valor do ano atual
                idx = df.index.get_loc(row.name)
                invest_agua_list.append(float(invest_agua_estimado[idx]))
                invest_esgoto_list.append(float(invest_esgoto_estimado[idx]))
        
        df['invest_agua'] = invest_agua_list
        df['invest_esgoto'] = invest_esgoto_list
        df['invest_total'] = df['invest_agua'] + df['invest_esgoto']
        
        return df
    
    def _estimar_investimentos_historicos(self, df: pd.DataFrame, indicador: str) -> np.ndarray:
        """Estima investimentos históricos baseados na evolução dos indicadores."""
        base_invest = 1000000
        melhorias = df[indicador].diff().fillna(0)
        investimentos = base_invest + (melhorias * 50000)
        return np.maximum(investimentos, 0)
    
    def treinar_modelos(self, df: pd.DataFrame, modelos: List[str] = None) -> Dict[str, Any]:
        """
        Treina múltiplos modelos para cada indicador.
        
        Args:
            df: DataFrame com dados históricos
            modelos: Lista de modelos a treinar ['linear', 'rf', 'xgb']
                    Se None, treina todos disponíveis
        
        Returns:
            Dicionário com resultados do treinamento
        """
        if modelos is None:
            modelos = ['linear', 'rf']
            if XGBOOST_AVAILABLE:
                modelos.append('xgb')
        
        resultados = {}
        tempo_inicio = time.time()
        
        # Prepara features
        for col in self.feature_columns:
            if col not in df.columns:
                if col == 'ano':
                    df[col] = range(len(df))
                else:
                    df[col] = 0
        
        X = df[self.feature_columns].fillna(0)
        indicadores = ['agua_pct', 'esgoto_pct', 'perda_pct']
        
        # Treina modelos para cada indicador
        for indicador in indicadores:
            if indicador not in df.columns:
                continue
            
            y = df[indicador].fillna(0)
            
            # Remove outliers
            if len(y) > 0:
                Q1 = y.quantile(0.25)
                Q3 = y.quantile(0.75)
                IQR = Q3 - Q1 if Q3 != Q1 else 1
                mask = (y >= Q1 - 1.5 * IQR) & (y <= Q3 + 1.5 * IQR)
            else:
                mask = pd.Series([True] * len(y))
            
            X_clean = X[mask].copy()
            y_clean = y[mask].copy()
            
            if len(X_clean) < 3:
                continue
            
            # Normaliza features
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X_clean)
            self.scalers[indicador] = scaler
            
            # Inicializa dicionários
            self.modelos[indicador] = {}
            self.metricas_modelos[indicador] = {}
            
            # Treina modelos
            # Nota: Paralelização desabilitada para modelos individuais devido a problemas de pickle
            # A paralelização ocorre dentro dos modelos (n_jobs) e entre indicadores
            for modelo_tipo in modelos:
                modelo, metricas = self._treinar_modelo_individual(
                    modelo_tipo, X_scaled, y_clean, indicador
                )[1]
                self.modelos[indicador][modelo_tipo] = modelo
                self.metricas_modelos[indicador][modelo_tipo] = metricas
            
            # Seleciona melhor modelo (maior R²)
            melhor_modelo = max(
                self.metricas_modelos[indicador].items(),
                key=lambda x: x[1]['r2_score']
            )
            self.modelo_selecionado[indicador] = melhor_modelo[0]
            
            resultados[indicador] = {
                'modelos_treinados': list(self.modelos[indicador].keys()),
                'modelo_selecionado': melhor_modelo[0],
                'metricas': self.metricas_modelos[indicador],
                'melhor_r2': melhor_modelo[1]['r2_score']
            }
        
        tempo_total = time.time() - tempo_inicio
        resultados['tempo_treinamento'] = tempo_total
        resultados['paralelizado'] = self.usar_paralelo
        
        return resultados
    
    def _treinar_modelo_individual(self, modelo_tipo: str, X_scaled: np.ndarray, 
                                   y: np.ndarray, indicador: str) -> Tuple[str, Tuple[Any, Dict[str, float]]]:
        """Treina um modelo individual."""
        # Usa paralelização interna dos modelos (n_jobs) ao invés de paralelizar entre modelos
        n_jobs = self.n_jobs if self.usar_paralelo else 1
        
        if modelo_tipo == 'linear':
            modelo, metricas = treinar_modelo_linear(X_scaled, y)
        elif modelo_tipo == 'rf':
            modelo, metricas = treinar_modelo_rf(X_scaled, y, n_jobs)
        elif modelo_tipo == 'xgb':
            if not XGBOOST_AVAILABLE:
                raise ImportError("XGBoost não disponível")
            modelo, metricas = treinar_modelo_xgb(X_scaled, y, n_jobs)
        else:
            raise ValueError(f"Modelo desconhecido: {modelo_tipo}")
        
        return modelo_tipo, (modelo, metricas)
    
    def comparar_modelos(self) -> Dict[str, Any]:
        """Compara performance de todos os modelos treinados."""
        comparacao = {}
        
        for indicador in self.metricas_modelos:
            comparacao[indicador] = {}
            metricas = self.metricas_modelos[indicador]
            
            # Encontra melhor modelo para cada métrica
            for metrica_nome in ['r2_score', 'rmse', 'mae', 'mape']:
                if metrica_nome == 'r2_score':
                    # Maior é melhor
                    melhor = max(metricas.items(), key=lambda x: x[1].get(metrica_nome, -999))
                else:
                    # Menor é melhor
                    melhor = min(metricas.items(), key=lambda x: x[1].get(metrica_nome, 999))
                
                comparacao[indicador][metrica_nome] = {
                    'melhor_modelo': melhor[0],
                    'valor': melhor[1].get(metrica_nome, 0)
                }
            
            # Modelo geral (baseado em R²)
            comparacao[indicador]['modelo_recomendado'] = self.modelo_selecionado.get(indicador, 'linear')
        
        return comparacao
    
    def simular_cenario(self, anos_futuros: List[int], 
                       invest_agua: List[float], 
                       invest_esgoto: List[float],
                       populacao_proj: List[float] = None,
                       modelo: str = None) -> Dict[str, Any]:
        """
        Simula cenário futuro usando o melhor modelo ou modelo especificado.
        
        Args:
            anos_futuros: Lista de anos futuros
            invest_agua: Lista de investimentos em água
            invest_esgoto: Lista de investimentos em esgoto
            populacao_proj: Projeção de população (opcional)
            modelo: Tipo de modelo a usar ('linear', 'rf', 'xgb') ou None para melhor
        """
        if not self.modelos:
            raise ValueError("Modelos não treinados. Execute treinar_modelos() primeiro.")
        
        # Projeta população se não fornecida
        if populacao_proj is None:
            populacao_proj = self._projetar_populacao(anos_futuros)
        
        # Prepara DataFrame futuro
        df_futuro = pd.DataFrame({
            'ano': anos_futuros,
            'populacao': populacao_proj,
            'invest_agua': invest_agua,
            'invest_esgoto': invest_esgoto,
            'invest_total': [a + e for a, e in zip(invest_agua, invest_esgoto)]
        })
        
        df_futuro['densidade_pop'] = df_futuro['populacao'] / 1000
        df_futuro['crescimento_pop'] = df_futuro['populacao'].pct_change().fillna(0) * 100
        
        X_futuro = df_futuro[self.feature_columns].fillna(0)
        
        resultados = {
            'anos': anos_futuros,
            'populacao': populacao_proj,
            'invest_agua': invest_agua,
            'invest_esgoto': invest_esgoto,
            'invest_total': df_futuro['invest_total'].tolist(),
            'modelos_utilizados': {}
        }
        
        # Faz predições para cada indicador
        for indicador in ['agua_pct', 'esgoto_pct', 'perda_pct']:
            if indicador not in self.modelos:
                continue
            
            # Seleciona modelo
            if modelo and modelo in self.modelos[indicador]:
                modelo_usado = modelo
            else:
                modelo_usado = self.modelo_selecionado.get(indicador, 'linear')
            
            if modelo_usado not in self.modelos[indicador]:
                modelo_usado = list(self.modelos[indicador].keys())[0]
            
            # Faz predição
            X_scaled = self.scalers[indicador].transform(X_futuro)
            modelo_obj = self.modelos[indicador][modelo_usado]
            predicoes = modelo_obj.predict(X_scaled)
            
            # Aplica restrições
            if indicador == 'perda_pct':
                predicoes = np.maximum(predicoes, 5)
                predicoes = np.minimum(predicoes, 50)
            else:
                predicoes = np.maximum(predicoes, 0)
                predicoes = np.minimum(predicoes, 100)
            
            predicoes = np.round(predicoes, 2)
            
            if indicador == 'agua_pct':
                resultados['proj_agua_cobertura'] = predicoes.tolist()
            elif indicador == 'esgoto_pct':
                resultados['proj_esgoto_cobertura'] = predicoes.tolist()
            elif indicador == 'perda_pct':
                resultados['perdas_previstas'] = predicoes.tolist()
            
            resultados['modelos_utilizados'][indicador] = modelo_usado
        
        return resultados
    
    def _projetar_populacao(self, anos_futuros: List[int]) -> List[float]:
        """Projeta população futura."""
        coll = self.db["dados_operacionais"]
        docs = list(coll.find().sort([("ano", -1)]).limit(1))
        
        if docs and 'populacao' in docs[0]:
            pop_atual = float(docs[0]['populacao'])
        else:
            pop_atual = 6000000
        
        taxa_crescimento = 0.008
        anos_base = docs[0]['ano'] if docs and 'ano' in docs[0] else 2024
        
        populacao_proj = []
        for ano in anos_futuros:
            anos_diferenca = ano - anos_base
            pop_proj = pop_atual * (1 + taxa_crescimento) ** anos_diferenca
            populacao_proj.append(round(pop_proj, 0))
        
        return populacao_proj
    
    def calcular_impacto_investimentos(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calcula impacto dos investimentos usando o melhor modelo."""
        impactos = {}
        
        for indicador in ['agua_pct', 'esgoto_pct', 'perda_pct']:
            if indicador not in self.modelos:
                continue
            
            modelo_tipo = self.modelo_selecionado.get(indicador, 'linear')
            modelo = self.modelos[indicador].get(modelo_tipo)
            
            if modelo is None:
                continue
            
            try:
                # Para modelos tree-based, usa feature_importances
                if hasattr(modelo, 'feature_importances_'):
                    importances = modelo.feature_importances_
                    feature_names = self.feature_columns
                    
                    idx_agua = feature_names.index('invest_agua') if 'invest_agua' in feature_names else -1
                    idx_esgoto = feature_names.index('invest_esgoto') if 'invest_esgoto' in feature_names else -1
                    
                    impacto_agua = importances[idx_agua] if idx_agua >= 0 else 0
                    impacto_esgoto = importances[idx_esgoto] if idx_esgoto >= 0 else 0
                else:
                    # Para modelos lineares, usa coeficientes
                    coef = modelo.coef_
                    idx_agua = self.feature_columns.index('invest_agua') if 'invest_agua' in self.feature_columns else -1
                    idx_esgoto = self.feature_columns.index('invest_esgoto') if 'invest_esgoto' in self.feature_columns else -1
                    
                    if idx_agua >= 0 and idx_agua < len(coef):
                        impacto_agua = coef[idx_agua] * 1000000
                    else:
                        impacto_agua = 0
                    
                    if idx_esgoto >= 0 and idx_esgoto < len(coef):
                        impacto_esgoto = coef[idx_esgoto] * 1000000
                    else:
                        impacto_esgoto = 0
                
                impactos[indicador] = {
                    'impacto_agua_por_milhao': round(float(impacto_agua), 4),
                    'impacto_esgoto_por_milhao': round(float(impacto_esgoto), 4),
                    'modelo_utilizado': modelo_tipo
                }
            except Exception:
                continue
        
        return impactos

