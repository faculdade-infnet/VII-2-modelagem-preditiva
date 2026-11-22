# Respostas do primeiro agente

## O agente

No `primeiro_agente.py` eu criei um `Agent` com o papel de **assistente de política de cancelamento da NeoStream**, sem nenhuma ferramenta externa, só com as primitivas `Agent` e `Runner`.

- **instructions:** é onde fica "a cara" do agente. Coloquei o papel dele, as regras da política de cancelamento da NeoStream e como ele deve se comportar (responder em português, curto e sem inventar nada que não esteja na política).
- **model:** usei o Groq com o modelo `openai/gpt-oss-20b`.
- **Runner.run_sync:** roda o agente com a pergunta e espera a resposta. A resposta final vem em `final_output`.

## Como executar

Com o ambiente virtual ativado, na pasta do projeto:

```powershell
python primeiro_agente.py
```

Assim ele roda as duas perguntas de exemplo abaixo.

Pra fazer outra pergunta, é só mandar ela entre aspas depois do nome do arquivo:

```powershell
python primeiro_agente.py "Posso trocar de plano em vez de cancelar?"
```

## Pergunta 1

**Usuário:** Como faço para cancelar minha assinatura?

**Agente:**

Para cancelar, abra o aplicativo ou o site da NeoStream e vá em **Minha conta > Assinatura > Cancelar**.
Não há taxa de cancelamento e você continuará acessando até o fim do período já pago.

## Pergunta 2

**Usuário:** Se eu cancelar hoje, perco o acesso na hora ou recebo algum reembolso?

**Agente:**

Se você cancelar hoje, seu acesso permanecerá ativo até o fim do período já pago. Não há reembolso proporcional.

## O que eu observei

- O agente respondeu as duas perguntas em português, de forma curta e educada, como pedi nas `instructions`.
- Ele usou só as regras da política que eu coloquei. Na primeira pergunta ele mostrou o caminho do menu e ainda avisou que não tem multa e que o acesso continua até o fim do período pago, mesmo sem eu perguntar isso.
- Na segunda pergunta ele respondeu as duas dúvidas de uma vez: o acesso não acaba na hora e não tem reembolso proporcional.
- Ele não inventou nenhum prazo nem valor fora da política. Isso mostra que as `instructions` são o que dá "a cara" do agente: sem elas, ele responderia com conhecimento geral, sem saber nada da NeoStream.
