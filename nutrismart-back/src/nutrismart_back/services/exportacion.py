"""Exportación de menús y cálculos a CSV, XLSX y PDF (RF30, RNF39).

La lógica de presentación vive aquí para que la API y el servicio de menús
sigan siendo delgados. Los valores ``None`` se conservan como "sin dato" y
nunca se convierten en cero.
"""
from __future__ import annotations

import csv
import io
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Literal
from xml.sax.saxutils import escape  # nosec B406

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    KeepTogether,
    LongTable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from nutrismart_back.models.menus import AsignacionMenu, Menu
from nutrismart_back.models.pacientes import Paciente

FormatoExportacion = Literal["csv", "xlsx", "pdf"]

CSV_MEDIA_TYPE = "text/csv; charset=utf-8"
XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
PDF_MEDIA_TYPE = "application/pdf"


@dataclass(frozen=True)
class NutrimentoExportacion:
    clave: str
    etiqueta: str
    unidad: str


NUTRIMENTOS: tuple[NutrimentoExportacion, ...] = (
    NutrimentoExportacion("energia_kcal", "Energía", "kcal"),
    NutrimentoExportacion("proteina_g", "Proteína", "g"),
    NutrimentoExportacion("lipidos_g", "Lípidos", "g"),
    NutrimentoExportacion("hidratos_carbono_g", "Hidratos de carbono", "g"),
    NutrimentoExportacion("fibra_g", "Fibra", "g"),
    NutrimentoExportacion("azucar_g", "Azúcar", "g"),
    NutrimentoExportacion("sodio_mg", "Sodio", "mg"),
    NutrimentoExportacion("potasio_mg", "Potasio", "mg"),
    NutrimentoExportacion("fosforo_mg", "Fósforo", "mg"),
    NutrimentoExportacion("calcio_mg", "Calcio", "mg"),
    NutrimentoExportacion("hierro_mg", "Hierro", "mg"),
    NutrimentoExportacion("zinc_mg", "Zinc", "mg"),
    NutrimentoExportacion("selenio_mcg", "Selenio", "mcg"),
    NutrimentoExportacion("vitamina_a_mcg_rae", "Vitamina A", "mcg RAE"),
    NutrimentoExportacion("vitamina_b1_mg", "Vitamina B1, tiamina", "mg"),
    NutrimentoExportacion("vitamina_b2_mg", "Vitamina B2, riboflavina", "mg"),
    NutrimentoExportacion("vitamina_b3_mg", "Vitamina B3, niacina", "mg"),
    NutrimentoExportacion("vitamina_b5_mg", "Vitamina B5", "mg"),
    NutrimentoExportacion("vitamina_b6_mg", "Vitamina B6", "mg"),
    NutrimentoExportacion("folato_b9_mcg", "Folato, B9", "mcg"),
    NutrimentoExportacion("vitamina_b12_mcg", "Vitamina B12", "mcg"),
    NutrimentoExportacion("vitamina_c_mg", "Vitamina C", "mg"),
    NutrimentoExportacion("vitamina_d_mcg", "Vitamina D", "mcg"),
    NutrimentoExportacion("vitamina_e_mg", "Vitamina E", "mg"),
    NutrimentoExportacion("vitamina_k_mcg", "Vitamina K", "mcg"),
    NutrimentoExportacion("agua_g", "Agua", "g"),
    NutrimentoExportacion("colesterol_mg", "Colesterol", "mg"),
    NutrimentoExportacion("ag_saturados_g", "Ácidos grasos saturados", "g"),
    NutrimentoExportacion(
        "ag_monoinsaturados_g", "Ácidos grasos monoinsaturados", "g"
    ),
    NutrimentoExportacion(
        "ag_poliinsaturados_g", "Ácidos grasos poliinsaturados", "g"
    ),
    NutrimentoExportacion("carga_glicemica", "Carga glucémica", ""),
    NutrimentoExportacion("alcohol_g", "Alcohol", "g"),
)
NUTRIMENTOS_POR_CLAVE = {item.clave: item for item in NUTRIMENTOS}

NUTRIMENTOS_TABLA_PDF = (
    "energia_kcal",
    "proteina_g",
    "lipidos_g",
    "hidratos_carbono_g",
    "sodio_mg",
    "potasio_mg",
    "fosforo_mg",
    "calcio_mg",
)

NUTRIMENTOS_DESTACADOS = (
    "energia_kcal",
    "proteina_g",
    "lipidos_g",
    "hidratos_carbono_g",
    "fibra_g",
    "sodio_mg",
    "potasio_mg",
    "fosforo_mg",
)


@dataclass(frozen=True)
class IngredienteExportacion:
    nombre: str
    peso_g: float
    aporte: dict[str, float | None] = field(default_factory=dict)


@dataclass(frozen=True)
class PlatilloExportacion:
    nombre: str
    ingredientes: tuple[IngredienteExportacion, ...]


@dataclass(frozen=True)
class ComidaExportacion:
    nombre: str
    platillos: tuple[PlatilloExportacion, ...]


@dataclass(frozen=True)
class DiaExportacion:
    numero: int
    comidas: tuple[ComidaExportacion, ...]
    totales: dict[str, float | None]
    incompletos: tuple[str, ...]


