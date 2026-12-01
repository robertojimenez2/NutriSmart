"""Lectura y validación de la plantilla de importación de menús (RF29).

Lógica pura: no consulta PostgreSQL ni MongoDB. Devuelve los menús agrupados y
los errores por fila para que el servicio decida si puede persistirlos.
"""
from __future__ import annotations

import csv
import io
import math
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

FORMATO_CSV = "csv"
FORMATO_XLSX = "xlsx"
FORMATOS = (FORMATO_CSV, FORMATO_XLSX)

COLUMNAS = (
    "menu",
    "tipo_menu",
    "fecha_inicio",
    "menu_descripcion",
    "dia",
    "comida",
    "platillo",
    "alimento_id",
    "alimento",
    "peso_g",
)
COLUMNAS_REQUERIDAS = ("menu", "dia", "comida", "platillo", "peso_g")
MAX_FILAS = 2000
MAX_MENUS = 10
MAX_INGREDIENTES = 500
TIPOS_MENU = ("diario", "semanal", "ciclico")
_ALIAS = {
    "menu": "menu",
    "menu_nombre": "menu",
    "nombre_menu": "menu",
    "tipo": "tipo_menu",
    "tipo_menu": "tipo_menu",
    "tipo_de_menu": "tipo_menu",
    "fecha_inicio": "fecha_inicio",
    "fecha_de_inicio": "fecha_inicio",
    "fecha": "fecha_inicio",
    "menu_descripcion": "menu_descripcion",
    "descripcion": "menu_descripcion",
    "descripcion_menu": "menu_descripcion",
    "descripcion_del_menu": "menu_descripcion",
    "dia": "dia",
    "numero_dia": "dia",
    "comida": "comida",
    "tiempo_comida": "comida",
    "platillo": "platillo",
    "alimento_id": "alimento_id",
    "id_alimento": "alimento_id",
    "id_del_alimento": "alimento_id",
    "id_del_alimento_(opcional)": "alimento_id",
    "id_del_alimento_opcional": "alimento_id",
    "alimento": "alimento",
    "nombre_alimento": "alimento",
    "alimento_nombre": "alimento",
    "peso_g": "peso_g",
    "peso": "peso_g",
    "peso_gramos": "peso_g",
    "peso_(g)": "peso_g",
    "peso_g_gramos": "peso_g",
    "gramos": "peso_g",
}
_PATRON_ID = re.compile(r"^[0-9a-fA-F]{24}$")


@dataclass(frozen=True)
class ErrorImportacion:
    fila: int | None
    columna: str | None
    mensaje: str

    def como_dict(self) -> dict[str, Any]:
        return {
            "fila": self.fila,
            "columna": self.columna,
            "mensaje": self.mensaje,
        }


@dataclass(frozen=True)
class FilaImportacion:
    fila: int
    menu: str
    tipo_menu: str
    fecha_inicio: date | None
    menu_descripcion: str | None
    dia: int
    comida: str
    platillo: str
    alimento_id: str | None
    alimento: str | None
    peso_g: float


@dataclass
class MenuImportado:
    nombre: str
    tipo_menu: str
    fecha_inicio: date | None
    descripcion: str | None
    filas: list[FilaImportacion] = field(default_factory=list)


@dataclass(frozen=True)
class LecturaImportacion:
    filas: int
    menus: tuple[MenuImportado, ...]
    errores: tuple[ErrorImportacion, ...]


def normalizar_texto(valor: str) -> str:
    """Normaliza para comparar encabezados y nombres sin acentos ni mayúsculas."""
    descompuesto = unicodedata.normalize("NFKD", valor)
    sin_acentos = "".join(c for c in descompuesto if not unicodedata.combining(c))
    return " ".join(sin_acentos.casefold().strip().split())


