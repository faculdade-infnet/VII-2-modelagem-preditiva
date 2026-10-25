
# ==========================================================
# DECISÕES DE DESIGN
# ==========================================================
#
# Por que estratificar a divisão:
#   só uns 20% dos clientes cancelaram. Se a divisão fosse feita
#   no sorteio puro, o treino e o teste poderiam ficar com
#   quantidades diferentes de cancelamentos. Estratificando, os dois
#   ficam com a mesma porcentagem, e o teste fica parecido com a
#   realidade.
#
# Por que usar ColumnTransformer:
#   o dataset tem colunas com números e colunas com texto, e cada uma
#   precisa ser tratada de um jeito diferente. Os números são colocados
#   na mesma escala e os textos viram colunas de 0 e 1. O
#   ColumnTransformer faz cada tratamento na coluna certa, tudo de uma
#   vez, e deixa de fora as colunas que não servem pro modelo.
#
# Por que usar Pipeline em vez de fazer cada passo na mão:
#   o Pipeline junta o tratamento dos dados e o modelo num lugar só.
#   Assim o tratamento aprende só com o treino, e o teste não "vaza"
#   pro treino sem querer. Também garante que os dados novos sempre
#   passem pelos mesmos passos e na mesma ordem, sem risco de alguém
#   esquecer algum.
# ==========================================================
import pandas as pd
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression

# carrega o dataset
drive_path = "/content/drive/MyDrive/7 semester/T2-agentes-IA/TP1/"
assinantes_neostream = f'{drive_path}assinantes_neostream.csv'
dfs_assinantes_neostream = pd.read_csv(assinantes_neostream)

# separa as features (X) e o alvo (y)
X = dfs_assinantes_neostream.drop(columns=["churn"])
y = dfs_assinantes_neostream["churn"]

# divisão estratificada em treino (80%) e teste (20%), mantendo a mesma proporção de churn nos dois
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

# colunas numéricas e categóricas
colunas_numericas = ["tempo_assinatura_meses", "uso_medio_semanal_horas", "numero_reclamacoes"]
colunas_categoricas = ["plano", "metodo_pagamento", "dispositivo_principal"]

# ColumnTransformer: StandardScaler nas numéricas e OneHotEncoder nas categóricas
preprocessador = ColumnTransformer(transformers=[
    ("numericas", StandardScaler(), colunas_numericas),
    ("categoricas", OneHotEncoder(handle_unknown="ignore"), colunas_categoricas)
])

# Pipeline: primeiro o preprocessamento, depois o LogisticRegression
pipeline = Pipeline(steps=[
    ("preprocessamento", preprocessador),
    ("modelo", LogisticRegression())
])

# grade de valores para o hiperparâmetro C (etapa "modelo" + "__" + parâmetro)
grade_parametros = {
    "modelo__C": [0.01, 0.1, 1, 10, 100]
}

# GridSearchCV com validação cruzada de 5 partes, executado só com o treino
busca = GridSearchCV(pipeline, grade_parametros, cv=5)
busca.fit(X_train, y_train)

# ajusta o Pipeline final com o melhor C encontrado pelo GridSearchCV
pipeline_final = pipeline.set_params(**busca.best_params_)

# treina o Pipeline final sobre todo o X_train
pipeline_final.fit(X_train, y_train)

best_params = busca.best_params_
best_score = busca.best_score_
print(f'O valor com melhor acurácia média na validação cruzada foi C={best_params["modelo__C"]}, com {best_score * 100:.2f}% de acurácia')
