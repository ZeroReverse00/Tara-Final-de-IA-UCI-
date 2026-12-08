"""Genera la presentación para la defensa oral (15 minutos).

Enfoque: priorización de inversiones eléctricas en Cuba. Usa resultados
reales de ``resultados/metricas.json`` y las figuras del experimento.
Requiere ``python-pptx`` y ``Pillow`` (requirements-doc.txt).

Uso:
    python presentacion/generar_presentacion.py
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image as PILImage
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

RAIZ = Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / "resultados"
SALIDA = RAIZ / "presentacion" / "TC_Grupo401_Acosta_ElectricidadCuba.pptx"

with open(RESULTADOS / "metricas.json", encoding="utf-8") as archivo:
    R = json.load(archivo)

CONTEXTO = R["metadatos"]["contexto_cubano"]
D = R["descripcion_dataset"]
CV = R["comparacion_modelos"]["por_modelo"]
MEJOR = R["mejor_modelo"]
ML = R["modelo_test"]
EXP = R["sistema_experto_test"]
PLAN = R["planificacion"]
AG = R["algoritmo_genetico"]
RESUMEN = R["resumen_cubano"]

AZUL = RGBColor(30, 58, 138)
CLARO = RGBColor(239, 246, 255)
GRIS = RGBColor(71, 85, 105)
BLANCO = RGBColor(255, 255, 255)
ROJO = RGBColor(180, 30, 30)
VERDE = RGBColor(5, 150, 105)
NEGRO = RGBColor(15, 23, 42)
AZUL_CLARO = RGBColor(191, 219, 254)


def fmt(valor, decimales: int = 4) -> str:
    return "n/d" if valor is None else f"{float(valor):.{decimales}f}"


prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANCO_LAYOUT = prs.slide_layouts[6]


def rect(slide, x, y, w, h, color, borde=None):
    forma = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    forma.fill.solid()
    forma.fill.fore_color.rgb = color
    if borde is None:
        forma.line.fill.background()
    else:
        forma.line.color.rgb = borde
        forma.line.width = Pt(1)
    return forma


def texto(slide, x, y, w, h, contenido, tam=18, negrita=False,
          color=NEGRO, alineacion=PP_ALIGN.LEFT, fuente="Calibri"):
    caja = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    marco = caja.text_frame
    marco.word_wrap = True
    marco.margin_left = Inches(0.05)
    marco.margin_right = Inches(0.05)
    marco.margin_top = Inches(0.02)
    marco.margin_bottom = Inches(0.02)
    parrafo = marco.paragraphs[0]
    parrafo.text = contenido
    parrafo.alignment = alineacion
    for corrida in parrafo.runs:
        corrida.font.size = Pt(tam)
        corrida.font.bold = negrita
        corrida.font.color.rgb = color
        corrida.font.name = fuente
    return caja


def viñetas(slide, x, y, w, h, elementos, tam=17, color=NEGRO, espacio=9):
    caja = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    marco = caja.text_frame
    marco.word_wrap = True
    for i, elemento in enumerate(elementos):
        parrafo = marco.paragraphs[0] if i == 0 else marco.add_paragraph()
        parrafo.text = "•  " + elemento
        parrafo.space_after = Pt(espacio)
        parrafo.level = 0
        for corrida in parrafo.runs:
            corrida.font.size = Pt(tam)
            corrida.font.color.rgb = color
            corrida.font.name = "Calibri"
    return caja


def tabla(slide, datos, x, y, w, h, anchos=None, tam=12):
    filas, columnas = len(datos), len(datos[0])
    forma = slide.shapes.add_table(
        filas, columnas, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    tabla_obj = forma.table
    if anchos:
        total = sum(anchos)
        for i, ancho in enumerate(anchos):
            tabla_obj.columns[i].width = Inches(w * ancho / total)
    for i, fila in enumerate(datos):
        for j, valor in enumerate(fila):
            celda = tabla_obj.cell(i, j)
            celda.text = str(valor)
            celda.fill.solid()
            celda.fill.fore_color.rgb = AZUL if i == 0 else (
                CLARO if i % 2 == 0 else BLANCO
            )
            celda.vertical_anchor = MSO_ANCHOR.MIDDLE
            celda.margin_left = Inches(0.07)
            celda.margin_right = Inches(0.07)
            for parrafo in celda.text_frame.paragraphs:
                for corrida in parrafo.runs:
                    corrida.font.size = Pt(tam)
                    corrida.font.bold = i == 0
                    corrida.font.color.rgb = BLANCO if i == 0 else NEGRO
                    corrida.font.name = "Calibri"
    return tabla_obj


def imagen(slide, clave, x, y, ancho_max, alto_max):
    ruta = Path(R["figuras"][clave])
    with PILImage.open(ruta) as img:
        px_ancho, px_alto = img.size
    relacion = px_ancho / px_alto
    ancho = min(ancho_max, alto_max * relacion)
    alto = ancho / relacion
    x_cent = x + (ancho_max - ancho) / 2
    y_cent = y + (alto_max - alto) / 2
    slide.shapes.add_picture(
        str(ruta), Inches(x_cent), Inches(y_cent),
        width=Inches(ancho), height=Inches(alto)
    )


def diapositiva(titulo, numero, subtitulo=None):
    slide = prs.slides.add_slide(BLANCO_LAYOUT)
    rect(slide, 0, 0, 13.333, 0.12, AZUL)
    texto(slide, 0.6, 0.28, 11.6, 0.55, titulo, tam=25, negrita=True, color=AZUL)
    if subtitulo:
        texto(slide, 0.62, 0.85, 11.9, 0.35, subtitulo, tam=13.5, color=GRIS)
    rect(slide, 0.6, 7.05, 12.1, 0.015, RGBColor(203, 213, 225))
    texto(slide, 0.6, 7.1, 9.2, 0.25,
          "TC · Electricidad en Cuba · Grupo 401 · Ernesto Acosta Newhall · UCI",
          tam=9.5, color=GRIS)
    texto(slide, 12.0, 7.1, 0.7, 0.25, str(numero), tam=10,
          color=GRIS, alineacion=PP_ALIGN.RIGHT)
    return slide


def notas(slide, contenido):
    slide.notes_slide.notes_text_frame.text = contenido


# ---------------------------------------------------------------------------
# 1. PORTADA
# ---------------------------------------------------------------------------
s = prs.slides.add_slide(BLANCO_LAYOUT)
rect(s, 0, 0, 13.333, 7.5, AZUL)
rect(s, 0.9, 1.0, 0.16, 4.3, RGBColor(59, 130, 246))
texto(s, 1.35, 1.0, 10.9, 2.1,
      "Priorización inteligente de inversiones eléctricas en Cuba",
      tam=32, negrita=True, color=BLANCO)
texto(s, 1.35, 3.1, 10.8, 0.9,
      "Aprendizaje automático · reglas difusas · optimización genética",
      tam=19, color=AZUL_CLARO)
texto(s, 1.35, 4.2, 10.5, 1.0,
      "Ernesto Acosta Newhall  |  Grupo 401  |  Curso 2026-2027\n"
      "Universidad de Ciencias Informáticas (UCI) · La Habana, Cuba",
      tam=16, color=BLANCO)
texto(s, 1.35, 6.2, 10.6, 0.4,
      "Defensa del Trabajo de Curso extra · 9 de diciembre de 2026",
      tam=13, color=AZUL_CLARO)
notas(s, "0:30. Presentarse y situar el problema: hay recursos limitados y "
         "16 territorios con presiones distintas. Aclarar desde el inicio que "
         "los datos son oficiales de ONEI, no inventados, y que el plan es "
         "indicativo y didáctico.")

# ---------------------------------------------------------------------------
# 2. AGENDA
# ---------------------------------------------------------------------------
s = diapositiva("Agenda", 2, "14.5 minutos de exposición + 0.5 de preguntas")
tabla(s, [
    ["Bloque", "Tiempo", "Contenido"],
    ["1. Problema y datos", "3:15", "Electricidad en Cuba, ONEI, etiqueta proxy"],
    ["2. Arquitectura y ML", "3:35", "Flujo integrado, modelos, AUC frente a F1"],
    ["3. Reglas difusas", "2:00", "RE01-RE07, traza y decisión por territorio"],
    ["4. Optimización", "2:15", "AG de presupuesto frente a dos líneas base voraces"],
    ["5. Integración y reflexión", "2:25", "Plan indicativo, exactitud insuficiente, ética"],
], 0.8, 1.5, 11.7, 3.6, [3.0, 1.7, 7.0], tam=14)
texto(s, 0.9, 5.4, 11.5, 0.8,
      "Los tres módulos forman un solo flujo: dato oficial → predicción → regla → plan.",
      tam=17, negrita=True, color=AZUL)
notas(s, "0:30. Recorrer la agenda rápidamente. Explicitar que la integración "
         "representa el 15 % de la rúbrica y que el código y el informe están en "
         "el repositorio.")

# ---------------------------------------------------------------------------
# 3. PROBLEMA CUBANO
# ---------------------------------------------------------------------------
s = diapositiva("1. El problema: reducir la dependencia de emergencia", 3,
                "Brecha entre generación, importación y consumo en 2023")
rect(s, 0.8, 1.45, 5.7, 4.9, CLARO)
texto(s, 1.1, 1.7, 5.1, 0.4, "Situación oficial", tam=20, negrita=True, color=AZUL)
viñetas(s, 1.1, 2.25, 5.1, 3.8, [
    "Generación bruta: 15 331,1 GWh.",
    "Importación: 4 493,8 GWh.",
    "Consumo: 16 051,3 GWh.",
    "Pérdidas en distribución: 3 080,6 GWh.",
], tam=15)
rect(s, 6.8, 1.45, 5.7, 4.9, RGBColor(254, 242, 242))
texto(s, 7.1, 1.7, 5.1, 0.4, "Qué aporta el sistema", tam=20, negrita=True, color=ROJO)
viñetas(s, 7.1, 2.25, 5.1, 3.8, [
    "Probabilidad de presión eléctrica con datos oficiales.",
    "Reglas que explican la prioridad de cada territorio.",
    "Plan que reparte un presupuesto limitado.",
    "Traza auditable para cada decisión.",
], tam=15, color=ROJO)
notas(s, "1:00. Motivar con la pregunta concreta: ¿dónde invertir primero para "
         "reducir el uso de grupos electrógenos? Destacar que no se inventaron "
         "datos municipales: las tablas oficiales solo desagregan por provincias.")

# ---------------------------------------------------------------------------
# 4. DATOS OFICIALES
# ---------------------------------------------------------------------------
s = diapositiva("2. Datos oficiales de ONEI", 4,
                "Electricidad 2023 + Censo 2012 · 16 territorios")
tabla(s, [
    ["Hoja", "Fuente", "Variable usada"],
    ["DESTINO", "ONEI 2023", "Consumo total, estatal, alumbrado, residencial"],
    ["DCFPP", "ONEI 2023", "Estructura porcentual del consumo"],
    ["GGEPP", "ONEI 2023", "Generación bruta con grupos electrógenos"],
    ["ENUMGE / PTIG", "ONEI 2023", "Número y potencia instalada de grupos"],
    ["BALANCE", "ONEI 2023", "Contexto nacional de generación y pérdidas"],
], 0.75, 1.45, 11.8, 3.2, [2.6, 2.0, 7.2], tam=13)
texto(s, 0.9, 4.9, 11.5, 0.9,
      f"{RESUMEN['consumo_total_gwh']:,.1f} GWh facturados · "
      f"{RESUMEN['generacion_grupos_2023_gwh']:,.1f} GWh con grupos · "
      f"{D['clase_alta']} territorios en la clase alta del proxy · "
      f"{D['valores_faltantes']} valores faltantes",
      tam=15, negrita=True, color=VERDE)
texto(s, 0.9, 5.9, 11.5, 0.5,
      "La potencia se interpreta como MW aunque la hoja rotule «Gigawatt»; la sospecha se declara en el informe.",
      tam=13, color=GRIS)
notas(s, "1:00. Señalar las fuentes en el informe. Recalcar que el parser lee "
         "el XLSX oficial directamente y valida 16 territorios, sin valores "
         "inventados ni sintéticos.")

# ---------------------------------------------------------------------------
# 5. ETIQUETA PROXY Y FUGA
# ---------------------------------------------------------------------------
s = diapositiva("3. Etiqueta proxy y fuga de información", 5)
rect(s, 0.8, 1.45, 5.7, 4.9, CLARO)
texto(s, 1.1, 1.7, 5.1, 0.4, "Cómo se construyó", tam=19, negrita=True, color=AZUL)
viñetas(s, 1.1, 2.2, 5.1, 3.9, [
    "Índice = 60 % dependencia de grupos + 25 % demanda residencial + 15 % grupos fuel.",
    "Se dicotomiza por la mediana: alta_presion_electrica.",
    "Es un PROXY DIDÁCTICO, no una variable oficial.",
    "No representa un dictamen de la Unión Eléctrica.",
], tam=14, color=ROJO)
rect(s, 6.8, 1.45, 5.7, 4.9, RGBColor(240, 253, 244))
texto(s, 7.1, 1.7, 5.1, 0.4, "Cómo se redujo la fuga", tam=19, negrita=True, color=VERDE)
viñetas(s, 7.1, 2.2, 5.1, 3.9, [
    "El ML usa 4 variables: consumo total, % estatal, % alumbrado y generación per cápita.",
    "Se excluyeron consumo y % residencial: reproducían exactamente el 25 % de la etiqueta.",
    "Sin generación per cápita el F1 de prueba cae a 0.50: la circularidad residual se declara.",
    "El Módulo 2 sí usa todos los indicadores para razonar la presión.",
], tam=13)
notas(s, "0:45. Ser muy claro: la etiqueta no es oficial. Se quitaron las dos "
         "variables que duplicaban el componente residencial y se midió la "
         "ablación: sin generación per cápita el F1 baja de 0.80 a 0.50. Eso "
         "demuestra que el proxy es circular por diseño; el modelo detecta el "
         "proxy, no una variable independiente.")

# ---------------------------------------------------------------------------
# 6. ARQUITECTURA
# ---------------------------------------------------------------------------
s = diapositiva("4. Arquitectura integrada", 6)
imagen(s, "arquitectura", 0.8, 1.35, 11.7, 5.0)
texto(s, 1.0, 6.45, 11.3, 0.4,
      "12 territorios para entrenar / 4 para probar; el plan usa los 16 y es descriptivo, no una validación independiente.",
      tam=12.5, color=GRIS, alineacion=PP_ALIGN.CENTER)
notas(s, "1:00. Seguir las flechas de la figura: ONEI → ML → reglas → AG → plan. "
         "El modelo reajustado con los 16 territorios solo genera prioridades "
         "para el plan indicativo.")

# ---------------------------------------------------------------------------
# 7. MÓDULO 1 - MODELOS
# ---------------------------------------------------------------------------
s = diapositiva("5. Módulo 1 · Modelos y validación", 7,
                "Leave-One-Out sobre 12 territorios de entrenamiento")
filas = [["Modelo", "F1", "Exactitud", "Recall", "ROC-AUC"]]
for nombre, m in CV.items():
    filas.append([
        nombre, fmt(m["f1"]["media"]), fmt(m["accuracy"]["media"]),
        fmt(m["recall"]["media"]), fmt(m["roc_auc"]["media"]),
    ])
tabla(s, filas, 0.75, 1.45, 8.0, 2.3, [2.9, 1.3, 1.4, 1.3, 1.3], tam=12)
texto(s, 0.85, 3.95, 7.8, 0.45,
      f"Seleccionado: {MEJOR} por F1 medio", tam=17, negrita=True, color=VERDE)
viñetas(s, 0.85, 4.45, 7.8, 2.0, [
    "Preprocesamiento dentro de cada pliegue: imputar, recortar, escalar.",
    "«n/d» = AUC no definible: pliegue con una sola clase.",
], tam=14)
imagen(s, "roc", 9.0, 1.55, 3.6, 4.8)
notas(s, "1:15. Justificar Leave-One-Out por el tamaño del universo. Explicar "
         "que el AUC no se promedia artificialmente cuando el pliegue tiene una "
         "sola clase. El criterio es F1 medio y la selección es determinista. "
         "Cada marcador de la curva ROC es un territorio; la forma escalonada se "
         "debe a que solo hay 12, no a un defecto del modelo.")

# ---------------------------------------------------------------------------
# 8. MÓDULO 1 - RESULTADO EN PRUEBA
# ---------------------------------------------------------------------------
s = diapositiva("6. Módulo 1 · Resultado en prueba", 8,
                "Resultado real en los 4 territorios de prueba")
tabla(s, [
    ["Métrica", "Valor", "Lectura"],
    ["ROC-AUC", fmt(ML["roc_auc"]), "Orden de las clases"],
    ["F1", fmt(ML["f1"]), "Equilibrio entre precisión y recall"],
    ["Exactitud", fmt(ML["accuracy"]), "3 de 4 correctos"],
    ["Matriz", str(ML["matriz_confusion"]), "Distribución real/predicha"],
], 0.8, 1.5, 7.2, 2.7, [2.1, 2.1, 3.0], tam=13)
rect(s, 8.3, 1.5, 4.2, 2.7, RGBColor(254, 242, 242))
texto(s, 8.6, 1.75, 3.6, 0.4, "Punto clave", tam=17, negrita=True, color=ROJO)
texto(s, 8.6, 2.3, 3.6, 1.6,
      "El AUC y el F1 cuentan historias distintas: cambiar el umbral cambia la decisión sin cambiar el modelo.",
      tam=15, color=ROJO)
imagen(s, "matrices", 0.9, 4.45, 11.5, 2.25)
notas(s, "1:15. Esta diapositiva sostiene la reflexión. Mostrar la matriz real "
         "de metricas.json. Con solo 4 territorios, un acierto mueve la "
         "exactitud 25 puntos: no se debe sobreinterpretar.")

# ---------------------------------------------------------------------------
# 9. MÓDULO 2 - REGLAS
# ---------------------------------------------------------------------------
s = diapositiva("7. Módulo 2 · Reglas y lógica difusa", 9,
                "Siete reglas de producción con conceptos vagos")
tabla(s, [
    ["Regla", "Prioridad", "Condición → consecuencia"],
    ["RE01", "100", "Probabilidad alta + presión difusa → modernización integral"],
    ["RE02 / RE03", "90 / 88", "Presión alta o baja modernización → reducir grupos"],
    ["RE04 / RE05", "70 / 60", "Demanda media o presión baja → reforzar / monitorear"],
    ["RE06", "95", "Contradicción ML-difuso → verificación en campo"],
    ["RE07", "45", "Alumbrado público elevado → señal de eficiencia"],
], 0.75, 1.45, 11.8, 3.1, [2.1, 1.8, 7.9], tam=12.5)
imagen(s, "membresias", 0.9, 4.75, 11.5, 2.0)
notas(s, "1:15. Explicar que «dependencia alta», «demanda residencial» y "
         "«baja modernización» son grados de pertenencia, no booleanos. RE06 "
         "impide degradar silenciosamente un territorio dudoso.")

# ---------------------------------------------------------------------------
# 10. MÓDULO 2 - TRAZA
# ---------------------------------------------------------------------------
s = diapositiva("8. Módulo 2 · Decisión trazable", 10,
                "Ejemplo real: territorio con mayor prioridad del plan")
mejor_dec = max(PLAN["decisiones"], key=lambda d: d["prioridad"])
indice = PLAN["decisiones"].index(mejor_dec)
texto(s, 0.85, 1.4, 11.6, 0.6,
      f"{mejor_dec['provincia']} · probabilidad ML = "
      f"{fmt(PLAN['probabilidades'][indice])} · prioridad = {fmt(mejor_dec['prioridad'])}",
      tam=18, negrita=True, color=AZUL)
tabla(s, [
    ["Campo", "Valor"],
    ["Categoría", mejor_dec["categoria"]],
    ["Acción propuesta", mejor_dec["accion_legible"]],
    ["Reglas disparadas", ", ".join(mejor_dec["reglas_disparadas"])],
    ["Señales", ", ".join(mejor_dec["senales"]) if mejor_dec["senales"] else "Sin señales adicionales"],
    ["Presión / demanda / baja modernización",
     f"{fmt(mejor_dec['membresias']['presion_grupos'], 3)} / "
     f"{fmt(mejor_dec['membresias']['demanda_residencial'], 3)} / "
     f"{fmt(mejor_dec['membresias']['baja_modernizacion'], 3)}"],
], 0.85, 2.15, 11.6, 3.6, [3.8, 7.8], tam=13)
texto(s, 0.85, 6.05, 11.6, 0.45,
      f"En prueba, el experto modificó {EXP['n_decisiones_modificadas']} de "
      f"{D['n_test']} decisiones y activó {EXP['n_revisiones']} revisiones.",
      tam=14, color=GRIS)
notas(s, "0:45. Leer la traza en voz alta. Aclarar que la comparación de F1 "
         "del experto no es independiente: usa los mismos indicadores que "
         "construyen la etiqueta proxy.")

# ---------------------------------------------------------------------------
# 11. MÓDULO 3 - AG
# ---------------------------------------------------------------------------
s = diapositiva("9. Módulo 3 · Algoritmo genético", 11,
                "Cromosoma de 16 genes · presupuesto de 10 000 unidades convencionales")
tabla(s, [
    ["Parámetro", "Valor", "Parámetro", "Valor"],
    ["Población", str(AG["parametros"]["tamano_poblacion"]),
     "Generaciones", str(AG["parametros"]["generaciones"])],
    ["Cruce", str(AG["parametros"]["prob_cruce"]),
     "Mutación", str(AG["parametros"]["prob_mutacion"])],
    ["Torneo", str(AG["parametros"]["tamano_torneo"]),
     "Elitismo", str(AG["parametros"]["n_elitas"])],
    ["Paso / mín. / máx.", "50 / 1 / 30",
     "Evaluaciones únicas", str(AG["n_evaluaciones"])],
], 0.75, 1.45, 6.2, 2.9, [2.2, 1.4, 2.2, 1.4], tam=12)
texto(s, 0.85, 4.55, 6.0, 1.8,
      f"Fitness AG: {fmt(AG['fitness'])}\n"
      f"Voraz round-robin: {fmt(AG['fitness_voraz'])}\n"
      f"Voraz marginal: {fmt(AG['fitness_voraz_marginal'])}\n"
      f"AG vs round-robin: {AG['mejora_porcentual']:+.2f} %\n"
      f"AG vs marginal: {AG['mejora_vs_voraz_marginal']:+.2f} %",
      tam=14, negrita=True, color=AZUL)
imagen(s, "convergencia", 7.1, 1.5, 5.4, 4.7)
notas(s, "1:15. Explicar la reparación de restricciones: mínimo por territorio, "
         "máximo y presupuesto exacto. La curva muestra convergencia estable. "
         "Se reportan dos líneas base: el AG gana a la voraz round-robin pero "
         f"queda {abs(AG['mejora_vs_voraz_marginal']):.2f} % por debajo de la "
         "voraz marginal. Es honesto: el AG no garantiza el óptimo; aporta "
         "exploración y manejo de restricciones.")

# ---------------------------------------------------------------------------
# 12. MÓDULO 3 - REPARTO
# ---------------------------------------------------------------------------
s = diapositiva("10. Módulo 3 · Reparto presupuestario", 12)
imagen(s, "asignacion", 0.75, 1.4, 11.8, 4.4)
texto(s, 0.9, 6.05, 11.5, 0.5,
      f"{AG['presupuesto_usado']:,}/{AG['presupuesto']:,} unidades ejecutadas · "
      "la prioridad difusa y la demanda residencial ponderan la cobertura.",
      tam=15, negrita=True, color=VERDE, alineacion=PP_ALIGN.CENTER)
notas(s, "1:00. Comparar las tres barras. El voraz ya es razonable; el AG "
         "permite cambiar ponderadores y restricciones sin reescribir el modelo. "
         "Las unidades son convencionales, no pesos cubanos.")

# ---------------------------------------------------------------------------
# 13. INTEGRACIÓN
# ---------------------------------------------------------------------------
s = diapositiva("11. Integración de resultados", 13)
tabla(s, [
    ["Configuración", "F1", "Exactitud", "Precisión", "Recall"],
    ["ML (modelo seleccionado)", fmt(ML["f1"]), fmt(ML["accuracy"]),
     fmt(ML["precision"]), fmt(ML["recall"])],
    ["ML + reglas difusas", fmt(EXP["f1"]), fmt(EXP["accuracy"]),
     fmt(EXP["precision"]), fmt(EXP["recall"])],
], 0.8, 1.45, 11.7, 1.9, [4.5, 1.8, 1.9, 1.8, 1.7], tam=13)
imagen(s, "prioridades", 0.85, 3.55, 6.1, 3.1)
imagen(s, "matrices", 7.15, 3.55, 5.3, 3.1)
notas(s, "1:00. Remarcar que el acoplamiento es real: la probabilidad alimenta "
         "las reglas y la prioridad alimenta el AG. Repetir la salvedad sobre "
         "la etiqueta proxy antes de celebrar el F1 del experto.")

# ---------------------------------------------------------------------------
# 14. REFLEXIÓN
# ---------------------------------------------------------------------------
s = diapositiva("12. ¿Por qué no basta la exactitud?", 14)
rect(s, 0.85, 1.45, 11.6, 4.9, CLARO)
texto(s, 1.15, 1.7, 11.0, 0.45,
      "Cinco razones, todas visibles en este experimento", tam=19,
      negrita=True, color=ROJO)
viñetas(s, 1.15, 2.3, 11.0, 3.8, [
    "Muestra pequeña: un acierto cambia la exactitud 25 puntos.",
    f"Umbral: AUC = {fmt(ML['roc_auc'])} convive con F1 = {fmt(ML['f1'])}.",
    "Costes asimétricos: no atender un territorio con alta presión sale más caro.",
    "Conceptos vagos: «dependencia alta» necesita grados, no solo 0/1.",
    "La meta es un plan bajo restricción, no acertar una etiqueta.",
], tam=16)
notas(s, "1:15. Responder explícitamente. Enlazar el AUC con el F1 reales de "
         "metricas.json para demostrar que una métrica engaña si se mira sola. "
         "Cerrar diciendo que los tres módulos compensan esa insuficiencia.")

# ---------------------------------------------------------------------------
# 15. ÉTICA Y CONCLUSIONES
# ---------------------------------------------------------------------------
s = diapositiva("13. Ética, límites y conclusiones", 15)
rect(s, 0.8, 1.45, 5.7, 4.9, RGBColor(254, 242, 242))
texto(s, 1.1, 1.7, 5.1, 0.4, "Límites declarados", tam=19, negrita=True, color=ROJO)
viñetas(s, 1.1, 2.2, 5.1, 3.9, [
    "Unidad disponible: provincias, no municipios.",
    "Etiqueta proxy y umbrales didácticos, no oficiales.",
    "Potencia interpretada como MW pese al rótulo de la fuente.",
    "El plan no sustituye los estudios de red de la Unión Eléctrica.",
], tam=14, color=ROJO)
rect(s, 6.8, 1.45, 5.7, 4.9, RGBColor(240, 253, 244))
texto(s, 7.1, 1.7, 5.1, 0.4, "Lo logrado", tam=19, negrita=True, color=VERDE)
viñetas(s, 7.1, 2.2, 5.1, 3.9, [
    "Tres módulos integrados y reproducibles.",
    f"{RESUMEN['n_criticidad_alta']}/16 territorios priorizados para inversión.",
    f"AG {AG['mejora_porcentual']:+.2f} % vs voraz simple; {AG['mejora_vs_voraz_marginal']:+.2f} % vs marginal.",
    "Código, informe, figuras y tablas con resultados reales.",
], tam=14.5)
texto(s, 0.9, 6.45, 11.5, 0.4,
      "IA generativa: OpenCode apoyó depuración, figuras y redacción; el autor revisó y asume la responsabilidad.",
      tam=12.5, color=GRIS, alineacion=PP_ALIGN.CENTER)
notas(s, "0:45. Cerrar la parte expositiva con honestidad. La declaración de IA "
         "generativa es obligatoria y aparece también en informe y README. "
         "Trabajo futuro: datos municipales, etiqueta validada por especialistas "
         "y costes reales de las medidas eléctricas.")

# ---------------------------------------------------------------------------
# 16. PREGUNTAS
# ---------------------------------------------------------------------------
s = prs.slides.add_slide(BLANCO_LAYOUT)
rect(s, 0, 0, 13.333, 7.5, AZUL)
texto(s, 1.0, 2.1, 11.3, 1.0, "Preguntas", tam=46, negrita=True,
      color=BLANCO, alineacion=PP_ALIGN.CENTER)
texto(s, 1.0, 3.4, 11.3, 0.5, "Gracias por su atención",
      tam=22, color=AZUL_CLARO, alineacion=PP_ALIGN.CENTER)
texto(s, 1.0, 4.9, 11.3, 1.3,
      "Código, informe y resultados: TC_Grupo401_Acosta_ElectricidadCuba\n"
      "URL pública: https://github.com/ZeroReverse00/Tara-Final-de-IA-UCI-\n"
      "Ernesto Acosta Newhall · Grupo 401 · UCI, La Habana",
      tam=15, color=BLANCO, alineacion=PP_ALIGN.CENTER)
notas(s, "0:30 de margen para preguntas. Si preguntan por datos municipales, "
         "responder que no están en las tablas públicas consultadas y que se "
         "propone como trabajo futuro, no como resultados actuales.")

prs.save(str(SALIDA))
print(f"Presentación generada: {SALIDA} ({len(prs.slides)} diapositivas)")
