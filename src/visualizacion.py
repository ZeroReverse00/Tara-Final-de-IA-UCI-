"""Generación de figuras y tablas del experimento de electricidad en Cuba."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import ConfusionMatrixDisplay

from .config import FIGURAS, TABLAS

plt.rcParams.update(
    {
        "font.size": 10.5,
        "axes.grid": True,
        "grid.alpha": 0.3,
        "figure.dpi": 120,
        "savefig.dpi": 180,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)

COLORES = ["#2563EB", "#DC2626", "#059669", "#D97706"]
CATEGORIAS = {
    "CRITICA": "#991B1B",
    "ALTA": "#DC2626",
    "MEDIA": "#D97706",
    "BAJA": "#059669",
}


def _guardar(fig, nombre: str) -> str:
    ruta = FIGURAS / nombre
    fig.tight_layout()
    fig.savefig(ruta, bbox_inches="tight")
    plt.close(fig)
    return str(ruta)


def grafico_arquitectura() -> str:
    """Arquitectura integrada anclada en el problema eléctrico cubano."""
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    fig, ax = plt.subplots(figsize=(10.2, 5.4))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.4)
    ax.axis("off")

    cajas = [
        (0.15, 1.9, 2.2, 1.5, "ONEI 2023 + Censo 2012\n16 territorios\nConsumo, grupos, potencia", "#DBEAFE"),
        (2.65, 1.9, 2.2, 1.5, "MÓDULO 1\nML: alta presión eléctrica\nvalidación Leave-One-Out", "#DCFCE7"),
        (5.15, 3.5, 2.35, 1.35, "MÓDULO 3\nAG: reparte presupuesto\nsegún prioridad", "#FEF3C7"),
        (5.15, 0.45, 2.35, 1.5, "MÓDULO 2\nReglas + difuso:\ngrupos, demanda,\nmodernización", "#FEE2E2"),
        (7.9, 1.9, 1.95, 1.5, "PLAN INDICATIVO\ninversión eléctrica\npor territorio", "#EDE9FE"),
    ]
    for x, y, w, h, texto, color in cajas:
        ax.add_patch(
            FancyBboxPatch(
                (x, y), w, h,
                boxstyle="round,pad=0.08,rounding_size=0.08",
                linewidth=1.4, edgecolor="#334155", facecolor=color,
            )
        )
        ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center", fontsize=8.6)

    flechas = [
        ((2.35, 2.65), (2.65, 2.65), ""),
        ((4.85, 2.65), (7.9, 2.65), ""),
        ((3.75, 3.4), (5.4, 3.6), "probabilidad"),
        ((6.3, 3.5), (4.4, 3.4), "subconjunto"),
        ((6.3, 2.6), (6.3, 1.95), "prob. + indicadores"),
        ((7.5, 1.2), (8.0, 2.0), ""),
    ]
    for inicio, fin, etiqueta in flechas:
        ax.add_patch(
            FancyArrowPatch(
                inicio, fin, arrowstyle="-|>", mutation_scale=14,
                linewidth=1.3, color="#475569",
            )
        )
        if etiqueta:
            ax.text(
                (inicio[0] + fin[0]) / 2,
                (inicio[1] + fin[1]) / 2 + 0.12,
                etiqueta, fontsize=7.4, ha="center", color="#475569",
            )

    ax.text(
        5, 5.13, "Priorización de inversiones eléctricas en Cuba: arquitectura integrada",
        ha="center", fontsize=12.2, fontweight="bold", color="#1E293B",
    )
    ax.text(
        5, 0.1,
        "Unidad disponible: provincias + Isla de la Juventud. No sustituye los estudios de red de la Unión Eléctrica.",
        ha="center", fontsize=8.2, color="#64748B",
    )
    return _guardar(fig, "fig00_arquitectura.png")


def grafico_indicadores(tabla: pd.DataFrame) -> str:
    """Indicadores eléctricos oficiales por territorio."""
    orden = tabla.sort_values("dependencia_grupos", ascending=False)
    fig, ejes = plt.subplots(1, 2, figsize=(12.2, 5.6), sharey=True)

    ejes[0].barh(
        orden["provincia"], orden["dependencia_grupos"] * 100, color=COLORES[0]
    )
    ejes[0].set_title("Generación con grupos / consumo facturado (%)")
    ejes[0].set_xlabel("Por ciento")

    ejes[1].barh(
        orden["provincia"], orden["pct_residencial"], color=COLORES[1]
    )
    ejes[1].set_title("Participación residencial en el consumo (%)")
    ejes[1].set_xlabel("Por ciento")

    for ax in ejes:
        ax.grid(axis="y", alpha=0.2)
        ax.tick_params(axis="y", labelsize=8)
    fig.suptitle(
        "Indicadores oficiales de presión eléctrica (ONEI, Electricidad en Cuba 2023)",
        fontsize=11.5, fontweight="bold",
    )
    return _guardar(fig, "fig01_indicadores.png")


def grafico_roc(curvas: dict) -> str:
    fig, ax = plt.subplots(figsize=(6.8, 5.2))
    for (nombre, curva), color in zip(curvas.items(), COLORES):
        ax.plot(
            curva["fpr"], curva["tpr"], lw=2, color=color,
            marker="o", markersize=3.5,
            label=f"{nombre} (AUC = {curva['auc']:.3f})",
        )
    ax.plot([0, 1], [0, 1], "--", color="gray", lw=1)
    ax.set_xlabel("Tasa de falsos positivos")
    ax.set_ylabel("Tasa de verdaderos positivos")
    ax.set_title(
        "Curvas ROC — validación Leave-One-Out (12 territorios de entrenamiento)",
        fontsize=10.5,
    )
    ax.legend(loc="lower right", fontsize=9)
    return _guardar(fig, "fig02_roc_modelos.png")


def grafico_matrices(resultados: dict) -> str:
    fig, ejes = plt.subplots(1, 2, figsize=(10.6, 4.4))
    items = [
        ("Modelo de ML", resultados["modelo_test"]["matriz_confusion"]),
        ("ML + reglas difusas", resultados["sistema_experto_test"]["matriz_confusion"]),
    ]
    for ax, (titulo, matriz) in zip(ejes, items):
        disp = ConfusionMatrixDisplay(
            confusion_matrix=np.array(matriz),
            display_labels=["Baja presión", "Alta presión"],
        )
        disp.plot(ax=ax, cmap="Blues", colorbar=False, values_format="d")
        ax.set_title(titulo)
        ax.grid(False)
    return _guardar(fig, "fig03_matrices_confusion.png")


def grafico_convergencia(historial: list[dict]) -> str:
    generaciones = [h["generacion"] for h in historial]
    mejor = [h["mejor_fitness"] for h in historial]
    medio = [h["fitness_medio"] for h in historial]
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    ax.plot(generaciones, mejor, "o-", color=COLORES[1], lw=2, label="Mejor fitness")
    ax.plot(generaciones, medio, "s--", color=COLORES[0], lw=1.6, label="Fitness medio")
    ax.set_xlabel("Generación")
    ax.set_ylabel("Aptitud (cobertura ponderada por prioridad y demanda)")
    ax.set_title("Convergencia del algoritmo genético")
    ax.legend()
    return _guardar(fig, "fig04_convergencia_ag.png")


def grafico_prioridades(resultados: dict) -> str:
    decisiones = resultados["planificacion"]["decisiones"]
    tabla_ord = sorted(decisiones, key=lambda d: d["prioridad"])
    nombres = [d["provincia"] for d in tabla_ord]
    valores = [d["prioridad"] for d in tabla_ord]
    colores = [CATEGORIAS[d["categoria"]] for d in tabla_ord]
    fig, ax = plt.subplots(figsize=(8.2, 5.6))
    ax.barh(nombres, valores, color=colores)
    ax.set_xlabel("Prioridad integrada (0-1)")
    ax.set_title("Prioridad calculada para la inversión eléctrica")
    ax.set_xlim(0, 1)
    ax.grid(axis="y", alpha=0.2)
    manejadores = [
        plt.Rectangle((0, 0), 1, 1, color=color, label=cat)
        for cat, color in CATEGORIAS.items()
    ]
    ax.legend(handles=manejadores, title="Categoría", fontsize=8, loc="lower right")
    return _guardar(fig, "fig05_prioridades.png")


def grafico_asignacion(resultados: dict) -> str:
    ag = resultados["algoritmo_genetico"]
    provincias = list(ag["asignacion"].keys())
    genetico = [ag["asignacion"][p] for p in provincias]
    voraz = [ag["asignacion_voraz"][p] for p in provincias]
    marginal = [
        ag.get("asignacion_voraz_marginal", ag["asignacion_voraz"])[p]
        for p in provincias
    ]
    pos = np.arange(len(provincias))
    ancho = 0.27
    fig, ax = plt.subplots(figsize=(11.8, 4.8))
    ax.bar(pos - ancho, genetico, ancho, label="Algoritmo genético", color=COLORES[0])
    ax.bar(
        pos, voraz, ancho, label="Voraz round-robin", color=COLORES[2], alpha=0.75
    )
    ax.bar(
        pos + ancho,
        marginal,
        ancho,
        label="Voraz marginal",
        color=COLORES[3],
        alpha=0.75,
    )
    ax.set_xticks(pos)
    ax.set_xticklabels(provincias, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("Unidades convencionales de inversión")
    ax.set_title("Reparto del presupuesto limitado de inversión eléctrica")
    ax.legend()
    return _guardar(fig, "fig06_asignacion.png")


def grafico_membresias() -> str:
    """Curvas de pertenencia difusa usadas por el Módulo 2."""
    from .config import UMBRALES

    u = UMBRALES

    def hombro(v, a, b):
        if v <= a:
            return 0.0
        if v >= b:
            return 1.0
        return (v - a) / (b - a)

    def trapecio(v, a, b, c, d):
        if v <= a or v >= d:
            return 0.0
        if v < b:
            return (v - a) / (b - a)
        if v <= c:
            return 1.0
        return (d - v) / (d - c)

    x = np.linspace(0, 0.6, 300)
    y_dependencia = np.array(
        [hombro(v, u["dependencia_baja"], u["dependencia_alta"]) for v in x]
    )
    xb = np.linspace(0, 0.9, 300)
    y_residencial = np.array(
        [
            trapecio(
                v,
                u["residencial_baja"],
                u["residencial_media"],
                u["residencial_alta"],
                u["residencial_alta"] * 1.2,
            )
            for v in xb
        ]
    )
    xc = np.linspace(0, 30, 300)
    y_modernizacion = np.array(
        [
            hombro(v, u["modernizacion_caida_baja"], u["modernizacion_caida_alta"])
            for v in xc
        ]
    )

    fig, ejes = plt.subplots(1, 3, figsize=(13.2, 4.2))
    ejes[0].plot(x, y_dependencia, color=COLORES[0], lw=2)
    ejes[0].set_title("Dependencia de grupos")
    ejes[0].set_xlabel("Generación de grupos / consumo")
    ejes[1].plot(xb, y_residencial, color=COLORES[1], lw=2)
    ejes[1].set_title("Demanda residencial")
    ejes[1].set_xlabel("Participación residencial en el consumo")
    ejes[2].plot(xc, y_modernizacion, color=COLORES[3], lw=2)
    ejes[2].set_title("Baja modernización")
    ejes[2].set_xlabel("Caída de potencia 2023 vs 2022 (puntos porcentuales)")
    for ax in ejes:
        ax.set_ylabel("Grado de pertenencia")
        ax.set_ylim(0, 1.05)
    fig.suptitle("Funciones de pertenencia del sistema de reglas", fontweight="bold")
    return _guardar(fig, "fig07_membresias.png")


def guardar_tablas(resultados: dict) -> list[str]:
    rutas = []

    filas = []
    for nombre, metricas in resultados["comparacion_modelos"]["por_modelo"].items():
        fila = {"modelo": nombre}
        for metrica, valores in metricas.items():
            fila[f"{metrica}_media"] = valores["media"]
            fila[f"{metrica}_desv"] = valores["desviacion"]
        filas.append(fila)
    ruta = TABLAS / "tabla01_validacion_loo.csv"
    pd.DataFrame(filas).to_csv(ruta, index=False)
    rutas.append(str(ruta))

    comparacion = pd.DataFrame(
        [
            {
                "configuracion": "Modelo de ML (prueba)",
                "f1": resultados["modelo_test"]["f1"],
                "accuracy": resultados["modelo_test"]["accuracy"],
                "precision": resultados["modelo_test"]["precision"],
                "recall": resultados["modelo_test"]["recall"],
            },
            {
                "configuracion": "ML + reglas difusas (prueba)",
                "f1": resultados["sistema_experto_test"]["f1"],
                "accuracy": resultados["sistema_experto_test"]["accuracy"],
                "precision": resultados["sistema_experto_test"]["precision"],
                "recall": resultados["sistema_experto_test"]["recall"],
            },
        ]
    )
    ruta = TABLAS / "tabla02_comparacion_final.csv"
    comparacion.to_csv(ruta, index=False)
    rutas.append(str(ruta))

    prioridades = pd.DataFrame(
        [
            {
                "provincia": d["provincia"],
                "probabilidad_ml": resultados["planificacion"]["probabilidades"][i],
                "prioridad": d["prioridad"],
                "categoria": d["categoria"],
                "accion": d["accion_legible"],
                "revision": d["revision"],
                "reglas": ";".join(d["reglas_disparadas"]),
            }
            for i, d in enumerate(resultados["planificacion"]["decisiones"])
        ]
    )
    ruta = TABLAS / "tabla03_prioridades.csv"
    prioridades.to_csv(ruta, index=False)
    rutas.append(str(ruta))

    ag = resultados["algoritmo_genetico"]
    asignacion = pd.DataFrame(
        [
            {
                "provincia": p,
                "prioridad": prioridades.set_index("provincia").loc[p, "prioridad"],
                "asignacion_genetica": ag["asignacion"][p],
                "asignacion_voraz": ag["asignacion_voraz"][p],
                "asignacion_voraz_marginal": ag.get(
                    "asignacion_voraz_marginal", {}
                ).get(p),
                "cobertura": ag["cobertura"][p],
            }
            for p in ag["asignacion"]
        ]
    )
    ruta = TABLAS / "tabla04_asignacion.csv"
    asignacion.to_csv(ruta, index=False)
    rutas.append(str(ruta))

    return rutas


def generar_todas_las_figuras(resultados: dict, tabla: pd.DataFrame) -> dict:
    return {
        "arquitectura": grafico_arquitectura(),
        "indicadores": grafico_indicadores(tabla),
        "roc": grafico_roc(resultados["curvas_roc"]),
        "matrices": grafico_matrices(resultados),
        "convergencia": grafico_convergencia(resultados["algoritmo_genetico"]["historial"]),
        "prioridades": grafico_prioridades(resultados),
        "asignacion": grafico_asignacion(resultados),
        "membresias": grafico_membresias(),
        "tablas": guardar_tablas(resultados),
    }