@dataclass(frozen=True)
class PlanExportacion:
    nombre: str
    tipo: str
    version: int | None
    ciclo_dias: int | None
    fecha_inicio_referencia: str | None
    paciente: str | None = None
    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    asignado_en: datetime | None = None
    dias: tuple[DiaExportacion, ...] = ()
    totales: dict[str, float | None] = field(default_factory=dict)
    incompletos: tuple[str, ...] = ()
    advertencias: tuple[str, ...] = ()
    ajustado: bool = False
    ajustes: tuple[dict[str, Any], ...] = ()


@dataclass(frozen=True)
class ArchivoExportado:
    contenido: bytes
    media_type: str
    nombre: str
    inline: bool


def plan_desde_menu(menu: Menu) -> PlanExportacion:
    totales_brutos = menu.totales if isinstance(menu.totales, dict) else {}
    base = totales_brutos.get("nutrimentos")
    base = base if isinstance(base, dict) else {}
    totales = _totales_efectivos(base, menu.ajustes_manuales)
    incompletos = _lista_texto(totales_brutos.get("incompletos"))
    advertencias = _lista_texto(totales_brutos.get("advertencias"))
    return _crear_plan(
        nombre=menu.nombre,
        tipo=menu.tipo.value,
        version=menu.version,
        ciclo_dias=menu.ciclo_dias,
        fecha_inicio_referencia=(
            menu.fecha_inicio.isoformat() if menu.fecha_inicio else None
        ),
        estructura=menu.estructura,
        totales=totales,
        incompletos=incompletos,
        advertencias=advertencias,
        ajustado=any(ajuste.get("vigente") for ajuste in menu.ajustes_manuales),
        ajustes=menu.ajustes_manuales,
    )


def plan_desde_asignacion(
    asignacion: AsignacionMenu, paciente: Paciente
) -> PlanExportacion:
    snapshot = asignacion.snapshot if isinstance(asignacion.snapshot, dict) else {}
    ajustes = _lista_dict(snapshot.get("ajustes_manuales"))
    totales = _mapa_numerico(snapshot.get("totales_efectivos"))
    if not totales:
        brutos = snapshot.get("totales")
        base = brutos.get("nutrimentos") if isinstance(brutos, dict) else {}
        totales = _totales_efectivos(
            base if isinstance(base, dict) else {},
            ajustes,
        )
    estructura = snapshot.get("estructura")
    return _crear_plan(
        nombre=_texto(snapshot.get("nombre"), "Menú sin nombre"),
        tipo=_texto(snapshot.get("tipo"), "diario"),
        version=_entero(snapshot.get("version")),
        ciclo_dias=_entero(snapshot.get("ciclo_dias")),
        fecha_inicio_referencia=_texto_opcional(
            snapshot.get("fecha_inicio_referencia")
        ),
        estructura=estructura if isinstance(estructura, dict) else {},
        totales=totales,
        incompletos=_lista_texto(snapshot.get("incompletos")),
        advertencias=_lista_texto(snapshot.get("advertencias")),
        ajustado=bool(snapshot.get("ajustado")),
        ajustes=ajustes,
        paciente=f"{paciente.nombre} {paciente.apellidos}".strip(),
        fecha_inicio=asignacion.fecha_inicio,
        fecha_fin=asignacion.fecha_fin,
        asignado_en=asignacion.asignado_en,
    )


def exportar(plan: PlanExportacion, formato: FormatoExportacion) -> ArchivoExportado:
    if formato == "csv":
        return ArchivoExportado(
            contenido=_exportar_csv(plan),
            media_type=CSV_MEDIA_TYPE,
            nombre=_nombre_archivo(plan, "csv"),
            inline=False,
        )
    if formato == "xlsx":
        return ArchivoExportado(
            contenido=_exportar_xlsx(plan),
            media_type=XLSX_MEDIA_TYPE,
            nombre=_nombre_archivo(plan, "xlsx"),
            inline=False,
        )
    if formato == "pdf":
        return ArchivoExportado(
            contenido=_exportar_pdf(plan),
            media_type=PDF_MEDIA_TYPE,
            nombre=_nombre_archivo(plan, "pdf"),
            inline=True,
        )
    raise ValueError(f"Formato de exportación no soportado: {formato}")


def formatear_numero(valor: float | None, *, decimales: int = 2) -> str:
    if valor is None:
        return "Sin dato"
    redondeado = round(float(valor), decimales)
    if redondeado == int(redondeado):
        return str(int(redondeado))
    return f"{redondeado:.{decimales}f}".rstrip("0").rstrip(".")


def etiqueta_con_unidad(item: NutrimentoExportacion) -> str:
    return f"{item.etiqueta} ({item.unidad})" if item.unidad else item.etiqueta


def _crear_plan(
    *,
    nombre: str,
    tipo: str,
    version: int | None,
    ciclo_dias: int | None,
    fecha_inicio_referencia: str | None,
    estructura: Any,
    totales: dict[str, float | None],
    incompletos: list[str],
    advertencias: list[str],
    ajustado: bool,
    ajustes: list[dict[str, Any]],
    paciente: str | None = None,
    fecha_inicio: date | None = None,
    fecha_fin: date | None = None,
    asignado_en: datetime | None = None,
) -> PlanExportacion:
    dias = tuple(_dias(estructura))
    return PlanExportacion(
        nombre=nombre.strip() or "Menú sin nombre",
        tipo=tipo,
        version=version,
        ciclo_dias=ciclo_dias,
        fecha_inicio_referencia=fecha_inicio_referencia,
        paciente=paciente,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        asignado_en=asignado_en,
        dias=dias,
        totales=totales,
        incompletos=tuple(incompletos),
        advertencias=tuple(advertencias),
        ajustado=ajustado,
        ajustes=tuple(ajustes),
    )


