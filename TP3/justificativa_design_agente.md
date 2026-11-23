# Justificativa de design do agente de churn

## O agente final

O `agente_churn_final.py` junta tudo o que foi feito do Exercício 4 ao 7 numa versão só:

- `Agent` com as `instructions` de assistente de retenção da NeoStream, e `Runner` pra rodar
- saída estruturada com o esquema Pydantic `RespostaAgente` (`categoria_risco`, `recomendacao` e `confianca`)
- execução assíncrona com `Runner.run`, `asyncio.gather` e `asyncio.run`
- `return_exceptions=True` e a validação de cada resposta, igual ao Exercício 7

Pra cada pergunta, o script pega os dados do assinante no dataset e calcula a probabilidade de churn com o pipeline do TP1 (`pipeline_final_churn.py`). A pergunta do time vai pro agente junto com esses dados e essa probabilidade.

Pra rodar:

```powershell
python agente_churn_final.py
```

## Resultado com 4 assinantes

- **CLI-09824** (premium, 1 mês, 3 reclamações, probabilidade 0.63) → risco **alto**, confiança 0.9. Recomendação: oferecer a troca pra um plano mais barato, explicando que o acesso continua até o fim do período pago e que ele pode voltar pro premium quando quiser.
- **CLI-04007** (basico, 16 meses, 2 reclamações, probabilidade 0.25) → risco **medio**, confiança 0.85. Recomendação: entrar em contato pra entender as reclamações e oferecer suporte.
- **CLI-05971** (basico, 25 meses, 1 reclamação, probabilidade 0.15) → risco **baixo**, confiança 0.9. Recomendação: nenhuma ação de retenção no momento.
- **CLI-08945** (premium, 72 meses, nenhuma reclamação, probabilidade 0.01) → risco **baixo**, confiança 0.97. Recomendação: não precisa intervir.

As 4 respostas passaram na validação do esquema (4 de 4), e as 4 perguntas rodaram juntas em 1.05s.

## Por que cada decisão

### Agent e Runner

- **Por que é necessário:** o time de retenção faz perguntas em linguagem natural, cada uma de um jeito ("ele vai cancelar?", "vale a pena entrar em contato?", "precisa de alguma ação?"). Um script tradicional, no estilo "se X, então Y", não consegue entender perguntas diferentes assim. O `Agent` com uma LLM entende a pergunta e decide o que responder.
- **As `instructions`** são o que dá "a cara" do agente. Nelas ficam o papel de assistente de retenção, a política de cancelamento da NeoStream e as regras pra avaliar o risco. Sem isso, o agente responderia com conhecimento geral, sem saber nada da NeoStream.
- **O `Runner`** é o que executa o agente: manda a pergunta pra LLM e devolve a resposta final. Assim a gente não precisa escrever o loop do agente na mão.
- **O modelo:** usei o Groq com o `openai/gpt-oss-120b`. Comecei com o `gpt-oss-20b`, mas ele às vezes falhava em gerar a resposta no formato do esquema (erro `json_validate_failed`). O 120b foi mais confiável pra saída estruturada.

### Saída estruturada com Pydantic

- **Por que é necessário:** a resposta do agente vai pra um painel interno da NeoStream que mostra o risco e a ação recomendada. Se a resposta fosse texto livre, alguém teria que ler cada uma pra achar essas informações, e o painel não conseguiria usar direto.
- Com o `output_type=RespostaAgente`, toda resposta vem no mesmo formato, com os mesmos 3 campos e os mesmos tipos. É como uma ficha que a LLM tem que preencher.
- Como o formato é sempre o mesmo, dá pra **validar por código** antes de mostrar no painel. No agente final, as 4 respostas passaram na validação.

### Execução assíncrona

- **Por que é necessário:** o painel é usado por vários usuários do time de retenção ao mesmo tempo. Com o `run_sync`, cada pergunta esperaria a anterior terminar e o painel ficaria travado.
- Com o `Runner.run` e o `asyncio.gather`, as perguntas são disparadas juntas. No agente final, as 4 perguntas levaram 1.05s no total. Se fosse uma de cada vez, o tempo seria a soma de todas (no Exercício 6, 2 perguntas levaram 0.92s juntas contra 1.76s em sequência).
- O `return_exceptions=True` é necessário porque a API pode falhar (como o erro 400 do Groq que aconteceu no Exercício 7). Com ele, se uma pergunta falhar, o painel continua mostrando as outras.

## O ciclo perceber → raciocinar → agir no agente final

No Exercício 1 eu descrevi o ciclo que o componente deveria seguir. Rodando o agente final, dá pra ver cada parte dele:

**Perceber**
- O agente recebe a pergunta do time em linguagem natural, os dados do assinante e a probabilidade de churn do modelo do TP1. Foi exatamente o que eu tinha previsto no Exercício 1.
- Ex.: pro CLI-09824 ele recebeu "ele vai cancelar? o que a gente faz?", junto com 1 mês de assinatura, 3 reclamações e probabilidade 0.63.

**Raciocinar**
- Ele entendeu o que cada pergunta queria, mesmo sendo escritas de jeitos diferentes.
- Usou a probabilidade como base pro risco (0.63 virou alto, 0.25 virou medio, 0.15 e 0.01 viraram baixo) e os dados do assinante pra ajustar a recomendação. Pro CLI-04007, ele levou em conta as 2 reclamações e recomendou entender essas reclamações.
- Ele respeitou a política: pro CLI-09824 recomendou trocar pra um plano mais barato e lembrou que o acesso continua até o fim do período pago e que ele pode voltar depois. As três coisas estão na política.

**Agir**
- A ação é a resposta pro time: o risco, a recomendação e a confiança, já no formato do esquema, prontos pro painel.
- A recomendação muda conforme o risco: oferta de plano mais barato pro risco alto, contato pro risco medio e nenhuma ação pros de risco baixo.

**Fechando o loop**
- No agente final o loop ainda não fecha sozinho: cada pergunta é respondida uma vez. Mas a resposta já serve como entrada pro próximo passo. Se o time voltar contando que o CLI-09824 aceitou o plano mais barato, ou trouxer dados novos dele, o agente percebe isso numa nova pergunta, raciocina de novo e age de novo.

**Diferença pro script tradicional**
- Um script do TP1/TP2 só devolveria 0 ou 1 pra cada assinante. O agente final recebeu perguntas diferentes, explicou o risco e deu uma ação que o time consegue usar direto, que é a diferença que eu descrevi no Exercício 1.
