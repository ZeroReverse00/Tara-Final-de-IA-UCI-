"""Punto de entrada del Trabajo de Curso: electricidad en Cuba.

Ejecuta los tres módulos y muestra un resumen. Todo lo necesario para
reproducir el experimento está en este archivo y en el paquete ``src``.

Uso:
    python main.py
"""

import warnings

from sklearn.exceptions import UndefinedMetricWarning

from src.integracion import ejecutar_sistema

warnings.filterwarnings(
    "ignore", message=".*probability.*parameter was deprecated.*", category=FutureWarning
)
# En Leave-One-Out hay pliegues con una sola clase; AUC y F1 no están definidos
# en esos pliegues y sklearn avisa. El promedio se calcula con los valores que
# sí son definibles y la limitación se documenta en el informe.
warnings.filterwarnings("ignore", category=UndefinedMetricWarning)


def main() -> None:
    resultados = ejecutar_sistema(verbose=True)

    print("\n" + "=" * 74)
    print("PRIORIZACION DE INVERSIONES ELECTRICAS EN CUBA - RESUMEN")
    print("=" * 74)
    desc = resultados["descripcion_dataset"]
    print(f"Fuente: {desc['fuente']}")
    print(f"Unidad: {desc['unidad_analisis']}")
    print(
        f"Territorios: {desc['n_territorios']} "
        f"(train {desc['n_train']} / test {desc['n_test']}), "
        f"clase alta {desc['clase_alta']} / baja {desc['clase_baja']}"
    )
    print(f"Mejor modelo (Leave-One-Out): {resultados['mejor_modelo']}")

    print("\nValidación Leave-One-Out (F1 medio):")
    for nombre, metricas in resultados["comparacion_modelos"]["por_modelo"].items():
        desv = metricas["f1"]["desviacion"]
        desv_txt = f"{desv:.4f}" if desv is not None else "n/d"
        media = metricas["f1"]["media"]
        media_txt = f"{media:.4f}" if media is not None else "n/d"
        print(f"  - {nombre:<22} {media_txt} +/- {desv_txt}")

    print("\nConjunto de prueba (4 territorios):")
    for etiqueta, clave in (
        ("Modelo de ML", "modelo_test"),
        ("ML + reglas difusas", "sistema_experto_test"),
    ):
        m = resultados[clave]
        print(
            f"  - {etiqueta:<22} F1={m['f1']:.4f}  Accuracy={m['accuracy']:.4f}  "
            f"Recall={m['recall']:.4f}  Precision={m['precision']:.4f}"
        )

    exp = resultados["sistema_experto_test"]
    print(
        f"\nReglas: {exp['n_revisiones']} territorios enviados a verificación, "
        f"{exp['n_decisiones_modificadas']} decisiones modificadas."
    )

    ag = resultados["algoritmo_genetico"]
    print(
        f"\nAlgoritmo genético: fitness {ag['fitness']:.4f} vs voraz "
        f"{ag['fitness_voraz']:.4f} ({ag['mejora_porcentual']:+.2f}%), "
        f"{ag['presupuesto_usado']}/{ag['presupuesto']} unidades ejecutadas en "
        f"{ag['parametros']['generaciones']} generaciones "
        f"({ag['n_evaluaciones']} evaluaciones)."
    )

    resumen = resultados["resumen_cubano"]
    print(
        f"\nPlan indicativo: {resumen['n_criticidad_alta']}/"
        f"{resumen['territorios']} territorios en categoría CRITICA/ALTA, "
        f"prioridad media {resumen['prioridad_media']:.4f}."
    )
    print("\nPrioridades más altas:")
    for decision in sorted(
        resultados["planificacion"]["decisiones"],
        key=lambda d: -d["prioridad"],
    )[:5]:
        print(
            f"  - {decision['provincia']:<22} {decision['prioridad']:.4f}  "
            f"{decision['categoria']}"
        )

    print(f"\nTiempo total: {resultados['metadatos']['tiempo_ejecucion_seg']} s")
    print("Resultados completos: resultados/metricas.json")
    print("=" * 74)


if __name__ == "__main__":
    main()