def _dias(estructura: Any) -> list[DiaExportacion]:
    if not isinstance(estructura, dict):
        return []
    dias_brutos = estructura.get("dias")
    if not isinstance(dias_brutos, list):
        return []
    dias: list[DiaExportacion] = []
    for indice, dia_bruto in enumerate(dias_brutos, start=1):
        if not isinstance(dia_bruto, dict):
            continue
        numero = _entero(dia_bruto.get("dia")) or indice
        comidas = _comidas(dia_bruto.get("comidas"))
        totales, incompletos = _totales_dia(comidas)
        dias.append(
            DiaExportacion(
                numero=numero,
                comidas=tuple(comidas),
                totales=totales,
                incompletos=tuple(sorted(incompletos)),
            )
        )
    return sorted(dias, key=lambda dia: dia.numero)


def _comidas(valor: Any) -> list[ComidaExportacion]:
    if not isinstance(valor, list):
        return []
    comidas: list[ComidaExportacion] = []
    for comida_bruta in valor:
        if not isinstance(comida_bruta, dict):
            continue
        platillos = _platillos(comida_bruta.get("platillos"))
        comidas.append(
            ComidaExportacion(
                nombre=_texto(comida_bruta.get("nombre"), "Comida"),
                platillos=tuple(platillos),
            )
        )
    return comidas


def _platillos(valor: Any) -> list[PlatilloExportacion]:
    if not isinstance(valor, list):
        return []
    platillos: list[PlatilloExportacion] = []
    for platillo_bruto in valor:
        if not isinstance(platillo_bruto, dict):
            continue
        platillos.append(
            PlatilloExportacion(
                nombre=_texto(platillo_bruto.get("nombre"), "Platillo"),
                ingredientes=tuple(_ingredientes(platillo_bruto.get("ingredientes"))),
            )
        )
    return platillos


def _ingredientes(valor: Any) -> list[IngredienteExportacion]:
    if not isinstance(valor, list):
        return []
    ingredientes: list[IngredienteExportacion] = []
    for ingrediente_bruto in valor:
        if not isinstance(ingrediente_bruto, dict):
            continue
        snapshot = ingrediente_bruto.get("nutrimentos_snapshot")
        aporte = snapshot.get("aporte_porcion") if isinstance(snapshot, dict) else {}
        ingredientes.append(
            IngredienteExportacion(
                nombre=_texto(ingrediente_bruto.get("nombre"), "Alimento"),
                peso_g=_numero(ingrediente_bruto.get("peso_g")),
                aporte=_mapa_numerico(aporte),
            )
        )
    return ingredientes


def _totales_dia(
    comidas: list[ComidaExportacion],
) -> tuple[dict[str, float | None], set[str]]:
    claves: set[str] = set()
    for comida in comidas:
        for platillo in comida.platillos:
            for ingrediente in platillo.ingredientes:
                claves.update(ingrediente.aporte)
    totales: dict[str, float | None] = {}
    incompletos: set[str] = set()
    for clave in claves:
        valores = [
            ingrediente.aporte.get(clave)
            for comida in comidas
            for platillo in comida.platillos
            for ingrediente in platillo.ingredientes
        ]
        if not valores or any(valor is None for valor in valores):
            totales[clave] = None
            incompletos.add(clave)
        else:
            totales[clave] = sum(valor for valor in valores if valor is not None)
    return totales, incompletos


def _claves(plan: PlanExportacion) -> list[NutrimentoExportacion]:
    claves = {item.clave for item in NUTRIMENTOS}
    claves.update(plan.totales)
    for dia in plan.dias:
        claves.update(dia.totales)
    conocidas = [item for item in NUTRIMENTOS if item.clave in claves]
    extras = [
        NutrimentoExportacion(clave, clave.replace("_", " ").capitalize(), "")
        for clave in sorted(claves - set(NUTRIMENTOS_POR_CLAVE))
    ]
    return [*conocidas, *extras]


def _exportar_csv(plan: PlanExportacion) -> bytes:
    claves = _claves(plan)
    salida = io.StringIO()
    escritor = csv.writer(salida, lineterminator="\n")
    escritor.writerow(
        ["Día", "Comida", "Platillo", "Alimento", "Peso (g)"]
        + [etiqueta_con_unidad(item) for item in claves]
    )
    for dia in plan.dias:
        for comida in dia.comidas:
            for platillo in comida.platillos:
                if not platillo.ingredientes:
                    escritor.writerow(
                        _fila_csv(dia.numero, comida.nombre, platillo.nombre, "Sin ingredientes", None, {}, claves)
                    )
                for ingrediente in platillo.ingredientes:
                    escritor.writerow(
                        _fila_csv(
                            dia.numero,
                            comida.nombre,
                            platillo.nombre,
                            ingrediente.nombre,
                            ingrediente.peso_g,
                            ingrediente.aporte,
                            claves,
                        )
                    )
        escritor.writerow(
            _fila_csv(
                dia.numero,
                "TOTAL DEL DÍA",
                "",
                "",
                None,
                dia.totales,
                claves,
            )
        )
    escritor.writerow(
        _fila_csv("", "TOTAL DEL MENÚ", "", "", None, plan.totales, claves)
    )

    if plan.advertencias or plan.incompletos:
        escritor.writerow([])
        escritor.writerow(["Notas"])
        for advertencia in plan.advertencias:
            escritor.writerow([advertencia])
        if plan.incompletos:
            escritor.writerow(
                ["Datos incompletos: " + ", ".join(_etiqueta(clave) for clave in plan.incompletos)]
            )
    if plan.ajustes:
        escritor.writerow([])
        escritor.writerow(["Ajustes manuales"])
        escritor.writerow(["Nutrimento", "Valor nuevo", "Motivo", "Vigente"])
        for ajuste in plan.ajustes:
            escritor.writerow(
                [
                    _etiqueta(_texto(ajuste.get("nutrimento"), "")),
                    formatear_numero(_numero_opcional(ajuste.get("valor_nuevo"))),
                    _texto(ajuste.get("motivo"), ""),
                    "Sí" if ajuste.get("vigente") else "No",
                ]
            )
    return ("\ufeff" + salida.getvalue()).encode("utf-8")


