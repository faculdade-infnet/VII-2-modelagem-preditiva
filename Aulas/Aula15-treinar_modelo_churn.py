"""
Gera o joblib do modelo final escolhido no Exercício 10 do gabarito do TP2.

Modelo escolhido: Pipeline (ColumnTransformer + LogisticRegression) do TP1,
ajustado por GridSearchCV (C em [0.001 ... 100], AUC-ROC, 5 folds), operando
com threshold de negócio = 0,10 (recomendação dos Ex. 2 e 10).

Uso:
    python treinar_modelo_churn.py [caminho_csv] [caminho_saida_joblib]
"""
import sys
from datetime import datetime

import joblib
import sklearn
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_score, recall_score, roc_auc_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

RANDOM_STATE = 42
THRESHOLD_NEGOCIO = 0.10

CSV = sys.argv[1] if len(sys.argv) > 1 else "assinantes_neostream.csv"
SAIDA = sys.argv[2] if len(sys.argv) > 2 else "modelo_churn.joblib"

features_numericas = ["tempo_assinatura_meses", "uso_medio_semanal_horas", "numero_reclamacoes"]
features_categoricas = ["plano", "metodo_pagamento", "dispositivo_principal"]

df = pd.read_csv(CSV)
X = df[features_numericas + features_categoricas]
y = df["churn"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=RANDOM_STATE)

preprocessor = ColumnTransformer([
    ("num", StandardScaler(), features_numericas),
    ("cat", OneHotEncoder(handle_unknown="ignore"), features_categoricas),
])
pipe_lr = Pipeline([
    ("preprocessor", preprocessor),
    ("classifier", LogisticRegression(max_iter=1000, random_state=RANDOM_STATE)),
])
grid_lr = GridSearchCV(
    pipe_lr,
    {"classifier__C": [0.001, 0.01, 0.1, 1, 10, 100]},
    cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE),
    scoring="roc_auc", n_jobs=-1,
)
grid_lr.fit(X_train, y_train)
modelo = grid_lr.best_estimator_

# Métricas de teste (devem bater com a tabela do Ex. 10)
proba = modelo.predict_proba(X_test)[:, 1]
y_thr = (proba >= THRESHOLD_NEGOCIO).astype(int)
metricas = {
    "auc_roc_teste": round(float(roc_auc_score(y_test, proba)), 4),
    "precisao_teste_thr": round(float(precision_score(y_test, y_thr)), 4),
    "recall_teste_thr": round(float(recall_score(y_test, y_thr)), 4),
    "auc_roc_cv": round(float(grid_lr.best_score_), 4),
}

artefato = {
    "modelo": modelo,
    "threshold": THRESHOLD_NEGOCIO,
    "features_numericas": features_numericas,
    "features_categoricas": features_categoricas,
    "categorias": {c: sorted(df[c].unique().tolist()) for c in features_categoricas},
    "melhores_params": grid_lr.best_params_,
    "metricas": metricas,
    "descricao": "TP2 Ex. 10 — LogisticRegression (pipeline TP1) com threshold de negócio 0,10",
    "sklearn_version": sklearn.__version__,
    "treinado_em": datetime.now().isoformat(timespec="seconds"),
}
joblib.dump(artefato, SAIDA)

print("Melhores hiperparâmetros:", grid_lr.best_params_)
print("Métricas:", metricas)
print("Artefato salvo em:", SAIDA)
