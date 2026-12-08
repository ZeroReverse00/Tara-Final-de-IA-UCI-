"""Módulo 1: aprendizaje automático sobre indicadores eléctricos cubanos.

Se comparan tres clasificadores con validación Leave-One-Out (un territorio se
deja fuera en cada pliegue), apropiada para el reducido universo de 16
territorios. El objetivo es anticipar ``alta_presion_electrica``, un proxy
didáctico, a partir de variables de consumo y estructura de la demanda.

Todas las transformaciones dependientes de los datos (imputación, recorte y
escalado) se ajustan dentro de cada pliegue para evitar fuga de información.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import LeaveOneOut, cross_val_predict, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from .config import SEMILLA


class Winsorizador(BaseEstimator, TransformerMixin):
    """Recorta valores extremos a los cuantiles aprendidos en ``fit``."""

    def __init__(self, inferior: float = 0.02, superior: float = 0.98):
        self.inferior = inferior
        self.superior = superior

    def fit(self, X, y=None):
        datos = np.asarray(X, dtype=float)
        self.limite_inf_ = np.quantile(datos, self.inferior, axis=0)
        self.limite_sup_ = np.quantile(datos, self.superior, axis=0)
        self.n_features_in_ = datos.shape[1]
        return self

    def transform(self, X):
        return np.clip(np.asarray(X, dtype=float), self.limite_inf_, self.limite_sup_)

    def get_feature_names_out(self, input_features=None):
        return np.asarray(input_features if input_features is not None else [], dtype=object)


def construir_preprocesador(X: pd.DataFrame) -> ColumnTransformer:
    """Imputación por mediana → winsorización → estandarización."""
    numericas = [c for c in X.columns if pd.api.types.is_numeric_dtype(X[c])]
    rama = Pipeline(
        [
            ("imputar", SimpleImputer(strategy="median")),
            ("recortar", Winsorizador()),
            ("escalar", StandardScaler()),
        ]
    )
    return ColumnTransformer([("num", rama, numericas)], sparse_threshold=0)


def modelos_base() -> dict[str, object]:
    """Tres clasificadores supervisados a comparar."""
    return {
        "Regresión Logística": LogisticRegression(max_iter=5000, random_state=SEMILLA),
        "Random Forest": RandomForestClassifier(
            n_estimators=300, random_state=SEMILLA, n_jobs=1
        ),
        "SVM (RBF)": SVC(kernel="rbf", probability=True, random_state=SEMILLA),
    }


def comparar_modelos(X: pd.DataFrame, y: pd.Series) -> dict:
    """Comparación Leave-One-Out; criterio de selección: F1 medio."""
    scoring = {
        "accuracy": "accuracy",
        "f1": "f1",
        "precision": "precision",
        "recall": "recall",
        "roc_auc": "roc_auc",
    }
    cv = LeaveOneOut()
    resultados = {}
    for nombre, estimador in modelos_base().items():
        pipeline = Pipeline(
            [("preprocesar", construir_preprocesador(X)), ("modelo", estimador)]
        )
        evaluacion = cross_validate(
            pipeline, X, y, cv=cv, scoring=scoring, n_jobs=1, error_score="raise"
        )
        resultados[nombre] = {}
        for metrica in scoring:
            valores = np.asarray(evaluacion[f"test_{metrica}"], dtype=float)
            definidos = valores[np.isfinite(valores)]
            if definidos.size == 0:
                resultados[nombre][metrica] = {
                    "media": None,
                    "desviacion": None,
                    "nota": "No definible: pliegues LOO con una sola clase",
                }
            else:
                resultados[nombre][metrica] = {
                    "media": round(float(np.mean(definidos)), 4),
                    "desviacion": round(float(np.std(definidos)), 4),
                }
    mejor = max(resultados, key=lambda n: resultados[n]["f1"]["media"])
    return {"por_modelo": resultados, "mejor_por_f1": mejor, "cv": "LeaveOneOut"}


def curvas_roc_validacion(X: pd.DataFrame, y: pd.Series) -> dict:
    """Probabilidades fuera de pliegue para las curvas ROC."""
    curvas = {}
    for nombre, estimador in modelos_base().items():
        pipeline = Pipeline(
            [("preprocesar", construir_preprocesador(X)), ("modelo", estimador)]
        )
        probabilidades = cross_val_predict(
            pipeline, X, y, cv=LeaveOneOut(), method="predict_proba", n_jobs=1
        )[:, 1]
        # drop_intermediate=False conserva un escalón por territorio: con 12
        # muestras, eliminar los puntos colineales ocultaba la naturaleza
        # discreta de la curva y hacía parecer que se usaban menos casos.
        fpr, tpr, _ = roc_curve(y, probabilidades, drop_intermediate=False)
        curvas[nombre] = {
            "fpr": [round(float(v), 5) for v in fpr],
            "tpr": [round(float(v), 5) for v in tpr],
            "auc": round(float(roc_auc_score(y, probabilidades)), 4),
        }
    return curvas


def ajustar_modelo(
    X_entrenamiento: pd.DataFrame,
    y_entrenamiento: pd.Series,
    nombre_modelo: str,
) -> Pipeline:
    """Ajusta el pipeline completo con el modelo indicado."""
    pipeline = Pipeline(
        [
            ("preprocesar", construir_preprocesador(X_entrenamiento)),
            ("modelo", modelos_base()[nombre_modelo]),
        ]
    )
    pipeline.fit(X_entrenamiento, y_entrenamiento)
    return pipeline


def evaluar_modelo(
    pipeline: Pipeline, X_prueba: pd.DataFrame, y_prueba: pd.Series
) -> dict:
    """Evalúa en el conjunto de prueba y devuelve métricas serializables."""
    predicciones = pipeline.predict(X_prueba)
    probabilidades = pipeline.predict_proba(X_prueba)[:, 1]
    fpr, tpr, _ = roc_curve(
        y_prueba, probabilidades, drop_intermediate=False
    )
    return {
        "accuracy": round(float(accuracy_score(y_prueba, predicciones)), 4),
        "f1": round(float(f1_score(y_prueba, predicciones, zero_division=0)), 4),
        "precision": round(float(precision_score(y_prueba, predicciones, zero_division=0)), 4),
        "recall": round(float(recall_score(y_prueba, predicciones, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_prueba, probabilidades)), 4),
        "matriz_confusion": confusion_matrix(y_prueba, predicciones).tolist(),
        "informe_clasificacion": classification_report(
            y_prueba, predicciones, output_dict=True, zero_division=0
        ),
        "curva_roc": {
            "fpr": [round(float(v), 5) for v in fpr],
            "tpr": [round(float(v), 5) for v in tpr],
        },
        "predicciones": predicciones.astype(int).tolist(),
        "probabilidades": [round(float(v), 5) for v in probabilidades],
    }


def probabilidades_loo(
    X: pd.DataFrame, y: pd.Series, nombre_modelo: str
) -> list[float]:
    """Probabilidades de la clase positiva generadas fuera de pliegue."""
    pipeline = Pipeline(
        [
            ("preprocesar", construir_preprocesador(X)),
            ("modelo", modelos_base()[nombre_modelo]),
        ]
    )
    predicciones = cross_val_predict(
        pipeline, X, y, cv=LeaveOneOut(), method="predict_proba", n_jobs=1
    )
    return [round(float(v), 5) for v in predicciones[:, 1]]


def importancia_caracteristicas(pipeline: Pipeline, caracteristicas: list[str]) -> dict:
    """Magnitud de pesos/importancias del modelo final."""
    modelo = pipeline.named_steps["modelo"]
    if hasattr(modelo, "feature_importances_"):
        valores = np.asarray(modelo.feature_importances_, dtype=float)
    elif hasattr(modelo, "coef_"):
        valores = np.abs(np.asarray(modelo.coef_, dtype=float).ravel())
    else:
        return {}
    nombres = pipeline.named_steps["preprocesar"].get_feature_names_out(caracteristicas)
    pares = sorted(zip(nombres.tolist(), valores), key=lambda p: -p[1])
    return {str(n).replace("num__", ""): round(float(v), 4) for n, v in pares}
