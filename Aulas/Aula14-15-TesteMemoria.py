"""
Exemplos de memória com o OpenAI Agents SDK usando o Gemini (endpoint compatível com OpenAI).

1. Memória de curto prazo   -> Session em memória (SQLiteSession sem arquivo)
2. Persistência de conversa -> SQLiteSession gravando em arquivo (sobrevive entre execuções)
3. Memória de longo prazo   -> fatos estruturados numa tabela SQLite, gravados por uma tool
                               e recuperados nas instruções dinâmicas do agente

Uso:
    python TesteGemini.py            # roda as três demonstrações
    python TesteGemini.py curto      # só a memória de curto prazo
    python TesteGemini.py persistente
    python TesteGemini.py longo
    python TesteGemini.py chat       # conversa interativa com sessão persistente + memória longa
    python TesteGemini.py limpar     # apaga os bancos de dados de exemplo
"""

import asyncio
import os
import sqlite3
import sys
from dataclasses import dataclass
from datetime import datetime

from dotenv import load_dotenv

from agents import (
    Agent,
    AsyncOpenAI,
    OpenAIChatCompletionsModel,
    RunContextWrapper,
    Runner,
    SQLiteSession,
    function_tool,
    set_tracing_disabled,
)

load_dotenv()
api_key = os.getenv("GEMINI_KEY")
if not api_key:
    sys.exit("Defina GEMINI_KEY no arquivo .env")

set_tracing_disabled(True)

client = AsyncOpenAI(
    api_key=api_key,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)
modelo = OpenAIChatCompletionsModel(model="gemini-3.5-flash", openai_client=client)

ARQUIVO_SESSOES = "conversas.db"  # histórico das conversas (SQLiteSession)
ARQUIVO_MEMORIA = "memoria_longo_prazo.db"  # fatos estruturados do usuário


# ---------------------------------------------------------------------------
# Memória de longo prazo estruturada
# ---------------------------------------------------------------------------
class MemoriaLongoPrazo:
    """Guarda fatos sobre o usuário como (categoria, chave, valor) num SQLite.

    Diferente da Session, que guarda o histórico bruto de mensagens, aqui só
    ficam fatos destilados, que valem para qualquer conversa futura.
    """

    def __init__(self, caminho: str = ARQUIVO_MEMORIA):
        self.caminho = caminho
        with sqlite3.connect(self.caminho) as con:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS memorias (
                    usuario_id    TEXT NOT NULL,
                    categoria     TEXT NOT NULL,
                    chave         TEXT NOT NULL,
                    valor         TEXT NOT NULL,
                    atualizado_em TEXT NOT NULL,
                    PRIMARY KEY (usuario_id, categoria, chave)
                )
                """
            )

    def salvar(self, usuario_id: str, categoria: str, chave: str, valor: str) -> None:
        with sqlite3.connect(self.caminho) as con:
            con.execute(
                """
                INSERT INTO memorias (usuario_id, categoria, chave, valor, atualizado_em)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT (usuario_id, categoria, chave)
                DO UPDATE SET valor = excluded.valor, atualizado_em = excluded.atualizado_em
                """,
                (usuario_id, categoria.lower(), chave.lower(), valor, datetime.now().isoformat()),
            )

    def buscar(self, usuario_id: str, categoria: str | None = None) -> list[tuple[str, str, str]]:
        sql = "SELECT categoria, chave, valor FROM memorias WHERE usuario_id = ?"
        params: list[str] = [usuario_id]
        if categoria:
            sql += " AND categoria = ?"
            params.append(categoria.lower())
        sql += " ORDER BY categoria, chave"
        with sqlite3.connect(self.caminho) as con:
            return con.execute(sql, params).fetchall()

    def esquecer(self, usuario_id: str, categoria: str, chave: str) -> bool:
        with sqlite3.connect(self.caminho) as con:
            cur = con.execute(
                "DELETE FROM memorias WHERE usuario_id = ? AND categoria = ? AND chave = ?",
                (usuario_id, categoria.lower(), chave.lower()),
            )
            return cur.rowcount > 0


@dataclass
class ContextoUsuario:
    """Contexto local da execução: não é enviado ao modelo, só às tools e instruções."""

    usuario_id: str
    memoria: MemoriaLongoPrazo


def formatar_memorias(linhas: list[tuple[str, str, str]]) -> str:
    if not linhas:
        return "(nenhuma memória registrada)"
    return "\n".join(f"- [{cat}] {chave}: {valor}" for cat, chave, valor in linhas)


# Tools que o agente usa para gravar e consultar a memória de longo prazo
@function_tool
def salvar_memoria(
    ctx: RunContextWrapper[ContextoUsuario], categoria: str, chave: str, valor: str
) -> str:
    """Grava um fato duradouro sobre o usuário para lembrar em conversas futuras.

    Args:
        categoria: Uma de: perfil, preferencia, projeto, fato.
        chave: Nome curto do atributo, em snake_case (ex.: nome, linguagem_favorita).
        valor: O valor do atributo.
    """
    ctx.context.memoria.salvar(ctx.context.usuario_id, categoria, chave, valor)
    return f"Memória salva: [{categoria}] {chave} = {valor}"


@function_tool
def buscar_memorias(ctx: RunContextWrapper[ContextoUsuario], categoria: str = "") -> str:
    """Consulta as memórias de longo prazo do usuário.

    Args:
        categoria: Filtra por categoria (perfil, preferencia, projeto, fato). Vazio = todas.
    """
    linhas = ctx.context.memoria.buscar(ctx.context.usuario_id, categoria or None)
    return formatar_memorias(linhas)


@function_tool
def esquecer_memoria(ctx: RunContextWrapper[ContextoUsuario], categoria: str, chave: str) -> str:
    """Apaga uma memória quando o usuário pedir ou quando ela deixar de ser verdade.

    Args:
        categoria: Categoria da memória.
        chave: Chave da memória.
    """
    ok = ctx.context.memoria.esquecer(ctx.context.usuario_id, categoria, chave)
    return "Memória apagada." if ok else "Memória não encontrada."


def instrucoes_com_memoria(ctx: RunContextWrapper[ContextoUsuario], agent: Agent) -> str:
    """Instruções dinâmicas: a cada execução, injeta no prompt o que já se sabe do usuário."""
    memorias = formatar_memorias(ctx.context.memoria.buscar(ctx.context.usuario_id))
    return f"""Você é um assistente prestativo. Responda em português, de forma breve.

