# Arquitetura perceber → raciocinar → agir

## 1. O ciclo no cenário do time de retenção

A ideia é que o time de retenção faça uma pergunta normal, como numa conversa, por exemplo: "o cliente CLI-01830 tem risco de cancelar? o que a gente faz com ele?". O componente funciona em um loop de três passos:

**Perceber**
- É a "janela pra realidade" do agente, o que ele recebe e enxerga.
- Ele percebe a pergunta que o time escreveu.
- Percebe os dados do assinante que aparece na pergunta: plano, tempo de assinatura, uso por semana, reclamações e forma de pagamento.
- Percebe a chance de cancelar que o modelo de churn do TP1 dá para esse assinante.

**Raciocinar**
- Ele entende o que o time quer saber: se é o risco de um cliente ou só uma dúvida sobre cancelamento.
- Decide sozinho quais informações precisa juntar para responder. Por exemplo, se precisa usar o modelo de churn ou não.
- Pensa no tamanho do risco: muita reclamação, pouco tempo de assinatura e uma chance alta de cancelar indicam um risco maior.
- Leva em conta que o pior erro é deixar passar um cliente que vai cancelar, como vimos no TP2. Então, na dúvida, é melhor tratar o cliente como risco.

**Agir**
- Responde ao time dizendo se o risco é baixo, médio ou alto e por quê.
- Recomenda o que fazer: oferecer um desconto, ligar para o cliente ou não fazer nada.

**Fechando o loop**
- O resultado da ação pode voltar como entrada. Por exemplo, o time conta que o cliente aceitou o desconto ou faz outra pergunta em cima da resposta. Aí o agente percebe isso, raciocina de novo e age de novo.

## 2. Comparação com o script tradicional

O script que a gente fez até o TP2 é uma linha reta:

entrada fixa (as colunas do assinante) → função (`predict` do pipeline) → saída fixa (0 ou 1)

Diferenças de arquitetura:

1. **Caminho pré-programado × agente decide o caminho**
   - No script, tudo foi pensado antes pelo programador, no estilo "se X, então Y". A gente programa o **como**.
   - No agente, a gente diz **o que** quer e ele decide sozinho o que usar e o que fazer, de acordo com a pergunta.

2. **Linha reta × loop**
   - O script roda uma vez, do começo ao fim, e acaba.
   - O agente trabalha num loop perceber → raciocinar → agir, e o resultado pode voltar como entrada para rodar de novo.

3. **Entrada e saída rígidas × linguagem natural**
   - O script só aceita as colunas no formato certo. Se mudar uma vírgula ou o formato, ele pode quebrar. E só devolve 0 ou 1, sem explicar nada.
   - O agente entende a pergunta escrita de qualquer jeito e responde com uma explicação e uma recomendação que o time consegue usar direto.
