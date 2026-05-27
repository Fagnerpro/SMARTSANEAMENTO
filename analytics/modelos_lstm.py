import os
import numpy as np

try:
    import tensorflow as tf
    from tensorflow.keras import layers, models
except Exception as e:
    tf = None

def preparar_janelas(series, window=3):
    X, y = [], []
    for i in range(len(series)-window):
        X.append(series[i:i+window])
        y.append(series[i+window])
    return np.array(X), np.array(y)

def treinar_lstm(series, window=3, epochs=50):
    if tf is None:
        raise RuntimeError("TensorFlow não disponível. Instale para usar LSTM.")
    series = np.array(series, dtype="float32")
    X, y = preparar_janelas(series, window=window)
    X = X.reshape((X.shape[0], X.shape[1], 1))
    model = models.Sequential([
        layers.Input(shape=(window,1)),
        layers.LSTM(32, return_sequences=False),
        layers.Dense(1)
    ])
    model.compile(optimizer="adam", loss="mse")
    model.fit(X, y, epochs=epochs, verbose=0)
    return model

def prever_lstm(model, last_window):
    arr = np.array(last_window, dtype="float32").reshape((1, len(last_window), 1))
    pred = model.predict(arr, verbose=0)[0,0]
    return float(pred)
