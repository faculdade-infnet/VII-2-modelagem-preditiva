from dotenv import load_dotenv
load_dotenv()   # carrega o GROQ_API_KEY e o OPENAI_AGENTS_DISABLE_TRACING do .env
import os
import sys
from pydantic import BaseModel, Field
from openai import AsyncOpenAI
from agents import Agent, Runner, OpenAIChatCompletionsModel
from primeiro_agente import instructions   # as instructions do agente do Exercício 4

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL = "openai/gpt-oss-20b"


# esquema Pydantic: o formato que o agente tem que preencher na resposta
class RespostaAgente(BaseModel):
    categoria_risco: str = Field(description="Risco do assinante cancelar: baixo, medio ou alto")
    recomendacao: str = Field(description="Ação recomendada para o time de retenção, em uma frase")
    confianca: float = Field(description="Confiança do agente na resposta, de 0 a 1")


def criar_modelo() -> OpenAIChatCompletionsModel:
    # cria o cliente apontando pro Groq (chave + url base) e o modelo
    client = AsyncOpenAI(api_key=os.getenv("GROQ_API_KEY"), base_url=GROQ_BASE_URL)
    return OpenAIChatCompletionsModel(model=GROQ_MODEL, openai_client=client)


# o mesmo agente do Exercício 4, agora com saída estruturada
agent = Agent(
    name="Assistente de cancelamento NeoStream",
    instructions=instructions + """
Quando receber dados de um assinante, avalie o risco dele cancelar a assinatura
e preencha todos os campos do esquema de saída:
- categoria_risco: baixo, medio ou alto
- recomendacao: o que o time de retenção deve fazer com esse assinante
- confianca: um número de 0 a 1 dizendo o quanto você tem certeza
""",
    model=criar_modelo(),
    output_type=RespostaAgente,   # <- esquema Pydantic tipado
)

if __name__ == "__main__":
    # se passar uma pergunta no terminal, usa ela; se não, usa a pergunta de exemplo
    if len(sys.argv) > 1:
        pergunta = sys.argv[1]
    else:
        pergunta = (
            "O assinante CLI-01830 está no plano premium há 3 meses, usa 2 horas por semana "
            "e fez 4 reclamações. Qual o risco dele cancelar e o que o time deve fazer?"
        )

    resultado = Runner.run_sync(agent, pergunta)
    resposta = resultado.final_output   # já é um objeto RespostaAgente, não um texto

    print("Usuário:", pergunta)
    print("categoria_risco:", resposta.categoria_risco)
    print("recomendacao:", resposta.recomendacao)
    print("confianca:", resposta.confianca)
