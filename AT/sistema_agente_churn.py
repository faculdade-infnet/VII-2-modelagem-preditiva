"""
sistema_agente_churn.py - Exercicio 14
Sistema ponta a ponta: agente de decisao de churn para a TeleConnect.

Arquitetura em camadas (importa dos exercicios anteriores, nao copia codigo):

- Camada de modelo: pipeline treinado no Exercicio 3 (pipeline_teleconnect.pkl)
- Camada de API: api_http.py (Exercicio 12) serve o pipeline via Flask
- Camada de ferramenta: consultar_churn_api de agente_api.py (Exercicio 12) com entrada tipada DadosClienteMinimo (Exercicio 11, 5 campos)
- Camada de memoria: funcoes de memoria.py (Exercicio 13) — curto prazo (historico de conversa em SQLite) e longo prazo (fatos do cliente em SQLite com categoria/chave/valor, injetados nas instrucoes dinamicas)
- Camada de agente: execucao assincrona (Exercicio 10), saida estruturada via instrucoes (Exercicio 10/11), tool_choice auto (Exercicio 12)

Decisao sobre saida estruturada:
Usamos o formato estruturado via instrucoes do agente (nao via output_type do SDK) porque o Groq nao suporta output_type + tools ao mesmo tempo.
O agente segue o formato nas instrucoes e retorna texto organizado.

Tratamento de API indisponivel:
A ferramenta consultar_churn_api (agente_api.py) ja captura ConnectionError, Timeout e RequestException, e retorna uma mensagem de erro como texto. O agente recebe essa mensagem e, pelas instrucoes, informa o operador que a previsao automatica nao esta disponivel no momento, sugere aguardar e tentar novamente, e orienta a seguir a politica de cancelamento com base nas informacoes que tem sobre o cliente.

Justificativa: o time de retencao nao pode travar esperando a API — precisa de uma orientacao imediata para continuar o atendimento ao vivo, mesmo sem o score do modelo. Uma falha silenciosa ou excecao nao tratada interromperia a apresentacao para a diretoria, como aconteceu com o outro time.
"""
import asyncio
import os
from dotenv import load_dotenv
from openai import AsyncOpenAI
from agents import Agent, Runner, OpenAIChatCompletionsModel

# Importa ferramenta do Exercicio 12 (com entrada tipada do Ex. 11)
from agente_api import consultar_churn_api

# Importa funcoes de memoria do Exercicio 13
import memoria
from memoria import (
    criar_tabelas,
    salvar_fato,
    buscar_fatos_cliente,
    montar_instrucoes,
    enviar_mensagem
)

load_dotenv()

# Banco separado para nao misturar com o demo do Exercicio 13
memoria.DB_PATH = "sistema_churn.db"

# Cliente Groq
client = AsyncOpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

model = OpenAIChatCompletionsModel(
    model="openai/gpt-oss-20b",
    openai_client=client
)


# =============================================
# Instrucoes estendidas — combina todas as camadas
# =============================================
def montar_instrucoes_completas(cliente_id):
    """Monta instrucoes combinando politica + memorias (Ex.13)
    com formato estruturado (Ex.10/11) e tratamento de falha (Ex.14)."""
    # Base: politica + memorias do cliente (importado do Exercicio 13)
    base = montar_instrucoes(cliente_id)

    # Extensao: formato estruturado + ferramenta + falha
    extensao = """
FERRAMENTA DE CONSULTA:
Quando receber dados de um cliente (tenure, Contract, MonthlyCharges, InternetService, TechSupport), use a ferramenta consultar_churn_api para obter a previsao do modelo treinado. Nao invente previsoes.

FORMATO DE RESPOSTA ESTRUTURADA:
Sempre que fizer uma previsao de churn, organize a resposta assim:
- RISCO: alto, medio ou baixo (baseado na probabilidade retornada pela API)
- PROBABILIDADE: o valor retornado pela API (ex: 0.72)
- RECOMENDACAO: acao concreta para o time de retencao
- CONFIANCA: alta, media ou baixa (baseada na qualidade dos dados recebidos)

Para perguntas sobre a politica de cancelamento, responda diretamente sem usar a ferramenta e sem o formato estruturado acima.

API INDISPONIVEL:
Se a ferramenta retornar um erro de conexao, timeout ou qualquer falha:
1. Informe o operador que a previsao automatica nao esta disponivel no momento
2. Oriente a tentar novamente em alguns minutos
3. De uma orientacao baseada na politica de cancelamento e nas informacoes que voce tem sobre o cliente (memorias de longo prazo)
4. NUNCA deixe o operador sem resposta — sempre de uma orientacao util"""

    return base + extensao


