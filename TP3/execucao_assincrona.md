# Execução assíncrona do agente

## Por que assíncrono

O painel do time de retenção recebe perguntas de vários usuários ao mesmo tempo. Com o `Runner.run_sync`, o programa fica parado esperando cada resposta, igual a um chat. Então, se chegam 2 perguntas, a segunda só começa quando a primeira termina, e o painel trava.

No assíncrono é como um batch: o programa dispara as perguntas e vai recebendo as respostas, sem ficar parado esperando uma de cada vez.

## O que eu fiz

O código está no `execucao_assincrona.py` e usa o mesmo agente do Exercício 5 (com a saída `RespostaAgente`).

1. **`Runner.run` dentro de `async def`:** criei a função `perguntar`, que roda o agente com `await Runner.run(agent, pergunta)`. O `await` é o ponto onde o programa espera a resposta, mas sem travar o resto. Ela também mede quanto tempo aquela chamada levou.
2. **`asyncio.run`:** no final do script, o `asyncio.run(main())` dispara a execução assíncrona.
3. **`asyncio.gather`:** dentro da `main`, o `asyncio.gather` dispara as 2 perguntas ao mesmo tempo e espera as duas voltarem. Usei o `time.perf_counter()` antes e depois pra medir o tempo total.

Pra estimar o tempo sequencial, somei o tempo de cada chamada, porque se fosse uma depois da outra, o tempo total seria essa soma.

## Resultado

| Chamada | Assinante                                        | categoria_risco | confianca | Tempo |
| ------- | ------------------------------------------------ | --------------- | --------- | ----- |
| 1       | CLI-01830 (premium, 3 meses, 4 reclamações)      | alto            | 0.86      | 0.83s |
| 2       | CLI-01150 (basico, 40 meses, nenhuma reclamação) | baixo           | 0.95      | 0.97s |

- **Tempo total com `asyncio.gather`:** 0.97s
- **Estimativa do tempo sequencial (soma das chamadas):** 1.80s

## Comparação

- No assíncrono, o tempo total (0.97s) ficou praticamente igual ao tempo da chamada mais demorada (0.97s), porque as duas rodaram ao mesmo tempo.
- No sequencial, o tempo seria a soma das duas (1.80s), quase o dobro.
- Com mais perguntas chegando juntas, a diferença ficaria ainda maior: no sequencial o tempo vai somando, e no assíncrono fica perto do tempo da pergunta mais lenta.

## Observações

- Na primeira vez que rodei, deu o erro 400 `json_validate_failed` do Groq: o modelo `openai/gpt-oss-20b` às vezes gera uma resposta que não bate com o esquema Pydantic. Troquei pro `openai/gpt-oss-120b` no `agente_saida_estruturada.py` e funcionou.
- Como a chamada 1 terminou antes da 2, aqui a ordem bateu, mas no assíncrono não dá pra contar com a ordem: a primeira pergunta disparada não chega necessariamente primeiro.
