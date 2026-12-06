"""
Aula 13 — Ferramentas hospedadas (hosted tools) no OpenAI Agents SDK
====================================================================

Demonstra, com execução assíncrona e saídas tipadas com Pydantic:
  1) WebSearchTool        — busca na web
  2) FileSearchTool       — busca em arquivos indexados num vector store
  3) ImageGenerationTool  — geração de imagens
  4) CodeInterpreterTool  — execução de código Python num sandbox

Essas ferramentas são executadas nos servidores da OpenAI e só existem na
Responses API. Por isso usam OpenAIResponsesModel e exigem OPENAI_API_KEY
(com créditos pré-pagos). Não funcionam pelo endpoint compatível do Gemini.
As ferramentas customizadas com @function_tool estão na Aula 12.

Uso:
  python Aula13-hosted_tools.py          # roda tudo
  python Aula13-hosted_tools.py 1 4      # roda só as seções escolhidas

.env esperado:
  OPENAI_API_KEY=...
"""

import os
import sys
import base64
import asyncio
import tempfile
from pathlib import Path

from pydantic import BaseModel, Field

from agents import (
    Agent, Runner, AsyncOpenAI,
    OpenAIResponsesModel, ModelSettings,
    WebSearchTool, FileSearchTool, ImageGenerationTool, CodeInterpreterTool,
    ToolCallItem,
    set_tracing_disabled,
)

from dotenv import load_dotenv
load_dotenv()

OPENAI_KEY = os.getenv("OPENAI_API_KEY")

set_tracing_disabled(True)

OPENAI_MODEL = "gpt-4o-mini"


def criar_modelo_openai() -> OpenAIResponsesModel:
    """Modelo OpenAI via Responses API — obrigatório para ferramentas hospedadas.

    Um cliente novo por chamada: o AsyncOpenAI fica preso ao event loop em que
    fez a primeira requisição.
    """
    client = AsyncOpenAI(api_key=OPENAI_KEY)
    return OpenAIResponsesModel(model=OPENAI_MODEL, openai_client=client)


# -----------------------------------------------------------------------------
# Utilitário: lista as ferramentas que o agente chamou durante a execução
# -----------------------------------------------------------------------------
def ferramentas_chamadas(result) -> list[str]:
    nomes = []
    for item in result.new_items:
        if isinstance(item, ToolCallItem):
            raw = item.raw_item
            if isinstance(raw, dict):
                nomes.append(raw.get("type", "?"))
            else:
                # hosted tools não têm .name; o tipo identifica a ferramenta
                nomes.append(getattr(raw, "type", "?"))
    return nomes



# ---- 1) WebSearchTool -------------------------------------------------------
class Noticia(BaseModel):
    titulo: str
    fonte: str
    url: str


class ResumoNoticias(BaseModel):
    tema: str
    noticias: list[Noticia] = Field(description="De 2 a 4 notícias recentes")
    sintese: str = Field(description="Síntese em até 3 frases")


async def exemplo_web_search():
    print("\n=== 1) WebSearchTool ===")
    agente = Agent(
        name="Pesquisador Web",
        instructions="Pesquise na web e responda em português do Brasil, citando fontes reais.",
        model=criar_modelo_openai(),
        tools=[WebSearchTool(
            user_location={"type": "approximate", "country": "BR", "city": "São Paulo"},
            search_context_size="low",
        )],
        model_settings=ModelSettings(tool_choice="required"),  # força a busca
        output_type=ResumoNoticias,  # hosted tool + saída Pydantic
    )
    r = await Runner.run(agente, "Quais as novidades mais recentes sobre o OpenAI Agents SDK?")
    print("Ferramentas chamadas:", ferramentas_chamadas(r))
    print(r.final_output_as(ResumoNoticias).model_dump_json(indent=2))


# ---- 2) FileSearchTool ------------------------------------------------------
TEXTO_APOSTILA = """\
Apostila — Agentes de IA

Aula 10: Introdução ao OpenAI Agents SDK. Agentes são compostos por instruções,
modelo e ferramentas. Runner.run_sync executa de forma síncrona.

Aula 11: Saída estruturada com Pydantic (output_type) e execução assíncrona com
Runner.run e asyncio.gather.

Aula 12: Ferramentas customizadas. @function_tool transforma funções Python em ferramentas.
tool_choice e tool_use_behavior controlam o uso das ferramentas.

Aula 13: Ferramentas hospedadas como
WebSearchTool, FileSearchTool, ImageGenerationTool e CodeInterpreterTool rodam
nos servidores da OpenAI.

Avaliação: projeto final entregue na Aula 16, com peso 60% da nota.
"""


