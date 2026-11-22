# Configuração do ambiente do OpenAI Agents SDK

Eu usei o **Groq** como LLM, porque ele tem uma API grátis e é compatível com o SDK da OpenAI. O agente continua sendo do SDK da OpenAI, só o "motor" (a LLM) que é do Groq, com o modelo `openai/gpt-oss-20b`.

## 1. Conferir a versão do Python

O SDK precisa do Python 3.11 ou mais novo.

```powershell
python --version
```

## 2. Criar e ativar o ambiente virtual

O ambiente virtual serve pra isolar as versões das bibliotecas desse projeto.

```powershell
python -m venv .venv
.venv\Scripts\activate
```

Obs.: `.venv` é a pasta do ambiente virtual. Ela é diferente do `.env`, que é o arquivo da chave.

## 3. Instalar as bibliotecas

As versões ficam registradas no `requirements.txt`. Pra instalar tudo de uma vez em outro computador:

```powershell
pip install -r requirements.txt
```

## 4. Criar a chave do Groq

1. Entrar em https://console.groq.com/keys e fazer login.
2. Clicar em **Create API Key**, dar um nome e escolher o tempo de expiração.
3. Copiar a chave na hora (começa com `gsk_`), porque o Groq só mostra ela uma vez.

## 5. Guardar a chave no .env

A chave nunca vai escrita no código. Ela fica num arquivo `.env` na pasta do projeto:

```txt
GROQ_API_KEY=sua-chave-aqui
```

Cuidado com o formato do `.env`: sem `$env:`, sem aspas e sem espaço antes ou depois do `=`.

No código, o `python-dotenv` lê esse arquivo e carrega a chave como variável de ambiente:

```py
from dotenv import load_dotenv
load_dotenv()
api_key = os.getenv("GROQ_API_KEY")
```

## 6. Não deixar a chave ir pro Git

- O `.env` e o `.venv` ficam no `.gitignore`, assim eles nunca são versionados:

```txt
.env
.venv/
```

- Pra mostrar como o `.env` deve ser, vai junto o `.env.example`, só com o nome da variável e um valor falso:

```txt
GROQ_API_KEY=sua-chave-aqui
```

## 7. Rodar o script de verificação

```powershell
python verificar_ambiente.py
```

O `verificar_ambiente.py` faz duas coisas:

1. Confere se a `GROQ_API_KEY` foi carregada do `.env`, **sem imprimir a chave**. Ele só mostra se encontrou ou não.
2. Cria um agente simples apontando pro Groq (`AsyncOpenAI` com a URL `https://api.groq.com/openai/v1` e `OpenAIChatCompletionsModel` com o modelo `openai/gpt-oss-20b`) e roda com `Runner.run_sync`. Se o agente responder, quer dizer que o SDK conseguiu usar a chave.

Saída esperada:

```txt
Chave GROQ_API_KEY encontrada no .env
Resposta do agente: Ambiente configurado com sucesso.
```

Também uso `set_tracing_disabled(True)` pra desligar o tracing, que tentaria mandar os registros pra OpenAI.
