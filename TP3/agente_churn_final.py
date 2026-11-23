from dotenv import load_dotenv
load_dotenv()   # carrega o GROQ_API_KEY e o OPENAI_AGENTS_DISABLE_TRACING do .env
import os
import asyncio
import time
from pydantic import BaseModel, Field
from openai import AsyncOpenAI
from agents import Agent, Runner, OpenAIChatCompletionsModel
from pipeline_final_churn import pipeline_final_tp1, X   # modelo de churn do TP1 e os dados dos assinantes

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL = "openai/gpt-oss-120b"


# esquema Pydantic: o formato da resposta que vai pro painel do time de retenção
class RespostaAgente(BaseModel):
    categoria_risco: str = Field(description="Risco do assinante cancelar: baixo, medio ou alto")
    recomendacao: str = Field(description="Ação recomendada para o time de retenção, em uma frase")
    confianca: float = Field(description="Confiança do agente na resposta, de 0 a 1")


# instructions: o papel do agente, a política de cancelamento e como avaliar o risco
instructions = """
Você é o assistente de retenção da NeoStream, um serviço de streaming por assinatura.
Você ajuda o time de retenção a decidir o que fazer com assinantes que podem cancelar.

Política de cancelamento da NeoStream:
1. O assinante pode cancelar a qualquer momento, pelo aplicativo ou pelo site.
2. Não existe multa de cancelamento em nenhum plano (basico, padrao ou premium).
3. Depois de cancelar, o acesso continua até o fim do período que já foi pago.
4. Não existe reembolso proporcional dos dias que sobraram no mês.
5. Antes de cancelar, o assinante pode trocar para um plano mais barato em vez de sair.
6. O assinante pode voltar a assinar quando quiser, sem taxa.

Como avaliar o risco:
1. Cada pergunta traz os dados do assinante e a probabilidade de churn calculada pelo modelo da NeoStream.
2. Use a probabilidade como base: abaixo de 0.20 é risco baixo, de 0.20 a 0.50 é risco medio e acima de 0.50 é risco alto.
3. Use os dados do assinante (tempo de assinatura, uso por semana e reclamações) pra explicar e ajustar a recomendação.
4. Deixar passar um assinante que vai cancelar é o pior erro, então na dúvida trate como risco maior.
5. As recomendações têm que seguir a política acima. Não invente descontos, valores ou regras.

Regras de resposta:
1. Responda em português.
2. Responda sempre preenchendo todos os campos do esquema de saída.
"""


def criar_modelo() -> OpenAIChatCompletionsModel:
    # cria o cliente apontando pro Groq (chave + url base) e o modelo
    client = AsyncOpenAI(api_key=os.getenv("GROQ_API_KEY"), base_url=GROQ_BASE_URL)
    return OpenAIChatCompletionsModel(model=GROQ_MODEL, openai_client=client)


agent = Agent(
    name="Assistente de retenção NeoStream",
    instructions=instructions,
    model=criar_modelo(),
    output_type=RespostaAgente,   # <- esquema Pydantic tipado
)


# junta a pergunta do time com os dados do assinante e a probabilidade do modelo de churn
def montar_pergunta(cliente_id, pergunta):
    assinante = X[X["cliente_id"] == cliente_id]
    probabilidade = pipeline_final_tp1.predict_proba(assinante)[0, 1]
    dados = assinante.iloc[0]
    return (
        f"{pergunta}\n"
        f"Dados do assinante {cliente_id}: plano {dados['plano']}, "
        f"{dados['tempo_assinatura_meses']} meses de assinatura, "
        f"usa {dados['uso_medio_semanal_horas']} horas por semana, "
        f"{dados['numero_reclamacoes']} reclamações, "
        f"paga com {dados['metodo_pagamento']} e assiste mais no {dados['dispositivo_principal']}.\n"
        f"Probabilidade de churn calculada pelo modelo: {probabilidade:.2f}"
    )


# confere se a resposta respeita o esquema: é um RespostaAgente, sem campo faltando e sem tipo errado
def validar_resposta(resposta):
    if not isinstance(resposta, RespostaAgente):
        return "não é um RespostaAgente"
    if not isinstance(resposta.categoria_risco, str):
        return "categoria_risco ausente ou não é texto"
    if not isinstance(resposta.recomendacao, str):
        return "recomendacao ausente ou não é texto"
    if not isinstance(resposta.confianca, float):
        return "confianca ausente ou não é float"
    return "válida"


async def main():
    # perguntas do time de retenção sobre assinantes específicos
    perguntas = [
        ("CLI-09824", "Esse assinante premium entrou faz pouco tempo e já reclamou bastante. Ele vai cancelar? O que a gente faz?"),
        ("CLI-04007", "Esse assinante do plano basico já fez 2 reclamações. Vale a pena entrar em contato com ele?"),
        ("CLI-05971", "Esse assinante está com a gente há 2 anos e fez só uma reclamação. Precisa de alguma ação de retenção?"),
        ("CLI-08945", "Esse assinante premium está com a gente há 6 anos. Ele corre risco de cancelar?"),
    ]
    entradas = [montar_pergunta(cliente_id, pergunta) for cliente_id, pergunta in perguntas]

    # dispara as 4 perguntas ao mesmo tempo; se uma falhar, as outras seguem
    inicio = time.perf_counter()
    resultados = await asyncio.gather(
        *(Runner.run(agent, entrada) for entrada in entradas),
        return_exceptions=True,
    )
    tempo_total = time.perf_counter() - inicio

    validos = 0
    for entrada, res in zip(entradas, resultados):
        print("\n" + "-" * 60)
        print("Usuário:", entrada)
        if isinstance(res, Exception):
            print("falhou:", res)
            continue
        resposta = res.final_output
        print("categoria_risco:", resposta.categoria_risco)
        print("recomendacao:", resposta.recomendacao)
        print("confianca:", resposta.confianca)
        resultado = validar_resposta(resposta)
        print("validação:", resultado)
        if resultado == "válida":
            validos += 1

    print(f"\nRespostas válidas: {validos} de {len(perguntas)}")
    print(f"Tempo total com asyncio.gather: {tempo_total:.2f}s")


if __name__ == "__main__":
    asyncio.run(main())   # dispara a execução assíncrona a partir do script principal
