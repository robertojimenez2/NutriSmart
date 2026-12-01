"""Plantillas descargables para importar menús y sus cálculos (RF29)."""
from __future__ import annotations

import csv
import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from nutrismart_back.domain.importacion.plantilla import COLUMNAS
from nutrismart_back.services.exportacion import (
    ArchivoExportado,
    CSV_MEDIA_TYPE,
    XLSX_MEDIA_TYPE,
)

ETIQUETAS = {
    "menu": "Menú",
    "tipo_menu": "Tipo de menú",
    "fecha_inicio": "Fecha de inicio",
    "menu_descripcion": "Descripción del menú",
    "dia": "Día",
    "comida": "Comida",
    "platillo": "Platillo",
    "alimento_id": "ID del alimento (opcional)",
    "alimento": "Alimento",
    "peso_g": "Peso (g)",
}

EJEMPLO = {
    "menu": "Plan de ejemplo",
    "tipo_menu": "diario",
    "fecha_inicio": "",
    "menu_descripcion": "Menú de ejemplo; sustituye o borra estas filas.",
    "dia": "1",
    "comida": "Desayuno",
    "platillo": "Avena con fruta",
    "alimento_id": "",
    "alimento": "Avena en hojuelas",
    "peso_g": "40",
}


def generar_plantilla(formato: str) -> ArchivoExportado:
    if formato == "csv":
        return ArchivoExportado(
            contenido=_csv(),
            media_type=CSV_MEDIA_TYPE,
            nombre="plantilla-importacion-menus.csv",
            inline=False,
        )
    if formato == "xlsx":
        return ArchivoExportado(
            contenido=_xlsx(),
            media_type=XLSX_MEDIA_TYPE,
            nombre="plantilla-importacion-menus.xlsx",
            inline=False,
        )
    raise ValueError("La plantilla solo está disponible en CSV o XLSX")


def _csv() -> bytes:
    salida = io.StringIO()
    escritor = csv.writer(salida, lineterminator="\n")
    escritor.writerow(COLUMNAS)
    escritor.writerow([EJEMPLO[columna] for columna in COLUMNAS])
    return salida.getvalue().encode("utf-8-sig")


def _xlsx() -> bytes:
    libro = Workbook()
    calculos = libro.active
    assert calculos is not None  # nosec B101
    calculos.title = "Cálculos"
    cabecera = [ETIQUETAS[columna] for columna in COLUMNAS]
    calculos.append(cabecera)
    calculos.append([EJEMPLO[columna] for columna in COLUMNAS])

    relleno = PatternFill("solid", fgColor="1F4D3A")
    for celda in calculos[1]:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = relleno
        celda.alignment = Alignment(vertical="center", wrap_text=True)
    calculos.freeze_panes = "A2"
    anchos = (26, 16, 16, 38, 8, 18, 24, 34, 30, 12)
    for indice, ancho in enumerate(anchos, start=1):
        calculos.column_dimensions[get_column_letter(indice)].width = ancho

    validacion_tipo = DataValidation(
        type="list",
        formula1='"diario,semanal,ciclico"',
        allow_blank=True,
    )
    validacion_dia = DataValidation(
        type="whole", operator="between", formula1="1", formula2="28"
    )
    validacion_peso = DataValidation(
        type="decimal", operator="greaterThan", formula1="0"
    )
    calculos.add_data_validation(validacion_tipo)
    calculos.add_data_validation(validacion_dia)
    calculos.add_data_validation(validacion_peso)
    validacion_tipo.add("B2:B2001")
    validacion_dia.add("E2:E2001")
    validacion_peso.add("J2:J2001")

    instrucciones = libro.create_sheet("Instrucciones")
    filas = [
        ("Importación de menús desde plantilla", ""),
        ("", ""),
        ("Hoja de datos", "Captura una fila por ingrediente en la hoja 'Cálculos'."),
        ("Columnas obligatorias", "Menú, Día, Comida, Platillo, Peso (g) y Alimento o ID del alimento."),
        ("Menú", "Nombre del menú. Puedes combinar varios menús en el archivo."),
        ("Tipo de menú", "diario, semanal o ciclico. Si se omite, se usa diario."),
        ("Fecha de inicio", "AAAA-MM-DD. Obligatoria solo para menús ciclicos."),
        ("Día", "Entero de 1 a 28. Diario usa solo el día 1; semanal del 1 al 7; cíclico consecutivo desde 1."),
        ("Alimento", "Nombre exacto del alimento activo en tu catálogo. Si el nombre se repite, usa el ID."),
        ("ID del alimento", "Identificador de 24 caracteres hexadecimales. Opcional si capturas el nombre."),
        ("Peso (g)", "Mayor que 0 y máximo 5000."),
        ("Límites", "Máximo 10 menús, 2000 filas y 500 ingredientes por menú."),
        ("Errores", "Si una fila tiene un error, no se crea ningún menú y se muestra el detalle por fila."),
        ("", ""),
        ("Ejemplo de una fila", ""),
    ]
    for fila in filas:
        instrucciones.append(fila)
    for celda in instrucciones["A"]:
        celda.font = Font(bold=True)
    instrucciones.column_dimensions["A"].width = 28
    instrucciones.column_dimensions["B"].width = 100
    for fila in instrucciones.iter_rows():
        for celda in fila:
            celda.alignment = Alignment(vertical="top", wrap_text=True)
    instrucciones.append([])
    instrucciones.append([ETIQUETAS[columna] for columna in COLUMNAS])
    instrucciones.append([EJEMPLO[columna] for columna in COLUMNAS])
    for celda in instrucciones[instrucciones.max_row - 1]:
        celda.font = Font(bold=True)

    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()
