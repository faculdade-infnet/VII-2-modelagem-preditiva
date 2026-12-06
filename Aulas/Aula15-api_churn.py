"""
API HTTP de inferência de churn (NeoStream) — serve o modelo do TP2 Ex. 10.

Executar:
    pip install flask joblib scikit-learn pandas
    python api_churn.py                      # http://127.0.0.1:8000

Variáveis de ambiente opcionais:
    MODELO_CHURN_PATH  caminho do joblib (padrão: modelo_churn.joblib)
    API_HOST / API_PORT

Endpoints:
    GET  /health   -> status e metadados do modelo
    POST /predict  -> previsão para um assinante (objeto JSON) ou vários (lista)

Exemplo:
    curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" -d '{
        "cliente_id": "AST-00004",
        "plano": "basico", "metodo_pagamento": "pix", "dispositivo_principal": "computador",
        "tempo_assinatura_meses": 10.3, "uso_medio_semanal_horas": 4.6, "numero_reclamacoes": 0
    }'
"""
import os

import joblib
import pandas as pd
from flask import Flask, jsonify, request

MODELO_PATH = os.getenv("MODELO_CHURN_PATH", "modelo_churn.joblib")
artefato = joblib.load(MODELO_PATH)

modelo = artefato["modelo"]
THRESHOLD = artefato["threshold"]
NUMERICAS = artefato["features_numericas"]
CATEGORICAS = artefato["features_categoricas"]
CATEGORIAS = artefato["categorias"]
FEATURES = NUMERICAS + CATEGORICAS

app = Flask(__name__)
app.json.ensure_ascii = False


def validar(registro: dict) -> list[str]:
    """Devolve a lista de erros de validação de um assinante."""
    if not isinstance(registro, dict):
        return ["cada assinante deve ser um objeto JSON"]
    erros = [f"campo obrigatório ausente: {c}" for c in FEATURES if c not in registro]
    for c in NUMERICAS:
        if c in registro:
            v = registro[c]
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                erros.append(f"{c} deve ser numérico")
            elif v < 0:
                erros.append(f"{c} não pode ser negativo")
    for c in CATEGORICAS:
        if c in registro and registro[c] not in CATEGORIAS[c]:
            erros.append(f"{c}='{registro[c]}' inválido; valores aceitos: {CATEGORIAS[c]}")
    return erros


@app.get("/health")
def health():
    return jsonify({
        "status": "ok",
        "modelo": artefato["descricao"],
        "threshold": THRESHOLD,
        "melhores_params": artefato["melhores_params"],
        "metricas": artefato["metricas"],
        "features": {"numericas": NUMERICAS, "categoricas": CATEGORIAS},
    })


@app.post("/predict")
def predict():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"erro": "corpo da requisição deve ser JSON"}), 400

    lote = isinstance(payload, list)
    registros = payload if lote else [payload]
    if not registros:
        return jsonify({"erro": "lista vazia"}), 400

    erros = {i: e for i, r in enumerate(registros) if (e := validar(r))}
    if erros:
        return jsonify({"erro": "dados inválidos", "detalhes": erros}), 422

    X = pd.DataFrame([{c: r[c] for c in FEATURES} for r in registros])
    probas = modelo.predict_proba(X)[:, 1]

    resultados = []
    for r, p in zip(registros, probas):
        churn = bool(p >= THRESHOLD)
        resultados.append({
            "cliente_id": r.get("cliente_id"),
            "probabilidade_churn": round(float(p), 4),
            "churn_previsto": churn,
            "classe": "cancela" if churn else "fica",
            "threshold": THRESHOLD,
        })
    return jsonify(resultados if lote else resultados[0])


if __name__ == "__main__":
    app.run(host=os.getenv("API_HOST", "127.0.0.1"), port=int(os.getenv("API_PORT", "8000")))
