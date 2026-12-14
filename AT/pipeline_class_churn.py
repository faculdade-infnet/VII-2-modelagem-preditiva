import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
import joblib

# Carregando e limpando os dados
df = pd.read_csv("WA_Fn-UseC_-Telco-Customer-Churn.csv")
df["TotalCharges"] = df["TotalCharges"].replace(" ", np.nan)
df["TotalCharges"] = pd.to_numeric(df["TotalCharges"])
df = df.dropna(subset=["TotalCharges"])

# Separando features e target
X = df.drop(columns=["Churn", "customerID"])
y = df["Churn"]

# Split estratificado
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

# Colunas
colunas_numericas = X.select_dtypes(include=["int64", "float64"]).columns.tolist()
colunas_categoricas = X.select_dtypes(include=["object", "str"]).columns.tolist()

# ColumnTransformer
preprocessador = ColumnTransformer(
    transformers=[
        ("numericas", StandardScaler(), colunas_numericas),
        ("categoricas", OneHotEncoder(drop="first", handle_unknown="error"), colunas_categoricas)
    ]
)

# Pipeline
pipeline = Pipeline(steps=[
    ("preprocessamento", preprocessador),
    ("modelo", LogisticRegression(max_iter=1000, random_state=42))
])

# GridSearchCV
grade_parametros = {"modelo__C": [0.001, 0.01, 0.1, 1, 10, 100]}
busca = GridSearchCV(pipeline, grade_parametros, cv=5, scoring="roc_auc", n_jobs=-1)
busca.fit(X_train, y_train)

print(f"Melhor C: {busca.best_params_['modelo__C']}")
print(f"Melhor AUC-ROC (CV): {busca.best_score_:.4f}")

# Salvando o pipeline treinado
pipeline_final = busca.best_estimator_
joblib.dump(pipeline_final, "pipeline.joblib")
print("Pipeline salvo em pipeline.joblib")
