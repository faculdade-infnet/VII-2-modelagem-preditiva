import os

from dotenv import load_dotenv
from agents import (
    Agent, Runner, AsyncOpenAI,
    OpenAIChatCompletionsModel,
    set_tracing_disabled
)

# lê o .env e carrega a chave como variável de ambiente
load_dotenv()
api_key = os.getenv("GROQ_API_KEY")

# confere se a chave foi carregada, sem mostrar o valor dela
if api_key:
    print("Chave GROQ_API_KEY encontrada no .env")

    # desliga o tracing (ele mandaria os registros pra OpenAI)
    set_tracing_disabled(True)

    # cliente apontando pro Groq
    client = AsyncOpenAI(
        api_key=api_key,
        base_url="https://api.groq.com/openai/v1"
    )

    agent = Agent(
        name="Verificador",
        instructions="Responda apenas: Ambiente configurado com sucesso.",
        model=OpenAIChatCompletionsModel(
            model="openai/gpt-oss-20b",
            openai_client=client
        )
    )

    # se o agente responder, o SDK conseguiu usar a chave
    result = Runner.run_sync(agent, "Teste de ambiente")
    print("Resposta do agente:", result.final_output)
else:
    print("Chave GROQ_API_KEY NÃO encontrada no .env")
