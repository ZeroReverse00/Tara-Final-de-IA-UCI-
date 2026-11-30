"""Configuración global del proyecto de electricidad en Cuba.

Centraliza rutas, semillas, umbrales y presupuesto para que el experimento sea
reproducible y modificable desde un único lugar.

HONESTIDAD DE DATOS
-------------------
Los indicadores proceden de la publicación oficial de ONEI "Electricidad en
Cuba. Indicadores Seleccionados. Enero - Diciembre 2023" y del Censo de
Población y Viviendas 2012 (solo como fuente de población territorial). La
unidad disponible es la provincia, más el municipio especial Isla de la
Juventud (16 territorios). La etiqueta ``alta_presion_electrica`` es un PROXY
didáctico derivado de la generación con grupos electrógenos; no es una variable
oficial ni un dictamen de la Unión Eléctrica.
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# Identificación del trabajo (usada también en los entregables)
# ---------------------------------------------------------------------------
AUTOR = "Ernesto Acosta Newhall"
GRUPO = "401"
CURSO = "2026-2027"
UNIVERSIDAD = "Universidad de Ciencias Informáticas (UCI)"
TITULO_CORTO = "ElectricidadCuba"
NOMBRE_ARCHIVO = f"TC_Grupo{GRUPO}_Acosta_{TITULO_CORTO}"
TITULO = (
    "Priorización inteligente de inversiones eléctricas en Cuba: "
    "aprendizaje automático, reglas difusas y optimización genética"
)

CONTEXTO_CUBANO = {
    "titulo": TITULO,
    "problema": (
        "En 2023 la generación bruta cubana cayó respecto a 2022 mientras la "
        "importación de energía eléctrica y el consumo crecieron. Los grupos "
        "electrógenos son una respuesta costosa y contaminante a esa brecha; "
        "decidir dónde invertir primero para reducir su uso es un problema de "
        "priorización con datos territoriales limitados."
    ),
    "unidad_analisis": (
        "15 provincias + municipio especial Isla de la Juventud (16 territorios). "
        "La publicación oficial consultada no desagrega estos indicadores por "
        "municipio."
    ),
    "origen_datos": (
        "ONEI, 'Electricidad en Cuba. Indicadores Seleccionados. Enero - "
        "Diciembre 2023' (edición 2024), hojas DESTINO, DCFPP, GGEPP, ENUMGE, "
        "PTIG y BALANCE; población del Censo de Población y Viviendas 2012."
    ),
    "decision": (
        "Plan indicativo de inversión eléctrica con un presupuesto limitado, "
        "orientado a reducir la dependencia de generación de emergencia y "
        "atender la demanda residencial."
    ),
    "advertencia": (
        "Trabajo didáctico. Ni el proxy de presión eléctrica ni el plan genético "
        "sustituyen el balance eléctrico, los estudios de red ni la planificación "
        "oficial de la Unión Eléctrica."
    ),
    "checklist": [
        "¿El problema es cubano y aparece en título, resumen y archivos? → sí.",
        "¿Los datos son cubanos y oficiales? → sí, ONEI 2012/2023.",
        "¿Se declara la unidad de análisis disponible? → provincias, no municipios.",
        "¿Se declara que la etiqueta es un proxy derivado? → sí.",
        "¿Las reglas usan conceptos locales (provincias, consumo, grupos)? → sí.",
        "¿Hay nota explícita de que no es un plan oficial? → sí.",
    ],
}

# ---------------------------------------------------------------------------
# Rutas del proyecto (independientes del directorio desde el que se ejecute)
# ---------------------------------------------------------------------------
RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "datos"
RUTA_CSV = DATOS / "electricidad_cuba_onei2023.csv"
RUTA_XLSX = DATOS / "electricidad_cuba_2023.xlsx"
RUTA_POBLACION = DATOS / "poblacion_censo2012_aux.csv"
RESULTADOS = RAIZ / "resultados"
FIGURAS = RESULTADOS / "figuras"
TABLAS = RESULTADOS / "tablas"
INFORME = RAIZ / "informe"
PRESENTACION = RAIZ / "presentacion"

for _directorio in (RESULTADOS, FIGURAS, TABLAS, INFORME, PRESENTACION):
    _directorio.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Reproducibilidad y validación
# ---------------------------------------------------------------------------
SEMILLA = 42
PROPORCION_TEST = 0.25
N_SPLITS = 16  # Leave-One-Out (un territorio sale en cada pliegue)

# Características del Módulo 1. Se excluyen las variables que construyen la
# etiqueta (generación con grupos, potencia instalada y número de grupos) para
# evitar fuga directa de información.
CARACTERISTICAS_ML = [
    "consumo_total_gwh",
    "consumo_residencial_gwh",
    "pct_residencial",
    "pct_estatal",
    "pct_alumbrado_publico",
    "generacion_grupos_mwh_por_hab",
]

# ---------------------------------------------------------------------------
# Módulo 2: reglas de producción + lógica difusa
# ---------------------------------------------------------------------------
UMBRALES = {
    # Funciones de pertenencia trapezoidales / triangulares
    "dependencia_baja": 0.12,
    "dependencia_media": 0.22,
    "dependencia_alta": 0.35,
    "dependencia_muy_alta": 0.55,
    "residencial_baja": 0.55,
    "residencial_media": 0.65,
    "residencial_alta": 0.72,
    "alumbrado_alto": 0.015,
    "perfecta_baja": 0.05,
    "perfecta_media": 0.12,
    "perfecta_alta": 0.20,
    "generacion_baja": 0.60,
    "generacion_media": 1.00,
    # Decisión final
    "critica": 0.70,
    "alta": 0.52,
    "media": 0.34,
    "prob_critica": 0.75,
    "prob_baja": 0.30,
}

# ---------------------------------------------------------------------------
# Módulo 3: algoritmo genético para asignación presupuestaria
# ---------------------------------------------------------------------------
PRESUPUESTO = 10_000  # unidades convencionales de inversión (no pesos cubanos)
PASO = 50             # resolución de cada gen
MIN_GEN = 1           # 50 unidades mínimas por territorio
MAX_GEN = 30          # 1500 unidades máximas por territorio

GA = {
    "tamano_poblacion": 24,
    "generaciones": 60,
    "prob_cruce": 0.85,
    "prob_mutacion": 0.10,
    "tamano_torneo": 3,
    "n_elitas": 2,
}
