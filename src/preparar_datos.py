"""Construye el dataset cubano de electricidad a partir de fuentes oficiales de ONEI.

Fuentes (archivos en ``datos/``):

* ``electricidad_cuba_2023.xlsx`` — ONEI, "Electricidad en Cuba. Indicadores
  Seleccionados. Enero - Diciembre 2023" (edición 2024). Se leen directamente
  las celdas de las hojas:
  - ``DESTINO``: consumo facturado de la red por provincia y destino (GWh).
  - ``DCFPP``: distribución porcentual del consumo por destino.
  - ``GGEPP``: generación bruta de grupos electrógenos por provincia (GWh).
  - ``ENUMGE``: número de grupos electrógenos por provincia.
  - ``PTIG``: potencia instalada de grupos electrógenos por provincia.
  - ``BALANCE``: balance nacional 2022/2023 (contexto, no filas del dataset).
* ``poblacion_censo2012_aux.csv`` — ONEI, Censo 2012: población por provincia.
  Se usa solo para construir indicadores per cápita; los consumos eléctricos
  corresponden a 2023, por lo que la población es una referencia censal
  declarada, no una estimación demográfica de 2023.

El resultado es ``datos/electricidad_cuba_onei2023.csv`` con 16 filas (15
provincias + Isla de la Juventud). Todas las cifras son oficiales; el único
campo derivado es la etiqueta ``alta_presion_electrica``, construida como un
proxy didáctico a partir de la generación eléctrica con grupos electrógenos.

NOTA SOBRE LA UNIDAD DE POTENCIA
-------------------------------
La hoja ``PTIG`` rotula la columna como "Gigawatt", pero los valores nacionales
(2601,22 en 2022 y 2480,40 en 2023) son coherentes con megawatts instalados,
no con gigawatts. El dataset usa ``mw_instalados_2023`` y la sospecha de error
de rotulación se declara en el informe.

El XLSX se lee sin dependencias adicionales: se interpreta el XML interno del
formato .xlsx con la biblioteca estándar ``zipfile`` y ``xml.etree``.

Uso:
    python src/preparar_datos.py
"""

from __future__ import annotations

import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pandas as pd

from .config import DATOS, RUTA_CSV, RUTA_POBLACION, RUTA_XLSX

M = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS = {"m": M, "r": R}

NOMBRES_OFICIALES = [
    "Pinar del Río",
    "Artemisa",
    "La Habana",
    "Mayabeque",
    "Matanzas",
    "Villa Clara",
    "Cienfuegos",
    "Sancti Spíritus",
    "Ciego de Ávila",
    "Camagüey",
    "Las Tunas",
    "Holguín",
    "Granma",
    "Santiago de Cuba",
    "Guantánamo",
    "Isla de la Juventud",
]


def normalizar(texto: object) -> str:
    """Normaliza nombres de provincia del XLSX para compararlos de forma robusta."""
    valor = str(texto).strip().lower()
    valor = (
        valor.replace("á", "a").replace("é", "e").replace("í", "i")
        .replace("ó", "o").replace("ú", "u").replace("ü", "u")
    )
    return re.sub(r"\s+", " ", valor)


def numero(valor: object) -> float | None:
    """Convierte un valor numérico del XLSX, devolviendo None si no es válido."""
    try:
        resultado = float(valor)
    except (TypeError, ValueError):
        return None
    return resultado if np.isfinite(resultado) else None


def indice_columna(referencia: str) -> int:
    """Convierte una referencia de celda (A1, D5, ...) en un número de columna."""
    letras = re.match(r"([A-Z]+)", referencia).group(1)
    indice = 0
    for letra in letras:
        indice = indice * 26 + ord(letra) - 64
    return indice


