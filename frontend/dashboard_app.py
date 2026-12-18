import os
import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import PyMongoError
import dash

load_dotenv()
import dash_bootstrap_components as dbc
from dash import dcc, html
import plotly.express as px
import plotly.graph_objects as go

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "saneamento")
MONGO_TIMEOUT_MS = int(os.getenv("MONGO_TIMEOUT_MS", "3000"))
client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=MONGO_TIMEOUT_MS)
db = client[MONGO_DB]

# Tema moderno personalizado
external_stylesheets = [
    dbc.themes.BOOTSTRAP,
    "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css",
    "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap"
]

app = dash.Dash(__name__, external_stylesheets=external_stylesheets)
app.title = "SmartSaneamento v1.2 | Dashboard Interativo"

def load_operational():
    try:
        df = pd.DataFrame(list(db["dados_operacionais"].find())).sort_values("ano")
    except (PyMongoError, KeyError):
        df = pd.DataFrame()
    if not len(df):
        df = pd.DataFrame([{"ano":2019,"agua":{"indice_atendimento_percentual":0.97},"esgoto":{"indice_atendimento_percentual":0.82},"indice_perda_agua":28.5},
                           {"ano":2020,"agua":{"indice_atendimento_percentual":0.975},"esgoto":{"indice_atendimento_percentual":0.835},"indice_perda_agua":27.9},
                           {"ano":2021,"agua":{"indice_atendimento_percentual":0.98},"esgoto":{"indice_atendimento_percentual":0.85},"indice_perda_agua":27.2}])
    df["agua_pct"] = df["agua"].apply(lambda x: x.get("indice_atendimento_percentual",0))*100
    df["esgoto_pct"] = df["esgoto"].apply(lambda x: x.get("indice_atendimento_percentual",0))*100
    df["perda"] = df["indice_perda_agua"]
    return df

def load_telemetry():
    try:
        docs = list(db["telemetria_pressao"].find().sort("timestamp", -1))
    except PyMongoError:
        docs = []
    df = pd.DataFrame(docs)
    if not len(df):
        return pd.DataFrame(columns=["timestamp","dmc_id","pressure_bar","battery_pct","anomaly_flag"])
    # Normaliza
    for col in ["pressure_bar","battery_pct"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df

# Template de cores moderno
color_scheme = {
    'primary': '#2563eb',
    'success': '#10b981',
    'warning': '#f59e0b',
    'danger': '#ef4444',
    'info': '#06b6d4',
    'gradient_1': ['#667eea', '#764ba2'],
    'gradient_2': ['#f093fb', '#f5576c'],
    'gradient_3': ['#4facfe', '#00f2fe'],
}

def hex_to_rgba(hex_color, alpha=0.1):
    """Converte cor hex para rgba"""
    hex_color = hex_color.lstrip('#')
    rgb = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    return f'rgba({rgb[0]}, {rgb[1]}, {rgb[2]}, {alpha})'

def create_modern_figure(df, x_col, y_col, title, color, icon="📊"):
    """Cria gráfico moderno com estilo profissional"""
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=df[x_col],
        y=df[y_col],
        mode='lines+markers',
        name=title,
        line=dict(color=color, width=3),
        marker=dict(size=8, color=color),
        fill='tonexty',
        fillcolor=hex_to_rgba(color, 0.1)
    ))
    
    fig.update_layout(
        title={
            'text': f"{icon} {title}",
            'font': {'size': 18, 'family': 'Inter, sans-serif', 'color': '#1e293b'},
            'x': 0.5,
            'xanchor': 'center'
        },
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(family='Inter, sans-serif', size=12),
        xaxis=dict(
            gridcolor='rgba(0,0,0,0.1)',
            showgrid=True,
            linecolor='rgba(0,0,0,0.2)'
        ),
        yaxis=dict(
            gridcolor='rgba(0,0,0,0.1)',
            showgrid=True,
            linecolor='rgba(0,0,0,0.2)'
        ),
        hovermode='x unified',
        margin=dict(l=20, r=20, t=60, b=20),
        height=400
    )
    
    return fig

df_op = load_operational()
fig_agua = create_modern_figure(df_op, "ano", "agua_pct", "Cobertura de Água (%)", color_scheme['primary'], "💧")
fig_esg = create_modern_figure(df_op, "ano", "esgoto_pct", "Cobertura de Esgoto (%)", color_scheme['success'], "♻️")
fig_perda = create_modern_figure(df_op, "ano", "perda", "Índice de Perdas de Água (%)", color_scheme['danger'], "⚠️")

