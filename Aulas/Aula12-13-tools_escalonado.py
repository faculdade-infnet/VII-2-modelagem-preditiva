"""
Aula 12 — Ferramentas (tools) no OpenAI Agents SDK
==================================================

Demonstra:
  1) Ferramentas customizadas com @function_tool, execução ASSÍNCRONA e
     tipagem Pydantic (nos argumentos, no retorno e na saída do agente)
  2) tool_choice      -> "auto" | "required" | "none" | "<nome_da_ferramenta>"
  3) tool_use_behavior -> "run_llm_again" | "stop_on_first_tool" |
                          StopAtTools | função customizada

Todas as seções usam o Gemini pela API compatível com Chat Completions
(OpenAIChatCompletionsModel), como nas aulas anteriores. Ferramentas criadas
com @function_tool funcionam com qualquer provedor que suporte function calling.
As ferramentas hospedadas da OpenAI estão na Aula 13.

Uso:
  python Aula12-tools_asyncio_pydantic.py            # roda tudo
  python Aula12-tools_asyncio_pydantic.py 1 3        # roda só as seções escolhidas

.env esperado:
  GEMINI_KEY=...
"""

import os
import sys
import json
import asyncio
import time
from typing import Any, Literal

from pydantic import BaseModel, Field

from agents import (
    Agent, Runner, AsyncOpenAI,
    OpenAIChatCompletionsModel,
    ModelSettings, RunContextWrapper,
    function_tool, FunctionToolResult, ToolsToFinalOutputResult, StopAtTools,
    ToolCallItem,
    set_tracing_disabled,
)

from dotenv import load_dotenv
load_dotenv()

GEMINI_KEY = os.getenv("GEMINI_KEY")

set_tracing_disabled(True)

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
GEMINI_MODEL = "gemini-3.5-flash"

# -----------------------------------------------------------------------------
# Pausas para evitar erro de rate limit (HTTP 429) na API do modelo
# -----------------------------------------------------------------------------
# Cada Runner.run pode fazer VÁRIAS requisições ao modelo (uma por rodada de
# ferramentas). Por isso:
#   * execuções "paralelas" começam escalonadas (PAUSA_ENTRE_RUNS segundos entre
#     o início de cada uma) — continuam concorrentes, mas sem disparar tudo junto;
#   * há uma pausa maior entre blocos de execuções e entre seções.
# Ajuste no .env conforme a cota do seu plano (a gratuita do Gemini é baixa).
PAUSA_ENTRE_RUNS = float(os.getenv("PAUSA_ENTRE_RUNS", "6"))
PAUSA_ENTRE_BLOCOS = float(os.getenv("PAUSA_ENTRE_BLOCOS", "16"))

def criar_modelo() -> OpenAIChatCompletionsModel:
    """Modelo Gemini (Chat Completions) para as ferramentas customizadas.

    Um cliente novo por chamada: o AsyncOpenAI fica preso ao event loop em que
    fez a primeira requisição.
    """
    client = AsyncOpenAI(api_key=GEMINI_KEY, base_url=GEMINI_BASE_URL)
    return OpenAIChatCompletionsModel(model=GEMINI_MODEL, openai_client=client)


# -----------------------------------------------------------------------------
# Utilitário: lista as ferramentas que o agente chamou durante a execução
# -----------------------------------------------------------------------------
async def pausar(segundos: float, motivo: str = ""):
    if segundos > 0:
        print(f"  ... aguardando {segundos:.0f}s{' (' + motivo + ')' if motivo else ''}")
        await asyncio.sleep(segundos)


async def run_escalonado(ordem: int, agente: Agent, entrada: str, **kwargs):
    """Runner.run com início atrasado em ordem * PAUSA_ENTRE_RUNS segundos.

    Usado dentro de asyncio.gather: as execuções seguem concorrentes, mas as
    requisições chegam espaçadas à API.
    """
    await asyncio.sleep(ordem * PAUSA_ENTRE_RUNS)
    return await Runner.run(agente, entrada, **kwargs)