O que você já sabe sobre este usuário (memória de longo prazo):
{memorias}

Regras de memória:
- Quando o usuário revelar um fato duradouro (nome, profissão, preferências, projetos,
  ferramentas que usa), chame `salvar_memoria` antes de responder.
- Não salve coisas passageiras (perguntas pontuais, cumprimentos).
- Se uma informação mudar, salve de novo com a mesma categoria e chave para atualizar.
- Use as memórias acima para personalizar a resposta."""


# ---------------------------------------------------------------------------
# Agentes
# ---------------------------------------------------------------------------
agente_simples = Agent(
    name="Assistente",
    instructions="Você é um assistente prestativo. Responda em português, em no máximo 2 frases.",
    model=modelo,
)

agente_com_memoria = Agent[ContextoUsuario](
    name="Assistente com memória",
    instructions=instrucoes_com_memoria,
    model=modelo,
    tools=[salvar_memoria, buscar_memorias, esquecer_memoria],
)


async def perguntar(agent, texto, session=None, context=None) -> str:
    print(f"\n👤 {texto}")
    result = await Runner.run(agent, texto, session=session, context=context)
    print(f"🤖 {result.final_output}")
    return result.final_output


def titulo(texto: str) -> None:
    print("\n" + "=" * 70 + f"\n{texto}\n" + "=" * 70)


# ---------------------------------------------------------------------------
# 1. Memória de curto prazo
# ---------------------------------------------------------------------------
async def demo_curto_prazo() -> None:
    titulo("1) MEMÓRIA DE CURTO PRAZO — Session em memória")

    print("\n--- Sem sessão: cada chamada é isolada ---")
    await perguntar(agente_simples, "Meu nome é Ana e estou estudando agentes com Ollama.")
    await perguntar(agente_simples, "Qual é o meu nome?")

    print("\n--- Com sessão: o SDK reenvia o histórico automaticamente ---")
    # Sem db_path, a SQLiteSession fica só na RAM: some quando o programa termina.
    sessao = SQLiteSession("demo-curto-prazo")
    await perguntar(agente_simples, "Meu nome é Ana e estou estudando agentes com Ollama.", sessao)
    await perguntar(agente_simples, "Qual é o meu nome e o que estou estudando?", sessao)

    itens = await sessao.get_items()
    print(f"\n📜 Itens no histórico da sessão: {len(itens)}")

    # A Session também permite desfazer o último turno (útil para correções)
    await sessao.pop_item()  # remove a última resposta do assistente
    await sessao.pop_item()  # remove a última pergunta do usuário
    print(f"↩️  Após desfazer o último turno: {len(await sessao.get_items())} itens")


# ---------------------------------------------------------------------------
# 2. Persistência entre execuções
# ---------------------------------------------------------------------------
async def demo_persistente() -> None:
    titulo("2) PERSISTÊNCIA ENTRE EXECUÇÕES — SQLiteSession em arquivo")

    # Mesmo session_id + mesmo arquivo = a conversa continua de onde parou.
    sessao = SQLiteSession(session_id="ana-projeto", db_path=ARQUIVO_SESSOES)
    historico = await sessao.get_items()
    print(f"\n📂 '{ARQUIVO_SESSOES}' -> sessão 'ana-projeto' tem {len(historico)} itens salvos.")

    if not historico:
        print("Primeira execução: vou contar algo ao agente. Rode o script de novo depois.")
        await perguntar(
            agente_simples,
            "Meu projeto se chama Atlas: um agente que roda Llama 3 local via Ollama.",
            sessao,
        )
    else:
        print("Execução seguinte: o agente deve lembrar da conversa anterior.")
        await perguntar(agente_simples, "Como se chama meu projeto e qual modelo ele usa?", sessao)

    print(f"\n💾 Agora a sessão tem {len(await sessao.get_items())} itens gravados em disco.")


# ---------------------------------------------------------------------------
# 3. Memória de longo prazo estruturada
# ---------------------------------------------------------------------------
async def demo_longo_prazo() -> None:
    titulo("3) MEMÓRIA DE LONGO PRAZO ESTRUTURADA — fatos em tabela SQLite")

    contexto = ContextoUsuario(usuario_id="ana", memoria=MemoriaLongoPrazo())

    print("\n--- Conversa A: o agente extrai e grava fatos ---")
    sessao_a = SQLiteSession("longo-conversa-a")  # histórico curto, descartável
    await perguntar(
        agente_com_memoria,
        "Sou engenheira de dados, uso Python 3.12 e prefiro exemplos com código. "
        "Estou montando um agente chamado Atlas.",
        sessao_a,
        contexto,
    )

    print("\n🗄️  Conteúdo da tabela 'memorias':")
    print(formatar_memorias(contexto.memoria.buscar("ana")))

    print("\n--- Conversa B: sessão nova, sem histórico, mas com memória recuperada ---")
    sessao_b = SQLiteSession("longo-conversa-b")
    print(f"(histórico da sessão B: {len(await sessao_b.get_items())} itens)")
    await perguntar(
        agente_com_memoria,
        "Me sugira um próximo passo para o meu projeto, do jeito que eu gosto.",
        sessao_b,
        contexto,
    )


# ---------------------------------------------------------------------------
# Modo interativo: as três memórias juntas
# ---------------------------------------------------------------------------
async def chat() -> None:
    usuario = input("ID do usuário [ana]: ").strip() or "ana"
    contexto = ContextoUsuario(usuario_id=usuario, memoria=MemoriaLongoPrazo())
    sessao = SQLiteSession(session_id=f"chat-{usuario}", db_path=ARQUIVO_SESSOES)
    print(
        f"Histórico: {len(await sessao.get_items())} itens | "
        f"Memórias: {len(contexto.memoria.buscar(usuario))} fatos"
    )
    print("Comandos: /memorias, /limpar (apaga o histórico), /sair\n")

    while True:
        texto = input("👤 ").strip()
        if not texto:
            continue
        if texto == "/sair":
            break
        if texto == "/memorias":
            print(formatar_memorias(contexto.memoria.buscar(usuario)))
            continue
        if texto == "/limpar":
            await sessao.clear_session()
            print("Histórico apagado (a memória de longo prazo continua).")
            continue
        result = await Runner.run(agente_com_memoria, texto, session=sessao, context=contexto)
        print(f"🤖 {result.final_output}\n")


def limpar() -> None:
    for arquivo in (ARQUIVO_SESSOES, ARQUIVO_MEMORIA):
        if os.path.exists(arquivo):
            os.remove(arquivo)
            print(f"Removido: {arquivo}")


async def main() -> None:
    modo = sys.argv[1] if len(sys.argv) > 1 else "todos"
    if modo == "limpar":
        limpar()
    elif modo == "chat":
        await chat()
    elif modo == "curto":
        await demo_curto_prazo()
    elif modo == "persistente":
        await demo_persistente()
    elif modo == "longo":
        await demo_longo_prazo()
    else:
        await demo_curto_prazo()
        await demo_persistente()
        await demo_longo_prazo()


if __name__ == "__main__":
    asyncio.run(main())