def leer_plantilla(
    contenido: bytes,
    formato: str,
    *,
    max_filas: int = MAX_FILAS,
    max_menus: int = MAX_MENUS,
    max_ingredientes: int = MAX_INGREDIENTES,
) -> LecturaImportacion:
    """Lee un CSV o XLSX y devuelve los menús agrupados y los errores por fila."""
    if formato not in FORMATOS:
        return LecturaImportacion(
            filas=0,
            menus=(),
            errores=(
                ErrorImportacion(None, None, "El formato debe ser CSV o XLSX."),
            ),
        )

    try:
        crudas = (
            _leer_csv(contenido) if formato == FORMATO_CSV else _leer_xlsx(contenido)
        )
    except ValueError as exc:
        return LecturaImportacion(
            filas=0,
            menus=(),
            errores=(ErrorImportacion(None, None, str(exc)),),
        )

    if not crudas:
        return LecturaImportacion(
            filas=0,
            menus=(),
            errores=(ErrorImportacion(None, None, "El archivo está vacío."),),
        )

    indice_cabecera = next(
        (i for i, fila in enumerate(crudas) if any(_texto(celda) for celda in fila)),
        None,
    )
    if indice_cabecera is None:
        return LecturaImportacion(
            filas=0,
            menus=(),
            errores=(ErrorImportacion(None, None, "El archivo no contiene datos."),),
        )

    numero_cabecera = indice_cabecera + 1
    cabeceras, error = _mapear_cabeceras(crudas[indice_cabecera], numero_cabecera)
    if error is not None:
        return LecturaImportacion(filas=0, menus=(), errores=(error,))

    filas: list[FilaImportacion] = []
    errores: list[ErrorImportacion] = []
    for indice, cruda in enumerate(crudas[indice_cabecera + 1 :], start=numero_cabecera + 1):
        if not any(_texto(celda) for celda in cruda):
            continue
        if len(filas) >= max_filas:
            errores.append(
                ErrorImportacion(
                    indice,
                    None,
                    f"El archivo supera el máximo de {max_filas} filas de datos.",
                )
            )
            break
        fila, errores_fila = _convertir_fila(cruda, cabeceras, indice)
        errores.extend(errores_fila)
        if fila is not None:
            filas.append(fila)

    if not filas and not errores:
        errores.append(
            ErrorImportacion(None, None, "La plantilla no contiene filas de datos.")
        )

    menus, errores_grupo = _agrupar_y_validar(
        filas,
        max_menus=max_menus,
        max_ingredientes=max_ingredientes,
    )
    errores.extend(errores_grupo)
    return LecturaImportacion(
        filas=len(filas),
        menus=tuple(menus) if not errores else (),
        errores=tuple(errores),
    )


def _leer_csv(contenido: bytes) -> list[list[Any]]:
    try:
        texto = contenido.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(
            "El CSV debe estar codificado en UTF-8. Vuelve a guardarlo desde Excel."
        ) from exc
    if "\x00" in texto:
        raise ValueError("El archivo no parece ser un CSV de texto válido.")
    muestra = texto[:8192]
    try:
        dialecto = csv.Sniffer().sniff(muestra, delimiters=",;")
    except csv.Error:
        dialecto = csv.excel
    lector = csv.reader(io.StringIO(texto), dialecto)
    return [list(fila) for fila in lector]


def _leer_xlsx(contenido: bytes) -> list[list[Any]]:
    if not contenido.startswith(b"PK\x03\x04"):
        raise ValueError("El archivo XLSX no es válido. Descarga la plantilla y vuelve a intentarlo.")
    try:
        libro = load_workbook(
            io.BytesIO(contenido), read_only=True, data_only=True
        )
    except (InvalidFileException, OSError, KeyError, ValueError) as exc:
        raise ValueError(
            "No se pudo leer el XLSX. Descarga la plantilla y vuelve a intentarlo."
        ) from exc
    try:
        hoja = next(
            (
                libro[nombre]
                for nombre in libro.sheetnames
                if normalizar_texto(nombre) in {"calculos", "cálculos"}
            ),
            libro[libro.sheetnames[0]],
        )
        return [list(fila) for fila in hoja.iter_rows(values_only=True)]
    finally:
        libro.close()