def _fila_csv(
    dia: int | str,
    comida: str,
    platillo: str,
    alimento: str,
    peso: float | None,
    valores: dict[str, float | None],
    claves: list[NutrimentoExportacion],
) -> list[str]:
    return [
        str(dia),
        comida,
        platillo,
        alimento,
        formatear_numero(peso) if peso is not None else "",
        *[formatear_numero(valores.get(item.clave)) if item.clave in valores else "" for item in claves],
    ]


def _exportar_xlsx(plan: PlanExportacion) -> bytes:
    claves = _claves(plan)
    libro = Workbook()
    resumen = libro.active
    if resumen is None:
        raise RuntimeError("No se pudo crear la hoja de resumen")
    resumen.title = "Resumen"
    plan_hoja = libro.create_sheet("Plan")
    calculos = libro.create_sheet("Cálculos")

    _hoja_resumen(resumen, plan, claves)
    _hoja_plan(plan_hoja, plan, claves)
    _hoja_calculos(calculos, plan, claves)

    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()


def _hoja_resumen(
    hoja: Worksheet, plan: PlanExportacion, claves: list[NutrimentoExportacion]
) -> None:
    hoja.merge_cells("A1:D1")
    titulo = hoja["A1"]
    titulo.value = "Plan de alimentación"
    titulo.font = Font(bold=True, size=16, color="FFFFFF")
    titulo.fill = PatternFill("solid", fgColor="2F3E46")
    titulo.alignment = Alignment(vertical="center")
    hoja.row_dimensions[1].height = 28

    filas = [
        ("Menú", plan.nombre),
        ("Tipo", _etiqueta_tipo(plan)),
        ("Versión", plan.version if plan.version is not None else "Sin dato"),
        ("Paciente", plan.paciente or "No aplica"),
        ("Fecha de inicio", _fecha(plan.fecha_inicio) or plan.fecha_inicio_referencia or "Sin dato"),
        ("Fecha de fin", _fecha(plan.fecha_fin) or "Sin fecha de fin"),
        ("Asignado", _fecha_hora(plan.asignado_en) or "No aplica"),
        ("Ajustes vigentes", "Sí" if plan.ajustado else "No"),
    ]
    fila = 3
    for etiqueta, dato in filas:
        hoja.cell(row=fila, column=1, value=etiqueta).font = Font(bold=True)
        hoja.cell(row=fila, column=2, value=dato)
        hoja.merge_cells(start_row=fila, start_column=2, end_row=fila, end_column=4)
        fila += 1

    fila += 1
    hoja.cell(row=fila, column=1, value="Totales del menú").font = Font(bold=True, size=12)
    fila += 1
    for columna, texto in enumerate(
        ["Nutrimento", "Valor", "Unidad", "Estado"], start=1
    ):
        celda = hoja.cell(row=fila, column=columna, value=texto)
        _estilo_encabezado(celda)
    fila += 1
    for item in claves:
        valor = plan.totales.get(item.clave)
        hoja.cell(row=fila, column=1, value=item.etiqueta)
        hoja.cell(row=fila, column=2, value=_numero_xlsx(valor))
        hoja.cell(row=fila, column=3, value=item.unidad)
        hoja.cell(
            row=fila,
            column=4,
            value="Sin dato" if valor is None else "Completo",
        )
        fila += 1

    if plan.advertencias:
        fila += 1
        hoja.cell(row=fila, column=1, value="Advertencias").font = Font(bold=True, size=12)
        for advertencia in plan.advertencias:
            fila += 1
            hoja.cell(row=fila, column=1, value=advertencia)
            hoja.merge_cells(
                start_row=fila, start_column=1, end_row=fila, end_column=4
            )
    if plan.ajustes:
        fila += 2
        hoja.cell(row=fila, column=1, value="Ajustes manuales").font = Font(
            bold=True, size=12
        )
        fila += 1
        for columna, texto in enumerate(
            ["Nutrimento", "Valor nuevo", "Motivo", "Vigente"], start=1
        ):
            _estilo_encabezado(hoja.cell(row=fila, column=columna, value=texto))
        for ajuste in plan.ajustes:
            fila += 1
            hoja.cell(
                row=fila,
                column=1,
                value=_etiqueta(_texto(ajuste.get("nutrimento"), "")),
            )
            hoja.cell(
                row=fila,
                column=2,
                value=_numero_xlsx(_numero_opcional(ajuste.get("valor_nuevo"))),
            )
            hoja.cell(row=fila, column=3, value=_texto(ajuste.get("motivo"), ""))
            hoja.cell(
                row=fila, column=4, value="Sí" if ajuste.get("vigente") else "No"
            )

    hoja.column_dimensions["A"].width = 32
    hoja.column_dimensions["B"].width = 28
    hoja.column_dimensions["C"].width = 14
    hoja.column_dimensions["D"].width = 16
    hoja.freeze_panes = "A3"


