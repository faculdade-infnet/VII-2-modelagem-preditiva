import os
import asyncio
import time
from typing import Literal

from pydantic import BaseModel, Field

from agents import (
    Agent, Runner, AsyncOpenAI,
    OpenAIChatCompletionsModel,
    set_tracing_disabled
)

from dotenv import load_dotenv
load_dotenv()
api_key = os.getenv("GEMINI_KEY")

#print("API KEY: ", repr(api_key))

set_tracing_disabled(True)

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
GEMINI_MODEL = "gemini-3.5-flash"


def criar_modelo() -> OpenAIChatCompletionsModel:
    """Cria um modelo com um cliente novo.

    O AsyncOpenAI fica preso ao event loop em que fez a primeira requisição.
    Como Runner.run_sync usa um loop próprio e asyncio.run() cria outro,
    cada bloco usa o seu próprio cliente para evitar o erro 'Event loop is closed'.
    """
    client = AsyncOpenAI(api_key=api_key, base_url=GEMINI_BASE_URL)
    return OpenAIChatCompletionsModel(model=GEMINI_MODEL, openai_client=client)


# =============================================================================
# 0) EXEMPLO ORIGINAL — execução síncrona, saída em texto livre
# =============================================================================
def exemplo_original_sincrono():
    print("\n=== 0) Síncrono (Runner.run_sync) — texto livre ===")

    agent = Agent(
        name="Assistente",
        instructions="Responda em italiano.",
        model=criar_modelo()
    )

    result = Runner.run_sync(
        agent,
        "Explique, em no máximo 3 frases, as vantagens de usar modelos locais "
        "servidos via Ollama para uso com OpenAI Agents SDK."
    )
    print(result.final_output)


# =============================================================================
# 1) SAÍDA ESTRUTURADA com esquema Pydantic tipado
# =============================================================================
# O SDK converte a classe em JSON Schema, envia como response_format ao modelo
# e valida a resposta: result.final_output vira uma INSTÂNCIA da classe,
# não uma string.

class Vantagem(BaseModel):
    titulo: str = Field(description="Nome curto da vantagem")
    explicacao: str = Field(description="Explicação em uma frase")


class AnaliseTecnologia(BaseModel):
    tecnologia: str = Field(description="Nome da tecnologia analisada")
    resumo: str = Field(description="Resumo em até 2 frases")
    vantagens: list[Vantagem] = Field(description="De 2 a 4 vantagens principais")
    desvantagens: list[str] = Field(description="De 1 a 3 desvantagens")
    nivel_dificuldade: Literal["iniciante", "intermediario", "avancado"]
    nota_recomendacao: int = Field(description="Nota de 0 a 10")


def criar_agente_analista() -> Agent:
    return Agent(
        name="Analista de Tecnologia",
        instructions=(
            "Você é um analista técnico. Responda em português do Brasil, "
            "preenchendo todos os campos do esquema de saída."
        ),
        model=criar_modelo(),
        output_type=AnaliseTecnologia,   # <- esquema Pydantic tipado
    )


def imprimir_analise(analise: AnaliseTecnologia):
    print(f"Tecnologia: {analise.tecnologia}")
    print(f"Resumo:     {analise.resumo}")
    print(f"Dificuldade: {analise.nivel_dificuldade} | Nota: {analise.nota_recomendacao}/10")
    print("Vantagens:")
    for v in analise.vantagens:
        print(f"  + {v.titulo}: {v.explicacao}")
    print("Desvantagens:")
    for d in analise.desvantagens:
        print(f"  - {d}")


def exemplo_saida_estruturada():
    print("\n=== 1) Saída estruturada (Pydantic) — execução síncrona ===")

    agente = criar_agente_analista()
    result = Runner.run_sync(agente, "Analise o uso de modelos locais via Ollama com o OpenAI Agents SDK.")

    analise = result.final_output_as(AnaliseTecnologia)  # tipado para o editor/IDE
    imprimir_analise(analise)

    # Por ser um objeto Pydantic, dá para serializar direto em JSON:
    print("\nJSON gerado:")
    print(analise.model_dump_json(indent=2))


# =============================================================================
# 2) EXECUÇÃO ASSÍNCRONA com Runner.run + loop asyncio
# =============================================================================
async def exemplo_assincrono():
    print("\n=== 2) Assíncrono (Runner.run) — texto livre ===")

    tradutor = Agent(
        name="Tradutor",
        instructions="Traduza o texto recebido para inglês. Responda só com a tradução.",
        model=criar_modelo(),
    )

    # 2a) Uma única chamada com await
    result = await Runner.run(tradutor, "Agentes assíncronos não bloqueiam o programa.")
    print("Chamada única:", result.final_output)

    # 2b) Várias chamadas EM PARALELO com asyncio.gather
    frases = [
        "O loop de eventos coordena as tarefas.",
        "Enquanto uma requisição espera a rede, outra pode avançar.",
        "Isso reduz o tempo total de execução.",
    ]
    inicio = time.perf_counter()
    resultados = await asyncio.gather(*(Runner.run(tradutor, f) for f in frases))
    duracao = time.perf_counter() - inicio

    for original, r in zip(frases, resultados):
        print(f"  {original}  ->  {r.final_output}")
    
    print(f"({len(frases)} chamadas concorrentes em {duracao:.1f}s)")


# =============================================================================
# 3) AMBOS: assíncrono + saída estruturada, em paralelo
# =============================================================================
async def exemplo_assincrono_estruturado():
    print("\n=== 3) Assíncrono + saída estruturada (Pydantic) em paralelo ===")

    agente = criar_agente_analista()
    tecnologias = ["Ollama", "LangChain", "OpenAI Agents SDK"]

    resultados = await asyncio.gather(
        *(Runner.run(agente, f"Analise a tecnologia: {t}") for t in tecnologias),
        return_exceptions=True,  # uma falha não derruba as demais
    )

    analises: list[AnaliseTecnologia] = []
    for tec, r in zip(tecnologias, resultados):
        if isinstance(r, Exception):
            print(f"\n[{tec}] falhou: {type(r).__name__}: {r}")
            continue
        analise = r.final_output_as(AnaliseTecnologia)
        analises.append(analise)
        print(f"\n--- {tec} ---")
        imprimir_analise(analise)

    # Como os dados são tipados, dá para processá-los como objetos comuns:
    if analises:
        melhor = max(analises, key=lambda a: a.nota_recomendacao)
        print(f"\nMaior nota: {melhor.tecnologia} ({melhor.nota_recomendacao}/10)")


async def main_async():
    #await exemplo_assincrono()
    await exemplo_assincrono_estruturado()

if __name__ == "__main__":
    # Parte síncrona (cada run_sync gerencia o próprio loop)
    #exemplo_original_sincrono()
    #exemplo_saida_estruturada()

    # Parte assíncrona: um único loop asyncio para tudo
    asyncio.run(main_async())
