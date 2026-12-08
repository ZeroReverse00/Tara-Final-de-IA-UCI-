# Priorización inteligente de inversiones eléctricas en Cuba

**Autor:** Ernesto Acosta Newhall · **Grupo:** 401 · **Curso:** 2026-2027  
**Universidad de Ciencias Informáticas (UCI)** — La Habana, Cuba

Trabajo de Curso de *Inteligencia Artificial*.

> **Repositorio público:** https://github.com/ZeroReverse00/Tara-Final-de-IA-UCI-

---

## 1. Enfoque cubano y honestidad de los datos

El sistema atiende un problema real del sector eléctrico cubano: con un
presupuesto limitado, **¿en qué territorios conviene invertir primero para
reducir la dependencia de los grupos electrógenos y atender la demanda
residencial?**

La solución integra tres módulos exigidos por la consigna:

| Módulo | Técnica | Salida |
|---|---|---|
| 1. Aprendizaje automático | Regresión logística, Random Forest y SVM; validación *Leave-One-Out* | Probabilidad de `alta_presion_electrica` |
| 2. Conocimiento e incertidumbre | 7 reglas de producción + lógica difusa | Categoría, acción y prioridad por territorio |
| 3. Búsqueda y optimización | Algoritmo genético con reparación de restricciones | Plan indicativo de inversión por territorio |

### Fuentes oficiales

Todas las cifras cubanas proceden de la **Oficina Nacional de Estadística e
Información (ONEI)**:

- **Electricidad en Cuba. Indicadores Seleccionados. Enero - Diciembre 2023**
  (edición 2024), descargada desde
  `http://onei.gob.cu/electricidad-en-cuba-indicadores-seleccionados-enero-diciembre-2023-0`:
  - hoja `DESTINO`: consumo total, estatal, alumbrado público y residencial;
  - hoja `DCFPP`: estructura porcentual del consumo;
  - hoja `GGEPP`: generación bruta con grupos electrógenos;
  - hoja `ENUMGE`: número de grupos;
  - hoja `PTIG`: potencia instalada y dinámica;
  - hoja `BALANCE`: generación bruta, importación, consumo y pérdidas nacionales.
- **Censo de Población y Viviendas 2012**: población por provincia, usada
  únicamente para construir indicadores per cápita (`datos/poblacion_censo2012_aux.csv`).

`src/preparar_datos.py` lee el XLSX oficial desde su XML interno (sin depender
de `openpyxl`), normaliza los 16 nombres territoriales y valida que no haya
faltantes ni duplicados. La hoja `DESTINO` contiene dos tablas: se conserva la
primera, en GWh, y se ignora la segunda, en por ciento.

### Limitaciones declaradas

- La unidad de análisis disponible en esas tablas públicas es la **provincia**
  (15 provincias más el municipio especial Isla de la Juventud, 16 territorios),
  **no el municipio**. No se inventaron datos municipales.
- La etiqueta `alta_presion_electrica` es un **proxy didáctico**: el índice
  normalizado combinó 60 % de dependencia de grupos electrógenos, 25 % de
  demanda residencial y 15 % de grupos fuel, y se dicotomizó por la mediana.
  **No es una variable oficial ni un dictamen de la Unión Eléctrica.**
- Para reducir la fuga directa, el Módulo 1 usa **cuatro variables**: consumo
  total, porcentaje estatal, porcentaje de alumbrado público y generación con
  grupos por habitante. Se excluyeron `consumo_residencial_gwh` y
  `pct_residencial` porque su cociente reproduce exactamente el 25 % residencial
  de la etiqueta. La ablación confirma que reincorporarlas no cambia las
  métricas y que, sin generación per cápita, el F1 de prueba cae de `0.8000` a
  `0.5000`: el proxy conserva circularidad y así se declara.
- El Módulo 2 sí usa dependencia, composición de grupos y modernización para
  razonar la presión, por lo que su comparación con la etiqueta **no es una
  validación independiente**; se interpreta como coherencia del plan, no como
  precisión externa.
