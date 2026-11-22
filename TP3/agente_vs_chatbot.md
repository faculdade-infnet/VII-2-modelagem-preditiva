# Agente de IA × chatbot × software de regras

## 1. Características que diferenciam um agente

**1. Decide sozinho o que fazer**
- O software de regras segue o caminho que o programador escreveu ("se X, então Y"), sem decidir nada.
- O chatbot espera a pergunta, responde e acaba ali. Também não decide nada sozinho.
- O agente tem um objetivo e decide sozinho o caminho pra chegar nele: que informações juntar e que ação tomar. Ele foca no objetivo final, não em comandos rígidos.

**2. Usa ferramentas e dados**
- O software de regras só usa o que foi programado.
- O chatbot só conversa: não busca informação em outros sistemas e não age.
- O agente tem o "cérebro" (a LLM), as "mãos e olhos" (ferramentas, como bancos de dados, modelos e outros sistemas) e o "livro de referência" (memória e contexto). Com isso ele consegue buscar dados e agir.

**3. Trabalha em loop e lida com situações ambíguas**
- O software de regras é uma linha reta e quebra se a entrada mudar um pouco, às vezes só por uma vírgula.
- O chatbot faz um passo só: pergunta → resposta.
- O agente trabalha no loop perceber → raciocinar → agir. O resultado de uma ação pode voltar como entrada, e ele consegue lidar com perguntas diferentes e situações que não foram previstas.

## 2. Aplicando na NeoStream

O componente de churn precisa ser um agente, e não um chatbot, porque:

- **Ele precisa decidir sozinho.** Cada pergunta do time de retenção é diferente: às vezes sobre um cliente, às vezes sobre vários, às vezes só uma dúvida. O componente tem que entender o que foi pedido e escolher o que fazer. Um chatbot só responderia a pergunta, sem decidir nada.
- **Ele precisa usar dados e o modelo de churn.** Pra responder se um cliente vai cancelar, ele tem que pegar os dados desse assinante e usar o modelo de churn do TP1. Um chatbot não acessa nada disso e acabaria respondendo só com conhecimento geral, sem saber nada do cliente.
- **Ele precisa dar uma resposta que vira ação.** O time quer saber o risco e o que fazer, por exemplo oferecer um desconto. Isso é raciocinar e agir, e não só conversar. E se o time voltar com mais informação, o agente roda o ciclo de novo.

Por isso não é "só um chatbot com acesso ao modelo de churn". O que muda o escopo é que o componente decide sozinho o que usar e o que recomendar, e o time de produto pode esperar que ele faça isso sem alguém dizer cada passo.

## 3. Caso em que um chatbot simples bastaria

- **Dúvidas frequentes sobre a política de cancelamento**, como "como faço pra cancelar minha assinatura?" ou "tem multa se eu cancelar?".
- A resposta é sempre a mesma pra todo mundo. Não precisa juntar dados do assinante, nem usar o modelo de churn, nem decidir nada.
- Usar um agente aqui seria exagero, por causa dos riscos vistos na aula:
  - **Custo e demora:** o agente gasta mais processamento e demora mais pra responder.
  - **Improvisação:** quanto mais liberdade, mais chance de ele escolher um caminho errado numa pergunta simples.
  - **Pouca explicabilidade:** fica mais difícil entender por que ele respondeu daquele jeito.
- Então, nesse caso, um chatbot simples resolve e é mais barato e mais seguro.
