"""Lectura pura de plantillas de importación de menús (RF29)."""
from datetime import date

from nutrismart_back.domain.importacion.plantilla import leer_plantilla
from nutrismart_back.services.plantillas_importacion import generar_plantilla

CABECERA = (
    "menu,tipo_menu,fecha_inicio,menu_descripcion,dia,comida,platillo,"
    "alimento_id,alimento,peso_g\n"
)


def _csv(filas: str) -> bytes:
    return (CABECERA + filas).encode("utf-8")


def test_lee_csv_valido_y_agrupa_por_menu():
    lectura = leer_plantilla(
        _csv(
            "Plan diario,diario,,Nota,1,Desayuno,Avena,,Avena,40\n"
            "Plan diario,diario,,Nota,1,Comida,Sopa,,Pollo,150\n"
        ),
        "csv",
    )

    assert lectura.errores == ()
    assert lectura.filas == 2
    assert len(lectura.menus) == 1
    menu = lectura.menus[0]
    assert menu.nombre == "Plan diario"
    assert menu.descripcion == "Nota"
    assert [fila.peso_g for fila in menu.filas] == [40, 150]


def test_lee_plantilla_xlsx_generada():
    archivo = generar_plantilla("xlsx")
    lectura = leer_plantilla(archivo.contenido, "xlsx")

    assert archivo.nombre.endswith(".xlsx")
    assert lectura.errores == ()
    assert lectura.menus[0].nombre == "Plan de ejemplo"


def test_rechaza_columna_desconocida_y_falta_de_obligatorias():
    desconocida = leer_plantilla(
        (
            "menu,tipo_menu,fecha_inicio,menu_descripcion,dia,comida,"
            "platillo,alimento_id,alimento,peso_g,notas\n"
            "Plan,diario,,,1,Desayuno,Avena,,Avena,40,extra\n"
        ).encode(),
        "csv",
    )
    assert any("Columna no reconocida" in e.mensaje for e in desconocida.errores)

    sin_peso = leer_plantilla(
        b"menu,dia,comida,platillo,alimento\nPlan,1,Desayuno,Avena,Avena\n",
        "csv",
    )
    assert any("Faltan columnas obligatorias" in e.mensaje for e in sin_peso.errores)


def test_reporta_errores_por_fila_sin_crear_menus():
    lectura = leer_plantilla(
        _csv(
            "Plan,diario,,,1,Desayuno,Avena,,Avena,0\n"
            "Plan,diario,,,2,Comida,Sopa,,Pollo,mucho\n"
        ),
        "csv",
    )

    assert lectura.menus == ()
    assert {error.fila for error in lectura.errores} == {2, 3}
    assert any(error.columna == "peso_g" for error in lectura.errores)


def test_valida_reglas_por_tipo_de_menu():
    diario = leer_plantilla(
        _csv("Plan,diario,,,1,Desayuno,Avena,,Avena,40\n"
             "Plan,diario,,,2,Comida,Sopa,,Pollo,150\n"),
        "csv",
    )
    assert any("menú diario" in e.mensaje for e in diario.errores)

    ciclico = leer_plantilla(
        _csv("Ciclo,ciclico,,Nota,1,Desayuno,Avena,,Avena,40\n"),
        "csv",
    )
    assert any("fecha_inicio" in (e.columna or "") for e in ciclico.errores)

    semanal = leer_plantilla(
        _csv(
            "Semana,semanal,,Nota,1,Desayuno,Avena,,Avena,40\n"
            "Semana,semanal,,Nota,2,Comida,Sopa,,Pollo,150\n"
        ),
        "csv",
    )
    assert semanal.errores == ()
    assert len(semanal.menus[0].filas) == 2


def test_ciclico_con_fecha_y_dias_consecutivos_es_valido():
    lectura = leer_plantilla(
        _csv(
            "Ciclo,ciclico,2026-11-16,Nota,1,Desayuno,Avena,,Avena,40\n"
            "Ciclo,ciclico,2026-11-16,Nota,2,Comida,Sopa,,Pollo,150\n"
        ),
        "csv",
    )

    assert lectura.errores == ()
    assert lectura.menus[0].fecha_inicio == date(2026, 11, 16)


def test_limita_menus_y_filas():
    lectura = leer_plantilla(
        _csv(
            "Plan A,diario,,,1,Desayuno,Avena,,Avena,40\n"
            "Plan B,diario,,,1,Comida,Sopa,,Pollo,150\n"
        ),
        "csv",
        max_menus=1,
    )
    assert any("máximo de 1 menús" in e.mensaje for e in lectura.errores)

    filas = "".join(
        f"Plan,diario,,,1,Desayuno,Avena,,Avena,{indice}\n"
        for indice in range(1, 4)
    )
    limitada = leer_plantilla(_csv(filas), "csv", max_filas=2)
    assert any("máximo de 2 filas" in e.mensaje for e in limitada.errores)


def test_rechaza_formato_no_soportado():
    lectura = leer_plantilla(b"contenido", "pdf")
    assert "CSV o XLSX" in lectura.errores[0].mensaje
