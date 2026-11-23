# Modelagem Preditiva e Construção de Agentes de IA

Transformar o modelo de churn da NeoStream (feito no TP1 e no TP2) num **agente de IA** com o **OpenAI Agents SDK**. O trabalho passa pela arquitetura perceber → raciocinar → agir, pela diferença entre agente e chatbot, pela configuração segura da chave, pelas primitivas `Agent` e `Runner`, pela saída estruturada com **Pydantic** e pela execução **assíncrona** com `asyncio`.

- LLM usada: **Groq** (grátis), com os modelos `openai/gpt-oss-20b` (Ex. 3 e 4) e `openai/gpt-oss-120b` (Ex. 5 a 8)
- Python 3.10 ou mais novo

# TP3 - Questões (10)

![Descrição](documentos/enunciado_TP3.png)

## Estrutura

```txt
TP3/
├── pipeline_final_churn.py                  # pipeline do TP1 (modelo de churn)
├── assinantes_neostream.csv                 # dataset usado pelo pipeline
├── requirements.txt                         # bibliotecas e versões
├── .env.example                             # modelo do .env (sem a chave real)
│
├── arquitetura_perceber_raciocinar_agir.md  # Ex. 1
├── agente_vs_chatbot.md                     # Ex. 2
├── verificar_ambiente.py                    # Ex. 3
├── setup_ambiente_sdk.md                    # Ex. 3
├── primeiro_agente.py                       # Ex. 4
├── respostas_primeiro_agente.md             # Ex. 4
├── agente_saida_estruturada.py              # Ex. 5
├── execucao_assincrona.py                   # Ex. 6
├── execucao_assincrona.md                   # Ex. 6
├── agente_estruturado_assincrono.py         # Ex. 7
├── validacao_saida_estruturada.md           # Ex. 7
├── agente_churn_final.py                    # Ex. 8
└── justificativa_design_agente.md           # Ex. 8
```

## Como preparar o ambiente

1. Criar e ativar o ambiente virtual (na pasta do projeto):

```powershell
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/Mac
source .venv/bin/activate
```

2. Instalar as bibliotecas:

```powershell
pip install -r requirements.txt
```

3. Criar a chave do Groq em https://console.groq.com/keys (ela começa com `gsk_` e só aparece uma vez).

4. Copiar o `.env.example` para `.env` e colocar a chave:

```txt
GROQ_API_KEY=sua-chave-aqui
OPENAI_AGENTS_DISABLE_TRACING=1
```

> ⚠️ O `.env` nunca vai pro GitHub. Ele tem que estar no `.gitignore`.

Todos os comandos abaixo são rodados na pasta do projeto, com o `.venv` ativado.

## Como testar cada questão

### Preâmbulo - Pipeline do TP1

```powershell
python pipeline_final_churn.py
```

Treina de novo o pipeline do TP1 e mostra o melhor `C` do GridSearchCV.

Saída esperada: `O valor com melhor acurácia média na validação cruzada foi C=0.01, com 80.44% de acurácia`

### Exercício 1 - Arquitetura perceber → raciocinar → agir

Só texto, não tem código. Ver o `arquitetura_perceber_raciocinar_agir.md`.

### Exercício 2 - Agente × chatbot

Só texto, não tem código. Ver o `agente_vs_chatbot.md`.

### Exercício 3 - Ambiente seguro

```powershell
python verificar_ambiente.py
```

Confere se a chave foi carregada do `.env` (sem mostrar a chave) e roda um agente simples no Groq.

Saída esperada:

```txt
Chave GROQ_API_KEY encontrada no .env
Resposta do agente: Ambiente configurado com sucesso.
```

Passo a passo completo no `setup_ambiente_sdk.md`.

### Exercício 4 - Primeiro agente (Agent + Runner)

```powershell
# roda as 2 perguntas de exemplo
python primeiro_agente.py

# ou faz uma pergunta nova
python primeiro_agente.py "Posso trocar de plano em vez de cancelar?"
```

Agente de política de cancelamento da NeoStream, rodado com `Runner.run_sync`. As respostas ficam em texto livre. Ver o `respostas_primeiro_agente.md`.

### Exercício 5 - Saída estruturada com Pydantic

```powershell
# roda a pergunta de exemplo
python agente_saida_estruturada.py

# ou faz uma pergunta nova
python agente_saida_estruturada.py "Um assinante do plano padrao, com 6 meses de assinatura, usa 5 horas por semana e fez 2 reclamações. Qual o risco dele cancelar?"
```

O mesmo agente do Ex. 4, agora com `output_type=RespostaAgente`. A resposta vem como objeto com os campos `categoria_risco`, `recomendacao` e `confianca`, impressos separados.

### Exercício 6 - Execução assíncrona

```powershell
python execucao_assincrona.py
```

Roda 2 perguntas ao mesmo tempo com `Runner.run` e `asyncio.gather`. No final mostra o tempo total e a estimativa do tempo sequencial (a soma das chamadas). Ver o `execucao_assincrona.md`.

### Exercício 7 - Estruturado + assíncrono

```powershell
python agente_estruturado_assincrono.py
```

Roda 3 perguntas ao mesmo tempo, com saída Pydantic, e valida se cada resposta respeita o esquema (sem campo faltando e sem tipo errado).

Saída esperada no final: `Total válidas: 3 de 3`. Ver o `validacao_saida_estruturada.md`.

### Exercício 8 - Agente final

```powershell
python agente_churn_final.py
```

Junta tudo: `Agent` e `Runner`, Pydantic, assíncrono e validação. Para 4 assinantes reais do dataset, calcula a probabilidade de churn com o pipeline do TP1 e manda junto com a pergunta pro agente. Demora alguns segundos no começo, porque o pipeline treina de novo.

Saída esperada no final: `Respostas válidas: 4 de 4`. As decisões de design estão no `justificativa_design_agente.md`.

## Problemas comuns

- **`Chave GROQ_API_KEY NÃO encontrada no .env`**: o `.env` não está na pasta do projeto ou o nome da variável está diferente.
- **`Error code: 400 - Failed to validate JSON` (`json_validate_failed`)**: o Groq às vezes não consegue gerar a resposta no formato do esquema. É só rodar de novo. Se continuar, confira se o modelo nos scripts é o `openai/gpt-oss-120b`.
- **`FileNotFoundError` do `assinantes_neostream.csv`**: o script tem que ser rodado de dentro da pasta do projeto, onde está o CSV.
- **Muitas chamadas ao mesmo tempo (erro 429)**: limite do plano grátis do Groq. Esperar um pouco e rodar de novo.