def _hoja_plan(
    hoja: Worksheet, plan: PlanExportacion, claves: list[NutrimentoExportacion]
) -> None:
    encabezados = ["Día", "Comida", "Platillo", "Alimento", "Peso (g)"] + [
        etiqueta_con_unidad(item) for item in claves
    ]
    for columna, texto in enumerate(encabezados, start=1):
        _estilo_encabezado(hoja.cell(row=1, column=columna, value=texto))
    hoja.row_dimensions[1].height = 34
    hoja.freeze_panes = "A2"
    hoja.auto_filter.ref = f"A1:{get_column_letter(len(encabezados))}1"

    fila = 2
    for dia in plan.dias:
        for comida in dia.comidas:
            for platillo in comida.platillos:
                if not platillo.ingredientes:
                    hoja.cell(row=fila, column=1, value=dia.numero)
                    hoja.cell(row=fila, column=2, value=comida.nombre)
                    hoja.cell(row=fila, column=3, value=platillo.nombre)
                    hoja.cell(row=fila, column=4, value="Sin ingredientes")
                    fila += 1
                for ingrediente in platillo.ingredientes:
                    hoja.cell(row=fila, column=1, value=dia.numero)
                    hoja.cell(row=fila, column=2, value=comida.nombre)
                    hoja.cell(row=fila, column=3, value=platillo.nombre)
                    hoja.cell(row=fila, column=4, value=ingrediente.nombre)
                    hoja.cell(row=fila, column=5, value=_numero_xlsx(ingrediente.peso_g))
                    for columna, item in enumerate(claves, start=6):
                        hoja.cell(
                            row=fila,
                            column=columna,
                            value=_numero_xlsx(ingrediente.aporte.get(item.clave)),
                        )
                    fila += 1
        _fila_total_xlsx(hoja, fila, dia.numero, dia.totales, claves)
        fila += 1

    _fila_total_xlsx(hoja, fila, "Menú", plan.totales, claves)

    hoja.column_dimensions["A"].width = 8
    hoja.column_dimensions["B"].width = 18
    hoja.column_dimensions["C"].width = 22
    hoja.column_dimensions["D"].width = 30
    hoja.column_dimensions["E"].width = 11
    for columna in range(6, len(encabezados) + 1):
        hoja.column_dimensions[get_column_letter(columna)].width = 15


def _fila_total_xlsx(
    hoja: Worksheet,
    fila: int,
    etiqueta: int | str,
    totales: dict[str, float | None],
    claves: list[NutrimentoExportacion],
) -> None:
    hoja.cell(row=fila, column=1, value=etiqueta)
    hoja.cell(
        row=fila,
        column=2,
        value="TOTAL DEL DÍA" if isinstance(etiqueta, int) else "TOTAL DEL MENÚ",
    )
    for columna, item in enumerate(claves, start=6):
        hoja.cell(
            row=fila,
            column=columna,
            value=_numero_xlsx(totales.get(item.clave)),
        )
    for columna in range(1, len(claves) + 6):
        celda = hoja.cell(row=fila, column=columna)
        celda.font = Font(bold=True)
        celda.fill = PatternFill("solid", fgColor="E8E3D8")


def _hoja_calculos(
    hoja: Worksheet, plan: PlanExportacion, claves: list[NutrimentoExportacion]
) -> None:
    for columna, texto in enumerate(
        ["Ámbito", "Nutrimento", "Valor", "Unidad", "Estado"], start=1
    ):
        _estilo_encabezado(hoja.cell(row=1, column=columna, value=texto))
    hoja.freeze_panes = "A2"

    fila = 2
    for dia in plan.dias:
        for item in claves:
            valor = dia.totales.get(item.clave)
            hoja.cell(row=fila, column=1, value=f"Día {dia.numero}")
            hoja.cell(row=fila, column=2, value=item.etiqueta)
            hoja.cell(row=fila, column=3, value=_numero_xlsx(valor))
            hoja.cell(row=fila, column=4, value=item.unidad)
            hoja.cell(
                row=fila,
                column=5,
                value="Sin dato" if valor is None else "Completo",
            )
            fila += 1
    for item in claves:
        valor = plan.totales.get(item.clave)
        hoja.cell(row=fila, column=1, value="Menú")
        hoja.cell(row=fila, column=2, value=item.etiqueta)
        hoja.cell(row=fila, column=3, value=_numero_xlsx(valor))
        hoja.cell(row=fila, column=4, value=item.unidad)
        hoja.cell(
            row=fila, column=5, value="Sin dato" if valor is None else "Completo"
        )
        fila += 1

    hoja.column_dimensions["A"].width = 16
    hoja.column_dimensions["B"].width = 30
    hoja.column_dimensions["C"].width = 16
    hoja.column_dimensions["D"].width = 12
    hoja.column_dimensions["E"].width = 14