def _mapear_cabeceras(
    cruda: list[Any], numero: int
) -> tuple[dict[int, str], ErrorImportacion | None]:
    cabeceras: dict[int, str] = {}
    vistos: set[str] = set()
    for indice, celda in enumerate(cruda):
        texto = _texto(celda)
        if not texto:
            continue
        normalizada = normalizar_texto(texto).replace(" ", "_")
        canonica = _ALIAS.get(normalizada)
        if canonica is None:
            return {}, ErrorImportacion(
                numero,
                texto,
                f"Columna no reconocida: {texto}. Usa la plantilla oficial.",
            )
        if canonica in vistos:
            return {}, ErrorImportacion(
                numero,
                texto,
                f"La columna {canonica} está repetida.",
            )
        vistos.add(canonica)
        cabeceras[indice] = canonica

    faltantes = [
        columna for columna in COLUMNAS_REQUERIDAS if columna not in vistos
    ]
    if "alimento_id" not in vistos and "alimento" not in vistos:
        faltantes.append("alimento o alimento_id")
    if faltantes:
        return {}, ErrorImportacion(
            numero,
            None,
            "Faltan columnas obligatorias: " + ", ".join(sorted(faltantes)),
        )
    return cabeceras, None


def _convertir_fila(
    cruda: list[Any], cabeceras: dict[int, str], numero: int
) -> tuple[FilaImportacion | None, list[ErrorImportacion]]:
    datos = {
        columna: cruda[indice] if indice < len(cruda) else None
        for indice, columna in cabeceras.items()
    }
    errores: list[ErrorImportacion] = []

    def texto_columna(columna: str) -> str | None:
        valor = _texto(datos.get(columna))
        return valor or None

    def requerido(columna: str, maximo: int) -> str | None:
        valor = texto_columna(columna)
        if valor is None:
            errores.append(
                ErrorImportacion(numero, columna, "Este campo es obligatorio.")
            )
            return None
        if len(valor) > maximo:
            errores.append(
                ErrorImportacion(
                    numero, columna, f"No puede exceder {maximo} caracteres."
                )
            )
            return None
        return valor

    menu = requerido("menu", 160)
    comida = requerido("comida", 120)
    platillo = requerido("platillo", 120)
    descripcion = texto_columna("menu_descripcion")
    if descripcion is not None and len(descripcion) > 4000:
        errores.append(
            ErrorImportacion(
                numero,
                "menu_descripcion",
                "La descripción no puede exceder 4000 caracteres.",
            )
        )
        descripcion = None

    tipo = normalizar_texto(texto_columna("tipo_menu") or "diario")
    if tipo not in TIPOS_MENU:
        errores.append(
            ErrorImportacion(
                numero,
                "tipo_menu",
                "El tipo debe ser diario, semanal o ciclico.",
            )
        )

    dia = _entero(datos.get("dia"))
    if dia is None or not 1 <= dia <= 28:
        errores.append(
            ErrorImportacion(numero, "dia", "El día debe ser un entero entre 1 y 28.")
        )
        dia = None

    peso = _decimal(datos.get("peso_g"))
    if peso is None or not 0 < peso <= 5000:
        errores.append(
            ErrorImportacion(
                numero,
                "peso_g",
                "El peso debe ser mayor que 0 y máximo 5000 g.",
            )
        )
        peso = None

    alimento_id = texto_columna("alimento_id")
    if alimento_id is not None and not _PATRON_ID.match(alimento_id):
        errores.append(
            ErrorImportacion(
                numero,
                "alimento_id",
                "El identificador del alimento debe tener 24 caracteres hexadecimales.",
            )
        )
        alimento_id = None
    alimento = requerido("alimento", 200) if texto_columna("alimento") else None
    if alimento_id is None and alimento is None:
        errores.append(
            ErrorImportacion(
                numero,
                "alimento",
                "Indica el nombre del alimento o su alimento_id.",
            )
        )

    fecha_inicio = None
    if datos.get("fecha_inicio") not in (None, ""):
        fecha_inicio = _fecha(datos.get("fecha_inicio"))
        if fecha_inicio is None:
            errores.append(
                ErrorImportacion(
                    numero,
                    "fecha_inicio",
                    "Usa una fecha válida en formato AAAA-MM-DD.",
                )
            )

    if errores:
        return None, errores
    assert menu is not None  # nosec B101
    assert comida is not None  # nosec B101
    assert platillo is not None  # nosec B101
    assert dia is not None  # nosec B101
    assert peso is not None  # nosec B101
    return (
        FilaImportacion(
            fila=numero,
            menu=menu,
            tipo_menu=tipo,
            fecha_inicio=fecha_inicio,
            menu_descripcion=descripcion,
            dia=dia,
            comida=comida,
            platillo=platillo,
            alimento_id=alimento_id,
            alimento=alimento,
            peso_g=peso,
        ),
        [],
    )