async def exemplo_file_search():
    print("\n=== 2) FileSearchTool ===")
    client = AsyncOpenAI(api_key=OPENAI_KEY)

    # 1. Cria um vector store e indexa um arquivo
    caminho = Path(tempfile.gettempdir()) / "apostila_agentes.txt"
    caminho.write_text(TEXTO_APOSTILA, encoding="utf-8")

    vs = await client.vector_stores.create(name="apostila-agentes-aula13")
    try:
        with caminho.open("rb") as f:
            arq = await client.vector_stores.files.upload_and_poll(vector_store_id=vs.id, file=f)
        print(f"Vector store {vs.id} criado; arquivo indexado: {arq.status}")

        # 2. Agente que consulta o vector store
        agente = Agent(
            name="Monitor da Disciplina",
            instructions="Responda em português usando SOMENTE a apostila. Se não estiver lá, diga que não sabe.",
            model=criar_modelo_openai(),
            tools=[FileSearchTool(
                vector_store_ids=[vs.id],
                max_num_results=3,
                include_search_results=True,
            )],
        )
        r = await Runner.run(agente, "Quando é entregue o projeto final e quanto ele vale?")
        print("Ferramentas chamadas:", ferramentas_chamadas(r))
        print("Resposta:", r.final_output)
    finally:
        # 3. Limpeza dos recursos criados na conta
        await client.vector_stores.delete(vs.id)
        caminho.unlink(missing_ok=True)
        print("Vector store removido.")


# ---- 3) ImageGenerationTool -------------------------------------------------
async def exemplo_image_generation():
    print("\n=== 3) ImageGenerationTool ===")
    agente = Agent(
        name="Ilustrador",
        instructions="Gere a imagem pedida e descreva-a em uma frase em português.",
        model=criar_modelo_openai(),
        tools=[ImageGenerationTool(
            tool_config={"type": "image_generation", "quality": "low", "size": "1024x1024"},
        )],
    )
    r = await Runner.run(agente, "Um robô simpático estudando Python numa biblioteca, estilo aquarela.")
    print("Ferramentas chamadas:", ferramentas_chamadas(r))
    print("Resposta:", r.final_output)

    # A imagem volta em base64 no item da chamada da ferramenta
    for item in r.new_items:
        raw = getattr(item, "raw_item", None)
        if isinstance(item, ToolCallItem) and getattr(raw, "type", None) == "image_generation_call":
            if raw.result:
                destino = Path("imagem_gerada.png")
                destino.write_bytes(base64.b64decode(raw.result))
                print(f"Imagem salva em {destino.resolve()}")


# ---- 4) CodeInterpreterTool -------------------------------------------------
class ResultadoCalculo(BaseModel):
    pergunta: str
    resposta: float
    metodo: str = Field(description="Como o cálculo foi feito, em uma frase")


async def exemplo_code_interpreter():
    print("\n=== 4) CodeInterpreterTool ===")
    agente = Agent(
        name="Matemático",
        instructions="Sempre execute código Python para calcular. Responda em português.",
        model=criar_modelo_openai(),
        tools=[CodeInterpreterTool(
            tool_config={"type": "code_interpreter", "container": {"type": "auto"}},
        )],
        output_type=ResultadoCalculo,
    )
    r = await Runner.run(agente, "Qual é a soma dos 100 primeiros números primos?")
    print("Ferramentas chamadas:", ferramentas_chamadas(r))

    # Mostra o código que o modelo executou no sandbox
    for item in r.new_items:
        raw = getattr(item, "raw_item", None)
        if isinstance(item, ToolCallItem) and getattr(raw, "type", None) == "code_interpreter_call":
            print("Código executado:\n" + (raw.code or "").strip())

    print(r.final_output_as(ResultadoCalculo).model_dump_json(indent=2))


# =============================================================================
# Execução
# =============================================================================
SECOES = {
    "1": exemplo_web_search,
    "2": exemplo_file_search,
    "3": exemplo_image_generation,
    "4": exemplo_code_interpreter,
}


async def main_async(escolhidas: list[str]):
    if not OPENAI_KEY:
        print("Defina OPENAI_API_KEY no .env (ferramentas hospedadas exigem a Responses API da OpenAI).")
        return
    for chave in escolhidas:
        try:
            await SECOES[chave]()
        except Exception as e:  # uma seção com erro não interrompe as demais
            print(f"\n[{chave}] erro: {type(e).__name__}: {e}")


if __name__ == "__main__":
    escolhidas = [a for a in sys.argv[1:] if a in SECOES] or list(SECOES)
    asyncio.run(main_async(escolhidas))
