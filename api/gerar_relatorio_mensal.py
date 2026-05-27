import os
from datetime import UTC, datetime
from statistics import mean
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from time_utils import utc_now, isoformat_z

def gerar_relatorio_mensal(mongo_db, pasta_saida: str = "relatorios") -> str:
    os.makedirs(pasta_saida, exist_ok=True)
    coll = mongo_db['telemetria_pressao']
    agora = utc_now()
    ano = agora.year
    mes = agora.month

    # Coleta básica do mês corrente
    inicio = datetime(ano, mes, 1, tzinfo=UTC)
    if mes == 12:
        fim = datetime(ano + 1, 1, 1, tzinfo=UTC)
    else:
        fim = datetime(ano, mes + 1, 1, tzinfo=UTC)

    docs = list(coll.find({"timestamp": {"$gte": isoformat_z(inicio), "$lt": isoformat_z(fim)}}))

    qtd = len(docs)
    press_list = [float(d.get('pressure_bar', 0)) for d in docs if 'pressure_bar' in d]
    bat_list = [float(d.get('battery_pct', 0)) for d in docs if 'battery_pct' in d]
    anomalias = sum(1 for d in docs if d.get('anomaly_flag'))

    press_media = round(mean(press_list), 2) if press_list else 0.0
    bat_media = round(mean(bat_list), 1) if bat_list else 0.0

    # Gera PDF simples
    nome_arquivo = os.path.join(pasta_saida, f"relatorio_{ano:04d}_{mes:02d}.pdf")
    c = canvas.Canvas(nome_arquivo, pagesize=A4)
    width, height = A4

    c.setFont("Helvetica-Bold", 14)
    c.drawString(2*cm, height-2*cm, "Relatório Mensal de Telemetria - SmartSaneamento")
    c.setFont("Helvetica", 11)
    c.drawString(2*cm, height-3*cm, f"Período: {mes:02d}/{ano}")
    c.drawString(2*cm, height-3.8*cm, f"Leituras coletadas: {qtd}")
    c.drawString(2*cm, height-4.6*cm, f"Pressão média (bar): {press_media}")
    c.drawString(2*cm, height-5.4*cm, f"Bateria média (%): {bat_media}")
    c.drawString(2*cm, height-6.2*cm, f"Anomalias detectadas: {anomalias}")

    c.setFont("Helvetica-Oblique", 10)
    c.drawString(2*cm, 2*cm, "Documento gerado automaticamente pelo módulo SmartSaneamento v1.1")

    c.showPage()
    c.save()
    return nome_arquivo
