"""Extrae las tablas del SMAE escaneado con OCR y visión artificial."""
from __future__ import annotations

import argparse
import re
import subprocess  # nosec B404
import tempfile
import xml.etree.ElementTree as ET  # nosec B405
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

DESPLAZAMIENTOS_COLUMNAS = [
    0, 60, 151, 218, 283, 349, 416, 483, 548, 615, 682, 748, 815, 882,
    947, 1014, 1080, 1147, 1214, 1279, 1346, 1413, 1478, 1545, 1611,
]
COLUMNAS = [
    "pagina_pdf",
    "alimento",
    "cantidad_sugerida",
    "unidad",
    "peso_bruto_g",
    "peso_neto_g",
    "energia_kcal",
    "proteina_g",
    "lipidos_g",
    "hidratos_carbono_g",
    "ag_saturados_g",
    "ag_monoinsaturados_g",
    "ag_poliinsaturados_g",
    "colesterol_mg",
    "azucar_g",
    "fibra_g",
    "vitamina_a_mg_re",
    "vitamina_c_mg",
    "folato_mg",
    "calcio_mg",
    "hierro_mg",
    "potasio_mg",
    "sodio_mg",
    "fosforo_mg",
    "etanol_g",
    "indice_glicemico",
    "carga_glicemica",
    "confianza_ocr",
    "texto_ocr",
]
NO_CONTINUACIONES = {"se", "de", "del", "la", "el", "los", "las", "y", "o", "|", "í"}
ENCABEZADOS_NUTRIMENTALES = {
    "alimento",
    "energía",
    "proteína",
    "lípidos",
    "hidratos",
    "saturados",
    "monoinsaturados",
    "poliinsaturados",
    "colesterol",
    "azúcar",
    "fibra",
    "vitamina a",
    "ascórbico",
    "fólico",
    "calcio",
    "hierro",
    "potasio",
    "sodio",
    "fósforo",
    "etanol",
    "glicémico",
    "glicémica",
}


@dataclass
class PalabraOCR:
    texto: str
    x1: int
    y1: int
    x2: int
    y2: int
    confianza: float


@dataclass
class LineaOCR:
    x1: int
    y1: int
    x2: int
    y2: int
    palabras: list[PalabraOCR]


def _ejecutar_tesseract(imagen: np.ndarray) -> str:
    ok, buffer = cv2.imencode(".png", imagen)
    if not ok:
        raise ValueError("No se pudo codificar la imagen de la página")
    resultado = subprocess.run(  # nosec B603, B607
        ["tesseract", "stdin", "stdout", "-l", "spa", "--psm", "6", "hocr"],
        input=buffer.tobytes(),
        capture_output=True,
        check=True,
    )
    return resultado.stdout.decode("utf-8", errors="replace")


def _bbox(title: str) -> tuple[int, int, int, int] | None:
    coincidencia = re.search(r"bbox (\d+) (\d+) (\d+) (\d+)", title)
    if coincidencia is None:
        return None
    x1, y1, x2, y2 = (int(valor) for valor in coincidencia.groups())
    return x1, y1, x2, y2


def _leer_lineas(hocr: str) -> list[LineaOCR]:
    raiz = ET.fromstring(hocr)  # nosec B314
    lineas: list[LineaOCR] = []
    for elemento in raiz.iter():
        if elemento.get("class") != "ocr_line":
            continue
        bbox_linea = _bbox(elemento.get("title", ""))
        if bbox_linea is None:
            continue
        palabras: list[PalabraOCR] = []
        for hijo in elemento:
            if hijo.get("class") != "ocrx_word":
                continue
            bbox_palabra = _bbox(hijo.get("title", ""))
            if bbox_palabra is None:
                continue
            confianza = re.search(r"x_wconf (\d+)", hijo.get("title", ""))
            texto = (hijo.text or "").strip()
            if not texto:
                continue
            palabras.append(
                PalabraOCR(
                    texto=texto,
                    x1=bbox_palabra[0],
                    y1=bbox_palabra[1],
                    x2=bbox_palabra[2],
                    y2=bbox_palabra[3],
                    confianza=float(confianza.group(1)) if confianza else 0.0,
                )
            )
        if palabras:
            lineas.append(LineaOCR(*bbox_linea, palabras))
    return lineas


