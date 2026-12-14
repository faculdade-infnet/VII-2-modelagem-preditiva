# Modelagem Preditiva e Construção de Agentes de IA — AT

## Estrutura

- `modelagem_churn.ipynb` — Exercícios 1 a 7 (notebook com código e gráficos)
- `config_agente.py` — Exercício 9 (agente com memória de curto prazo)
- `saida_estruturada_assincrona.py` — Exercício 10 (saída Pydantic + asyncio.gather)
- `tool_campos_entrada.py` — Exercício 11 (ferramenta com @function_tool e entrada tipada)
- `api_http.py` — Exercício 12 (API Flask servindo o pipeline treinado)
- `agente_api.py` — Exercício 12 (agente que consulta a API via requests)
- `memoria.py` — Exercício 13 (memória curto e longo prazo em SQLite)
- `sistema_agente_churn.py` — Exercício 14 (sistema ponta a ponta)
- `pipeline_teleconnect.pkl` — Pipeline treinado no Exercício 3
- `relatorio.pdf` — Exercícios 8 a 14 (texto e evidências)

## Configuração do ambiente

### 1. Criar ambiente virtual

```bash
py -m venv .venv --upgrade-deps
.venv\Scripts\Activate.ps1
```

### 2. Instalar dependências

```bash
pip install -r requirements.txt
```

Ou manualmente:

```bash
pip install jupyter nbconvert scikit-learn pandas numpy matplotlib seaborn joblib python-dotenv openai-agents requests flask
```

### 3. Configurar chave de API

Criar um arquivo `.env` na raiz do projeto com a chave do Groq:

```
GROQ_API_KEY="gsk-..."
```

## Executar o notebook (Exercícios 1-7)

```bash
jupyter nbconvert --execute --inplace "modelagem_churn.ipynb"
```

## Executar os scripts

```bash
# Exercício 9 — agente com memória de curto prazo
python config_agente.py

# Exercício 10 — saída estruturada + execução assíncrona
python saida_estruturada_assincrona.py

# Exercício 11 — ferramenta com entrada tipada
python tool_campos_entrada.py

# Exercício 12 — API + agente (dois terminais)
python api_http.py                # Terminal 1: sobe a API na porta 5000
python agente_api.py              # Terminal 2: roda o agente

# Exercício 13 — memória persistente (rodar 2x para testar reidratação)
python memoria.py                 # 1ª execução: cria histórico e fatos
python memoria.py                 # 2ª execução: reidrata do SQLite

# Exercício 14 — sistema ponta a ponta (dois terminais)
python api_http.py                # Terminal 1: sobe a API
python sistema_agente_churn.py    # Terminal 2: roda o sistema completo
# No teste 3, pare a API e pressione Enter para demonstrar a falha graceful
```

## Gerar requirements.txt

```bash
pip freeze > requirements.txt
```

![Descrição](documentos/enunciado_AT.png)
