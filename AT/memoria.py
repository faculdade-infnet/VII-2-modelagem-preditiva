"""
memoria.py - Exercicio 13
Memoria de curto prazo (historico persistido em SQLite) e
memoria de longo prazo (fatos do cliente em SQLite com categoria/chave/valor).
Criterio de recuperacao: filtra por cliente_id — traz tudo do mesmo cliente.
"""
import asyncio
import sqlite3
import os
from dotenv import load_dotenv
from openai import AsyncOpenAI
from agents import Agent, Runner, OpenAIChatCompletionsModel

load_dotenv()

# =============================================
# Cliente Groq
# =============================================
client = AsyncOpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

model = OpenAIChatCompletionsModel(
    model="openai/gpt-oss-20b",
    openai_client=client
)

DB_PATH = "memoria_teleconnect.db"

# =============================================
# Banco SQLite — criacao das tabelas
# =============================================
def criar_tabelas():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Curto prazo: historico de conversa por sessao
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS historico_conversa (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL
        )
    """)

    # Longo prazo: fatos do cliente (categoria/chave/valor)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS memoria_longo_prazo (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente_id TEXT NOT NULL,
            categoria TEXT NOT NULL,
            chave TEXT NOT NULL,
            valor TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()

# =============================================
# Curto prazo — salvar e carregar historico
# =============================================
def salvar_mensagem(session_id, role, content):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO historico_conversa (session_id, role, content) VALUES (?, ?, ?)",
        (session_id, role, content)
    )
    conn.commit()
    conn.close()

def carregar_historico(session_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT role, content FROM historico_conversa WHERE session_id = ? ORDER BY id",
        (session_id,)
    )
    mensagens = cursor.fetchall()
    conn.close()
    return [{"role": role, "content": content} for role, content in mensagens]

# =============================================
# Longo prazo — salvar e buscar fatos do cliente
# Criterio: filtra por cliente_id, traz todos os
# fatos daquele cliente para injetar nas instrucoes.
# Justificativa: o operador atende um cliente por vez,
# entao o mais relevante e tudo que ja sabemos sobre
# aquele cliente especifico, sem misturar com outros.
# =============================================
def salvar_fato(cliente_id, categoria, chave, valor):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO memoria_longo_prazo (cliente_id, categoria, chave, valor) VALUES (?, ?, ?, ?)",
        (cliente_id, categoria, chave, valor)
    )
    conn.commit()
    conn.close()

def buscar_fatos_cliente(cliente_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT categoria, chave, valor FROM memoria_longo_prazo WHERE cliente_id = ? ORDER BY id",
        (cliente_id,)
    )
    fatos = cursor.fetchall()
    conn.close()
    return fatos

# =============================================
# Instrucoes dinamicas — injeta memoria de longo prazo
# =============================================
def montar_instrucoes(cliente_id):
    base = """Voce e o agente de atendimento da TeleConnect, operadora de telecomunicacoes.

POLITICA DE CANCELAMENTO:
1. Canais: app, site ou central de atendimento. Cliente recebe protocolo na hora.
2. Contrato mensal (Month-to-month): pode ser cancelado a qualquer momento, sem multa.
3. Contratos anual (One year) e bienal (Two year): multa de 20% sobre mensalidades restantes.
4. Arrependimento: ate 7 dias apos contratacao nao paga multa, qualquer contrato.
5. Vigencia: cancelamento vale no fim do ciclo de faturamento. Sem reembolso proporcional.
6. Retencao: desconto de ate 20% por 3 meses ou migracao de contrato. Cliente nao obrigado a aceitar.
7. Debitos pendentes: nao impedem cancelamento, mas continuam devidos."""

    fatos = buscar_fatos_cliente(cliente_id)
    if fatos:
        base += "\n\nMEMORIAS SOBRE ESTE CLIENTE:"
        for categoria, chave, valor in fatos:
            base += f"\n- [{categoria}] {chave}: {valor}"

    return base

# =============================================
# Funcao auxiliar para enviar mensagem com historico
# =============================================
async def enviar_mensagem(agente, session_id, pergunta):
    # Carrega historico do SQLite
    historico = carregar_historico(session_id)

    # Monta input: historico + pergunta atual
    if historico:
        input_completo = historico + [{"role": "user", "content": pergunta}]
    else:
        input_completo = pergunta

    # Executa o agente
    resultado = await Runner.run(agente, input=input_completo)
    resposta = resultado.final_output

    # Salva pergunta e resposta no SQLite (curto prazo)
    salvar_mensagem(session_id, "user", pergunta)
    salvar_mensagem(session_id, "assistant", resposta)

    return resposta

# =============================================
# EXECUCAO
# =============================================
async def main():
    criar_tabelas()

    cliente_id = "CLI-7890"
    session_id = f"sessao_{cliente_id}"

    # Verifica se ja existe historico (segunda execucao)
    historico_existente = carregar_historico(session_id)

    if not historico_existente:
        # ============================================
        # PRIMEIRA EXECUCAO — cria historico e memorias
        # ============================================
        print("=" * 60)
        print("PRIMEIRA EXECUCAO — Sessao nova")
        print("=" * 60)

        agente = Agent(
            name="Agente TeleConnect",
            instructions=montar_instrucoes(cliente_id),
            model=model
        )

        # Salva fatos de longo prazo sobre o cliente
        salvar_fato(cliente_id, "contrato", "tipo", "Month-to-month")
        salvar_fato(cliente_id, "contrato", "tenure", "4 meses")
        salvar_fato(cliente_id, "historico", "retencao_anterior", "Recebeu desconto de 20% em outubro/2026")
        print("Fatos salvos na memoria de longo prazo.\n")

        # Pergunta 1
        print("-" * 40)
        print("Pergunta 1: Quero cancelar meu plano")
        print("-" * 40)
        r1 = await enviar_mensagem(agente, session_id, "Quero cancelar meu plano.")
        print(f"Resposta: {r1}\n")

        await asyncio.sleep(3)

        # Pergunta 2 — testa continuidade
        print("-" * 40)
        print("Pergunta 2: Tem multa? (referencia a pergunta 1)")
        print("-" * 40)
        r2 = await enviar_mensagem(agente, session_id, "Tem multa?")
        print(f"Resposta: {r2}\n")

        print("Historico salvo em", DB_PATH)
        print("Execute o script novamente para testar a reidratacao.\n")

    else:
        # ============================================
        # SEGUNDA EXECUCAO — reidrata historico + memoria
        # ============================================
        print("=" * 60)
        print("SEGUNDA EXECUCAO — Reidratando sessao anterior")
        print("=" * 60)
        print(f"Mensagens recuperadas do SQLite: {len(historico_existente)}\n")

        # Recria agente com instrucoes dinamicas (memoria de longo prazo injetada)
        agente = Agent(
            name="Agente TeleConnect",
            instructions=montar_instrucoes(cliente_id),
            model=model
        )

        # Mostra memorias de longo prazo
        fatos = buscar_fatos_cliente(cliente_id)
        print("Memorias de longo prazo recuperadas:")
        for cat, chave, valor in fatos:
            print(f"  [{cat}] {chave}: {valor}")
        print()

        # Pergunta 3 — referencia sessao anterior + memoria de longo prazo
        print("-" * 40)
        print("Pergunta 3: Voces ja me ofereceram desconto antes, ainda vale?")
        print("-" * 40)
        r3 = await enviar_mensagem(
            agente, session_id,
            "Voces ja me ofereceram desconto antes, ainda vale?"
        )
        print(f"Resposta: {r3}\n")

if __name__ == "__main__":
    asyncio.run(main())