"""
Módulo para geração de dados simulados de telemetria de pressão.
Gera dados realistas com padrões temporais, variações de pressão e anomalias.
"""

import random
import math
from datetime import timedelta
from typing import List, Dict, Any, Optional
from time_utils import utc_from_timestamp, utc_now

PIPELINE_VERSION = "1.1.0"


class GeradorTelemetriaSimulada:
    """
    Gera dados simulados de telemetria de pressão para DMCs (Dispositivos de Monitoramento de Pressão).
    
    Características:
    - Múltiplos DMCs com comportamentos distintos
    - Variações de pressão realistas (padrões diurnos, sazonais)
    - Anomalias ocasionais (quedas de pressão, falhas)
    - Degradação gradual de bateria
    - Variações de sinal (RSSI, SNR)
    - Timestamps sequenciais
    """
    
    def __init__(self, seed: Optional[int] = None):
        """
        Args:
            seed: Semente para reprodutibilidade. None = não-determinístico.
        """
        self.seed = seed
        self.pipeline_version = PIPELINE_VERSION
        if seed is not None:
            random.seed(seed)

        # DMCs pré-configurados com características distintas
        self.dmcs = [
            {"id": "DMC-TRD-001", "pressao_base": 3.5, "variacao": 0.3, "zona": "Zona Norte"},
            {"id": "DMC-TRD-002", "pressao_base": 2.8, "variacao": 0.4, "zona": "Zona Sul"},
            {"id": "DMC-TRD-003", "pressao_base": 4.2, "variacao": 0.2, "zona": "Zona Leste"},
            {"id": "DMC-TRD-004", "pressao_base": 3.0, "variacao": 0.5, "zona": "Zona Oeste"},
            {"id": "DMC-TRD-005", "pressao_base": 3.8, "variacao": 0.3, "zona": "Centro"},
            {"id": "DMC-TRD-006", "pressao_base": 2.5, "variacao": 0.6, "zona": "Zona Industrial"},
            {"id": "DMC-TRD-007", "pressao_base": 4.0, "variacao": 0.25, "zona": "Zona Residencial"},
            {"id": "DMC-TRD-008", "pressao_base": 3.2, "variacao": 0.35, "zona": "Zona Comercial"},
        ]
        
        # Versões de firmware
        self.fw_versions = ["1.0.0", "1.1.0", "1.2.0", "1.2.1"]
        
        # Status possíveis
        self.status_options = ["OK", "WARN", "ERROR", "MAINTENANCE"]
    
    def gerar_pressao_realista(
        self, 
        pressao_base: float, 
        variacao: float, 
        timestamp: float,
        hora: int,
        incluir_anomalia: bool = False
    ) -> float:
        """
        Gera valor de pressão realista com padrões temporais.
        
        Padrões:
        - Variação diurna (maior pressão durante o dia)
        - Ruído aleatório
        - Anomalias ocasionais (quedas súbitas)
        """
        # Padrão diurno: pressão maior durante o dia (6h-22h)
        if 6 <= hora < 22:
            fator_diurno = 1.0 + 0.1 * math.sin((hora - 6) * math.pi / 16)
        else:
            fator_diurno = 0.95  # Pressão ligeiramente menor à noite
        
        # Variação sazonal (simulada com base no timestamp)
        dias_ano = (timestamp / 86400) % 365
        fator_sazonal = 1.0 + 0.05 * math.sin(dias_ano * 2 * math.pi / 365)
        
        # Ruído aleatório
        ruido = random.gauss(0, variacao * 0.3)
        
        # Pressão base com variações
        pressao = pressao_base * fator_diurno * fator_sazonal + ruido
        
        # Anomalia: queda súbita de pressão (5% de chance se solicitado)
        if incluir_anomalia and random.random() < 0.05:
            pressao = random.uniform(0.2, 0.5)  # Pressão crítica
        
        # Garante limites físicos
        pressao = max(0.1, min(6.0, pressao))
        
        return round(pressao, 2)
    
    def gerar_bateria_realista(
        self, 
        timestamp: float, 
        timestamp_inicial: float,
        bateria_inicial: float = 100.0
    ) -> float:
        """
        Gera nível de bateria com degradação gradual ao longo do tempo.
        """
        # Tempo decorrido em dias
        dias_decorridos = (timestamp - timestamp_inicial) / 86400
        
        # Degradação: ~0.5% por dia (simulação)
        degradacao = dias_decorridos * 0.5
        
        # Variação aleatória pequena
        variacao = random.gauss(0, 1.0)
        
        bateria = bateria_inicial - degradacao + variacao
        
        # Garante limites
        bateria = max(20.0, min(100.0, bateria))
        
        return round(bateria, 1)
    
    def gerar_sinal_realista(self, dmc_id: str) -> tuple:
        """
        Gera valores realistas de RSSI e SNR baseados no DMC.
        """
        # RSSI: -100 a -80 dBm (sinal fraco a bom)
        # DMCs diferentes têm qualidade de sinal diferente
        base_rssi = -95 + hash(dmc_id) % 15  # Variação baseada no ID
        rssi = base_rssi + random.gauss(0, 3)
        rssi = max(-120, min(-70, rssi))
        
        # SNR: 3 a 12 dB (relacionado ao RSSI)
        snr_base = 5 + (rssi + 100) / 5
        snr = snr_base + random.gauss(0, 1.5)
        snr = max(2.0, min(15.0, snr))
        
        return round(rssi, 1), round(snr, 1)
    
    def determinar_status(self, pressao: float, bateria: float) -> str:
        """
        Determina status baseado em pressão e bateria.
        """
        if pressao < 0.5:
            return "ERROR"
        elif pressao < 1.0 or bateria < 30:
            return "WARN"
        elif bateria < 50:
            return "WARN"
        elif random.random() < 0.01:  # 1% chance de manutenção
            return "MAINTENANCE"
        else:
            return "OK"
    
    def gerar_registros(
        self,
        quantidade: int = 100,
        periodo_dias: int = 7,
        dmcs_ids: Optional[List[str]] = None,
        incluir_anomalias: bool = True,
        intervalo_minutos: int = 60,
        inject_anomaly_rate: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        """
        Gera lista de registros de telemetria simulados.

        Args:
            quantidade: Número total de registros a gerar
            periodo_dias: Período em dias para distribuir os registros
            dmcs_ids: Lista de IDs de DMCs (None = usa todos)
            incluir_anomalias: Anomalias aleatórias (Modo B)
            intervalo_minutos: Intervalo entre leituras em minutos
            inject_anomaly_rate: Taxa de injeção controlada 0–1 (Modo A — ground truth).
                Quando fornecido, substitui a lógica aleatória de anomalias e cada
                registro anômalo recebe ``ground_truth_anomaly=True``.

        Returns:
            Lista de dicionários com registros de telemetria.
            Metadados de reprodutibilidade presentes em cada registro:
            ``pipeline_version``, ``seed``.
        """
        registros = []
        modo_a = inject_anomaly_rate is not None

        # Seleciona DMCs
        if dmcs_ids is None:
            dmcs_selecionados = self.dmcs
        else:
            dmcs_selecionados = [d for d in self.dmcs if d["id"] in dmcs_ids]

        if not dmcs_selecionados:
            dmcs_selecionados = self.dmcs

        # Timestamp inicial (agora - período)
        agora = utc_now()
        timestamp_inicial = (agora - timedelta(days=periodo_dias)).timestamp()

        total_segundos = periodo_dias * 86400

        for i in range(quantidade):
            offset = (i * total_segundos) / quantidade
            timestamp = timestamp_inicial + offset

            dmc = dmcs_selecionados[i % len(dmcs_selecionados)]
            dt = utc_from_timestamp(timestamp)
            hora = dt.hour

            # Modo A: injeção determinística de anomalias com label
            if modo_a:
                is_anomalia = random.random() < inject_anomaly_rate
                pressao = self._gerar_pressao_modo_a(dmc, timestamp, hora, is_anomalia)
            else:
                is_anomalia = None
                pressao = self.gerar_pressao_realista(
                    dmc["pressao_base"],
                    dmc["variacao"],
                    timestamp,
                    hora,
                    incluir_anomalias,
                )

            bateria = self.gerar_bateria_realista(timestamp, timestamp_inicial)
            rssi, snr = self.gerar_sinal_realista(dmc["id"])
            status = self.determinar_status(pressao, bateria)
            fw_ver = random.choice(self.fw_versions)

            registro: Dict[str, Any] = {
                "timestamp": int(timestamp),
                "dmc_id": dmc["id"],
                "pressure_bar": pressao,
                "battery_pct": bateria,
                "rssi_dbm": rssi,
                "snr_db": snr,
                "fw_ver": fw_ver,
                "status": status,
                "pipeline_version": self.pipeline_version,
                "seed": self.seed,
            }

            if modo_a:
                registro["ground_truth_anomaly"] = bool(is_anomalia)

            registros.append(registro)

        registros.sort(key=lambda x: x["timestamp"])
        return registros

    def _gerar_pressao_modo_a(
        self, dmc: Dict, timestamp: float, hora: int, is_anomalia: bool
    ) -> float:
        """Gera pressão com injeção controlada (Modo A — ground truth)."""
        if is_anomalia:
            return round(random.uniform(0.1, 0.5), 2)
        return self.gerar_pressao_realista(
            dmc["pressao_base"], dmc["variacao"], timestamp, hora, False
        )
    
    def gerar_registros_em_tempo_real(
        self,
        quantidade: int = 10,
        dmcs_ids: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Gera registros com timestamps atuais (últimas horas).
        Útil para simular dados recentes.
        """
        agora = utc_now()
        timestamp_inicial = (agora - timedelta(hours=2)).timestamp()
        
        registros = []
        
        if dmcs_ids is None:
            dmcs_selecionados = self.dmcs
        else:
            dmcs_selecionados = [d for d in self.dmcs if d["id"] in dmcs_ids]
        
        if not dmcs_selecionados:
            dmcs_selecionados = self.dmcs
        
        for i in range(quantidade):
            # Distribui nas últimas 2 horas
            offset = (i * 7200) / quantidade
            timestamp = timestamp_inicial + offset
            
            dmc = dmcs_selecionados[i % len(dmcs_selecionados)]
            dt = utc_from_timestamp(timestamp)
            hora = dt.hour
            
            pressao = self.gerar_pressao_realista(
                dmc["pressao_base"],
                dmc["variacao"],
                timestamp,
                hora,
                incluir_anomalia=True
            )
            
            bateria = self.gerar_bateria_realista(timestamp, timestamp_inicial)
            rssi, snr = self.gerar_sinal_realista(dmc["id"])
            status = self.determinar_status(pressao, bateria)
            fw_ver = random.choice(self.fw_versions)
            
            registro = {
                "timestamp": int(timestamp),
                "dmc_id": dmc["id"],
                "pressure_bar": pressao,
                "battery_pct": bateria,
                "rssi_dbm": rssi,
                "snr_db": snr,
                "fw_ver": fw_ver,
                "status": status
            }
            
            registros.append(registro)
        
        registros.sort(key=lambda x: x["timestamp"])
        return registros


def gerar_dados_simulados(
    quantidade: int = 100,
    periodo_dias: int = 7,
    dmcs_ids: Optional[List[str]] = None,
    incluir_anomalias: bool = True,
    intervalo_minutos: int = 60,
    tempo_real: bool = False,
    seed: Optional[int] = None,
    inject_anomaly_rate: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Função principal para gerar dados simulados de telemetria.

    Args:
        seed: Semente para reprodutibilidade (Modo A exige seed fixa).
        inject_anomaly_rate: Taxa 0–1 de anomalias injetadas com ground truth (Modo A).
            None = comportamento aleatório padrão (Modo B).

    Returns:
        Dicionário com 'registros', 'estatisticas' e 'metadata' (seed, pipeline_version, modo).
    """
    gerador = GeradorTelemetriaSimulada(seed=seed)

    if tempo_real:
        registros = gerador.gerar_registros_em_tempo_real(quantidade, dmcs_ids)
    else:
        registros = gerador.gerar_registros(
            quantidade=quantidade,
            periodo_dias=periodo_dias,
            dmcs_ids=dmcs_ids,
            incluir_anomalias=incluir_anomalias,
            intervalo_minutos=intervalo_minutos,
            inject_anomaly_rate=inject_anomaly_rate,
        )
    
    # Calcula estatísticas
    if registros:
        pressoes = [r["pressure_bar"] for r in registros]
        baterias = [r["battery_pct"] for r in registros]
        anomalias = sum(1 for r in registros if r.get("status") in ["ERROR", "WARN"])
        
        estatisticas = {
            "total_registros": len(registros),
            "dmcs_unicos": len(set(r["dmc_id"] for r in registros)),
            "pressao_media": round(sum(pressoes) / len(pressoes), 2),
            "pressao_min": round(min(pressoes), 2),
            "pressao_max": round(max(pressoes), 2),
            "bateria_media": round(sum(baterias) / len(baterias), 1),
            "bateria_min": round(min(baterias), 1),
            "anomalias": anomalias,
            "percentual_anomalias": round((anomalias / len(registros)) * 100, 1)
        }
    else:
        estatisticas = {}
    
    modo = "A_ground_truth" if inject_anomaly_rate is not None else "B_operational"
    metadata = {
        "seed": seed,
        "pipeline_version": PIPELINE_VERSION,
        "modo": modo,
    }
    if inject_anomaly_rate is not None:
        metadata["inject_anomaly_rate"] = inject_anomaly_rate

    return {
        "registros": registros,
        "estatisticas": estatisticas,
        "metadata": metadata,
    }

