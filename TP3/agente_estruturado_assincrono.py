import asyncio
from agents import Runner
from agente_saida_estruturada import agent, RespostaAgente   # agente do Ex. 5 (saída Pydantic)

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
    perguntas = [
        "Um assinante do plano premium, com 2 meses de assinatura, usa 3 horas por semana "
        "e fez 3 reclamações. Qual o risco dele cancelar e o que o time deve fazer?",
        "Um assinante do plano padrao, com 12 meses de assinatura, usa 9 horas por semana "
        "e fez 1 reclamação. Qual o risco dele cancelar e o que o time deve fazer?",
        "Um assinante do plano basico, com 48 meses de assinatura, usa 15 horas por semana "
        "e nunca fez reclamação. Qual o risco dele cancelar e o que o time deve fazer?",
    ]

    # dispara as 3 perguntas ao mesmo tempo; se uma falhar, as outras seguem
    resultados = await asyncio.gather(
        *(Runner.run(agent, p) for p in perguntas),
        return_exceptions=True,
    )

    # junta os objetos RespostaAgente que voltaram (com o número da pergunta)
    respostas = []
    for i, (pergunta, res) in enumerate(zip(perguntas, resultados), start=1):
        print(f"\n--- Pergunta {i} ---")
        print("Usuário:", pergunta)
        if isinstance(res, Exception):
            print("falhou:", res)
            continue
        resposta = res.final_output
        respostas.append((i, resposta))
        print("categoria_risco:", resposta.categoria_risco)
        print("recomendacao:", resposta.recomendacao)
        print("confianca:", resposta.confianca)

    # validação: confere cada objeto contra o esquema
    print("\n=== Validação do esquema ===")
    print(f"Objetos recebidos: {len(respostas)} de {len(perguntas)}")
    validos = 0
    for i, resposta in respostas:
        resultado = validar_resposta(resposta)
        if resultado == "válida":
            validos += 1
            print(f"Resposta da pergunta {i}: válida (todos os campos presentes e com o tipo certo)")
        else:
            print(f"Resposta da pergunta {i}: INVÁLIDA -> {resultado}")
    print(f"Total válidas: {validos} de {len(perguntas)}")


if __name__ == "__main__":
    asyncio.run(main())
