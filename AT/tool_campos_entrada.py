"""
tool_campos_entrada.py - Exercicio 11
Ferramenta customizada com @function_tool e inputs tipados (Pydantic)
"""

import asyncio
import os
from typing import Optional
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from openai import AsyncOpenAI
from agents import Agent, Runner, OpenAIChatCompletionsModel, function_tool

# ===== Gestao segura de credenciais =====
load_dotenv()

# ===== Cliente Groq =====
client = AsyncOpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

model = OpenAIChatCompletionsModel(
    model="qwen/qwen3.8-27b",
    openai_client=client
)

# ===== Pydantic de ENTRADA — campos minimos pra previsao =====
class DadosClienteMinimo(BaseModel):
    tenure: int = Field(description="Meses como cliente")
    Contract: str = Field(description="Tipo de contrato: Month-to-month, One year ou Two year")
    MonthlyCharges: float = Field(description="Valor mensal em reais")
    InternetService: str = Field(description="Tipo de internet: DSL, Fiber optic ou No")
    TechSupport: str = Field(description="Tem suporte tecnico: Yes ou No")

# ===== Pydantic de SAIDA — mesmo esquema do Exercicio 10, com campos opcionais =====
class RespostaAgente(BaseModel):
    resposta_politica: Optional[str] = Field(default=None, description="Resposta sobre a politica de cancelamento, quando a pergunta for sobre a politica")
    categoria_risco: Optional[str] = Field(default=None, description="Risco do cliente cancelar: baixo, medio ou alto")
    recomendacao: Optional[str] = Field(default=None, description="Acao recomendada para o time de retencao")
    confianca: Optional[float] = Field(default=None, description="Confianca do agente na resposta, de 0 a 1")

# ===== Ferramenta customizada =====
@function_tool
def prever_churn(dados: DadosClienteMinimo) -> str:
    """Recebe os dados minimos de um cliente e retorna uma previsao simulada de risco de churn."""
    # Logica simulada baseada nos campos mais relevantes do dataset
    risco = 0

    # Contrato mensal e o maior fator de churn no dataset
    if dados.Contract == "Month-to-month":
        risco += 40
    elif dados.Contract == "One year":
        risco += 15
    else:
        risco += 5

    # Pouco tempo como cliente aumenta o risco
    if dados.tenure < 6:
        risco += 25
    elif dados.tenure < 12:
        risco += 15
    elif dados.tenure < 24:
        risco += 5

    # Valor mensal alto aumenta o risco
    if dados.MonthlyCharges > 80:
        risco += 15
    elif dados.MonthlyCharges > 50:
        risco += 5

    # Fibra optica tem mais churn no dataset
    if dados.InternetService == "Fiber optic":
        risco += 10

    # Sem suporte tecnico aumenta o risco
    if dados.TechSupport == "No":
        risco += 10

    if risco >= 60:
        categoria = "alto"
    elif risco >= 35:
        categoria = "medio"
    else:
        categoria = "baixo"

    return f"Previsao simulada — Risco: {categoria} (score: {risco}/100)"

# ===== Instrucoes do agente =====
instrucoes = """
Voce e o agente de atendimento da TeleConnect.

Voce tem duas funcoes:
1. Responder perguntas sobre a politica de cancelamento (use o campo resposta_politica)
2. Quando receber dados de um cliente, use a ferramenta prever_churn pra avaliar o risco
   e preencha os campos categoria_risco, recomendacao e confianca

Se a pergunta for sobre a politica, preencha apenas resposta_politica.
Se receber dados de cliente, use a ferramenta e preencha categoria_risco, recomendacao e confianca.
Se a pergunta nao estiver coberta, informe no campo resposta_politica.

POLITICA DE CANCELAMENTO DA TELECONNECT:

1. Canais: app, site ou central de atendimento. Protocolo na hora.
2. Contrato mensal (Month-to-month): sem multa.
3. Contratos anual e bienal: multa de 20% sobre mensalidades restantes.
4. Arrependimento: ate 7 dias, sem multa.
5. Vigencia: cancelamento vale no fim do ciclo. Sem reembolso proporcional.
6. Retencao: desconto de ate 20% por 3 meses ou migracao de contrato.
7. Debitos pendentes: nao impedem cancelamento, mas continuam devidos.
"""

# ===== Agente com ferramenta =====
agente = Agent(
    name="Agente TeleConnect",
    instructions=instrucoes,
    model=model,
    tools=[prever_churn]
)

# ===== Teste =====
async def main():
    # Teste 1: pergunta sobre politica (nao usa a ferramenta)
    print("=" * 60)
    print("TESTE 1: Pergunta sobre politica")
    print("=" * 60)
    r1 = await Runner.run(agente, input="Contrato mensal tem multa pra cancelar?")
    print(f"Resposta: {r1.final_output}\n")

    await asyncio.sleep(15)  # pausa pra evitar rate limit

    # Teste 2: dados de cliente (usa a ferramenta prever_churn)
    print("\n" + "=" * 60)
    print("TESTE 2: Previsao de churn com dados do cliente")
    print("=" * 60)
    r2 = await Runner.run(
        agente,
        input="Avalie o risco deste cliente: tenure=3, Contract=Month-to-month, "
              "MonthlyCharges=85.50, InternetService=Fiber optic, TechSupport=No"
    )
    print(r2.final_output)

if __name__ == "__main__":
    asyncio.run(main())