def _detectar_lineas_verticales(imagen: np.ndarray) -> list[int]:
    gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)
    binaria = cv2.threshold(
        gris, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )[1]
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 40))
    verticales = cv2.morphologyEx(binaria, cv2.MORPH_OPEN, kernel)
    proyeccion = verticales.sum(axis=0) / 255
    candidatas = [
        indice for indice, valor in enumerate(proyeccion) if valor > imagen.shape[0] * 0.1
    ]
    return _agrupar_posiciones(candidatas)


def _detectar_lineas_horizontales(imagen: np.ndarray) -> list[int]:
    gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)
    binaria = cv2.threshold(
        gris, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )[1]
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))
    horizontales = cv2.morphologyEx(binaria, cv2.MORPH_OPEN, kernel)
    proyeccion = horizontales.sum(axis=1) / 255
    candidatas = [
        indice for indice, valor in enumerate(proyeccion) if valor > imagen.shape[1] * 0.1
    ]
    return _agrupar_posiciones(candidatas)


def _agrupar_posiciones(posiciones: list[int]) -> list[int]:
    grupos: list[list[int]] = []
    for posicion in posiciones:
        if grupos and posicion - grupos[-1][-1] <= 3:
            grupos[-1].append(posicion)
        else:
            grupos.append([posicion])
    return [sum(grupo) // len(grupo) for grupo in grupos]


def _limites_columnas(verticales: list[int], dpi: int = 200) -> list[int]:
    if not verticales:
        return []
    escala = dpi / 200
    return [
        verticales[0] + round(desplazamiento * escala)
        for desplazamiento in DESPLAZAMIENTOS_COLUMNAS
    ]


def _indice_columna(x: int, limites: list[int]) -> int:
    indice = 0
    while indice < len(limites) and x >= limites[indice]:
        indice += 1
    return min(indice, 25)


def _tokens_numericos(texto: str) -> list[str]:
    limpio = re.sub(r"[|/;]", " ", texto)
    return [token for token in limpio.split() if token]


def _asignar_palabra(
    palabra: PalabraOCR,
    limites: list[int],
    columnas: list[list[str]],
) -> None:
    columna_inicio = _indice_columna(palabra.x1, limites)
    columna_fin = _indice_columna(max(palabra.x1, palabra.x2 - 1), limites)
    if columna_inicio == 0:
        columnas[0].append(palabra.texto)
        return
    if columna_inicio == 1:
        columnas[1].append(palabra.texto)
        return
    abarcadas = list(range(columna_inicio, columna_fin + 1))
    tokens = _tokens_numericos(palabra.texto)
    if len(abarcadas) > 1 and len(tokens) > 1:
        for indice, token in zip(abarcadas, tokens):
            columnas[indice].append(token)
        for token in tokens[len(abarcadas):]:
            columnas[abarcadas[-1]].append(token)
        return
    columnas[columna_inicio].append(palabra.texto)


def _normalizar_valor(texto: str) -> str:
    limpio = texto.strip().strip("[]|")
    limpio = limpio.replace(",", ".").replace(":", ".")
    if limpio in {"", "-", "—", "–", "_"}:
        return ""
    if limpio.upper() in {"ND", "NONE", "NAN"}:
        return "ND"
    if limpio[:1] in {"=", "+", "@"}:
        limpio = limpio.lstrip("=+@").strip()
    return limpio


def _es_fila_alimento(fila: dict[str, object]) -> bool:
    nombre = str(fila.get("alimento", ""))
    if not re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]{2,}", nombre):
        return False
    try:
        if float(str(fila.get("confianza_ocr", 100))) < 25:
            return False
    except (TypeError, ValueError):
        return False
    texto = str(fila.get("texto_ocr", "")).lower()
    if any(encabezado in texto for encabezado in ENCABEZADOS_NUTRIMENTALES):
        return False
    return any(
        re.search(r"\d", str(fila.get(columna, "")))
        or str(fila.get(columna, "")).upper() == "ND"
        for columna in COLUMNAS[4:-2]
    )


