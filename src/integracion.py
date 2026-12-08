"""Orquestación de los tres módulos del sistema inteligente de electricidad.

Flujo:
    ONEI 2023 → (Módulo 1) ML con Leave-One-Out
              → (Módulo 2) reglas + lógica difusa → prioridad territorial
              → (Módulo 3) AG reparte presupuesto limitado
              → resultados, figuras y tablas.

El conjunto de prueba no interviene en la selección de modelo ni en la
planificación genética; esta última usa el modelo reajustado con los 16
territorios para obtener las prioridades del plan indicativo. Ese plan es
descriptivo: no es una evaluación independiente del sistema.
"""

from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd

from . import datos, visualizacion
from .algoritmo_genetico import AlgoritmoGeneticoInversion
from .config import (
    AUTOR,
    CONTEXTO_CUBANO,
    CURSO,
    GRUPO,
    NOMBRE_ARCHIVO,
    RESULTADOS,
    SEMILLA,
    UMBRALES,
    UNIVERSIDAD,
)
from .pipeline_ml import (
    ajustar_modelo,
    comparar_modelos,
    curvas_roc_validacion,
    evaluar_modelo,
    importancia_caracteristicas,
    probabilidades_loo,
)
from .sistema_experto import (
    MotorReglasDifusas,
    aplicar_reglas,
    evaluar_sistema_experto,
)


def _evaluar_variante_ablacion(
    tabla: pd.DataFrame, y: pd.Series, columnas: list[str]
) -> dict:
    """Repite la comparación LOO y la prueba para un subconjunto de variables."""
    X_variante = tabla[columnas]
    X_train, X_test, y_train, y_test = datos.separar_train_test(X_variante, y)
    comparacion = comparar_modelos(X_train, y_train)
    mejor = comparacion["mejor_por_f1"]
    evaluacion = evaluar_modelo(
        ajustar_modelo(X_train, y_train, mejor), X_test, y_test
    )
    return {
        "n_caracteristicas": len(columnas),
        "variables": list(columnas),
        "loo_mejor_modelo": mejor,
        "loo_f1": comparacion["por_modelo"][mejor]["f1"]["media"],
        "test_f1": evaluacion["f1"],
        "test_accuracy": evaluacion["accuracy"],
        "test_recall": evaluacion["recall"],
        "test_roc_auc": evaluacion["roc_auc"],
    }


