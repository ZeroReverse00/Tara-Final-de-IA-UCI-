"""Carga, caracterización y partición del dataset cubano de electricidad.

El CSV se genera desde la publicación oficial de ONEI con
``python src/preparar_datos.py``. Esta capa solo lo lee, describe y separa, sin
modificar las cifras originales.
"""

from __future__ import annotations

import pandas as pd
from sklearn.model_selection import train_test_split

from .config import CARACTERISTICAS_ML, CONTEXTO_CUBANO, PROPORCION_TEST, RUTA_CSV, SEMILLA


def cargar_dataset() -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, list[str]]:
    """Devuelve (tabla_completa, X, y, nombres_de_características).

    ``tabla_completa`` conserva todos los indicadores para el módulo de reglas;
    ``X`` contiene únicamente las variables admitidas por el modelo de ML.
    """
    tabla = pd.read_csv(RUTA_CSV, encoding="utf-8")
    if "alta_presion_electrica" not in tabla.columns:
        raise ValueError("El CSV no contiene la etiqueta 'alta_presion_electrica'")

    X = tabla[CARACTERISTICAS_ML].copy()
    y = tabla["alta_presion_electrica"].astype(int).rename("alta_presion_electrica")
    return tabla, X, y, list(CARACTERISTICAS_ML)


def describir_dataset(tabla: pd.DataFrame, X: pd.DataFrame, y: pd.Series) -> dict:
    """Resumen descriptivo y de honestidad de la fuente."""
    return {
        "fuente": CONTEXTO_CUBANO["origen_datos"],
        "unidad_analisis": CONTEXTO_CUBANO["unidad_analisis"],
        "n_territorios": int(len(tabla)),
        "n_caracteristicas": int(X.shape[1]),
        "n_columnas_csv": int(tabla.shape[1]),
        "clase_alta": int(y.sum()),
        "clase_baja": int((y == 0).sum()),
        "proporcion_alta": round(float(y.mean()), 4),
        "valores_faltantes": int(tabla.isna().sum().sum()),
        "filas_duplicadas": int(tabla.duplicated().sum()),
        "etiqueta_es_proxy": True,
        "nota_etiqueta": (
            "La etiqueta se construye con la generación de grupos electrógenos "
            "respecto al consumo, la participación residencial y la proporción "
            "de grupos fuel. No es una variable oficial de 'crisis eléctrica'."
        ),
        "rango_consumo_total_gwh": [
            round(float(tabla["consumo_total_gwh"].min()), 4),
            round(float(tabla["consumo_total_gwh"].max()), 4),
        ],
    }


def separar_train_test(
    X: pd.DataFrame, y: pd.Series
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Partición estratificada 75/25 fija por la semilla global."""
    return train_test_split(
        X,
        y,
        test_size=PROPORCION_TEST,
        stratify=y,
        random_state=SEMILLA,
    )


def a_diccionario_territorio(fila: pd.Series) -> dict[str, float]:
    """Extrae los indicadores eléctricos que consume el sistema de reglas."""
    claves = [
        "provincia",
        "poblacion_censo",
        "consumo_total_gwh",
        "consumo_residencial_gwh",
        "pct_residencial",
        "pct_estatal",
        "pct_alumbrado_publico",
        "generacion_grupos_2022_gwh",
        "generacion_grupos_2023_gwh",
        "grupos_2023",
        "grupos_diesel_2023",
        "grupos_fuel_2023",
        "mw_instalados_2023",
        "dinamica_potencia_pct",
        "dependencia_grupos",
        "generacion_grupos_mwh_por_hab",
        "pct_grupos_fuel",
        "presion_cruda",
        "indice_presion",
    ]
    resultado = {}
    for clave in claves:
        if clave not in fila.index:
            continue
        valor = fila[clave]
        resultado[clave] = str(valor) if clave == "provincia" else float(valor)
    return resultado