def _estilo_encabezado(celda: Any) -> None:
    celda.font = Font(bold=True, color="FFFFFF")
    celda.fill = PatternFill("solid", fgColor="2F3E46")
    celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    celda.border = Border(bottom=Side(style="thin", color="FFFFFF"))


def _exportar_pdf(plan: PlanExportacion) -> bytes:
    salida = io.BytesIO()
    documento = SimpleDocTemplate(
        salida,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"Plan de alimentación · {plan.nombre}",
        author="NutriSmart",
        subject="Plan de alimentación y cálculos nutrimentales",
    )
    estilos = _estilos_pdf()
    contenido: list[Any] = [
        Paragraph(_escapar(plan.nombre), estilos["titulo"]),
        Paragraph(_subtitulo_plan(plan), estilos["subtitulo"]),
        Spacer(1, 6 * mm),
        _tabla_metadatos(plan, estilos),
        Spacer(1, 6 * mm),
    ]

    if plan.advertencias or plan.incompletos:
        contenido.append(_bloque_avisos(plan, estilos))
        contenido.append(Spacer(1, 5 * mm))

    contenido.append(Paragraph("Resumen nutrimental", estilos["h2"]))
    contenido.append(Spacer(1, 2 * mm))
    contenido.append(_tabla_totales(plan, estilos))

    if plan.ajustes:
        contenido.extend(_bloque_ajustes(plan, estilos))

    contenido.append(Spacer(1, 6 * mm))
    contenido.append(Paragraph("Plan de comidas", estilos["h2"]))

    if not plan.dias:
        contenido.append(
            Paragraph(
                "Este menú no tiene días capturados.",
                estilos["cuerpo"],
            )
        )
    for dia in plan.dias:
        contenido.extend(_bloque_dia(dia, estilos))

    documento.build(contenido, onFirstPage=_pie_pagina, onLaterPages=_pie_pagina)
    return salida.getvalue()


def _estilos_pdf() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "titulo": ParagraphStyle(
            "TituloPlan",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=colors.HexColor("#2F3E46"),
            spaceAfter=2,
        ),
        "subtitulo": ParagraphStyle(
            "SubtituloPlan",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#5B6770"),
        ),
        "h2": ParagraphStyle(
            "H2Plan",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=16,
            textColor=colors.HexColor("#2F3E46"),
            spaceBefore=2,
            spaceAfter=2,
        ),
        "h3": ParagraphStyle(
            "H3Plan",
            parent=base["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=10.5,
            leading=13,
            textColor=colors.HexColor("#2F3E46"),
            spaceBefore=4,
            spaceAfter=2,
        ),
        "cuerpo": ParagraphStyle(
            "CuerpoPlan",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
        ),
        "pequeno": ParagraphStyle(
            "PequenoPlan",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=9,
        ),
        "pequeno_negrita": ParagraphStyle(
            "PequenoNegritaPlan",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=9,
        ),
        "celda": ParagraphStyle(
            "CeldaPlan",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=9,
        ),
        "celda_encabezado": ParagraphStyle(
            "CeldaEncabezadoPlan",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=9,
            textColor=colors.white,
            alignment=1,
        ),
    }


def _subtitulo_plan(plan: PlanExportacion) -> str:
    partes = [_etiqueta_tipo(plan)]
    if plan.paciente:
        partes.append(f"Paciente: {plan.paciente}")
    if plan.fecha_inicio:
        inicio = _fecha(plan.fecha_inicio)
        fin = _fecha(plan.fecha_fin)
        texto = f"Inicio: {inicio}"
        if fin:
            texto += f" · Fin: {fin}"
        partes.append(texto)
    elif plan.fecha_inicio_referencia:
        partes.append(f"Fecha de referencia: {plan.fecha_inicio_referencia}")
    if plan.version is not None:
        partes.append(f"Versión {plan.version}")
    return _escapar(" · ".join(partes))


def _tabla_metadatos(
    plan: PlanExportacion, estilos: dict[str, ParagraphStyle]
) -> Table:
    datos = [
        [
            Paragraph("<b>Menú</b>", estilos["celda"]),
            Paragraph(_escapar(plan.nombre), estilos["celda"]),
            Paragraph("<b>Tipo</b>", estilos["celda"]),
            Paragraph(_escapar(_etiqueta_tipo(plan)), estilos["celda"]),
        ],
        [
            Paragraph("<b>Paciente</b>", estilos["celda"]),
            Paragraph(_escapar(plan.paciente or "No aplica"), estilos["celda"]),
            Paragraph("<b>Asignado</b>", estilos["celda"]),
            Paragraph(_escapar(_fecha_hora(plan.asignado_en) or "No aplica"), estilos["celda"]),
        ],
        [
            Paragraph("<b>Inicio</b>", estilos["celda"]),
            Paragraph(
                _escapar(_fecha(plan.fecha_inicio) or plan.fecha_inicio_referencia or "Sin dato"),
                estilos["celda"],
            ),
            Paragraph("<b>Fin</b>", estilos["celda"]),
            Paragraph(
                _escapar(_fecha(plan.fecha_fin) or "Sin fecha de fin"),
                estilos["celda"],
            ),
        ],
    ]
    tabla = Table(datos, colWidths=[24 * mm, 62 * mm, 24 * mm, 64 * mm])
    tabla.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9D4C7")),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F3F0E9")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F3F0E9")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return tabla