telemetry_df = load_telemetry()
if len(telemetry_df):
    fig_press = px.box(
        telemetry_df, 
        x="dmc_id", 
        y="pressure_bar", 
        points="all", 
        title="📊 Distribuição de Pressão por DMC (bar)",
        color_discrete_sequence=[color_scheme['info']]
    )
    fig_press.update_layout(
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(family='Inter, sans-serif'),
        height=500
    )
    
    fig_bat = px.histogram(
        telemetry_df, 
        x="battery_pct", 
        nbins=10, 
        title="🔋 Níveis de Bateria (%)",
        color_discrete_sequence=[color_scheme['warning']]
    )
    fig_bat.update_layout(
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(family='Inter, sans-serif'),
        height=500
    )
else:
    fig_press = go.Figure()
    fig_press.add_annotation(text="Sem dados de telemetria", xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False)
    fig_press.update_layout(title="📊 Distribuição de Pressão", height=500)
    
    fig_bat = go.Figure()
    fig_bat.add_annotation(text="Sem dados de telemetria", xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False)
    fig_bat.update_layout(title="🔋 Níveis de Bateria", height=500)

# Layout moderno
app.layout = dbc.Container([
    # Header
    dbc.Row([
        dbc.Col([
            html.Div([
                html.H1([
                    html.I(className="fas fa-water", style={'marginRight': '10px', 'color': '#667eea'}),
                    "SmartSaneamento v1.2"
                ], className="text-center mb-2", style={
                    'fontFamily': 'Inter, sans-serif',
                    'fontWeight': '800',
                    'background': 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                    'WebkitBackgroundClip': 'text',
                    'WebkitTextFillColor': 'transparent',
                    'fontSize': '2.5rem'
                }),
                html.P([
                    html.I(className="fas fa-graduation-cap", style={'marginRight': '5px'}),
                    "Dashboard Interativo • Projeto Integrador • SENAI/FATESG • SANEAGO"
                ], className="text-center text-muted mb-4")
            ], style={'padding': '2rem 0'})
        ])
    ]),
    
    # Tabs
    dbc.Tabs([
        dbc.Tab([
            html.Div([
                dbc.Row([
                    dbc.Col([
                        dbc.Card([
                            dbc.CardBody([
                                dcc.Graph(figure=fig_agua, config={'displayModeBar': False})
                            ])
                        ], className="shadow-sm mb-4", style={'borderRadius': '15px', 'border': 'none'})
                    ], md=4),
                    dbc.Col([
                        dbc.Card([
                            dbc.CardBody([
                                dcc.Graph(figure=fig_esg, config={'displayModeBar': False})
                            ])
                        ], className="shadow-sm mb-4", style={'borderRadius': '15px', 'border': 'none'})
                    ], md=4),
                    dbc.Col([
                        dbc.Card([
                            dbc.CardBody([
                                dcc.Graph(figure=fig_perda, config={'displayModeBar': False})
                            ])
                        ], className="shadow-sm mb-4", style={'borderRadius': '15px', 'border': 'none'})
                    ], md=4),
                ])
            ], style={'padding': '1rem 0'})
        ], label=[
            html.I(className="fas fa-chart-line", style={'marginRight': '8px'}),
            "Dados Operacionais"
        ], tab_id="tab-op", activeTabClassName="fw-bold"),
        
        dbc.Tab([
            html.Div([
                dbc.Row([
                    dbc.Col([
                        dbc.Card([
                            dbc.CardBody([
                                dcc.Graph(figure=fig_press, config={'displayModeBar': False})
                            ])
                        ], className="shadow-sm mb-4", style={'borderRadius': '15px', 'border': 'none'})
                    ], md=8),
                    dbc.Col([
                        dbc.Card([
                            dbc.CardBody([
                                dcc.Graph(figure=fig_bat, config={'displayModeBar': False})
                            ])
                        ], className="shadow-sm mb-4", style={'borderRadius': '15px', 'border': 'none'})
                    ], md=4),
                ])
            ], style={'padding': '1rem 0'})
        ], label=[
            html.I(className="fas fa-satellite-dish", style={'marginRight': '8px'}),
            "Telemetria"
        ], tab_id="tab-tel", activeTabClassName="fw-bold"),
    ], id="tabs", active_tab="tab-op", className="mb-4"),
    
    # Footer
    html.Footer([
        html.Hr(),
        html.P([
            html.I(className="fas fa-copyright", style={'marginRight': '5px'}),
            "2025 SMART SANEAMENTO v1.2 | Dashboard Inteligente de Saneamento"
        ], className="text-center text-muted mt-3 mb-3")
    ])
    
], fluid=True, style={
    'background': 'linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%)',
    'minHeight': '100vh',
    'fontFamily': 'Inter, sans-serif',
    'padding': '0'
})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8050, debug=True)