- La "baja modernización" se calcula como la caída de potencia instalada 2023
  frente a 2022 (`100 - Dinámica` de PTIG), no como la dinámica directa. La
  dependencia usa una función de hombro monótona para no castigar con
  pertenencia cero a los territorios más dependientes. Puede superar `1.0`
  cuando la generación con grupos excede el consumo facturado (Isla de la
  Juventud, `1.1553`); se interpreta como saturación de la señal, no como un
  porcentaje literal.
- La hoja `PTIG` rotula la potencia como «Gigawatt», pero los valores nacionales
  (2 601,22 en 2022 y 2 480,40 en 2023) sugieren MW. El código usa
  `mw_instalados_2023` y declara la sospecha sin inventar cifras.
- El presupuesto son **unidades convencionales** (no pesos cubanos) y el plan es
  **indicativo**: no sustituye los estudios de red ni la planificación oficial
  del sector eléctrico.

---

## 2. Estructura

```text
TC_Grupo401_Acosta_ElectricidadCuba/
├── main.py                       # punto de entrada
├── requirements.txt              # dependencias de ejecución
├── requirements-doc.txt          # dependencias para PDF y PPTX
├── datos/
│   ├── electricidad_cuba_2023.xlsx  # fuente oficial ONEI (descargada)
│   ├── electricidad_cuba_2023.pdf   # publicación oficial (descargada)
│   ├── aec-2022_1.pdf               # contexto oficial (descargado)
│   ├── poblacion_censo2012_aux.csv  # población territorial del Censo 2012
│   └── electricidad_cuba_onei2023.csv  # dataset derivado, 16 filas
├── src/
│   ├── preparar_datos.py         # extracción y validación desde ONEI
│   ├── config.py                 # rutas, semilla, umbrales y presupuesto
│   ├── datos.py                  # carga, descripción y partición
│   ├── pipeline_ml.py            # Módulo 1
│   ├── sistema_experto.py        # Módulo 2
│   ├── algoritmo_genetico.py     # Módulo 3
│   ├── integracion.py            # orquestación y métricas
│   └── visualizacion.py          # figuras y tablas
├── resultados/
│   ├── metricas.json             # todos los resultados reales
│   ├── figuras/                  # 8 figuras PNG
│   └── tablas/                   # 4 tablas CSV
├── informe/
│   ├── generar_informe.py        # genera el PDF tipo artículo
│   └── TC_Grupo401_Acosta_ElectricidadCuba.pdf
└── presentacion/
    ├── generar_presentacion.py   # genera la defensa de 15 min
    └── TC_Grupo401_Acosta_ElectricidadCuba.pptx
```

---

## 3. Reproducción

Requiere Python 3.10 o superior.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -r requirements-doc.txt