def _bloque_avisos(
    plan: PlanExportacion, estilos: dict[str, ParagraphStyle]
) -> Table:
    lineas: list[str] = []
    lineas.extend(f"• {_escapar(texto)}" for texto in plan.advertencias)
    if plan.incompletos:
        nombres = ", ".join(_etiqueta(clave) for clave in plan.incompletos)
        lineas.append(
            "• Datos incompletos: hay alimentos sin dato en " + _escapar(nombres) + "."
        )
    contenido = Paragraph("<br/>".join(lineas), estilos["pequeno"])
    tabla = Table([[contenido]], colWidths=[174 * mm])
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF4D6")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#D9B44A")),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return tabla


def _tabla_totales(
    plan: PlanExportacion, estilos: dict[str, ParagraphStyle]
) -> LongTable:
    claves = _claves(plan)
    filas: list[list[Any]] = []
    for indice in range(0, len(claves), 2):
        izquierda = claves[indice]
        derecha = claves[indice + 1] if indice + 1 < len(claves) else None
        fila: list[Any] = [
            Paragraph(_escapar(izquierda.etiqueta), estilos["celda"]),
            Paragraph(
                _escapar(_valor_con_unidad(plan.totales.get(izquierda.clave), izquierda)),
                estilos["celda"],
            ),
        ]
        if derecha is not None:
            fila.extend(
                [
                    Paragraph(_escapar(derecha.etiqueta), estilos["celda"]),
                    Paragraph(
                        _escapar(_valor_con_unidad(plan.totales.get(derecha.clave), derecha)),
                        estilos["celda"],
                    ),
                ]
            )
        else:
            fila.extend([Paragraph("", estilos["celda"])] * 2)
        filas.append(fila)
    tabla = LongTable(filas, colWidths=[48 * mm, 38 * mm, 48 * mm, 40 * mm], repeatRows=0)
    tabla.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D9D4C7")),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F3F0E9")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F3F0E9")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    return tabla


def _bloque_ajustes(
    plan: PlanExportacion, estilos: dict[str, ParagraphStyle]
) -> list[Any]:
    filas: list[list[Any]] = [
        [
            Paragraph("Nutrimento", estilos["celda_encabezado"]),
            Paragraph("Valor", estilos["celda_encabezado"]),
            Paragraph("Motivo", estilos["celda_encabezado"]),
            Paragraph("Vigente", estilos["celda_encabezado"]),
        ]
    ]
    for ajuste in plan.ajustes:
        filas.append(
            [
                Paragraph(
                    _escapar(_etiqueta(_texto(ajuste.get("nutrimento"), ""))),
                    estilos["celda"],
                ),
                Paragraph(
                    _escapar(
                        formatear_numero(_numero_opcional(ajuste.get("valor_nuevo")))
                    ),
                    estilos["celda"],
                ),
                Paragraph(_escapar(_texto(ajuste.get("motivo"), "")), estilos["celda"]),
                Paragraph("Sí" if ajuste.get("vigente") else "No", estilos["celda"]),
            ]
        )
    tabla = LongTable(filas, colWidths=[42 * mm, 26 * mm, 82 * mm, 24 * mm], repeatRows=1)
    tabla.setStyle(_estilo_tabla_datos())
    return [Spacer(1, 5 * mm), Paragraph("Ajustes manuales", estilos["h2"]), tabla]


def _bloque_dia(
    dia: DiaExportacion, estilos: dict[str, ParagraphStyle]
) -> list[Any]:
    elementos: list[Any] = [
        Spacer(1, 4 * mm),
        Paragraph(f"Día {dia.numero}", estilos["h3"]),
    ]
    resumen = _resumen_dia(dia, estilos)
    if resumen is not None:
        elementos.append(resumen)
    if not dia.comidas:
        elementos.append(Paragraph("Sin comidas.", estilos["pequeno"]))
        return elementos
    for comida in dia.comidas:
        bloque: list[Any] = [Paragraph(_escapar(comida.nombre), estilos["cuerpo"])]
        if not comida.platillos:
            bloque.append(Paragraph("Sin platillos.", estilos["pequeno"]))
        for platillo in comida.platillos:
            bloque.append(
                Paragraph(f"<b>{_escapar(platillo.nombre)}</b>", estilos["pequeno"])
            )
            if platillo.ingredientes:
                bloque.append(_tabla_ingredientes(platillo, estilos))
            else:
                bloque.append(Paragraph("Sin ingredientes.", estilos["pequeno"]))
        elementos.append(KeepTogether(bloque))
    return elementos


def _resumen_dia(
    dia: DiaExportacion, estilos: dict[str, ParagraphStyle]
) -> Paragraph | None:
    partes: list[str] = []
    for clave in NUTRIMENTOS_DESTACADOS:
        item = NUTRIMENTOS_POR_CLAVE[clave]
        valor = dia.totales.get(clave)
        if valor is not None:
            partes.append(f"{_escapar(item.etiqueta)}: {formatear_numero(valor)} {item.unidad}".strip())
    if not partes:
        return None
    return Paragraph(" · ".join(partes), estilos["pequeno"])