def _agrupar_y_validar(
    filas: list[FilaImportacion],
    *,
    max_menus: int,
    max_ingredientes: int,
) -> tuple[list[MenuImportado], list[ErrorImportacion]]:
    grupos: dict[str, MenuImportado] = {}
    errores: list[ErrorImportacion] = []

    for fila in filas:
        clave = normalizar_texto(fila.menu)
        menu = grupos.get(clave)
        if menu is None:
            grupos[clave] = MenuImportado(
                nombre=fila.menu,
                tipo_menu=fila.tipo_menu,
                fecha_inicio=fila.fecha_inicio,
                descripcion=fila.menu_descripcion,
                filas=[fila],
            )
            continue
        if menu.tipo_menu != fila.tipo_menu:
            errores.append(
                ErrorImportacion(
                    fila.fila,
                    "tipo_menu",
                    f"El menú '{fila.menu}' tiene tipos distintos en el archivo.",
                )
            )
        if menu.fecha_inicio != fila.fecha_inicio:
            errores.append(
                ErrorImportacion(
                    fila.fila,
                    "fecha_inicio",
                    f"El menú '{fila.menu}' tiene fechas de inicio distintas.",
                )
            )
        if menu.descripcion != fila.menu_descripcion:
            errores.append(
                ErrorImportacion(
                    fila.fila,
                    "menu_descripcion",
                    f"El menú '{fila.menu}' tiene descripciones distintas.",
                )
            )
        menu.filas.append(fila)

    if len(grupos) > max_menus:
        errores.append(
            ErrorImportacion(
                None,
                "menu",
                f"El archivo supera el máximo de {max_menus} menús.",
            )
        )

    for menu in grupos.values():
        if len(menu.filas) > max_ingredientes:
            errores.append(
                ErrorImportacion(
                    menu.filas[0].fila,
                    "menu",
                    f"El menú '{menu.nombre}' supera {max_ingredientes} ingredientes.",
                )
            )
        dias = {fila.dia for fila in menu.filas}
        if menu.tipo_menu == "diario" and dias != {1}:
            _marcar(
                errores,
                menu,
                "dia",
                "Un menú diario debe usar únicamente el día 1.",
            )
        elif menu.tipo_menu == "semanal" and any(dia > 7 for dia in dias):
            _marcar(
                errores,
                menu,
                "dia",
                "Un menú semanal solo admite días del 1 al 7.",
            )
        elif menu.tipo_menu == "ciclico":
            maximo = max(dias, default=0)
            if dias != set(range(1, maximo + 1)):
                _marcar(
                    errores,
                    menu,
                    "dia",
                    "Los días de un menú cíclico deben ser consecutivos desde 1.",
                )
            if menu.fecha_inicio is None:
                _marcar(
                    errores,
                    menu,
                    "fecha_inicio",
                    "Un menú cíclico necesita fecha_inicio.",
                )
        elif menu.tipo_menu != "ciclico" and menu.fecha_inicio is not None:
            _marcar(
                errores,
                menu,
                "fecha_inicio",
                "Solo los menús cíclicos pueden tener fecha_inicio.",
            )
    return list(grupos.values()), errores


def _marcar(
    errores: list[ErrorImportacion],
    menu: MenuImportado,
    columna: str,
    mensaje: str,
) -> None:
    for fila in menu.filas:
        errores.append(ErrorImportacion(fila.fila, columna, mensaje))


def _texto(valor: Any) -> str:
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, (datetime, date)):
        return valor.isoformat()
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor).strip()


def _decimal(valor: Any) -> float | None:
    if valor is None or valor == "":
        return None
    if isinstance(valor, bool):
        return None
    if isinstance(valor, (int, float)):
        numero = float(valor)
    else:
        texto = str(valor).strip().replace(",", ".")
        try:
            numero = float(texto)
        except ValueError:
            return None
    if not math.isfinite(numero):
        return None
    return numero


def _entero(valor: Any) -> int | None:
    numero = _decimal(valor)
    if numero is None or not numero.is_integer():
        return None
    return int(numero)


def _fecha(valor: Any) -> date | None:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    if valor is None:
        return None
    texto = str(valor).strip()
    if not texto:
        return None
    try:
        return date.fromisoformat(texto)
    except ValueError:
        return None
