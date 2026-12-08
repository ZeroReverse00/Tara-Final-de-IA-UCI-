"""Genera el informe técnico (artículo) en PDF sobre la electricidad en Cuba.

Lee ``resultados/metricas.json`` y las figuras producidas por el sistema, de modo
que el documento refleja exactamente el experimento ejecutado. Requiere
``reportlab`` y ``Pillow`` (requirements-doc.txt).

Uso:
    python informe/generar_informe.py
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

RAIZ = Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / "resultados"
SALIDA = RAIZ / "informe" / "TC_Grupo401_Acosta_ElectricidadCuba.pdf"

with open(RESULTADOS / "metricas.json", encoding="utf-8") as archivo:
    R = json.load(archivo)

CONTEXTO = R["metadatos"]["contexto_cubano"]
DESC = R["descripcion_dataset"]
CV = R["comparacion_modelos"]["por_modelo"]
MEJOR = R["mejor_modelo"]
ML = R["modelo_test"]
EXP = R["sistema_experto_test"]
PLAN = R["planificacion"]
AG = R["algoritmo_genetico"]
RESUMEN = R["resumen_cubano"]
ABL = R.get("ablacion_caracteristicas", {})
VARIANTES_ABL = ABL.get("variantes", {})
ABL_DUP = VARIANTES_ABL.get("con_duplicados_residenciales", {})
ABL_GEN = VARIANTES_ABL.get("sin_generacion_per_capita", {})

# ---------------------------------------------------------------------------
# Estilos
# ---------------------------------------------------------------------------
AZUL = colors.HexColor("#1E3A8A")
AZUL_CLARO = colors.HexColor("#EFF6FF")
GRIS = colors.HexColor("#475569")
LINEA = colors.HexColor("#CBD5E1")


def _fuentes_portada() -> tuple[str, str]:
    """Usa Arial si está disponible; si no, Helvetica (idéntico en esencia)."""
    try:
        pdfmetrics.registerFont(TTFont("Arial", r"C:\Windows\Fonts\arial.ttf"))
        pdfmetrics.registerFont(TTFont("Arial-Bold", r"C:\Windows\Fonts\arialbd.ttf"))
        return "Arial", "Arial-Bold"
    except Exception:
        return "Helvetica", "Helvetica-Bold"


FUENTE, FUENTE_NEGRITA = _fuentes_portada()

hoja = getSampleStyleSheet()
TITULO = ParagraphStyle(
    "titulo", parent=hoja["Title"], fontName="Helvetica-Bold", fontSize=17,
    leading=21, alignment=TA_CENTER, textColor=AZUL, spaceAfter=8,
)
SUBTITULO = ParagraphStyle(
    "subtitulo", fontName="Helvetica", fontSize=11, leading=15,
    alignment=TA_CENTER, textColor=GRIS, spaceAfter=10,
)
H1 = ParagraphStyle(
    "h1", fontName="Helvetica-Bold", fontSize=13, leading=16,
    textColor=colors.black, spaceBefore=13, spaceAfter=6,
)
H2 = ParagraphStyle(
    "h2", fontName="Helvetica-Bold", fontSize=10.8, leading=14,
    textColor=colors.black, spaceBefore=9, spaceAfter=4,
)
CUERPO = ParagraphStyle(
    "cuerpo", fontName="Helvetica", fontSize=9.4, leading=13.4,
    alignment=TA_JUSTIFY, spaceAfter=6,
)
RESUMEN_ESTILO = ParagraphStyle(
    "resumen", parent=CUERPO, fontSize=9.2, leading=13, leftIndent=10,
    rightIndent=10,
)
CELDA = ParagraphStyle("celda", fontName="Helvetica", fontSize=7.8, leading=10)
CELDA_CAB = ParagraphStyle(
    "celda_cab", fontName="Helvetica-Bold", fontSize=7.8, leading=10,
    textColor=colors.white,
)
PIECELL = ParagraphStyle(
    "piececell", fontName="Helvetica-Oblique", fontSize=8.2, leading=11,
    textColor=GRIS, alignment=TA_CENTER, spaceAfter=8,
)
REF = ParagraphStyle(
    "ref", fontName="Helvetica", fontSize=8.4, leading=11.5,
    leftIndent=12, firstLineIndent=-12, spaceAfter=4,
)

# Portada inspirada en la plantilla oficial de trabajos extraclase (UCI/CITEC).
PORTADA_UNI = ParagraphStyle(
    "portada_uni", fontName=FUENTE_NEGRITA, fontSize=16, leading=20,
    alignment=TA_CENTER, textColor=colors.black,
)
PORTADA_TITULO = ParagraphStyle(
    "portada_titulo", fontName=FUENTE, fontSize=18, leading=23,
    alignment=TA_CENTER, textColor=colors.black,
)
PORTADA_MATERIA = ParagraphStyle(
    "portada_materia", fontName=FUENTE_NEGRITA, fontSize=18, leading=23,
    alignment=TA_CENTER, textColor=colors.black,
)
PORTADA_NORMAL = ParagraphStyle(
    "portada_normal", fontName=FUENTE, fontSize=18, leading=23,
    alignment=TA_CENTER, textColor=colors.black,
)
PORTADA_PIE = ParagraphStyle(
    "portada_pie", fontName=FUENTE_NEGRITA, fontSize=12, leading=16,
    alignment=TA_CENTER, textColor=colors.black,
)
PORTADA_URL = ParagraphStyle(
    "portada_url", fontName=FUENTE, fontSize=9.5, leading=13,
    alignment=TA_CENTER, textColor=GRIS,
)


def P(texto: str, estilo=CUERPO) -> Paragraph:
    return Paragraph(texto, estilo)


def tabla(filas: list[list], anchos: list[float], cabecera: bool = True) -> Table:
    datos = []
    for i, fila in enumerate(filas):
        estilo = CELDA_CAB if (cabecera and i == 0) else CELDA
        datos.append([c if hasattr(c, "wrap") else P(str(c), estilo) for c in fila])
    estilo_tabla = [
        ("GRID", (0, 0), (-1, -1), 0.4, LINEA),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]
    if cabecera:
        estilo_tabla += [
            ("BACKGROUND", (0, 0), (-1, 0), AZUL),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, AZUL_CLARO]),
        ]
    else:
        estilo_tabla += [
            ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, AZUL_CLARO])
        ]
    resultado = Table(datos, colWidths=[a * cm for a in anchos], repeatRows=1 if cabecera else 0)
    resultado.setStyle(TableStyle(estilo_tabla))
    return resultado


def figura(clave: str, ancho_cm: float = 15.8) -> Image:
    ruta = Path(R["figuras"][clave])
    with PILImage.open(ruta) as imagen:
        ancho_px, alto_px = imagen.size
    escala = (ancho_cm * cm) / ancho_px
    return Image(str(ruta), width=ancho_cm * cm, height=alto_px * escala)


def fmt(valor, decimales: int = 4) -> str:
    """Formatea métricas que pueden ser ``null`` (AUC no definible en LOO)."""
    if valor is None:
        return "n/d"
    return f"{float(valor):.{decimales}f}"


def pie(canvas, documento):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.4)
    canvas.setFillColor(GRIS)
    canvas.drawString(2.2 * cm, A4[1] - 1.3 * cm,
                      "TC - Priorización de inversiones eléctricas en Cuba - Grupo 401")
    canvas.drawRightString(A4[0] - 2.2 * cm, A4[1] - 1.3 * cm,
                           "Ernesto Acosta Newhall")
    canvas.setStrokeColor(LINEA)
    canvas.line(2.2 * cm, A4[1] - 1.45 * cm, A4[0] - 2.2 * cm, A4[1] - 1.45 * cm)
    canvas.line(2.2 * cm, 1.32 * cm, A4[0] - 2.2 * cm, 1.32 * cm)
    canvas.drawString(2.2 * cm, 0.98 * cm,
                      "UCI - Inteligencia Artificial - 2026-2027")
    canvas.drawRightString(A4[0] - 2.2 * cm, 0.98 * cm, f"Página {documento.page}")
    canvas.restoreState()


def pie_portada(canvas, documento):
    """La portada no lleva encabezado, igual que la plantilla de la UCI."""
    canvas.saveState()
    canvas.restoreState()


historia: list = []

# ===========================================================================
# PORTADA (ESTILO VISUAL DE LA PLANTILLA UCI/CITEC) Y RESUMEN
# ===========================================================================
logo = Image(str(RAIZ / "informe" / "logo_uci.jpg"), width=153, height=99)
logo.hAlign = "CENTER"
historia.append(Spacer(1, 0.10 * cm))
historia.append(logo)
historia.append(Spacer(1, 0.12 * cm))
historia.append(P("UNIVERSIDAD DE LAS CIENCIAS INFORMÁTICAS", PORTADA_UNI))
historia.append(P("FACULTAD CITEC", PORTADA_UNI))
historia.append(Spacer(1, 0.40 * cm))
historia.append(P(f"Título: {CONTEXTO['titulo']}", PORTADA_TITULO))
historia.append(Spacer(1, 0.40 * cm))
historia.append(P(
    "Trabajo de Curso de Inteligencia Artificial",
    PORTADA_MATERIA,
))
historia.append(Spacer(1, 0.22 * cm))
historia.append(P("Autor: Ernesto Acosta Newhall, 401", PORTADA_NORMAL))
historia.append(Spacer(1, 0.30 * cm))
historia.append(P("Curso: 2026-2027", PORTADA_NORMAL))
historia.append(Spacer(1, 0.85 * cm))
historia.append(P("La Habana, 9 de diciembre de 2026", PORTADA_PIE))
historia.append(P("«Año del Centenario del Comandante en Jefe Fidel Castro Ruz»", PORTADA_PIE))
historia.append(Spacer(1, 0.25 * cm))
historia.append(P(
    "URL pública del repositorio: https://github.com/ZeroReverse00/Tara-Final-de-IA-UCI-",
    PORTADA_URL,
))

historia.append(PageBreak())

historia.append(Spacer(1, 0.15 * cm))
historia.append(P("<b>Resumen</b>", H2))
historia.append(P(
    "Se diseñó e implementó un sistema de apoyo a la decisión para priorizar "
    "inversiones eléctricas en Cuba a partir de estadísticas oficiales de la "
    "Oficina Nacional de Estadística e Información (ONEI). La unidad de análisis "
    "disponible en las tablas públicas es el territorio —15 provincias y el "
    "municipio especial Isla de la Juventud— y no el municipio. El Módulo 1 "
    "compara regresión logística, Random Forest y SVM con validación "
    "<i>Leave-One-Out</i> para anticipar una etiqueta proxy de alta presión "
    "eléctrica, construida con la generación de grupos electrógenos respecto al "
    "consumo, la demanda residencial y la composición de esos grupos. De sus "
    "entradas se excluyeron las dos variables que reproducen de forma exacta el "
    "componente residencial, y la ablación declara la circularidad restante. "
    "El Módulo 2 combina siete reglas de producción con funciones de pertenencia "
    "difusas para convertir la probabilidad en una categoría, una acción y una "
    "traza auditable. El Módulo 3 aplica un algoritmo genético que reparte un "
    "presupuesto limitado: supera a una voraz round-robin, aunque una voraz por "
    "ganancia marginal resulta ligeramente mejor, lo que se informa sin "
    "exageración. El mejor clasificador por F1 medio fue "
    f"{MEJOR} ({fmt(CV[MEJOR]['f1']['media'])}). En el conjunto de prueba de 4 "
    f"territorios, el modelo obtuvo F1 = {fmt(ML['f1'])} y ROC-AUC = "
    f"{fmt(ML['roc_auc'])}, mientras que el sistema integrado obtuvo F1 = "
    f"{fmt(EXP['f1'])}. Este contraste motiva la reflexión final sobre por qué "
    "la exactitud es insuficiente en decisiones públicas con costes asimétricos "
    "e incertidumbre."
    , RESUMEN_ESTILO
))
historia.append(Spacer(1, 0.1 * cm))
historia.append(P(
    "<b>Palabras clave:</b> electricidad en Cuba, ONEI, grupos electrógenos, "
    "aprendizaje automático, lógica difusa, reglas de producción, algoritmo "
    "genético, priorización territorial, exactitud insuficiente.", RESUMEN_ESTILO
))
historia.append(PageBreak())

# ===========================================================================
# 1. INTRODUCCIÓN
# ===========================================================================
historia.append(P("Introducción", H1))
historia.append(P(
    "El sistema eléctrico cubano enfrenta una brecha entre generación, consumo e "
    "importación. Según la hoja BALANCE de la fuente oficial consultada, en 2023 "
    "la generación bruta fue de 15 331,1 GWh, la importación de energía eléctrica "
    "alcanzó 4 493,8 GWh y el consumo ascendió a 16 051,3 GWh; las pérdidas "
    "totales fueron 3 716,5 GWh, de las cuales 3 080,6 GWh corresponden a "
    "distribución. En ese contexto, los grupos electrógenos sostienen parte del "
    "servicio con costes operativos y ambientales elevados."
))
historia.append(P(
    "Decidir dónde invertir para reducir esa dependencia no es únicamente un "
    "problema de predicción: es un problema de priorización bajo incertidumbre, "
    "con información territorial limitada, conceptos vagos y consecuencias "
    "asimétricas. Un territorio con alta generación de emergencia y fuerte "
    "demanda residencial puede merecer atención antes que otro con mejor "
    "comportamiento aparente, aun cuando una etiqueta binaria diga lo contrario."
))
historia.append(P(
    "Este trabajo integra los tres paradigmas del curso en un único flujo "
    "anclado en Cuba: (i) aprendizaje automático para estimar presión eléctrica "
    "a partir de magnitudes de consumo y estructura de la demanda; (ii) "
    "conocimiento experto e incertidumbre mediante reglas y lógica difusa; y "
    "(iii) búsqueda y optimización mediante un algoritmo genético que reparte un "
    "presupuesto finito. La contribución no es una nueva métrica de exactitud, "
    "sino una arquitectura auditable que transforma datos oficiales en una "
    "decisión explicable y modificable."
))
historia.append(P(
    "La pregunta de investigación es: <b>¿cómo combinar indicadores eléctricos "
    "oficiales, reglas interpretables y optimización evolutiva para proponer un "
    "plan indicativo de inversión eléctrica por territorio en Cuba?</b> Como "
    "subproducto, se responde explícitamente a la reflexión exigida sobre la "
    "insuficiencia de la exactitud."
))
historia.append(P(
    "El desarrollo comienza con los datos oficiales y su unidad de análisis, "
    "continúa con la arquitectura y los tres módulos, integra resultados y "
    "responde a la pregunta de reflexión, trata ética y límites, y cierra con "
    "las conclusiones y el trabajo futuro."
))

historia.append(PageBreak())

# ===========================================================================
# DESARROLLO
# ===========================================================================
historia.append(P("Desarrollo", H1))

# ===========================================================================
# 2. DATOS
# ===========================================================================
historia.append(P("Datos oficiales y unidad de análisis", H1))
historia.append(P(
    "Se utilizaron las hojas DESTINO, DCFPP, GGEPP, ENUMGE, PTIG y BALANCE de "
    "la publicación ONEI «Electricidad en Cuba. Indicadores Seleccionados. Enero "
    "- Diciembre 2023» (edición 2024). La población por provincia se tomó del "
    "Censo de Población y Viviendas 2012 únicamente para construir indicadores "
    "per cápita. El script <font face='Courier'>src/preparar_datos.py</font> lee "
    "el XLSX directamente de su XML interno, normaliza los nombres territoriales "
    "y comprueba que haya exactamente 16 filas, sin faltantes ni duplicados."
))
historia.append(P(
    f"El dataset resultante tiene {DESC['n_territorios']} filas y "
    f"{DESC['n_columnas_csv']} columnas. El Módulo 1 usa "
    f"{DESC['n_caracteristicas']} variables de entrada y una etiqueta binaria. "
    f"El consumo facturado agregado por los 16 territorios es "
    f"{RESUMEN['consumo_total_gwh']:,.1f} GWh, la generación con grupos "
    f"electrógenos es {RESUMEN['generacion_grupos_2023_gwh']:,.1f} GWh y el "
    f"consumo residencial suma {RESUMEN['consumo_residencial_gwh']:,.1f} GWh. "
    f"No hay valores faltantes ({DESC['valores_faltantes']}) ni filas "
    f"duplicadas ({DESC['filas_duplicadas']}); la clase alta del proxy tiene "
    f"{DESC['clase_alta']} territorios y la baja {DESC['clase_baja']}."
))
historia.append(P("Etiqueta derivada y prevención de fuga", H2))
historia.append(P(
    "No existe en las fuentes una variable oficial que diga «alta presión "
    "eléctrica». Por ello se construyó un índice didáctico que combina, con "
    "ponderaciones 0,60 / 0,25 / 0,15, la generación con grupos electrógenos "
    "respecto al consumo facturado, la participación residencial y la proporción "
    "de grupos que usan fuel. La mediana del índice define "
    "<font face='Courier'>alta_presion_electrica</font>. <b>Se declara que se "
    "trata de un proxy didáctico, no de una medición oficial.</b>"
))
historia.append(P(
    "Para reducir la fuga de información, el clasificador usa cuatro entradas: "
    "consumo total, porcentaje estatal, porcentaje de alumbrado público y "
    "generación con grupos por habitante. Se excluyeron "
    "<font face='Courier'>consumo_residencial_gwh</font> y "
    "<font face='Courier'>pct_residencial</font> porque su cociente reproduce "
    "exactamente el 25 % residencial del índice y son redundantes entre sí; la "
    "ablación confirma que reincorporarlas deja las métricas iguales "
    f"(F1 LOO {fmt(ABL_DUP.get('loo_f1'))}, F1 prueba "
    f"{fmt(ABL_DUP.get('test_f1'))}). También se declara una circularidad "
    "residual: la generación per cápita está ligada al 60 % de la etiqueta y, al "
    f"retirarla, el F1 de prueba cae a {fmt(ABL_GEN.get('test_f1'))} y el F1 LOO "
    f"a {fmt(ABL_GEN.get('loo_f1'))}. El Módulo 1 se interpreta, por tanto, como "
    "un detector del proxy, no como un predictor causal independiente."
))
historia.append(P(
    "La hoja PTIG rotula la columna de potencia instalada como «Gigawatt», pero "
    "los valores nacionales (2 601,22 en 2022 y 2 480,40 en 2023) son coherentes "
    "con megawatts. El código renombra el campo a "
    "<font face='Courier'>mw_instalados_2023</font> y la sospecha de error de "
    "rotulación se declara aquí; no se inventa ninguna cifra. La dependencia "
    "puede superar 1.0 cuando la generación con grupos excede el consumo "
    "facturado (Isla de la Juventud, 1.1553); se interpreta como saturación de "
    "la señal, no como un porcentaje literal."
))
historia.append(figura("indicadores", 15.8))
historia.append(P(
    "Figura 1. Indicadores eléctricos oficiales por territorio: dependencia de "
    "grupos electrógenos y participación residencial (ONEI, 2023).", PIECELL
))

# ===========================================================================
# 3. ARQUITECTURA
# ===========================================================================
historia.append(P("Arquitectura integrada", H1))
historia.append(P(
    "El flujo parte del CSV derivado de ONEI. El Módulo 1 genera probabilidades "
    "fuera de pliegue para seleccionar modelo y un modelo reajustado con los 16 "
    "territorios para la planificación. El Módulo 2 toma esa probabilidad y los "
    "indicadores eléctricos, calcula grados difusos y aplica reglas hasta obtener "
    "una prioridad y una acción legible. El Módulo 3 usa esas prioridades como "
    "entrada de la función de aptitud y propone el reparto presupuestario. El "
    "conjunto de prueba no interviene en la selección de modelo ni en la "
    "planificación. El plan se calcula con el modelo reajustado sobre los 16 "
    "territorios, por lo que es descriptivo y no una evaluación independiente."
))
historia.append(figura("arquitectura", 15.8))
historia.append(P("Figura 2. Arquitectura del sistema de priorización de inversiones eléctricas.", PIECELL))

# ===========================================================================
# 4. MÓDULO 1
# ===========================================================================
historia.append(P("Módulo 1: aprendizaje automático", H1))
historia.append(P("Preprocesamiento y validación", H2))
historia.append(P(
    "Se empleó un <font face='Courier'>ColumnTransformer</font> con imputación "
    "por mediana, winsorización a los cuantiles 2 % y 98 % y estandarización. "
    "Todas las transformaciones se ajustan dentro de cada pliegue. Dado el "
    "reducido número de territorios, se usó <i>Leave-One-Out</i> en el conjunto "
    "de entrenamiento (12 territorios) para comparar tres clasificadores: "
    "regresión logística, Random Forest y SVM con núcleo RBF. El criterio de "
    "selección fue el F1 medio. La partición de prueba (4 territorios) es "
    "estratificada y fija, con semilla 42."
))
historia.append(tabla([
    ["Modelo", "F1 (media ± desv.)", "Exactitud", "Precisión", "Recall", "ROC-AUC"],
    *[
        [
            nombre,
            f"{fmt(m['f1']['media'])} ± {fmt(m['f1']['desviacion'])}",
            fmt(m["accuracy"]["media"]),
            fmt(m["precision"]["media"]),
            fmt(m["recall"]["media"]),
            fmt(m["roc_auc"]["media"]),
        ]
        for nombre, m in CV.items()
    ],
], [3.6, 3.5, 2.3, 2.3, 2.3, 2.4]))
historia.append(P(
    "Tabla 1. Comparación con validación <i>Leave-One-Out</i> sobre entrenamiento. "
    "«n/d» indica que el AUC no es definible porque en ese pliegue aparece una "
    "sola clase; se prefiere declarar la limitación a promediar un valor "
    "artificial.", PIECELL
))
historia.append(P(
    f"El criterio F1 medio seleccionó {MEJOR}. Las variables con mayor influencia "
    "en el modelo reajustado fueron "
    + ", ".join(
        f"{nombre} ({valor})"
        for nombre, valor in list(PLAN["importancias"].items())[:3]
    )
    + ". La generación per cápita domina el modelo, lo que confirma la "
    "advertencia sobre la circularidad del proxy: el clasificador aprende sobre "
    "todo la señal más próxima a la etiqueta. Si dos modelos empatan, se "
    "conserva el primero en el orden de comparación "
    "para que la selección sea determinista. Cada marcador de la Figura 3 "
    "corresponde a un territorio; la forma escalonada refleja el tamaño "
    "muestral, no un defecto del modelo."
))
historia.append(figura("roc", 12.4))
historia.append(P(
    "Figura 3. Curvas ROC con probabilidades fuera de pliegue; cada marcador "
    "es un territorio de validación.", PIECELL
))

historia.append(P("Evaluación en el conjunto de prueba", H2))
historia.append(P(
    f"El modelo seleccionado alcanzó exactitud = {fmt(ML['accuracy'])}, "
    f"F1 = {fmt(ML['f1'])}, precisión = {fmt(ML['precision'])}, "
    f"recall = {fmt(ML['recall'])} y ROC-AUC = {fmt(ML['roc_auc'])}. La matriz "
    f"de confusión fue {ML['matriz_confusion']}. Con solo cuatro territorios en "
    "prueba, un cambio de una decisión altera la exactitud en 25 puntos. Estas "
    "cifras se leen como evidencia de inestabilidad muestral, no como una "
    "afirmación definitiva sobre la calidad del clasificador."
))

# ===========================================================================
# 5. MÓDULO 2
# ===========================================================================
historia.append(P("Módulo 2: reglas de producción e incertidumbre difusa", H1))
historia.append(P(
    "Los conceptos «dependencia alta de grupos electrógenos», «demanda "
    "residencial elevada» y «baja modernización» no son binarios. Se "
    "implementaron funciones trapezoidales, triangulares y de hombro que "
    "devuelven un grado de pertenencia, y se combinaron en tres magnitudes: "
    "<i>presion_grupos</i> (dependencia y generación per cápita), "
    "<i>demanda_residencial</i> (participación residencial y alumbrado público) "
    "y <i>baja_modernizacion</i> (caída de la potencia instalada). La "
    "dependencia usa un hombro monótono que crece de 0.12 a 0.35 y se satura: "
    "así los territorios más dependientes no quedan castigados con pertenencia "
    "cero, como ocurría con el trapecio anterior. La baja modernización se "
    "calcula como 100 menos la «Dinámica» de PTIG, es decir, la caída de "
    "potencia de 2023 frente a 2022 en puntos porcentuales. El motor de "
    "encadenamiento hacia adelante dispara las reglas por prioridad, deja "
    "constancia de cada una en una traza y permite que una regla escale la "
    "categoría, nunca que la degrade."
))
reglas_resumen = [
    ("RE01", "100", "Probabilidad ML ≥ 0.75 y presión ≥ 0.65 → modernización integral"),
    ("RE02", "90", "Presión ≥ 0.60 y demanda ≥ 0.45 → reducir dependencia de grupos"),
    ("RE03", "88", "Baja modernización (caída de potencia) ≥ 0.60 y presión ≥ 0.40 → inversión compensatoria para reducir grupos"),
    ("RE04", "70", "Demanda media (0.30–0.50) y presión < 0.60 → reforzar red residencial"),
    ("RE05", "60", "Probabilidad < 0.30 y presión < 0.30 → monitoreo de la red"),
    ("RE06", "95", "Modelo alto pero presión difusa baja → verificación en campo"),
    ("RE07", "45", "Alumbrado público elevado → señal ALUMBRADO_PUBLICO_ELEVADO"),
]
historia.append(tabla(
    [["Regla", "Prioridad", "Condición y consecuencia"]] + [list(r) for r in reglas_resumen],
    [1.6, 1.9, 12.9]
))
historia.append(P("Tabla 2. Base de reglas de priorización eléctrica (diseño didáctico).", PIECELL))
historia.append(figura("membresias", 12.6))
historia.append(P("Figura 4. Ejemplos de funciones de pertenencia difusa del Módulo 2.", PIECELL))

historia.append(P("Política de seguridad y trazabilidad", H2))
historia.append(P(
    "La prioridad final combina 70 % del núcleo difuso y 30 % de la probabilidad "
    "del modelo. La categoría se obtiene del puntaje cuando ninguna regla se "
    "activa, y una regla solo puede escalarla, nunca degradarla. Categoría y "
    "prioridad responden a preguntas distintas: la primera expresa severidad "
    "cualitativa —incluidas reglas específicas, como el refuerzo residencial— y "
    "la segunda ordena el reparto presupuestario, por lo que pueden no coincidir. "
    "La regla RE06 actúa como mecanismo de "
    "seguridad: si el modelo y el conocimiento difuso se contradicen, el "
    "territorio se envía a <i>verificación en campo</i> en lugar de aceptar "
    "silenciosamente la predicción. Cada decisión conserva las reglas disparadas, "
    "lo que permite explicar el plan ante un decisor."
))
historia.append(P("Resultados del módulo sobre la prueba", H2))
historia.append(P(
    f"El sistema integrado alcanzó exactitud = {fmt(EXP['accuracy'])}, "
    f"F1 = {fmt(EXP['f1'])}, precisión = {fmt(EXP['precision'])} y "
    f"recall = {fmt(EXP['recall'])}, con matriz {EXP['matriz_confusion']}. "
    f"Modificó {EXP['n_decisiones_modificadas']} de {DESC['n_test']} decisiones "
    f"del modelo y activó {EXP['n_revisiones']} revisiones. "
    "<b>Esta comparación no es una validación independiente</b>: el módulo "
    "difuso observa los indicadores que intervienen en la construcción de la "
    "etiqueta proxy. La diferencia de F1 debe interpretarse como coherencia "
    "interna del razonamiento, no como superioridad estadística frente al "
    "clasificador: el sistema gana precisión pero pierde recall, porque deja de "
    "señalar un territorio de clase alta. Ese intercambio se declara y debe "
    "decidirse con el decisor según el coste asimétrico de cada error."
))
historia.append(figura("matrices", 12.2))
historia.append(P("Figura 5. Matrices de confusión del modelo y del sistema integrado en prueba.", PIECELL))

# ===========================================================================
# 6. MÓDULO 3
# ===========================================================================
historia.append(P("Módulo 3: optimización evolutiva del presupuesto", H1))
historia.append(P(
    "El cromosoma es un vector de 16 genes enteros; cada gen representa unidades "
    "de inversión en múltiplos de 50 unidades convencionales. La reparación de "
    "restricciones garantiza un mínimo de un paso por territorio, un máximo de "
    "30 y el agotamiento exacto del presupuesto de 10 000 unidades. La aptitud "
    "combina una curva de cobertura saturante ponderada por la prioridad difusa "
    "y por el consumo residencial relativo, con penalizaciones por inversión en "
    "territorios de baja prioridad y por presupuesto no ejecutado."
))
historia.append(tabla([
    ["Parámetro", "Valor", "Parámetro", "Valor"],
    ["Población", str(AG["parametros"]["tamano_poblacion"]),
     "Generaciones", str(AG["parametros"]["generaciones"])],
    ["Cruce", str(AG["parametros"]["prob_cruce"]),
     "Mutación", str(AG["parametros"]["prob_mutacion"])],
    ["Torneo", str(AG["parametros"]["tamano_torneo"]),
     "Elitismo", str(AG["parametros"]["n_elitas"])],
    ["Presupuesto", f"{AG['presupuesto']:,}",
     "Paso / mínimo / máximo", f"{AG['parametros']['paso']} / {AG['parametros']['min_gen']} / {AG['parametros']['max_gen']}"],
    ["Evaluaciones únicas", str(AG["n_evaluaciones"]), "Semilla", "42"],
], [3.3, 4.8, 3.6, 4.7]))
historia.append(P("Tabla 3. Parámetros del algoritmo genético.", PIECELL))
historia.append(figura("convergencia", 13.0))
historia.append(P("Figura 6. Convergencia del mejor fitness y del fitness medio.", PIECELL))
historia.append(P(
    f"El mejor individuo ejecutó {AG['presupuesto_usado']:,} de "
    f"{AG['presupuesto']:,} unidades, con fitness {fmt(AG['fitness'])} frente a "
    f"{fmt(AG['fitness_voraz'])} de la voraz round-robin "
    f"({AG['mejora_porcentual']:+.2f} %). Frente a una voraz por ganancia "
    f"marginal, el AG queda en {AG['mejora_vs_voraz_marginal']:+.2f} %. Se "
    "reportan ambas líneas base para no exagerar: en este problema casi "
    "separable y cóncavo, una heurística marginal es muy competitiva y el AG no "
    "garantiza el óptimo. Su aporte es explorar el espacio y respetar "
    "restricciones cuando cambian los ponderadores, el presupuesto o el número "
    "de territorios."
))
historia.append(figura("asignacion", 15.2))
historia.append(P("Figura 7. Reparto del presupuesto: algoritmo genético frente a las dos variantes voraces.", PIECELL))

# ===========================================================================
# 7. RESULTADOS INTEGRADOS Y REFLEXIÓN
# ===========================================================================
historia.append(P("Integración, resultados y reflexión", H1))
historia.append(P(
    "La tabla 4 reúne las dos configuraciones evaluadas en el conjunto de "
    "prueba. El acoplamiento es real: la probabilidad del Módulo 1 alimenta las "
    "reglas, y la prioridad resultante alimenta la función de aptitud del Módulo "
    "3 para todo el universo de territorios."
))
historia.append(tabla([
    ["Configuración", "F1", "Exactitud", "Precisión", "Recall"],
    ["ML (modelo seleccionado)", fmt(ML["f1"]), fmt(ML["accuracy"]), fmt(ML["precision"]), fmt(ML["recall"])],
    ["ML + reglas difusas", fmt(EXP["f1"]), fmt(EXP["accuracy"]), fmt(EXP["precision"]), fmt(EXP["recall"])],
], [6.2, 2.5, 2.6, 2.6, 2.5]))
historia.append(P(
    "Tabla 4. Comparación en el conjunto de prueba. Véase la salvedad sobre la "
    "etiqueta proxy en la sección «¿Por qué no basta la exactitud?».", PIECELL
))

historia.append(P("Plan indicativo de inversión eléctrica", H2))
historia.append(P(
    f"El plan calculó {RESUMEN['n_criticidad_alta']} de "
    f"{RESUMEN['territorios']} territorios en categoría CRITICA o ALTA, con "
    f"prioridad media {fmt(RESUMEN['prioridad_media'])}. Las cinco prioridades "
    "más altas se muestran en la tabla 5. Son el resultado de un modelo y unas "
    "reglas didácticas, <b>no un ranking oficial</b>."
))
historia.append(tabla([
    ["Territorio", "Prioridad", "Categoría", "Acción propuesta", "Reglas disparadas"],
    *[
        [
            d["provincia"], fmt(d["prioridad"]), d["categoria"],
            d["accion_legible"],
            ", ".join(d["reglas_disparadas"]) or "—",
        ]
        for d in sorted(PLAN["decisiones"], key=lambda x: -x["prioridad"])[:5]
    ],
], [2.7, 1.7, 1.9, 5.2, 4.9]))
historia.append(P(
    "Tabla 5. Territorios con mayor prioridad calculada para la inversión "
    "eléctrica. La traza completa está en resultados/tablas/tabla03_prioridades.csv.",
    PIECELL
))
historia.append(figura("prioridades", 14.4))
historia.append(P("Figura 8. Prioridad integrada por territorio y categoría de decisión.", PIECELL))

historia.append(P("¿Por qué no basta la exactitud?", H2))
historia.append(P(
    "<b>Respuesta explícita.</b> La exactitud es insuficiente en este problema "
    "por cinco razones. Primero, la muestra es pequeña y la clase está "
    "equilibrada solo por construcción: con cuatro territorios en prueba, un "
    "solo cambio de decisión mueve la exactitud 25 puntos. Segundo, la "
    "exactitud depende del umbral: una misma probabilidad puede cambiar de "
    "clase al mover el corte sin que el modelo haya aprendido nada nuevo. "
    "Tercero, los errores no cuestan lo mismo: no atender un territorio con alta "
    "presión de grupos electrógenos es más grave que invertir antes en uno menos "
    "urgente, y la exactitud trata ambos errores por igual. Cuarto, las "
    "categorías relevantes son vagas y necesitan grados de pertenencia, trazas y "
    "revisión, no solo un 0/1. Quinto, el objetivo real no es acertar una "
    "etiqueta sino asignar un presupuesto finito con reglas auditables: esa "
    "decisión requiere optimización bajo restricciones. La integración de los "
    "tres módulos aporta lo que la exactitud no da: interpretación, coherencia "
    "con el conocimiento del dominio, mecanismos de seguridad y un plan "
    "ejecutable."
))

# ===========================================================================
# 8. ÉTICA Y LIMITACIONES
# ===========================================================================
historia.append(P("Ética, límites y declaración de IA generativa", H1))
historia.append(P(
    "El trabajo respeta la procedencia de los datos: todas las cifras cubanas "
    "son oficiales y se citan sus hojas. No se generaron territorios ni valores "
    "sintéticos para rellenar vacíos. La unidad de análisis se declara "
    "explícitamente como provincia/territorio porque la publicación consultada "
    "no desagrega estos indicadores por municipio; presentar el plan como "
    "municipal sería engañoso."
))
historia.append(P(
    "La etiqueta proxy, los umbrales difusos y la interpretación de la potencia "
    "en MW son construcciones declaradas. El plan genético usa unidades "
    "convencionales y no debe interpretarse como un presupuesto en pesos "
    "cubanos ni como una recomendación de política real. Un despliegue auténtico "
    "exigiría datos municipales, series temporales más largas, validación por "
    "especialistas de la Unión Eléctrica y análisis de equidad."
))
historia.append(P(
    "Se empleó un asistente de IA generativa (<b>OpenCode</b>) como apoyo en la "
    "depuración del código, la extracción de las tablas del XLSX oficial, la "
    "generación de figuras y sugerencias de redacción. El estudiante revisó, "
    "validó y asumió la responsabilidad técnica total del contenido. Las cifras "
    "provienen de ONEI; las interpretaciones y construcciones didácticas son "
    "responsabilidad del autor."
))

historia.append(PageBreak())

# ===========================================================================
# 9. CONCLUSIONES
# ===========================================================================
historia.append(P("Conclusiones y trabajo futuro", H1))
historia.append(P(
    "Se cumplió el objetivo de integrar los tres módulos en un sistema cubano "
    "coherente: datos oficiales de ONEI, clasificación con validación "
    "<i>Leave-One-Out</i>, decisión difusa con traza y optimización genética de "
    "un presupuesto limitado. El experimento muestra con honestidad sus "
    "límites: el mejor modelo por F1 medio obtuvo "
    f"{fmt(CV[MEJOR]['f1']['media'])} en validación, el sistema integrado "
    f"alcanzó F1 = {fmt(EXP['f1'])} en prueba, el AG mejoró "
    f"{AG['mejora_porcentual']:+.2f} % frente a la voraz round-robin y quedó "
    f"{AG['mejora_vs_voraz_marginal']:+.2f} % frente a la marginal. La ablación "
    "mostró que el proxy conserva circularidad: sin generación per cápita, el "
    f"F1 de prueba baja a {fmt(ABL_GEN.get('test_f1'))}. "
    "Esos resultados no son una debilidad oculta: son la evidencia que justifica "
    "no delegar la decisión en una sola métrica."
))
historia.append(P(
    "Como trabajo futuro se propone: (1) incorporar tablas oficiales por "
    "municipio cuando estén disponibles; (2) sustituir el proxy por una etiqueta "
    "validada por especialistas del sector eléctrico; (3) combinar 2023 con "
    "series mensuales y datos de apagones publicados oficialmente; (4) calibrar "
    "umbrales y funciones de pertenencia con criterio experto; (5) evaluar "
    "costes reales de las medidas y restricciones de ejecución por año; y (6) "
    "publicar el repositorio con su URL definitiva y una licencia de datos clara."
))
historia.append(PageBreak())
historia.append(P("Referencias bibliográficas", H2))
referencias = [
    "ONEI. Electricidad en Cuba. Indicadores Seleccionados. Enero - Diciembre 2023 "
    "(edición 2024). http://onei.gob.cu/electricidad-en-cuba-indicadores-seleccionados-enero-diciembre-2023-0",
    "ONEI. Censo de Población y Viviendas 2012. "
    "http://www.onei.gob.cu/sites/default/files/publicaciones/2023-05/censo_2012_0.pdf",
    "Zadeh, L. A. (1965). Fuzzy sets. Information and Control, 8(3), 338–353.",
    "Holland, J. H. (1975). Adaptation in Natural and Artificial Systems. University of Michigan Press.",
    "Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. JMLR, 12, 2825–2830.",
]
for i, referencia in enumerate(referencias, 1):
    historia.append(P(f"[{i}] {referencia}", REF))

doc = SimpleDocTemplate(
    str(SALIDA), pagesize=A4,
    leftMargin=2.2 * cm, rightMargin=2.2 * cm,
    topMargin=1.9 * cm, bottomMargin=1.7 * cm,
    title=CONTEXTO["titulo"], author="Ernesto Acosta Newhall",
)
doc.build(historia, onFirstPage=pie_portada, onLaterPages=pie)
print(f"Informe generado: {SALIDA}")
