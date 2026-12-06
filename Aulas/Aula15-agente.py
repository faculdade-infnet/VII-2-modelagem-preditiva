import os
import sys

import pandas as pd
import requests

from agents import (
    Agent, Runner, AsyncOpenAI,
    OpenAIChatCompletionsModel,
    function_tool,
    set_tracing_disabled
)

from dotenv import load_dotenv
load_dotenv()
api_key=os.getenv("GEMINI_KEY")

#print("API KEY: ", repr(api_key))

set_tracing_disabled(True)

client = AsyncOpenAI(
    api_key = api_key,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

modelo_gemini = OpenAIChatCompletionsModel(
    model="gemini-3.5-flash",
    openai_client=client
)

agent = Agent(
    name="Assistente",
    instructions="Responda em francês.",
    model=modelo_gemini
)

result = Runner.run_sync(agent, "Explique, em no máximo 3 frases, as vantagens de usar modelos locais servidos via Ollama para uso com OpenAI Agents SDK.")
print(result.final_output)


# ---------------------------------------------------------------------------
# Agente de previsão de churn
#   - a base de clientes vem do CSV (assinantes_neostream.csv)
#   - a previsão vem da API HTTP (api_churn.py) -> POST /predict
#   Suba a API antes:  python api_churn.py
# ---------------------------------------------------------------------------
CHURN_API_URL = os.getenv("CHURN_API_URL", "http://127.0.0.1:8000/predict")
CLIENTES_CSV = os.getenv("CLIENTES_CSV", "assinantes_neostream.csv")

FEATURES_MODELO = [
    "plano", "metodo_pagamento", "dispositivo_principal",
    "tempo_assinatura_meses", "uso_medio_semanal_horas", "numero_reclamacoes",
]

# A coluna "churn" (rótulo real) não é enviada à API nem ao agente.
clientes = pd.read_csv(CLIENTES_CSV).set_index("cliente_id")


def normalizar_id(cliente_id: str) -> str:
    """Aceita 'AST-00004', 'ast-4' ou só '4'."""
    cid = cliente_id.strip().upper()
    numero = cid.removeprefix("AST-").removeprefix("AST")
    return f"AST-{int(numero):05d}" if numero.isdigit() else cid


@function_tool
def prever_churn_cliente(cliente_id: str) -> dict:
    """Consulta a previsão de churn (cancelamento) de um assinante da NeoStream.

    Busca os dados do assinante na base de clientes e envia ao endpoint /predict
    da API do modelo de churn.

    Args:
        cliente_id: Identificador do assinante, por exemplo "AST-00004".
    """
    cid = normalizar_id(cliente_id)
    if cid not in clientes.index:
        return {"erro": f"Cliente {cliente_id} não encontrado na base."}

    dados = clientes.loc[cid, FEATURES_MODELO].to_dict()
    payload = {"cliente_id": cid, **{k: (v.item() if hasattr(v, "item") else v) for k, v in dados.items()}}

    try:
        resp = requests.post(CHURN_API_URL, json=payload, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as e:
        return {"erro": f"Falha ao consultar a API de churn ({CHURN_API_URL}): {e}"}

    return {"dados_cliente": payload, "previsao": resp.json()}


agente_churn = Agent(
    name="Analista de Churn",
    instructions=(
        "Você é um analista de retenção da NeoStream e responde em português. "
        "Para qualquer pergunta sobre risco de cancelamento de um assinante, use SEMPRE a ferramenta "
        "prever_churn_cliente com o ID do cliente; nunca invente previsões. "
        "Informe a probabilidade de churn em %, se o modelo prevê que o cliente cancela ou fica "
        "e o threshold usado (0,10: o modelo foi calibrado para priorizar recall, então "
        "muitos alertas são preventivos). Cite os dados do cliente que ajudam a explicar o risco "
        "(pouco tempo de assinatura, baixo uso e mais reclamações elevam o risco). "
        "Se a ferramenta retornar erro, explique o problema ao usuário."
    ),
    model=modelo_gemini,
    tools=[prever_churn_cliente],
)

pergunta = sys.argv[1] if len(sys.argv) > 1 else "Qual é a previsão de churn do cliente AST-00004?"
result_churn = Runner.run_sync(agente_churn, pergunta)
print("\n=== Agente de Churn ===")
print(result_churn.final_output)