def criar_agente(cliente_id):
    """Cria o agente com tool_choice=auto para decidir quando usar a ferramenta."""
    return Agent(
        name="Agente TeleConnect - Sistema Completo",
        instructions=montar_instrucoes_completas(cliente_id),
        tools=[consultar_churn_api],
        model=model,
        model_settings={"tool_choice": "auto"}
    )


async def main():
    # Limpa banco anterior para demo limpa
    if os.path.exists(memoria.DB_PATH):
        os.remove(memoria.DB_PATH)
    criar_tabelas()

    cliente_id = "CLI-2024"
    session_id = f"sistema_{cliente_id}"

    # Salva fatos de longo prazo sobre o cliente (Exercicio 13)
    salvar_fato(cliente_id, "contrato", "tipo", "Month-to-month")
    salvar_fato(cliente_id, "contrato", "tenure", "5 meses")
    salvar_fato(cliente_id, "servico", "internet", "Fiber optic")
    salvar_fato(cliente_id, "historico", "reclamacoes", "2 chamados no ultimo mes")
    print("Fatos de longo prazo salvos para o cliente", cliente_id)

    agente = criar_agente(cliente_id)

    # ----- TESTE 1: Pergunta sobre politica (sem ferramenta[tool])-----
    print("\n" + "=" * 60)
    print("TESTE 1: Pergunta sobre politica de cancelamento")
    print("(agente responde sem usar a ferramenta)")
    print("=" * 60)
    r1 = await enviar_mensagem(
        agente, session_id,
        "O cliente quer cancelar o plano. Contrato mensal tem multa?"
    )
    print(f"Resposta:\n{r1}\n")

    await asyncio.sleep(5)

    # ----- TESTE 2: Consulta de churn via API (API rodando) -----
    print("=" * 60)
    print("TESTE 2: Previsao de churn (com API rodando)")
    print("(agente usa a ferramenta e retorna resposta estruturada)")
    print("=" * 60)
    r2 = await enviar_mensagem(
        agente, session_id,
        "Avalie o risco deste cliente: tenure=5, Contract=Month-to-month, "
        "MonthlyCharges=79.90, InternetService=Fiber optic, TechSupport=No"
    )
    print(f"Resposta:\n{r2}\n")

    # ----- TESTE 3: API indisponivel -----
    # (demonstra tratamento de falha graceful — requisito da diretoria)
    print("=" * 60)
    print("TESTE 3: Previsao de churn com API DESLIGADA")
    print("O agente deve dar uma resposta util mesmo sem a API.")
    print("=" * 60)
    input(">>> Pare o servidor api_http.py e pressione Enter... ")
    print()

    r3 = await enviar_mensagem(
        agente, session_id,
        "Chegou outro cliente preocupado: tenure=2, Contract=Month-to-month, "
        "MonthlyCharges=95.00, InternetService=Fiber optic, TechSupport=No. "
        "Qual o risco de cancelar?"
    )
    print(f"Resposta:\n{r3}\n")

    # ----- Resumo -----
    print("=" * 60)
    print("RESUMO DA DEMONSTRACAO")
    print("=" * 60)
    print("Teste 1: Politica — agente respondeu sem usar a API")
    print("Teste 2: Churn — agente consultou a API e deu resposta estruturada")
    print("Teste 3: API fora — agente informou a falha e orientou o operador")
    print(f"Historico persistido em: {memoria.DB_PATH}")
    print(f"Total de interacoes na sessao: {len(memoria.carregar_historico(session_id))}")


if __name__ == "__main__":
    asyncio.run(main())