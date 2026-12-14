"""
agente_api.py - Exercicio 12
Agente que consulta a API HTTP de churn via requests.
Usa tool_choice e tool_use_behavior para controlar comportamento.
"""
import asyncio
import os
import requests
from dotenv import load_dotenv
from openai import AsyncOpenAI
from agents import Agent, Runner, function_tool, OpenAIChatCompletionsModel
from pydantic import BaseModel

load_dotenv()

# =============================================
# Cliente Groq
# =============================================
client = AsyncOpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

model = OpenAIChatCompletionsModel(
    model="openai/gpt-oss-20b",
    openai_client=client
)

# =============================================
# Modelo Pydantic para entrada da ferramenta
# (mesmo do Exercicio 11 - 5 campos principais)
# =============================================
class DadosClienteMinimo(BaseModel):
    tenure: int
    Contract: str
    MonthlyCharges: float
    InternetService: str
    TechSupport: str

# =============================================
# Ferramenta que consulta a API via requests
# =============================================
@function_tool
def consultar_churn_api(dados: DadosClienteMinimo) -> str:
    """Consulta a API HTTP de churn da TeleConnect com os dados do cliente.
    Envia os 5 campos recebidos mais valores padrão para os demais campos
    que o pipeline precisa. Retorna a previsão e probabilidade."""
    try:
        # Monta o JSON completo com valores padrao para campos nao informados
        payload = {
            "gender": "Male",
            "SeniorCitizen": 0,
            "Partner": "No",
            "Dependents": "No",
            "tenure": dados.tenure,
            "PhoneService": "Yes",
            "MultipleLines": "No",
            "InternetService": dados.InternetService,
            "OnlineSecurity": "No",
            "OnlineBackup": "No",
            "DeviceProtection": "No",
            "TechSupport": dados.TechSupport,
            "StreamingTV": "No",
            "StreamingMovies": "No",
            "Contract": dados.Contract,
            "PaperlessBilling": "Yes",
            "PaymentMethod": "Electronic check",
            "MonthlyCharges": dados.MonthlyCharges,
            "TotalCharges": dados.MonthlyCharges * dados.tenure
        }

        resposta = requests.post(
            "http://localhost:5000/predict",
            json=payload,
            timeout=10
        )

        if resposta.status_code != 200:
            return f"Erro da API (status {resposta.status_code}): {resposta.text}"

        resultado = resposta.json()
        return (
            f"Previsao de churn: {resultado['churn']}, "
            f"Probabilidade: {resultado['probabilidade']}"
        )

    except requests.ConnectionError:
        return "Erro: nao foi possivel conectar na API. Verifique se api_http.py esta rodando na porta 5000."
    except requests.Timeout:
        return "Erro: a API demorou demais para responder (timeout de 10s)."
    except requests.RequestException as e:
        return f"Erro na requisicao HTTP: {str(e)}"

# =============================================
# Instrucoes do agente (politica TeleConnect)
# =============================================
instrucoes = """Voce e o agente de atendimento da TeleConnect, operadora de telecomunicacoes.

POLITICA DE CANCELAMENTO:
1. Canais: app, site ou central de atendimento. Cliente recebe protocolo na hora.
2. Contrato mensal (Month-to-month): pode ser cancelado a qualquer momento, sem multa.
3. Contratos anual (One year) e bienal (Two year): multa de 20% sobre mensalidades restantes.
4. Arrependimento: ate 7 dias apos contratacao nao paga multa, qualquer contrato.
5. Vigencia: cancelamento vale no fim do ciclo de faturamento. Sem reembolso proporcional.
6. Retencao: desconto de ate 20% por 3 meses ou migracao de contrato. Cliente nao obrigado a aceitar.
7. Debitos pendentes: nao impedem cancelamento, mas continuam devidos.

Quando receber dados de um cliente, use a ferramenta consultar_churn_api para verificar
o risco de churn antes de dar qualquer recomendacao."""

# =============================================
# CONFIGURACAO ADEQUADA
# tool_choice="required" -> forca o agente a usar a ferramenta
# tool_use_behavior="stop_on_first_tool" -> para apos a primeira execucao da tool
# =============================================
agente_adequado = Agent(
    name="Agente TeleConnect Adequado",
    instructions=instrucoes,
    tools=[consultar_churn_api],
    model=model,
    model_settings={"tool_choice": "required"},
    tool_use_behavior="stop_on_first_tool"
)

# =============================================
# CONFIGURACAO INADEQUADA (para comparacao)
# tool_choice="auto" -> agente decide se usa ou nao
# sem tool_use_behavior -> pode fazer loop de raciocinio
# =============================================
agente_inadequado = Agent(
    name="Agente TeleConnect Inadequado",
    instructions=instrucoes,
    tools=[consultar_churn_api],
    model=model,
    model_settings={"tool_choice": "auto"}
)

# =============================================
# Testes
# =============================================
async def main():
    entrada = (
        "Cliente com 3 meses de contrato mensal, paga R$89.90, "
        "tem internet fibra optica e nao tem suporte tecnico. "
        "Dados: tenure=3, Contract=Month-to-month, MonthlyCharges=89.90, "
        "InternetService=Fiber optic, TechSupport=No"
    )

    print("=" * 60)
    print("CONFIGURACAO ADEQUADA")
    print("tool_choice=required + tool_use_behavior=stop_on_first_tool")
    print("=" * 60)
    try:
        r1 = await Runner.run(agente_adequado, input=entrada)
        print(f"Resposta:\n{r1.final_output}\n")
    except Exception as e:
        print(f"Erro: {e}\n")

    await asyncio.sleep(10)

    print("=" * 60)
    print("CONFIGURACAO INADEQUADA")
    print("tool_choice=auto, sem tool_use_behavior")
    print("=" * 60)
    try:
        r2 = await Runner.run(agente_inadequado, input=entrada)
        print(f"Resposta:\n{r2.final_output}\n")
    except Exception as e:
        print(f"Erro: {e}\n")

if __name__ == "__main__":
    asyncio.run(main())