class LectorXLSX:
    """Lector mínimo de XLSX basado en la biblioteca estándar de Python."""

    def __init__(self, ruta: Path):
        self.ruta = ruta
        with zipfile.ZipFile(ruta) as archivo:
            libro = ET.fromstring(archivo.read("xl/workbook.xml"))
            relaciones = ET.fromstring(archivo.read("xl/_rels/workbook.xml.rels"))
            objetivos = {r.get("Id"): r.get("Target") for r in relaciones}
            cadenas: list[str] = []
            if "xl/sharedStrings.xml" in archivo.namelist():
                tabla_cadenas = ET.fromstring(archivo.read("xl/sharedStrings.xml"))
                for si in tabla_cadenas.findall("m:si", NS):
                    cadenas.append("".join(t.text or "" for t in si.iter(f"{{{M}}}t")))
            self.hojas: dict[str, dict[int, dict[int, object]]] = {}
            for hoja in libro.find("m:sheets", NS):
                objetivo = objetivos[hoja.get(f"{{{R}}}id")]
                if not objetivo.startswith("xl/"):
                    objetivo = "xl/" + objetivo.lstrip("/")
                raiz = ET.fromstring(archivo.read(objetivo))
                celdas: dict[int, dict[int, object]] = {}
                for fila in raiz.findall(".//m:sheetData/m:row", NS):
                    numero_fila = int(fila.get("r"))
                    valores: dict[int, object] = {}
                    for celda in fila.findall("m:c", NS):
                        tipo = celda.get("t")
                        nodo = celda.find("m:v", NS)
                        if tipo == "inlineStr":
                            valor = "".join(x.text or "" for x in celda.iter(f"{{{M}}}t"))
                        elif nodo is None:
                            continue
                        elif tipo == "s":
                            valor = cadenas[int(nodo.text)]
                        else:
                            valor = nodo.text
                        valores[indice_columna(celda.get("r"))] = valor
                    if valores:
                        celdas[numero_fila] = valores
                self.hojas[hoja.get("name")] = celdas

    def filas(self, hoja: str) -> list[dict[int, object]]:
        """Devuelve las filas de una hoja ordenadas por número de fila."""
        return [self.hojas[hoja][n] for n in sorted(self.hojas[hoja])]

    def tabla_territorios(
        self,
        hoja: str,
        columnas: dict[str, int],
        cabecera: int | None = None,
        solo_primeras_coincidencias: bool = False,
    ) -> tuple[dict[str, dict[str, float]], dict[str, float]]:
        """Extrae las filas de territorios y la fila 'Cuba' de una hoja.

        ``columnas`` asocia nombres de campo con números de columna (1-based).
        ``cabecera`` permite ignorar las filas de título y encabezados.
        ``solo_primeras_coincidencias`` evita mezclar una segunda tabla de
        porcentajes que aparece más abajo en la misma hoja (caso de DESTINO).
        """
        territorios: dict[str, dict[str, float]] = {}
        total_nacional: dict[str, float] = {}
        vistos: set[str] = set()
        nombres_normalizados = {normalizar(n): n for n in NOMBRES_OFICIALES}
        filas = self.filas(hoja)
        if cabecera is not None:
            filas = [f for n, f in zip(sorted(self.hojas[hoja]), filas) if n > cabecera]
        for fila in filas:
            nombre = str(fila.get(1, "")).strip()
            normalizado = normalizar(nombre)
            es_cuba = normalizado == "cuba"
            oficial = nombres_normalizados.get(normalizado)
            if not (es_cuba or oficial):
                continue
            if solo_primeras_coincidencias and normalizado in vistos:
                continue
            vistos.add(normalizado)
            registro: dict[str, float] = {}
            for clave, columna in columnas.items():
                valor = numero(fila.get(columna))
                if valor is None:
                    raise ValueError(f"Valor ausente en {hoja}, fila '{nombre}', columna {columna}")
                registro[clave] = valor
            if es_cuba:
                total_nacional = registro
            else:
                territorios[oficial] = registro
        if len(territorios) != 16:
            raise ValueError(f"Se esperaban 16 territorios en {hoja}; se obtuvieron {len(territorios)}")
        return territorios, total_nacional


