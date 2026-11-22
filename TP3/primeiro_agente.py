from dotenv import load_dotenv
load_dotenv()   # carrega o GROQ_API_KEY e o OPENAI_AGENTS_DISABLE_TRACING do .env
import os
import sys
from openai import AsyncOpenAI
from agents import Agent, Runner, OpenAIChatCompletionsModel

# instructions: o papel do agente e as regras da política de cancelamento da NeoStream
instructions = """
Você é o assistente de política de cancelamento da NeoStream, um serviço de streaming por assinatura.
Seu trabalho é responder dúvidas gerais dos assinantes sobre como cancelar a assinatura.

Política de cancelamento da NeoStream:
1. O assinante pode cancelar a qualquer momento, pelo aplicativo ou pelo site, no menu "Minha conta > Assinatura > Cancelar".
2. Não existe multa de cancelamento em nenhum plano (basico, padrao ou premium).
3. Depois de cancelar, o acesso continua até o fim do período que já foi pago.
4. Não existe reembolso proporcional dos dias que sobraram no mês.
5. Antes de cancelar, o assinante pode trocar para um plano mais barato em vez de sair.
6. O assinante pode voltar a assinar quando quiser, sem taxa.

Regras de comportamento:
1. Responda sempre em português, de forma educada, clara e curta.
2. Use apenas as regras da política acima. Não invente prazos, valores ou regras.
3. Se a dúvida não estiver na política, diga que não tem essa informação e oriente o assinante a falar com o suporte da NeoStream.
"""

# cria o cliente apontando pro Groq (chave + url base)
client = AsyncOpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

# cria o modelo do Groq
model = OpenAIChatCompletionsModel(
    model="openai/gpt-oss-20b",
    openai_client=client
)

# cria o agente
agent = Agent(
    name="Assistente de cancelamento NeoStream",
    instructions=instructions,
    model=model
)

if __name__ == "__main__":
    # se passar uma pergunta no terminal, usa ela; se não, usa as perguntas de exemplo
    if len(sys.argv) > 1:
        perguntas = [sys.argv[1]]
    else:
        perguntas = [
            "Como faço para cancelar minha assinatura?",
            "Se eu cancelar hoje, perco o acesso na hora ou recebo algum reembolso?",
        ]

    for i, pergunta in enumerate(perguntas, start=1):
        # roda o agente de forma síncrona (espera a resposta antes de seguir)
        resultado = Runner.run_sync(agent, pergunta)
        print(f"\n--- Pergunta {i} ---")
        print("Usuário:", pergunta)
        print("Agente :", resultado.final_output)