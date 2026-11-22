import pandas as pd
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression

# carrega o dataset (o csv fica na mesma pasta do projeto)
dfs_assinantes_neostream = pd.read_csv("assinantes_neostream.csv")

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
pipeline_final_tp1 = pipeline.set_params(**busca.best_params_)

# treina o Pipeline final sobre todo o X_train
pipeline_final_tp1.fit(X_train, y_train)

if __name__ == "__main__":
    best_params = busca.best_params_
    best_score = busca.best_score_
    print(f'O valor com melhor acurácia média na validação cruzada foi C={best_params["modelo__C"]}, com {best_score * 100:.2f}% de acurácia')
