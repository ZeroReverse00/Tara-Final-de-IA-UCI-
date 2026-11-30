"""Módulo 2: conocimiento e incertidumbre (reglas + lógica difusa).

La exactitud del Módulo 1 no basta para decidir dónde invertir: los conceptos
"dependencia alta de grupos electrógenos", "demanda residencial elevada" y
"baja modernización" son vagos. Se modelan con funciones de pertenencia y se
combinan con reglas de producción mediante encadenamiento hacia adelante. La
salida es una prioridad y una acción planificable por territorio.

ADVERTENCIA: plan didáctico. No sustituye los estudios de red ni un dictamen
técnico de la Unión Eléctrica, y la etiqueta del ML es un proxy declarado.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

from .config import UMBRALES
from .datos import a_diccionario_territorio

ACCIONES_LEGIBLES = {
    "MODERNIZACION_INTEGRAL": "Modernización integral de generación y red en el territorio",
    "REDUCCION_GRUPOS": "Reducir dependencia de grupos electrógenos con inversión prioritaria",
    "REFUERZO_RESIDENCIAL": "Refuerzo de la red de distribución residencial",
    "ILUMINACION_PUBLICA": "Eficiencia de alumbrado público y control de pérdidas",
    "MONITOREO_RED": "Monitoreo y mantenimiento rutinario de la red",
    "VERIFICACION_CAMPO": "Verificación técnica en campo antes de asignar inversión",
}


# ---------------------------------------------------------------------------
# Lógica difusa
# ---------------------------------------------------------------------------
def trapecio(x: float, a: float, b: float, c: float, d: float) -> float:
    """Pertenencia trapezoida: 0 antes de a, 1 entre b y c, 0 después de d."""
    if x <= a or x >= d:
        return 0.0
    if a < x < b:
        return round((x - a) / (b - a), 4)
    if b <= x <= c:
        return 1.0
    return round((d - x) / (d - c), 4)


def campana(x: float, a: float, b: float, c: float) -> float:
    """Pertenencia triangular con núcleo en b."""
    if x <= a or x >= c:
        return 0.0
    if x < b:
        return round((x - a) / (b - a), 4)
    return round((c - x) / (c - b), 4)


def membresias(indicadores: dict[str, float], umbrales: dict | None = None) -> dict[str, float]:
    """Calcula los conceptos difusos usados por las reglas."""
    u = umbrales or UMBRALES

    dependencia = trapecio(
        float(indicadores["dependencia_grupos"]),
        u["dependencia_baja"],
        u["dependencia_media"],
        u["dependencia_alta"],
        u["dependencia_muy_alta"],
    )
    residencial = trapecio(
        float(indicadores["pct_residencial"]) / 100,
        u["residencial_baja"],
        u["residencial_media"],
        u["residencial_alta"],
        u["residencial_alta"] * 1.2,
    )
    alumbrado = trapecio(
        float(indicadores["pct_alumbrado_publico"]) / 100,
        0.0,
        u["alumbrado_alto"] * 0.5,
        u["alumbrado_alto"],
        u["alumbrado_alto"] * 2,
    )
    generacion = trapecio(
        float(indicadores["generacion_grupos_mwh_por_hab"]),
        u["generacion_baja"],
        u["generacion_media"],
        u["generacion_media"] * 2.5,
        u["generacion_media"] * 4,
    )
    dinamica = float(indicadores["dinamica_potencia_pct"])
    if dinamica <= u["perfecta_baja"] * 100:
        baja_modernizacion = 1.0
    elif dinamica >= u["perfecta_alta"] * 100:
        baja_modernizacion = 0.0
    else:
        baja_modernizacion = round(
            (u["perfecta_alta"] * 100 - dinamica)
            / ((u["perfecta_alta"] - u["perfecta_baja"]) * 100),
            4,
        )

    presion = round(min(1.0, 0.60 * dependencia + 0.40 * generacion), 4)
    demanda = round(min(1.0, 0.80 * residencial + 0.20 * alumbrado), 4)

    return {
        "presion_grupos": presion,
        "demanda_residencial": demanda,
        "baja_modernizacion": baja_modernizacion,
        "dependencia": dependencia,
        "residencial": residencial,
        "alumbrado": alumbrado,
        "generacion_per_capita": generacion,
    }


# ---------------------------------------------------------------------------
# Reglas de producción
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Regla:
    id: str
    descripcion: str
    prioridad: int
    condiciones: tuple[Callable[[dict], bool], ...]
    acciones: dict[str, Any]


class MotorReglasDifusas:
    """Motor de encadenamiento hacia adelante con resolución por prioridad."""

    def __init__(self, umbrales: dict | None = None):
        self.umbrales = umbrales or UMBRALES
        self.reglas = self._construir_reglas()

    def _construir_reglas(self) -> list[Regla]:
        u = self.umbrales

        def critica(m):
            return m["probabilidad_ml"] >= u["prob_critica"] and m["presion_grupos"] >= 0.65

        def presion_alta(m):
            return m["presion_grupos"] >= 0.60 and m["demanda_residencial"] >= 0.45

        def sin_modernizacion(m):
            return m["baja_modernizacion"] >= 0.60 and m["presion_grupos"] >= 0.40

        def demanda_media(m):
            return 0.30 <= m["demanda_residencial"] < 0.50 and m["presion_grupos"] < 0.60

        def bajo(m):
            return m["probabilidad_ml"] < u["prob_baja"] and m["presion_grupos"] < 0.30

        def contradiccion(m):
            return m["probabilidad_ml"] >= 0.65 and m["presion_grupos"] < 0.25

        def alumbrado(m):
            return m["alumbrado"] >= 0.60

        def anadir_senal(texto: str):
            return lambda m: m["senales"] + [texto]

        return [
            Regla(
                id="RE01",
                descripcion=(
                    "Si el modelo anticipa alta presión eléctrica y la presión "
                    "difusa es elevada, incluir el territorio en modernización integral."
                ),
                prioridad=100,
                condiciones=(critica,),
                acciones={"categoria": "CRITICA", "accion": "MODERNIZACION_INTEGRAL"},
            ),
            Regla(
                id="RE02",
                descripcion=(
                    "Si la dependencia de grupos es alta y hay demanda residencial, "
                    "reducir la generación de emergencia con inversión prioritaria."
                ),
                prioridad=90,
                condiciones=(presion_alta,),
                acciones={"categoria": "ALTA", "accion": "REDUCCION_GRUPOS"},
            ),
            Regla(
                id="RE03",
                descripcion=(
                    "Si la potencia instalada apenas se modernizó y persiste la presión, "
                    "aplicar inversión compensatoria de equipamiento."
                ),
                prioridad=88,
                condiciones=(sin_modernizacion,),
                acciones={"categoria": "ALTA", "accion": "REDUCCION_GRUPOS"},
            ),
            Regla(
                id="RE04",
                descripcion=(
                    "Si la demanda residencial es media y la presión es moderada, "
                    "reforzar la red de distribución residencial."
                ),
                prioridad=70,
                condiciones=(demanda_media,),
                acciones={"categoria": "MEDIA", "accion": "REFUERZO_RESIDENCIAL"},
            ),
            Regla(
                id="RE05",
                descripcion=(
                    "Si la probabilidad del modelo y la presión difusa son bajas, "
                    "mantener monitoreo y mantenimiento rutinario."
                ),
                prioridad=60,
                condiciones=(bajo,),
                acciones={"categoria": "BAJA", "accion": "MONITOREO_RED"},
            ),
            Regla(
                id="RE06",
                descripcion=(
                    "Si el modelo y las reglas difusas se contradicen, verificar el "
                    "territorio en campo antes de asignar inversión (fail-safe)."
                ),
                prioridad=95,
                condiciones=(contradiccion,),
                acciones={
                    "revision": True,
                    "accion": "VERIFICACION_CAMPO",
                    "senales": anadir_senal("CONTRADICCION_ML_DIFUSO"),
                },
            ),
            Regla(
                id="RE07",
                descripcion="Si el alumbrado público tiene peso elevado, marcar eficiencia y pérdidas.",
                prioridad=45,
                condiciones=(alumbrado,),
                acciones={"senales": anadir_senal("ALUMBRADO_PUBLICO_ELEVADO")},
            ),
        ]

    def inferir(
        self,
        probabilidad_ml: float,
        prediccion_ml: int,
        indicadores: dict[str, float],
    ) -> dict:
        """Ejecuta el razonamiento y devuelve prioridad, acción y traza."""
        u = self.umbrales
        difusas = membresias(indicadores, u)
        memoria: dict[str, Any] = {
            **indicadores,
            **difusas,
            "probabilidad_ml": float(probabilidad_ml),
            "prediccion_ml": int(prediccion_ml),
            "categoria": None,
            "accion": None,
            "revision": False,
            "senales": [],
        }

        traza: list[dict] = []
        disparadas: set[str] = set()
        hubo_cambios = True
        while hubo_cambios:
            hubo_cambios = False
            for regla in sorted(self.reglas, key=lambda r: (-r.prioridad, r.id)):
                if regla.id in disparadas or not all(c(memoria) for c in regla.condiciones):
                    continue
                efectos = []
                for clave, valor in regla.acciones.items():
                    resuelto = valor(memoria) if callable(valor) else valor
                    if clave == "categoria" and memoria["categoria"] in ("CRITICA", "ALTA"):
                        continue
                    memoria[clave] = resuelto
                    efectos.append(f"{clave}={resuelto}")
                disparadas.add(regla.id)
                traza.append(
                    {
                        "regla": regla.id,
                        "descripcion": regla.descripcion,
                        "efectos": efectos,
                    }
                )
                hubo_cambios = True

        base = (
            0.45 * difusas["presion_grupos"]
            + 0.30 * difusas["demanda_residencial"]
            + 0.25 * difusas["baja_modernizacion"]
        )
        prioridad = round(0.70 * base + 0.30 * float(probabilidad_ml), 4)

        if prioridad >= u["critica"]:
            categoria = "CRITICA"
        elif prioridad >= u["alta"]:
            categoria = "ALTA"
        elif prioridad >= u["media"]:
            categoria = "MEDIA"
        else:
            categoria = "BAJA"

        # Una revisión impide degradar silenciosamente un territorio.
        if memoria["revision"] and categoria == "BAJA":
            categoria = "MEDIA"
        if memoria["revision"]:
            accion_final = "VERIFICACION_CAMPO"
        else:
            accion_final = memoria["accion"] or {
                "CRITICA": "MODERNIZACION_INTEGRAL",
                "ALTA": "REDUCCION_GRUPOS",
                "MEDIA": "REFUERZO_RESIDENCIAL",
                "BAJA": "MONITOREO_RED",
            }[categoria]

        return {
            "provincia": str(indicadores.get("provincia", "")),
            "categoria": categoria,
            "accion": accion_final,
            "accion_legible": ACCIONES_LEGIBLES.get(accion_final, accion_final),
            "prioridad": prioridad,
            "revision": bool(memoria["revision"]),
            "senales": memoria["senales"],
            "membresias": difusas,
            "reglas_disparadas": [t["regla"] for t in traza],
            "traza": traza,
        }


def aplicar_reglas(
    tabla: pd.DataFrame,
    probabilidades: list[float],
    predicciones: list[int],
    motor: MotorReglasDifusas | None = None,
) -> list[dict]:
    """Aplica el motor a cada territorio de la tabla."""
    motor = motor or MotorReglasDifusas()
    return [
        motor.inferir(float(prob), int(pred), a_diccionario_territorio(fila))
        for (_, fila), prob, pred in zip(tabla.iterrows(), probabilidades, predicciones)
    ]


def evaluar_sistema_experto(
    tabla: pd.DataFrame,
    y_real: pd.Series,
    probabilidades: list[float],
    predicciones: list[int],
    motor: MotorReglasDifusas | None = None,
) -> dict:
    """Evalúa la decisión integrada frente a la etiqueta proxy."""
    decisiones = aplicar_reglas(tabla, probabilidades, predicciones, motor)
    binarias = np.array([1 if d["categoria"] in ("CRITICA", "ALTA") else 0 for d in decisiones])
    real = np.asarray(y_real, dtype=int)
    return {
        "accuracy": round(float(accuracy_score(real, binarias)), 4),
        "f1": round(float(f1_score(real, binarias, zero_division=0)), 4),
        "precision": round(float(precision_score(real, binarias, zero_division=0)), 4),
        "recall": round(float(recall_score(real, binarias, zero_division=0)), 4),
        "matriz_confusion": confusion_matrix(real, binarias).tolist(),
        "n_revisiones": int(sum(d["revision"] for d in decisiones)),
        "n_decisiones_modificadas": int(np.sum(binarias != np.asarray(predicciones, dtype=int))),
        "decisiones": decisiones,
    }