def ejecutar_sistema(verbose: bool = True) -> dict:
    """Ejecuta el experimento completo y persiste todos los resultados."""
    inicio = time.time()

    def avisar(mensaje: str) -> None:
        if verbose:
            print(f"[INFO] {mensaje}", flush=True)

    # ------------------------------------------------------------------
    # 1. Datos oficiales
    # ------------------------------------------------------------------
    avisar("Cargando dataset cubano de electricidad (ONEI 2023 + Censo 2012)...")
    tabla, X, y, nombres = datos.cargar_dataset()
    descripcion = datos.describir_dataset(tabla, X, y)
    X_train, X_test, y_train, y_test = datos.separar_train_test(X, y)
    tabla_test = tabla.loc[X_test.index].copy()
    descripcion["n_train"] = int(len(X_train))
    descripcion["n_test"] = int(len(X_test))

    # ------------------------------------------------------------------
    # 2. Módulo 1: aprendizaje automático
    # ------------------------------------------------------------------
    avisar("Módulo 1: comparando modelos con validación Leave-One-Out...")
    comparacion = comparar_modelos(X_train, y_train)
    mejor_modelo = comparacion["mejor_por_f1"]
    avisar(f"Mejor modelo según F1: {mejor_modelo}")

    avisar("Calculando curvas ROC fuera de pliegue...")
    curvas_roc = curvas_roc_validacion(X_train, y_train)

    modelo_entrenado = ajustar_modelo(X_train, y_train, mejor_modelo)
    evaluacion_test = evaluar_modelo(modelo_entrenado, X_test, y_test)
    probabilidades_test = evaluacion_test["probabilidades"]
    predicciones_test = evaluacion_test["predicciones"]

    # Ablación: documenta cuánto depende el proxy de sus indicadores de origen.
    avisar("Ablación de características para medir la dependencia del proxy...")
    variantes_ablacion = {
        "con_duplicados_residenciales": list(nombres)
        + ["consumo_residencial_gwh", "pct_residencial"],
        "sin_generacion_per_capita": [
            c for c in nombres if c != "generacion_grupos_mwh_por_hab"
        ],
    }
    ablacion = {
        "nota": (
            "Variantes entrenadas con la misma partición y semilla. "
            "'con_duplicados_residenciales' reincorpora las dos variables que "
            "reproducen el 25 % residencial de la etiqueta; "
            "'sin_generacion_per_capita' retira la variable asociada al 60 % de "
            "la etiqueta. Sirve para declarar la circularidad del proxy, no "
            "para elegir modelo."
        ),
        "final": {
            "n_caracteristicas": len(nombres),
            "variables": list(nombres),
            "loo_mejor_modelo": mejor_modelo,
            "loo_f1": comparacion["por_modelo"][mejor_modelo]["f1"]["media"],
            "test_f1": evaluacion_test["f1"],
            "test_accuracy": evaluacion_test["accuracy"],
        },
        "variantes": {
            nombre: _evaluar_variante_ablacion(tabla, y, columnas)
            for nombre, columnas in variantes_ablacion.items()
        },
    }

    # ------------------------------------------------------------------
    # 3. Módulo 2: reglas de producción + lógica difusa
    # ------------------------------------------------------------------
    avisar("Módulo 2: aplicando reglas difusas a los territorios de prueba...")
    motor = MotorReglasDifusas(UMBRALES)
    experto_test = evaluar_sistema_experto(
        tabla_test, y_test, probabilidades_test, predicciones_test, motor
    )
    avisar(
        f"Experto: {experto_test['n_revisiones']} revisiones, "
        f"{experto_test['n_decisiones_modificadas']} decisiones modificadas"
    )

    # Modelo reajustado con el universo completo para generar el plan indicativo.
    avisar("Reajustando el modelo con los 16 territorios para la planificación...")
    modelo_final = ajustar_modelo(X, y, mejor_modelo)
    probabilidades_all = [round(float(v), 5) for v in modelo_final.predict_proba(X)[:, 1]]
    predicciones_all = modelo_final.predict(X).astype(int).tolist()
    decisiones_all = aplicar_reglas(tabla, probabilidades_all, predicciones_all, motor)
    prioridades = [d["prioridad"] for d in decisiones_all]

    # Probabilidades Leave-One-Out del modelo seleccionado, para transparencia.
    loo_probabilidades = probabilidades_loo(X, y, mejor_modelo)
    comparacion["probabilidades_loo"] = loo_probabilidades

    # ------------------------------------------------------------------
    # 4. Módulo 3: optimización presupuestaria
    # ------------------------------------------------------------------
    avisar("Módulo 3: ejecutando algoritmo genético de asignación presupuestaria...")
    ag = AlgoritmoGeneticoInversion()
    optimizacion = ag.ejecutar(tabla, prioridades)
    avisar(
        f"AG: fitness {optimizacion['fitness']:.4f} vs voraz "
        f"{optimizacion['fitness_voraz']:.4f} "
        f"({optimizacion['mejora_porcentual']:+.2f}%)"
    )

    importancias = importancia_caracteristicas(modelo_final, nombres)

    resultados = {
        "metadatos": {
            "titulo": CONTEXTO_CUBANO["titulo"],
            "autor": AUTOR,
            "grupo": GRUPO,
            "curso": CURSO,
            "universidad": UNIVERSIDAD,
            "nombre_archivo": NOMBRE_ARCHIVO,
            "semilla": SEMILLA,
            "umbrales_experto": UMBRALES,
            "contexto_cubano": CONTEXTO_CUBANO,
            "declaracion_ia": (
                "Se empleó un asistente de IA generativa (OpenCode) como apoyo en la "
                "depuración del código, la extracción de tablas, la generación de "
                "figuras y sugerencias de redacción. El estudiante revisó, validó y "
                "asumió la responsabilidad técnica total del contenido. Las cifras "
                "provienen de ONEI; la etiqueta y las reglas son construcciones "
                "didácticas declaradas, no dictámenes oficiales."
            ),
            "tiempo_ejecucion_seg": round(time.time() - inicio, 2),
        },
        "descripcion_dataset": descripcion,
        "ablacion_caracteristicas": ablacion,
        "comparacion_modelos": comparacion,
        "curvas_roc": curvas_roc,
        "mejor_modelo": mejor_modelo,
        "modelo_test": evaluacion_test,
        "sistema_experto_test": experto_test,
        "planificacion": {
            "probabilidades": probabilidades_all,
            "predicciones": predicciones_all,
            "decisiones": decisiones_all,
            "prioridades": [round(float(p), 4) for p in prioridades],
            "importancias": importancias,
        },
        "algoritmo_genetico": optimizacion,
        "resumen_cubano": {
            "territorios": len(tabla),
            "consumo_total_gwh": round(float(tabla["consumo_total_gwh"].sum()), 4),
            "consumo_residencial_gwh": round(float(tabla["consumo_residencial_gwh"].sum()), 4),
            "generacion_grupos_2023_gwh": round(
                float(tabla["generacion_grupos_2023_gwh"].sum()), 4
            ),
            "prioridad_media": round(float(np.mean(prioridades)), 4),
            "n_criticidad_alta": int(
                sum(d["categoria"] in ("CRITICA", "ALTA") for d in decisiones_all)
            ),
        },
    }

    avisar("Generando figuras y tablas...")
    rutas = visualizacion.generar_todas_las_figuras(resultados, tabla)
    resultados["figuras"] = rutas

    ruta_json = RESULTADOS / "metricas.json"
    with open(ruta_json, "w", encoding="utf-8") as archivo:
        json.dump(resultados, archivo, ensure_ascii=False, indent=2)
    avisar(f"Resultados guardados en {ruta_json}")

    return resultados