def construir_dataset() -> pd.DataFrame:
    """Combina las tablas oficiales en el CSV del proyecto."""
    lector = LectorXLSX(RUTA_XLSX)
    print(f"[INFO] Hojas leídas: {', '.join(lector.hojas)}")

    destino, cuba_destino = lector.tabla_territorios(
        "DESTINO",
        {
            "consumo_total_gwh": 2,
            "consumo_estatal_gwh": 4,
            "alumbrado_publico_gwh": 5,
            "consumo_privado_gwh": 7,
            "consumo_residencial_gwh": 8,
        },
        cabecera=13,
        solo_primeras_coincidencias=True,
    )
    porcentajes, cuba_porcentajes = lector.tabla_territorios(
        "DCFPP",
        {
            "pct_estatal": 2,
            "pct_alumbrado_publico": 3,
            "pct_privado": 5,
            "pct_residencial": 6,
        },
        cabecera=13,
    )
    generacion, cuba_generacion = lector.tabla_territorios(
        "GGEPP",
        {
            "generacion_grupos_2022_gwh": 2,
            "generacion_grupos_2023_gwh": 3,
            "generacion_diesel_2023_gwh": 6,
            "generacion_fuel_2023_gwh": 9,
        },
    )
    grupos, cuba_grupos = lector.tabla_territorios(
        "ENUMGE",
        {
            "grupos_2022": 2,
            "grupos_2023": 3,
            "grupos_diesel_2023": 6,
            "grupos_fuel_2023": 9,
        },
    )
    potencia, cuba_potencia = lector.tabla_territorios(
        "PTIG",
        {
            "mw_instalados_2022": 2,
            "mw_instalados_2023": 3,
            "dinamica_potencia_pct": 11,
        },
    )

    poblacion = pd.read_csv(RUTA_POBLACION, encoding="utf-8")
    poblacion["provincia"] = poblacion["provincia"].astype(str).str.strip()
    mapa_poblacion = dict(zip(poblacion["provincia"], poblacion["poblacion_censo"]))
    faltantes = [n for n in NOMBRES_OFICIALES if n not in mapa_poblacion]
    if faltantes:
        raise ValueError(f"Faltan provincias en el CSV de población: {faltantes}")

    # La fila 'Cuba' no existe en BALANCE; se extraen las cifras por etiqueta.
    balance_datos: dict[str, float] = {}
    etiquetas = {
        "generacion_bruta_2023_gwh": "GENERACIÓN BRUTA TOTAL",
        "importacion_2023_gwh": "IMPORTACION DE ENERGIA ELÉCTRICA",
        "consumo_2023_gwh": "CONSUMO",
        "perdidas_2023_gwh": "PERDIDAS",
        "perdidas_distribucion_2023_gwh": "Perdidas en distribución",
    }
    for fila in lector.filas("BALANCE"):
        texto = normalizar(fila.get(1, ""))
        for clave, etiqueta in etiquetas.items():
            if texto == normalizar(etiqueta):
                valor = numero(fila.get(3))
                if valor is not None:
                    balance_datos[clave] = valor
    if len(balance_datos) != len(etiquetas):
        raise ValueError(f"No se pudieron extraer todas las cifras del balance: {balance_datos}")

    registros: list[dict[str, object]] = []
    for nombre in NOMBRES_OFICIALES:
        d = destino[nombre]
        p = porcentajes[nombre]
        g = generacion[nombre]
        gr = grupos[nombre]
        pot = potencia[nombre]
        hab = float(mapa_poblacion[nombre])

        dependencia = g["generacion_grupos_2023_gwh"] / d["consumo_total_gwh"]
        residencial = d["consumo_residencial_gwh"] / d["consumo_total_gwh"]
        generacion_hab = g["generacion_grupos_2023_gwh"] * 1000 / hab
        perfecta = (
            1 - gr["grupos_diesel_2023"] / max(gr["grupos_2023"], 1)
        )
        presion_cruda = (
            0.60 * dependencia / 0.30
            + 0.25 * residencial / 0.70
            + 0.15 * perfecta / 0.50
        )
        registro = {
            "provincia": nombre,
            "poblacion_censo": int(hab),
            **d,
            **p,
            **g,
            **gr,
            **pot,
            "dependencia_grupos": round(dependencia, 4),
            "pct_residencial_calculado": round(residencial, 4),
            "generacion_grupos_mwh_por_hab": round(generacion_hab, 4),
            "pct_grupos_fuel": round(perfecta, 4),
            "presion_cruda": round(presion_cruda, 4),
        }
        registros.append(registro)

    tabla = pd.DataFrame(registros)
    umbral = float(tabla["presion_cruda"].median())
    tabla["alta_presion_electrica"] = (tabla["presion_cruda"] >= umbral).astype(int)
    tabla["indice_presion"] = (
        (tabla["presion_cruda"] - tabla["presion_cruda"].min())
        / (tabla["presion_cruda"].max() - tabla["presion_cruda"].min())
    ).round(4)

    if tabla.isna().any().any():
        raise ValueError("El dataset contiene valores faltantes")
    if tabla["provincia"].duplicated().any():
        raise ValueError("El dataset contiene provincias duplicadas")
    if tabla["alta_presion_electrica"].nunique() != 2:
        raise ValueError("La etiqueta proxy no tiene las dos clases esperadas")

    RUTA_CSV.parent.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(RUTA_CSV, index=False, encoding="utf-8")

    resumen = {
        "archivo": str(RUTA_CSV),
        "filas": int(len(tabla)),
        "columnas": int(tabla.shape[1]),
        "umbral_mediana_presion": round(umbral, 4),
        "clase_alta": int(tabla["alta_presion_electrica"].sum()),
        "clase_baja": int((tabla["alta_presion_electrica"] == 0).sum()),
        "balance_nacional_2023": {
            k: round(v, 4) for k, v in balance_datos.items()
        },
        "totales_oficiales": {
            "consumo_total_gwh": round(
                sum(v["consumo_total_gwh"] for v in destino.values()), 4
            ),
            "generacion_grupos_2023_gwh": round(cuba_generacion["generacion_grupos_2023_gwh"], 4),
            "grupos_2023": int(cuba_grupos["grupos_2023"]),
            "mw_instalados_2023": round(cuba_potencia["mw_instalados_2023"], 4),
        },
    }
    ruta_resumen = DATOS / "resumen_fuentes.json"
    import json

    with open(ruta_resumen, "w", encoding="utf-8") as archivo:
        json.dump(resumen, archivo, ensure_ascii=False, indent=2)

    print(f"[INFO] Dataset guardado: {RUTA_CSV}")
    print(
        f"[INFO] {resumen['filas']} territorios, {resumen['columnas']} columnas, "
        f"umbral de mediana {umbral:.4f}"
    )
    print(f"[INFO] Balance y totales guardados: {ruta_resumen}")
    return tabla


if __name__ == "__main__":
    try:
        construir_dataset()
    except Exception as error:
        print(f"[ERROR] {error}", file=sys.stderr)
        raise
