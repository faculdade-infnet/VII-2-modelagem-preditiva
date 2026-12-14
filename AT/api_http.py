"""
api_http.py - Exercicio 12
API HTTP local que serve o pipeline de churn treinado no Exercicio 3.
Endpoint /predict recebe JSON com dados do cliente e retorna
a probabilidade de churn e a classe prevista.
"""
from flask import Flask, request, jsonify
import joblib
import pandas as pd

app = Flask(__name__)

# Carrega o pipeline treinado no Exercicio 3
pipeline = joblib.load("pipeline_teleconnect.pkl")

@app.route("/predict", methods=["POST"])
def predict():
    try:
        dados = request.get_json()
        df_cliente = pd.DataFrame([dados])

        probabilidade = pipeline.predict_proba(df_cliente)[:, 1][0]
        classe = "Yes" if probabilidade >= 0.5 else "No"

        return jsonify({
            "churn": classe,
            "probabilidade": round(float(probabilidade), 4)
        })
    except Exception as e:
        return jsonify({"erro": str(e)}), 400

if __name__ == "__main__":
    app.run(debug=False, port=5000)