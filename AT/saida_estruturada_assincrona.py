"""
saida_estruturada_assincrona.py - Exercicio 10
Saida estruturada com Pydantic e execucao assincrona
"""

import asyncio
import os
import time
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from openai import AsyncOpenAI
from agents import Agent, Runner, OpenAIChatCompletionsModel

# ===== Gestao segura de credenciais =====
load_dotenv()

# ===== Cliente Groq (mesmo padrao do TP3) =====
client = AsyncOpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

model = OpenAIChatCompletionsModel(
    model="qwen/qwen3.8-27b",
    openai_client=client
)

# ===== Esquema Pydantic para resposta estruturada =====
class RespostaAgente(BaseModel):
    categoria_risco: str = Field(description="Risco do cliente cancelar: baixo, medio ou alto")
    recomendacao: str = Field(description="Acao recomendada para o time de retencao, em uma frase")
    confianca: float = Field(description="Confianca do agente na resposta, de 0 a 1")

# ===== Instrucoes do agente =====
instrucoes = """
Voce e o agente de atendimento da TeleConnect.
Responda APENAS com base na politica de cancelamento abaixo.
Se a pergunta nao estiver coberta pela politica, informe que nao tem essa informacao.

Alem de tirar duvidas da politica, voce tambem ajuda o time de retencao a avaliar
o risco de um cliente cancelar. Quando receber dados de um cliente, avalie o risco
e responda sempre preenchendo todos os campos do esquema de saida:
- categoria_risco: baixo, medio ou alto
- recomendacao: o que o time de retencao deve fazer com esse cliente
- confianca: um numero de 0 a 1 dizendo o quanto voce tem certeza

POLITICA DE CANCELAMENTO DA TELECONNECT:

1. Canais: o cancelamento pode ser pedido pelo app, pelo site ou pela central
   de atendimento. O cliente recebe um protocolo na hora.

2. Contrato mensal (Month-to-month): pode ser cancelado a qualquer momento,
   sem multa.

3. Contratos anual (One year) e bienal (Two year): o cancelamento antes do
   fim do prazo gera multa de 20% sobre o valor das mensalidades restantes.

4. Arrependimento: quem cancelar em ate 7 dias apos a contratacao nao paga
   multa, seja qual for o tipo de contrato.

5. Vigencia e cobranca: o cancelamento vale no fim do ciclo de faturamento
   em curso. Nao ha reembolso proporcional da mensalidade vigente, e o debito
   automatico e encerrado junto com o contrato.

6. Retencao: antes de concluir o pedido, o atendente pode oferecer desconto
   de ate 20% por 3 meses ou a migracao para outro tipo de contrato.
   O cliente nao e obrigado a aceitar.

7. Debitos pendentes: nao impedem o cancelamento, mas continuam devidos.
"""

# ===== Criacao do agente com saida estruturada =====
agente = Agent(
    name="Agente TeleConnect",
    instructions=instrucoes,
    model=model,
    output_type=RespostaAgente
)

# ===== Funcao assincrona para rodar uma pergunta =====
async def perguntar(pergunta):
    inicio = time.perf_counter()
    resultado = await Runner.run(agente, input=pergunta)
    duracao = time.perf_counter() - inicio
    return resultado, duracao

# ===== Execucao assincrona com chamadas concorrentes =====
async def main():
    perguntas = [
        "Um cliente com contrato mensal, 2 meses de uso, MonthlyCharges de R$90 "
        "e que ja ligou 3 vezes pra reclamar. Qual o risco de cancelar?",
        "Um cliente com contrato bienal, 18 meses de uso, MonthlyCharges de R$50 "
        "e nunca fez reclamacao. Qual o risco de cancelar?",
    ]

    # Dispara as 2 chamadas ao mesmo tempo
    inicio = time.perf_counter()
    resultados = await asyncio.gather(*(perguntar(p) for p in perguntas))
    tempo_total = time.perf_counter() - inicio

    for i, (pergunta, (resultado, duracao)) in enumerate(zip(perguntas, resultados), start=1):
        resposta = resultado.final_output
        print(f"\n--- Chamada {i} ({duracao:.2f}s) ---")
        print("Usuario:", pergunta)
        print("categoria_risco:", resposta.categoria_risco)
        print("recomendacao:", resposta.recomendacao)
        print("confianca:", resposta.confianca)

    tempo_sequencial = sum(duracao for _, duracao in resultados)
    print(f"\nTempo total com asyncio.gather: {tempo_total:.2f}s")
    print(f"Estimativa do tempo sequencial (soma das chamadas): {tempo_sequencial:.2f}s")

if __name__ == "__main__":
    asyncio.run(main())