def ferramentas_chamadas(result) -> list[str]:
    nomes = []
    for item in result.new_items:
        if isinstance(item, ToolCallItem):
            raw = item.raw_item
            if isinstance(raw, dict):
                nomes.append(raw.get("name") or raw.get("type", "?"))
            else:
                nomes.append(getattr(raw, "name", None) or getattr(raw, "type", "?"))
    return nomes


# =============================================================================
# 1) FERRAMENTAS CUSTOMIZADAS com @function_tool + async + Pydantic
# =============================================================================
# O decorador @function_tool:
#   * lê a assinatura da função e gera o JSON Schema dos argumentos
#     (inclusive de modelos Pydantic aninhados);
#   * usa a docstring como descrição da ferramenta e de cada argumento;
#   * aceita funções sync ou async — as async são aguardadas pelo Runner,
#     então várias ferramentas podem rodar concorrentemente;
#   * valida os argumentos enviados pelo LLM antes de chamar a função.

# ---- Tipos de ENTRADA das ferramentas ---------------------------------------
class ConsultaClima(BaseModel):
    cidade: str = Field(description="Nome da cidade, ex.: 'Recife'")
    unidade: Literal["C", "F"] = Field(description="Celsius (C) ou Fahrenheit (F)")


# ---- Tipos de SAÍDA das ferramentas -----------------------------------------
class Clima(BaseModel):
    cidade: str
    temperatura: float
    unidade: Literal["C", "F"]
    condicao: str


class Conversao(BaseModel):
    valor_original: float
    moeda_origem: str
    valor_convertido: float
    moeda_destino: str
    taxa: float


# ---- Contexto local (NÃO é enviado ao LLM; só as ferramentas o enxergam) ----
class ContextoUsuario(BaseModel):
    nome: str
    plano: Literal["gratis", "premium"]


# ---- Dados simulados ---------------------------------------------------------
_CLIMA_FAKE = {
    "recife": (31.0, "ensolarado"),
    "são paulo": (19.0, "garoa"),
    "sao paulo": (19.0, "garoa"),
    "curitiba": (12.0, "nublado"),
    "lisboa": (22.0, "céu limpo"),
}
_TAXAS = {("BRL", "USD"): 0.18, ("BRL", "EUR"): 0.16, ("USD", "BRL"): 5.55, ("EUR", "BRL"): 6.25}


@function_tool
async def obter_clima(consulta: ConsultaClima) -> Clima:
    """Consulta o clima atual de uma cidade.

    Args:
        consulta: Cidade e unidade de temperatura desejada.
    """
    await asyncio.sleep(1)  # simula latência de rede (I/O não bloqueante)
    temp_c, condicao = _CLIMA_FAKE.get(consulta.cidade.lower(), (25.0, "parcialmente nublado"))
    temp = temp_c if consulta.unidade == "C" else temp_c * 9 / 5 + 32
    return Clima(cidade=consulta.cidade, temperatura=round(temp, 1),
                 unidade=consulta.unidade, condicao=condicao)


@function_tool
async def converter_moeda(
    valor: float,
    moeda_origem: Literal["BRL", "USD", "EUR"],
    moeda_destino: Literal["BRL", "USD", "EUR"],
) -> Conversao:
    """Converte um valor entre moedas usando a cotação do dia.

    Args:
        valor: Quantia a converter.
        moeda_origem: Código ISO da moeda de origem.
        moeda_destino: Código ISO da moeda de destino.
    """
    await asyncio.sleep(1)
    taxa = 1.0 if moeda_origem == moeda_destino else _TAXAS.get((moeda_origem, moeda_destino), 1.0)
    return Conversao(valor_original=valor, moeda_origem=moeda_origem,
                     valor_convertido=round(valor * taxa, 2),
                     moeda_destino=moeda_destino, taxa=taxa)


@function_tool(name_override="saudacao_personalizada")
async def saudar(ctx: RunContextWrapper[ContextoUsuario]) -> str:
    """Retorna uma saudação para o usuário logado (dados vêm do contexto local)."""
    u = ctx.context
    extra = " Você tem acesso a roteiros detalhados." if u.plano == "premium" else ""
    return f"Olá, {u.nome}!{extra}"