def _parsear_pagina(
    imagen: np.ndarray,
    pagina: int,
    *,
    dpi: int = 200,
) -> list[dict[str, object]]:
    verticales = _detectar_lineas_verticales(imagen)
    limites = _limites_columnas(verticales, dpi)
    if not limites:
        return []
    horizontales = _detectar_lineas_horizontales(imagen)
    cabecera_inferior = max([y for y in horizontales if y < 800], default=0)
    lineas = _leer_lineas(_ejecutar_tesseract(imagen))
    if cabecera_inferior == 0:
        primera_dato = next(
            (
                linea
                for linea in lineas
                if any(
                    _indice_columna(palabra.x1, limites) > 0
                    for palabra in linea.palabras
                )
            ),
            None,
        )
        cabecera_inferior = (primera_dato.y1 - 10) if primera_dato else 0

    filas: list[dict[str, object]] = []
    ultima_y = 0
    for linea in lineas:
        if linea.y2 <= cabecera_inferior:
            continue
        columnas: list[list[str]] = [[] for _ in range(26)]
        for palabra in linea.palabras:
            _asignar_palabra(palabra, limites, columnas)
        valores = [" ".join(columna).strip() for columna in columnas]
        nombre = _normalizar_valor(valores[0])
        tiene_datos = any(
            re.search(r"\d", valor) or valor.upper() == "ND" for valor in valores[1:]
        )
        if nombre and tiene_datos:
            confianza = sum(palabra.confianza for palabra in linea.palabras) / len(
                linea.palabras
            )
            fila = {"pagina_pdf": pagina, "alimento": nombre}
            for indice, columna in enumerate(COLUMNAS[2:-2], start=1):
                fila[columna] = _normalizar_valor(valores[indice])
            fila["confianza_ocr"] = round(confianza, 1)
            texto = " ".join(palabra.texto for palabra in linea.palabras)
            if texto[:1] in {"=", "+", "@"}:
                texto = " " + texto
            fila["texto_ocr"] = texto
            filas.append(fila)
            ultima_y = linea.y1
        elif (
            nombre
            and filas
            and re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]", nombre)
            and nombre.lower() not in NO_CONTINUACIONES
            and len(nombre) > 2
            and linea.x1 > 100
            and linea.x1 < limites[0]
            and abs(linea.y1 - ultima_y) < 70
        ):
            filas[-1]["alimento"] = f"{filas[-1]['alimento']} {nombre}".strip()
            ultima_y = linea.y1
    return filas


def _paginas_solicitadas(especificacion: str | None, total: int) -> list[int]:
    if especificacion is None:
        return list(range(1, total + 1))
    paginas: set[int] = set()
    for parte in especificacion.split(","):
        if "-" in parte:
            inicio, fin = parte.split("-", 1)
            paginas.update(range(int(inicio), int(fin) + 1))
        else:
            paginas.add(int(parte))
    return sorted(pagina for pagina in paginas if 1 <= pagina <= total)


def _total_paginas(ruta_pdf: Path) -> int:
    resultado = subprocess.run(  # nosec B603, B607
        ["pdfinfo", str(ruta_pdf)], capture_output=True, check=True, text=True
    )
    coincidencia = re.search(r"^Pages:\s+(\d+)", resultado.stdout, re.MULTILINE)
    if coincidencia is None:
        raise ValueError("No se pudo determinar el número de páginas del PDF")
    return int(coincidencia.group(1))


