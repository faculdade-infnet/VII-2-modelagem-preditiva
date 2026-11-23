import asyncio
import time
from agents import Runner
from agente_saida_estruturada import agent   # o agente do Exercício 5 (com saída Pydantic)


# roda o agente de forma assíncrona e mede quanto tempo essa chamada levou
async def perguntar(pergunta):
    inicio = time.perf_counter()
    resultado = await Runner.run(agent, pergunta)   # await: espera sem travar o programa
    duracao = time.perf_counter() - inicio
    return resultado, duracao


async def main():
    # 2 perguntas de usuários diferentes chegando ao mesmo tempo no painel
    perguntas = [
        "Um assinante do plano premium, com 3 meses de assinatura, usa 2 horas por semana "
        "e fez 4 reclamações. Qual o risco dele cancelar e o que o time deve fazer?",
        "Um assinante do plano basico, com 40 meses de assinatura, usa 15 horas por semana "
        "e nunca fez reclamação. Qual o risco dele cancelar e o que o time deve fazer?",
    ]

    # dispara as 2 chamadas ao mesmo tempo e espera as duas voltarem
    inicio = time.perf_counter()
    resultados = await asyncio.gather(*(perguntar(p) for p in perguntas))
    tempo_total = time.perf_counter() - inicio

    for i, (pergunta, (resultado, duracao)) in enumerate(zip(perguntas, resultados), start=1):
        resposta = resultado.final_output
        print(f"\n--- Chamada {i} ({duracao:.2f}s) ---")
        print("Usuário:", pergunta)
        print("categoria_risco:", resposta.categoria_risco)
        print("recomendacao:", resposta.recomendacao)
        print("confianca:", resposta.confianca)

    # se fosse sequencial, o tempo seria a soma do tempo de cada chamada
    tempo_sequencial = sum(duracao for _, duracao in resultados)
    print(f"\nTempo total com asyncio.gather: {tempo_total:.2f}s")
    print(f"Estimativa do tempo sequencial (soma das chamadas): {tempo_sequencial:.2f}s")


if __name__ == "__main__":
    asyncio.run(main())   # dispara a execução assíncrona a partir do script principal
