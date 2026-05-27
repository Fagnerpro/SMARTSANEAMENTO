from pymongo import MongoClient
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score
import matplotlib.pyplot as plt
import os

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "saneamento")

def carregar_dados():
    client = MongoClient(MONGO_URI)
    coll = client[MONGO_DB]["dados_operacionais"]
    df = pd.DataFrame(list(coll.find()))
    if not len(df):
        raise RuntimeError("Sem dados em 'dados_operacionais'. Rode o app e carregue a base.")
    df = df.sort_values("ano")
    df["agua_pct"] = df["agua"].apply(lambda x: x.get("indice_atendimento_percentual",0))*100
    df["esgoto_pct"] = df["esgoto"].apply(lambda x: x.get("indice_atendimento_percentual",0))*100
    df["perda"] = df["indice_perda_agua"].astype(float)
    return df

def regressao_linear(df, y_col="agua_pct"):
    X = df[["ano"]].values
    y = df[y_col].values
    model = LinearRegression().fit(X, y)
    pred = model.predict(X)
    score = r2_score(y, pred)
    return model, pred, score

if __name__ == "__main__":
    df = carregar_dados()
    model, pred, score = regressao_linear(df, "agua_pct")
    print(f"R2 (agua): {score:.3f}")
    plt.figure()
    plt.plot(df["ano"], df["agua_pct"], marker="o", label="Real")
    plt.plot(df["ano"], pred, linestyle="--", label="Regressão Linear")
    plt.title("Cobertura de Água - Regressão Linear")
    plt.xlabel("Ano"); plt.ylabel("%"); plt.legend(); plt.grid(True, alpha=.2)
    os.makedirs("relatorios", exist_ok=True)
    plt.savefig("relatorios/projecao_agua_reg_linear.png", dpi=150, bbox_inches="tight")
    print("Figura salva em relatorios/projecao_agua_reg_linear.png")
