import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder

# carrega o dataset
drive_path = "/content/drive/MyDrive/7 semester/T2-agentes-IA/TP1/"
assinantes_neostream = f'{drive_path}assinantes_neostream.csv'
dfs_assinantes_neostream = pd.read_csv(assinantes_neostream)

# separa as features (X) e o alvo (y)
X = dfs_assinantes_neostream.drop(columns=["churn"])
y = dfs_assinantes_neostream["churn"]

# divide em treino (80%) e teste (20%), mantendo a mesma proporção de churn nos dois
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

# colunas numéricas e categóricas
colunas_numericas = ["tempo_assinatura_meses", "uso_medio_semanal_horas", "numero_reclamacoes"]
colunas_categoricas = ["plano", "metodo_pagamento", "dispositivo_principal"]

# StandardScaler nas numéricas e OneHotEncoder nas categóricas
preprocessador = ColumnTransformer(transformers=[
    ("numericas", StandardScaler(), colunas_numericas),
    ("categoricas", OneHotEncoder(handle_unknown="ignore"), colunas_categoricas)
])

# fit só no treino e transform no treino e no teste (sem data leakage)
X_train_transformado = preprocessador.fit_transform(X_train)
X_test_transformado = preprocessador.transform(X_test)