# ---- Saída estruturada do AGENTE --------------------------------------------
class RecomendacaoViagem(BaseModel):
    cidade: str
    clima_resumo: str = Field(description="Temperatura e condição, em uma frase")
    orcamento_convertido: str = Field(description="Valor convertido com a moeda, ex.: 'EUR 160.00'")
    levar_guarda_chuva: bool
    dica: str = Field(description="Uma dica curta de viagem")


def criar_agente_viagem() -> Agent[ContextoUsuario]:
    return Agent[ContextoUsuario](
        name="Assistente de Viagem",
        instructions=(
            "Você é um assistente de viagem. Responda em português do Brasil. "
            "Use as ferramentas para obter clima e converter valores; nunca invente esses dados. "
            "Comece cumprimentando o usuário com a ferramenta de saudação."
        ),
        model=criar_modelo(),
        tools=[obter_clima, converter_moeda, saudar],
        output_type=RecomendacaoViagem,
    )


async def exemplo_function_tools():
    print("\n=== 1) @function_tool + async + Pydantic ===")

    # O SDK expõe o esquema gerado — é exatamente o que o LLM recebe:
    print("Esquema JSON gerado para 'obter_clima':")
    print(json.dumps(obter_clima.params_json_schema, indent=2, ensure_ascii=False))

    agente = criar_agente_viagem()
    contexto = ContextoUsuario(nome="Ana", plano="premium")

    pedidos = [
        "Vou para Lisboa com 1000 reais. Como está o clima e quanto dá em euros?",
        "Vou para Curitiba e tenho 200 dólares. Clima e valor em reais?",
    ]

    inicio = time.perf_counter()
    resultados = await asyncio.gather(
        *(run_escalonado(i, agente, p, context=contexto) for i, p in enumerate(pedidos)),
        return_exceptions=True,
    )
    print(f"\n({len(pedidos)} execuções concorrentes em {time.perf_counter() - inicio:.1f}s, "
          f"incluindo {PAUSA_ENTRE_RUNS * (len(pedidos) - 1):.0f}s de escalonamento)")

    for pedido, r in zip(pedidos, resultados):
        print(f"\n> {pedido}")
        if isinstance(r, Exception):
            print(f"  falhou: {type(r).__name__}: {r}")
            continue
        print("  Ferramentas chamadas:", ferramentas_chamadas(r))
        rec = r.final_output_as(RecomendacaoViagem)
        print(rec.model_dump_json(indent=2))


# =============================================================================
# 2) tool_choice — QUANDO o modelo deve usar ferramentas
# =============================================================================
#   "auto"      -> o modelo decide (padrão)
#   "required"  -> o modelo é obrigado a chamar alguma ferramenta
#   "none"      -> o modelo não pode chamar ferramentas
#   "<nome>"    -> o modelo é obrigado a chamar ESSA ferramenta
#
# Após uma chamada de ferramenta, o SDK volta tool_choice para "auto"
# (Agent.reset_tool_choice=True), evitando um loop infinito de chamadas
# quando se usa "required" ou um nome específico.

async def exemplo_tool_choice():
    print("\n=== 2) tool_choice ===")

    pergunta = "Oi! Tudo bem? Me conta uma curiosidade sobre Recife."
    opcoes = ["auto", "required", "none", "obter_clima"]

    def agente_com(choice: str) -> Agent:
        return Agent(
            name=f"Agente tool_choice={choice}",
            instructions="Responda em português, em no máximo 2 frases.",
            model=criar_modelo(),
            tools=[obter_clima, converter_moeda],
            model_settings=ModelSettings(tool_choice=choice),
        )

    resultados = await asyncio.gather(
        *(run_escalonado(i, agente_com(c), pergunta) for i, c in enumerate(opcoes)),
        return_exceptions=True,
    )

    for choice, r in zip(opcoes, resultados):
        print(f"\n[tool_choice={choice!r}]")
        if isinstance(r, Exception):
            print(f"  falhou: {type(r).__name__}: {r}")
            continue
        print("  Ferramentas chamadas:", ferramentas_chamadas(r) or "nenhuma")
        print("  Resposta:", r.final_output)


