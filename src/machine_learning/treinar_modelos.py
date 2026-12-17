"""
Treina e compara 3 modelos de classificação para prever ATRASOS nas entregas
da Rotaluz Distribuição (EMPRESA FICTÍCIA — DADOS SIMULADOS):

    1. Regressão Logística   (simples e interpretável)
    2. Árvore de Decisão     (regras "se... então", fácil de explicar)
    3. Floresta Aleatória    (Random Forest: várias árvores votando)

Proteções contra ajuste excessivo (overfitting):
    * divisão TEMPORAL treino × teste (o teste é usado uma única vez);
    * escolha de parâmetros com validação cruzada TEMPORAL (TimeSeriesSplit),
      somente dentro do treino;
    * complexidade limitada (profundidade máxima, mínimo de amostras por folha);
    * comparação do desempenho no treino × teste.

Rodar (pasta do projeto, .venv ativo):
    python -m src.machine_learning.treinar_modelos
Saídas: models/modelo_atraso.joblib e models/metricas_modelos.json
"""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

from src.machine_learning.preparar_dados import (VARIAVEIS_CATEGORICAS, VARIAVEIS_NUMERICAS,
                                                 dividir_treino_teste, montar_base)

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_MODELOS = RAIZ_PROJETO / "models"
SEMENTE = 42
LIMIAR_CLASSIFICACAO = 0.5    # probabilidade a partir da qual a entrega é marcada "com risco"


def criar_preprocessador() -> ColumnTransformer:
    """Prepara as variáveis para os modelos:
    * numéricas  → padronizadas (média 0, desvio 1), para a Regressão Logística comparar escalas;
    * categóricas → One-Hot: cada categoria vira uma coluna 0/1 (ex.: regiao_MG = 1).
    """
    return ColumnTransformer([
        ("numericas", StandardScaler(), VARIAVEIS_NUMERICAS),
        ("categoricas", OneHotEncoder(handle_unknown="ignore"), VARIAVEIS_CATEGORICAS),
    ])


# Cada modelo com a grade de parâmetros a testar na validação cruzada.
# class_weight="balanced" dá mais peso à classe rara (atrasos): sem isso,
# o modelo tende a virar o "preguiçoso" que sempre diz "não atrasa".
MODELOS = {
    "Regressão Logística": (
        LogisticRegression(class_weight="balanced", max_iter=2000),
        {"modelo__C": [0.1, 1.0, 10.0]},           # C menor = modelo mais "simples"
    ),
    "Árvore de Decisão": (
        DecisionTreeClassifier(class_weight="balanced", random_state=SEMENTE),
        {"modelo__max_depth": [4, 6, 8], "modelo__min_samples_leaf": [50, 200]},
    ),
    "Random Forest": (
        RandomForestClassifier(class_weight="balanced", n_estimators=200, n_jobs=-1,
                               random_state=SEMENTE),
        {"modelo__max_depth": [8, 12], "modelo__min_samples_leaf": [20, 50]},
    ),
}


def avaliar(y_real, probabilidade, limiar=LIMIAR_CLASSIFICACAO) -> dict:
    """Calcula as métricas pedidas no projeto."""
    previsto = (probabilidade >= limiar).astype(int)
    vn, fp, fn, vp = confusion_matrix(y_real, previsto).ravel()
    return {
        "acuracia": accuracy_score(y_real, previsto),
        "precisao": precision_score(y_real, previsto),
        "recall": recall_score(y_real, previsto),
        "f1": f1_score(y_real, previsto),
        "roc_auc": roc_auc_score(y_real, probabilidade),
        "matriz_confusao": {"verdadeiro_negativo": int(vn), "falso_positivo": int(fp),
                            "falso_negativo": int(fn), "verdadeiro_positivo": int(vp)},
    }


def treinar_e_comparar(base: pd.DataFrame):
    """Treina os 3 modelos, escolhe parâmetros por validação temporal e avalia no teste."""
    X_treino, X_teste, y_treino, y_teste = dividir_treino_teste(base)
    validacao_temporal = TimeSeriesSplit(n_splits=4)   # dobras em ordem de tempo

    resultados, modelos_treinados = {}, {}
    for nome, (estimador, grade) in MODELOS.items():
        pipeline = Pipeline([("preparo", criar_preprocessador()), ("modelo", estimador)])
        busca = GridSearchCV(pipeline, grade, cv=validacao_temporal, scoring="roc_auc", n_jobs=-1)
        busca.fit(X_treino, y_treino)
        melhor = busca.best_estimator_

        metricas_teste = avaliar(y_teste, melhor.predict_proba(X_teste)[:, 1])
        auc_treino = roc_auc_score(y_treino, melhor.predict_proba(X_treino)[:, 1])
        resultados[nome] = {
            "melhores_parametros": {k.replace("modelo__", ""): v for k, v in busca.best_params_.items()},
            "roc_auc_validacao_cruzada": busca.best_score_,
            "roc_auc_treino": auc_treino,
            **metricas_teste,
        }
        modelos_treinados[nome] = melhor
        print(f"{nome:<22} AUC treino {auc_treino:.3f} | validação {busca.best_score_:.3f} | "
              f"teste {metricas_teste['roc_auc']:.3f} | recall {metricas_teste['recall']:.1%}")
    return resultados, modelos_treinados, (X_treino, X_teste, y_treino, y_teste)


def escolher_melhor(resultados: dict) -> str:
    """Critério: maior ROC-AUC na VALIDAÇÃO CRUZADA (não no teste, para não 'espiar' o teste)."""
    return max(resultados, key=lambda nome: resultados[nome]["roc_auc_validacao_cruzada"])


if __name__ == "__main__":
    base = montar_base()
    resultados, modelos, (X_treino, *_ ) = treinar_e_comparar(base)
    vencedor = escolher_melhor(resultados)

    # "Entrega típica" do treino: usada para explicar cada previsão (ver sistema_risco.py).
    referencia = {**X_treino[VARIAVEIS_NUMERICAS].median().to_dict(),
                  **X_treino[VARIAVEIS_CATEGORICAS].mode().iloc[0].to_dict()}

    PASTA_MODELOS.mkdir(exist_ok=True)
    joblib.dump({"modelo": modelos[vencedor], "nome": vencedor, "referencia": referencia},
                PASTA_MODELOS / "modelo_atraso.joblib")
    with open(PASTA_MODELOS / "metricas_modelos.json", "w", encoding="utf-8") as arquivo:
        json.dump({"modelo_escolhido": vencedor, "resultados": resultados}, arquivo,
                  ensure_ascii=False, indent=2, default=float)

    tabela = pd.DataFrame(resultados).T[["acuracia", "precisao", "recall", "f1", "roc_auc"]]
    print("\nMétricas no TESTE (abr–nov/2026):")
    print(tabela.astype(float).round(3).to_string())
    print(f"\n✅ Modelo escolhido: {vencedor} → models/modelo_atraso.joblib")