def _renderizar_paginas(ruta_pdf: Path, directorio: Path, paginas: list[int], dpi: int) -> list[Path]:
    prefijo = directorio / "pagina"
    for pagina in paginas:
        subprocess.run(  # nosec B603, B607
            [
                "pdftoppm",
                "-f",
                str(pagina),
                "-l",
                str(pagina),
                "-r",
                str(dpi),
                "-png",
                "-singlefile",
                str(ruta_pdf),
                str(prefijo),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        origen = prefijo.with_suffix(".png")
        destino = directorio / f"pagina-{pagina:03d}.png"
        origen.replace(destino)
    return [directorio / f"pagina-{pagina:03d}.png" for pagina in paginas]


def extraer_tablas_a_excel(
    ruta_pdf: str | Path,
    ruta_salida: str | Path,
    *,
    dpi: int = 300,
    paginas: str | None = None,
    excluir_paginas: str | None = None,
    filtrar: bool = False,
) -> pd.DataFrame:
    ruta_pdf = Path(ruta_pdf)
    ruta_salida = Path(ruta_salida)
    total = _total_paginas(ruta_pdf)
    seleccion = _paginas_solicitadas(paginas, total)
    if excluir_paginas:
        excluidas = set(_paginas_solicitadas(excluir_paginas, total))
        seleccion = [pagina for pagina in seleccion if pagina not in excluidas]
    filas: list[dict[str, object]] = []
    with tempfile.TemporaryDirectory(prefix="smae_ocr_") as temporal:
        directorio = Path(temporal)
        imagenes = _renderizar_paginas(ruta_pdf, directorio, seleccion, dpi)
        for numero, ruta_imagen in zip(seleccion, imagenes, strict=True):
            imagen = cv2.imread(str(ruta_imagen))
            if imagen is None:
                continue
            filas_pagina = _parsear_pagina(imagen, numero, dpi=dpi)
            filas.extend(filas_pagina)
            print(f"Página {numero}: {len(filas_pagina)} filas")
    dataframe = pd.DataFrame(filas, columns=COLUMNAS)
    if filtrar and not dataframe.empty:
        dataframe = dataframe[
            dataframe.apply(_es_fila_alimento, axis=1)
        ]
        dataframe = dataframe[
            dataframe["alimento"]
            .astype(str)
            .str.contains(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]{2,}", regex=True)
        ]
        dataframe = dataframe.reset_index(drop=True)
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    dataframe.to_excel(ruta_salida, index=False, sheet_name="SMAE")
    print(f"Archivo generado: {ruta_salida}")
    print(f"Total de filas: {len(dataframe)}")
    if not dataframe.empty:
        confianza = dataframe["confianza_ocr"].astype(float)
        print(f"Confianza OCR promedio: {confianza.mean():.1f}")
        print(f"Filas con confianza < 60: {(confianza < 60).sum()}")
    return dataframe


def _argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pdf", type=Path, default=Path("data/raw/smae.pdf"),
        help="Ruta del PDF escaneado del SMAE",
    )
    parser.add_argument(
        "--salida", type=Path, default=Path("data/processed/smae_pasada_1.xlsx"),
        help="Ruta del Excel de salida",
    )
    parser.add_argument(
        "--dpi", type=int, default=300, help="Resolución de renderizado (por defecto 300)",
    )
    parser.add_argument(
        "--paginas", type=str, default=None,
        help="Páginas a procesar, por ejemplo 16-232 o 16,18,20",
    )
    parser.add_argument(
        "--excluir-paginas", type=str, default=None,
        help="Páginas a omitir, por ejemplo 131,132,143,162,189,202,203,206",
    )
    parser.add_argument(
        "--filtrar", action="store_true",
        help="Conserva solo filas con nombre de alimento y algún dato nutrimental",
    )
    return parser.parse_args()


def main() -> None:
    argumentos = _argumentos()
    extraer_tablas_a_excel(
        argumentos.pdf,
        argumentos.salida,
        dpi=argumentos.dpi,
        paginas=argumentos.paginas,
        excluir_paginas=argumentos.excluir_paginas,
        filtrar=argumentos.filtrar,
    )


if __name__ == "__main__":
    main()
