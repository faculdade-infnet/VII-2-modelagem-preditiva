# Validação da saída estruturada

## O que eu fiz

No `agente_estruturado_assincrono.py` eu juntei os Exercícios 5 e 6 numa versão só do agente:

- **Saída estruturada (Ex. 5):** o agente é o mesmo do `agente_saida_estruturada.py`, com `output_type=RespostaAgente`. Então cada resposta já vem como um objeto `RespostaAgente`, e não como texto.
- **Assíncrono (Ex. 6):** as 3 perguntas são disparadas ao mesmo tempo com `Runner.run` e `asyncio.gather`, dentro de uma `async def main()`, e o script roda com `asyncio.run(main())`.
- **`return_exceptions=True`:** se uma pergunta der erro, o script só avisa e continua com as outras.

## As 3 perguntas e as respostas

**Pergunta 1:** Um assinante do plano premium, com 2 meses de assinatura, usa 3 horas por semana e fez 3 reclamações. Qual o risco dele cancelar e o que o time deve fazer?

- categoria_risco: alto
- recomendacao: Entrar em contato oferecendo um plano mais barato ou benefícios extras e entender as reclamações
- confianca: 0.85

**Pergunta 2:** Um assinante do plano padrao, com 12 meses de assinatura, usa 9 horas por semana e fez 1 reclamação. Qual o risco dele cancelar e o que o time deve fazer?

- categoria_risco: medio
- recomendacao: Entrar em contato oferecendo um plano mais barato ou benefícios adicionais para reengajar o usuário
- confianca: 0.78

**Pergunta 3:** Um assinante do plano basico, com 48 meses de assinatura, usa 15 horas por semana e nunca fez reclamação. Qual o risco dele cancelar e o que o time deve fazer?

- categoria_risco: baixo
- recomendacao: Manter contato leve, agradecendo a fidelidade e informar a possibilidade de mudar para um plano mais barato se desejar; sem necessidade de ação urgente
- confianca: 0.86

## Como eu validei

Criei a função `validar_resposta`, que confere cada objeto que voltou usando o `isinstance`:

1. Se ele é mesmo um `RespostaAgente`.
2. Se o `categoria_risco` existe e é texto (`str`).
3. Se o `recomendacao` existe e é texto (`str`).
4. Se o `confianca` existe e é número (`float`).

Se o campo estiver faltando, ele fica vazio e não passa no `isinstance`, então essa mesma conferência pega campo ausente e tipo errado. Se der algum problema, a resposta aparece como INVÁLIDA e mostra qual campo está errado.

## Resultado da validação

```txt
=== Validação do esquema ===
Objetos recebidos: 3 de 3
Resposta da pergunta 1: válida (todos os campos presentes e com o tipo certo)
Resposta da pergunta 2: válida (todos os campos presentes e com o tipo certo)
Resposta da pergunta 3: válida (todos os campos presentes e com o tipo certo)
Total válidas: 3 de 3
```

Os 3 objetos respeitaram o esquema: nenhum campo faltando e nenhum tipo errado.

## Observações

- As respostas também fazem sentido: o assinante com pouco tempo de assinatura e muitas reclamações ficou com risco alto, o do meio ficou médio e o assinante antigo e sem reclamações ficou baixo.
- Nas primeiras vezes que rodei, as 3 perguntas falharam com o erro 400 `json_validate_failed` do Groq, e o modelo não gerava nada. O problema estava nas `instructions`: o agente do Ex. 4 tem a regra "se a dúvida não estiver na política, diga que não tem essa informação", e avaliar risco não está na política. Então ele ficava entre responder em texto e preencher o esquema. Corrigi deixando claro nas `instructions` do Ex. 5 que avaliar risco também é trabalho dele e que a resposta é sempre pelos campos.
- Nesse erro, o `return_exceptions=True` fez o script não quebrar: ele mostrou as 3 falhas e a validação contou 0 de 3. Isso mostra por que é importante tratar as falhas no assíncrono.
