"""
config_agente.py - Exercicio 9
Primeiro agente funcional com memoria de curto prazo
Politica de cancelamento da TeleConnect
"""

import asyncio
import os
from dotenv import load_dotenv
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
    model="openai/gpt-oss-20b",
    openai_client=client
)

# ===== Instrucoes do agente (politica de cancelamento) =====
instrucoes = """
Voce e o agente de atendimento da TeleConnect.
Responda APENAS com base na politica de cancelamento abaixo.
Se a pergunta nao estiver coberta pela politica, informe que nao tem essa informacao.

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

# ===== Criacao do agente =====
agente = Agent(
    name="Agente TeleConnect",
    instructions=instrucoes,
    model=model
)

# ===== Execucao com memoria de curto prazo (historico manual) =====
async def main():
    # Historico da conversa — simula o Session reenviando mensagens anteriores
    historico = []

    # --- Primeira pergunta ---
    print("=" * 60)
    print("PERGUNTA 1: Quais sao os canais pra pedir cancelamento?")
    print("=" * 60)
    pergunta1 = "Quais sao os canais pra pedir cancelamento?"
    historico.append({"role": "user", "content": pergunta1})
    resultado1 = await Runner.run(agente, input=historico)
    print(resultado1.final_output)
    historico.append({"role": "assistant", "content": resultado1.final_output})

    # --- Segunda pergunta ---
    print("\n" + "=" * 60)
    print("PERGUNTA 2: E se o contrato for mensal, tem multa?")
    print("=" * 60)
    pergunta2 = "E se o contrato for mensal, tem multa?"
    historico.append({"role": "user", "content": pergunta2})
    resultado2 = await Runner.run(agente, input=historico)
    print(resultado2.final_output)
    historico.append({"role": "assistant", "content": resultado2.final_output})

    # --- Terceira pergunta (testa continuidade / memoria) ---
    print("\n" + "=" * 60)
    print("PERGUNTA 3: E se for anual? (referencia a pergunta anterior)")
    print("=" * 60)
    pergunta3 = "E se for anual?"
    historico.append({"role": "user", "content": pergunta3})
    resultado3 = await Runner.run(agente, input=historico)
    print(resultado3.final_output)
    historico.append({"role": "assistant", "content": resultado3.final_output})

if __name__ == "__main__":
    asyncio.run(main())