python src/preparar_datos.py     # opcional: reconstruye el CSV desde el XLSX oficial
python main.py                   # ejecuta los tres módulos
python informe/generar_informe.py
python presentacion/generar_presentacion.py
```

La semilla global es `42`, la partición es estratificada 75/25 y la validación
del Módulo 1 es *Leave-One-Out* sobre el conjunto de entrenamiento.

---

## 4. Resultados obtenidos

Valores leídos directamente de `resultados/metricas.json`:

- 16 territorios, 8 en la clase alta del proxy y 8 en la baja; el consumo
  facturado agregado es 14 650,0 GWh y la generación con grupos electrógenos
  suma 2 743,8 GWh.
- Validación *Leave-One-Out* (F1 medio): Regresión Logística `0.3333`,
  Random Forest `0.2500`, SVM `0.3333`. Se selecciona Regresión Logística por F1.
  En algunos pliegues LOO hay una sola clase, por lo que AUC no es definible y
  se reporta como "no definible" en lugar de inventar un valor.
- Conjunto de prueba (4 territorios): el modelo de ML alcanza F1 `0.8000`,
  exactitud `0.7500`, precisión `0.6667`, recall `1.0000` y ROC-AUC `1.0000`;
  la matriz de confusión es `[[1, 1], [0, 2]]`. Es decir, ordena bien y acierta
  todos los territorios de clase alta, pero comete un falso positivo: la
  exactitud por sí sola oculta ese coste asimétrico.
- Reglas + difuso sobre la prueba: F1 `0.6667`, exactitud `0.7500`, precisión
  `1.0000`, recall `0.5000`, matriz `[[2, 0], [1, 1]]`; 2 de 4 decisiones
  modificadas y ninguna revisión. **No implica superioridad estadística**,
  porque el sistema difuso observa variables que construyen la etiqueta; se lee
  como coherencia del razonamiento, no como validación externa. Además, gana
  precisión pero pierde recall: deja de señalar un territorio de clase alta, un
  intercambio que se declara en lugar de ocultarse.
- Ablación de características: con las dos variables residenciales duplicadas,
  las métricas no cambian (F1 prueba `0.8000`); sin generación per cápita, el
  F1 LOO baja a `0.2500` y el F1 de prueba a `0.5000`. Es evidencia de la
  circularidad del proxy, declarada como limitación.
- Plan indicativo: 5 de 16 territorios en categoría CRITICA/ALTA; las cinco
  prioridades más altas son Isla de la Juventud (`0.7364`, CRITICA), Cienfuegos
  (`0.6150`, CRITICA), Sancti Spíritus (`0.5525`, ALTA), Pinar del Río
  (`0.5283`, ALTA) y Villa Clara (`0.5212`, ALTA).
- Algoritmo genético: 10 000/10 000 unidades ejecutadas, fitness `5.4076`
  frente a `5.3893` de la voraz round-robin (+0.34 %) y `5.4091` de la voraz
  por ganancia marginal (-0.03 %), en 60 generaciones y 1 208 evaluaciones.
  Se reportan ambas líneas base: el AG no garantiza el óptimo y su aporte es la
  exploración del espacio bajo restricciones.

---

## 5. ¿Por qué no basta la exactitud?

La exactitud es insuficiente en este problema por cinco razones:

1. **Muestra pequeña:** con 16 territorios y 4 en prueba, un acierto cambia la
   exactitud 25 puntos; la métrica es inestable.
2. **Umbral vs. orden:** el modelo ordenó perfectamente las clases (AUC `1.0`)
   y aun así su umbral por defecto produjo un falso positivo (F1 `0.8`, no
   `1.0`). Cambiar el umbral cambia la decisión sin cambiar el modelo.
3. **Costes asimétricos:** no atender un territorio con alta presión de grupos
   electrógenos es más costoso que invertir antes en uno menos urgente; la
   exactitud trata ambos errores igual.
4. **Vaguedad:** "dependencia alta", "demanda residencial elevada" y "baja
   modernización" no son booleanos naturales; requieren grados de pertenencia y
   trazabilidad.
5. **Decisión bajo restricción:** el objetivo no es acertar una etiqueta, sino
   repartir un presupuesto finito con reglas auditables y un plan ejecutable.

Por eso el sistema combina ML + reglas difusas + optimización, y por eso el
informe incluye advertencias, límites y una reflexión explícita.

---

## 6. Declaración de uso de IA generativa

Se empleó un asistente de IA generativa (**OpenCode**) como apoyo en la
depuración del código, la extracción de tablas del XLSX oficial, la generación
de figuras y sugerencias de redacción. **El estudiante revisó, validó y asumió
la responsabilidad técnica total del contenido.** Las cifras son oficiales
(ONEI); la etiqueta proxy, los umbrales difusos y el plan genético son
construcciones didácticas declaradas, no dictámenes oficiales.

---

## 7. Licencia de datos

Las publicaciones de ONEI son fuentes oficiales de acceso público. El código y
los derivados de este repositorio se entregan con fines docentes dentro del
Trabajo de Curso de la UCI.