def _tabla_ingredientes(
    platillo: PlatilloExportacion, estilos: dict[str, ParagraphStyle]
) -> LongTable:
    encabezados = [
        "Alimento",
        "Peso (g)",
        *[NUTRIMENTOS_POR_CLAVE[clave].etiqueta for clave in NUTRIMENTOS_TABLA_PDF],
    ]
    filas: list[list[Any]] = [
        [Paragraph(_escapar(texto), estilos["celda_encabezado"]) for texto in encabezados]
    ]
    for ingrediente in platillo.ingredientes:
        fila: list[Any] = [
            Paragraph(_escapar(ingrediente.nombre), estilos["celda"]),
            Paragraph(formatear_numero(ingrediente.peso_g), estilos["celda"]),
        ]
        for clave in NUTRIMENTOS_TABLA_PDF:
            fila.append(
                Paragraph(
                    _escapar(formatear_numero(ingrediente.aporte.get(clave))),
                    estilos["celda"],
                )
            )
        filas.append(fila)
    tabla = LongTable(
        filas,
        colWidths=[52 * mm, 15 * mm, 18 * mm, 17 * mm, 18 * mm, 18 * mm, 15 * mm, 16 * mm, 15 * mm],
        repeatRows=1,
    )
    tabla.setStyle(_estilo_tabla_datos())
    return tabla


def _estilo_tabla_datos() -> TableStyle:
    return TableStyle(
        [
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D9D4C7")),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2F3E46")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]
    )


def _pie_pagina(canvas: Canvas, documento: SimpleDocTemplate) -> None:
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#D9D4C7"))
    canvas.setLineWidth(0.4)
    ancho, _ = A4
    canvas.line(18 * mm, 13 * mm, ancho - 18 * mm, 13 * mm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#5B6770"))
    canvas.drawString(18 * mm, 9 * mm, "NutriSmart · Plan de alimentación")
    canvas.drawRightString(ancho - 18 * mm, 9 * mm, f"Página {documento.page}")
    canvas.restoreState()


def _nombre_archivo(plan: PlanExportacion, extension: str) -> str:
    prefijo = {
        "semanal": "plan-semanal",
        "diario": "plan-diario",
        "ciclico": "plan-ciclico",
    }.get(plan.tipo, "plan-alimentacion")
    partes = [prefijo, _slug(plan.nombre)]
    if plan.fecha_inicio:
        partes.append(plan.fecha_inicio.isoformat())
    elif plan.fecha_inicio_referencia:
        partes.append(plan.fecha_inicio_referencia)
    return "-".join(parte for parte in partes if parte) + f".{extension}"


def _slug(valor: str) -> str:
    normalizado = unicodedata.normalize("NFKD", valor)
    ascii = normalizado.encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", ascii).strip("-")[:60]


def _etiqueta_tipo(plan: PlanExportacion) -> str:
    if plan.tipo == "ciclico":
        return f"Cíclico de {plan.ciclo_dias} días" if plan.ciclo_dias else "Cíclico"
    if plan.tipo == "semanal":
        return "Plan semanal"
    if plan.tipo == "diario":
        return "Plan diario"
    return plan.tipo.capitalize() if plan.tipo else "Sin tipo"


def _etiqueta(clave: str) -> str:
    item = NUTRIMENTOS_POR_CLAVE.get(clave)
    return item.etiqueta if item is not None else clave.replace("_", " ").capitalize()


def _valor_con_unidad(
    valor: float | None, item: NutrimentoExportacion
) -> str:
    if valor is None:
        return "Sin dato"
    texto = formatear_numero(valor)
    return f"{texto} {item.unidad}".strip()


def _fecha(valor: date | None) -> str | None:
    return valor.strftime("%d/%m/%Y") if valor is not None else None


def _fecha_hora(valor: datetime | None) -> str | None:
    return valor.strftime("%d/%m/%Y %H:%M") if valor is not None else None


def _texto(valor: Any, predeterminado: str) -> str:
    if isinstance(valor, str) and valor.strip():
        return valor
    return predeterminado


def _texto_opcional(valor: Any) -> str | None:
    return valor if isinstance(valor, str) and valor.strip() else None


def _entero(valor: Any) -> int | None:
    if isinstance(valor, bool) or not isinstance(valor, int):
        return None
    return valor


def _numero(valor: Any) -> float:
    numero = _numero_opcional(valor)
    return numero if numero is not None else 0.0


def _numero_opcional(valor: Any) -> float | None:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return None
    return float(valor)


def _numero_xlsx(valor: float | None) -> float | None:
    return None if valor is None else float(valor)


def _mapa_numerico(valor: Any) -> dict[str, float | None]:
    if not isinstance(valor, dict):
        return {}
    return {str(clave): _numero_opcional(item) for clave, item in valor.items()}


def _lista_texto(valor: Any) -> list[str]:
    if not isinstance(valor, list):
        return []
    return [item for item in valor if isinstance(item, str)]


def _lista_dict(valor: Any) -> list[dict[str, Any]]:
    if not isinstance(valor, list):
        return []
    return [item for item in valor if isinstance(item, dict)]


def _totales_efectivos(
    totales: dict[str, Any], ajustes: list[dict[str, Any]]
) -> dict[str, float | None]:
    efectivos = {str(clave): _numero_opcional(valor) for clave, valor in totales.items()}
    for ajuste in ajustes:
        if not ajuste.get("vigente"):
            continue
        clave = ajuste.get("nutrimento")
        if isinstance(clave, str):
            efectivos[clave] = _numero_opcional(ajuste.get("valor_nuevo"))
    return efectivos


def _escapar(texto: str) -> str:
    return escape(texto)
