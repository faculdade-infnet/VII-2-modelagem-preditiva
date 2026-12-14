# Modelagem Preditiva e Construção de Agentes de IA — AT

## Estrutura

- `modelagem_churn.ipynb` — Exercícios 1 a 7 (notebook com código e gráficos)
- `config_agente.py` — Exercício 9 (agente com Session)
- `relatorio.pdf` — Exercícios 8 a 14 (texto e evidências)

## Configuração do ambiente

### 1. Criar ambiente virtual

```bash
py -m venv .venv --upgrade-deps
.venv\Scripts\Activate.ps1
```

### 2. Instalar dependências

```bash
pip install jupyter nbconvert scikit-learn pandas numpy matplotlib seaborn joblib python-dotenv openai-agents
```

Ou, se já tiver o `requirements.txt`:

```bash
pip install -r requirements.txt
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

## Executar o agente (Exercício 9)

```bash
python config_agente.py
```

## Executar saída estruturada (Exercício 10)

```bash
python saida_estruturada_assincrona.py
```

## Gerar requirements.txt

```bash
pip freeze > requirements.txt
```

![Descrição](documentos/enunciado_AT.png)