# =============================================================================
# 3) tool_use_behavior — O QUE ACONTECE depois que a ferramenta roda
# =============================================================================
#   "run_llm_again"       -> (padrão) o resultado volta ao LLM, que escreve a resposta
#   "stop_on_first_tool"  -> a saída da 1ª ferramenta vira a resposta final (sem 2ª ida ao LLM)
#   StopAtTools(...)      -> para só se uma das ferramentas listadas for chamada
#   função customizada    -> você inspeciona os resultados e decide se para

def decidir_pelo_clima(
    ctx: RunContextWrapper[Any], resultados: list[FunctionToolResult]
) -> ToolsToFinalOutputResult:
    """Se fizer calor (>= 28 °C), encerra com um alerta próprio; senão, devolve ao LLM."""
    for r in resultados:
        # r.output é o retorno ORIGINAL da função (aqui, um objeto Clima)
        if isinstance(r.output, Clima) and r.output.unidade == "C" and r.output.temperatura >= 28:
            return ToolsToFinalOutputResult(
                is_final_output=True,
                final_output=f"ALERTA DE CALOR em {r.output.cidade}: {r.output.temperatura} °C. Hidrate-se!",
            )
    return ToolsToFinalOutputResult(is_final_output=False, final_output=None)


async def exemplo_tool_use_behavior():
    print("\n=== 3) tool_use_behavior ===")

    comportamentos: dict[str, Any] = {
        "run_llm_again": "run_llm_again",
        "stop_on_first_tool": "stop_on_first_tool",
        "StopAtTools([converter_moeda])": StopAtTools(stop_at_tool_names=["converter_moeda"]),
        "função customizada": decidir_pelo_clima,
    }

    casos = [
        "Qual o clima em Recife em Celsius?",
        "Qual o clima em Curitiba em Celsius?",
    ]

    for n, (rotulo, comportamento) in enumerate(comportamentos.items()):
        if n > 0:
            await pausar(PAUSA_ENTRE_BLOCOS, "próximo tool_use_behavior")
        agente = Agent(
            name=f"Agente {rotulo}",
            instructions="Responda em português, em uma frase. Use as ferramentas disponíveis.",
            model=criar_modelo(),
            tools=[obter_clima, converter_moeda],
            tool_use_behavior=comportamento,
        )
        resultados = await asyncio.gather(
            *(run_escalonado(i, agente, c) for i, c in enumerate(casos)), return_exceptions=True
        )

        print(f"\n[tool_use_behavior = {rotulo}]")
        for caso, r in zip(casos, resultados):
            if isinstance(r, Exception):
                print(f"  {caso} -> falhou: {type(r).__name__}: {r}")
                continue
            saida = r.final_output
            # Com stop_on_first_tool, a saída final é o objeto Pydantic devolvido pela ferramenta!
            print(f"  {caso}")
            print(f"    tipo da saída: {type(saida).__name__} | ferramentas: {ferramentas_chamadas(r)}")
            print(f"    saída: {saida}")


# =============================================================================
# Execução
# =============================================================================
SECOES = {
    "1": exemplo_function_tools,
    "2": exemplo_tool_choice,
    "3": exemplo_tool_use_behavior,
}


async def main_async(escolhidas: list[str]):
    for n, chave in enumerate(escolhidas):
        if n > 0:
            await pausar(PAUSA_ENTRE_BLOCOS, "próxima seção")
        if not GEMINI_KEY:
            print(f"\n[{chave}] pulada: defina GEMINI_KEY.")
            continue
        try:
            await SECOES[chave]()
        except Exception as e:  # uma seção com erro não interrompe as demais
            print(f"\n[{chave}] erro: {type(e).__name__}: {e}")


if __name__ == "__main__":
    args = sys.argv[1:]
    escolhidas = [a for a in args if a in SECOES] or list(SECOES)
    asyncio.run(main_async(escolhidas))
