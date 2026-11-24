"""Pruebas unitarias del extractor OCR del SMAE (sin ejecutar Tesseract)."""
from nutrismart_back.scripts.extraer_smae import (
    COLUMNAS,
    PalabraOCR,
    _asignar_palabra,
    _es_fila_alimento,
    _limites_columnas,
    _normalizar_valor,
    _paginas_solicitadas,
    _tokens_numericos,
)


def _fila(**cambios: object) -> dict[str, object]:
    fila: dict[str, object] = {
        "alimento": "Acelga cocida",
        "confianza_ocr": 80.0,
        "texto_ocr": "Acelga cocida 1/2 taza 19",
    }
    for columna in COLUMNAS[2:-2]:
        fila[columna] = ""
    fila["energia_kcal"] = "19"
    fila.update(cambios)
    return fila


def test_normalizar_valor_conserva_cero_y_convierte_faltantes() -> None:
    assert _normalizar_valor("1,5") == "1.5"
    assert _normalizar_valor("0") == "0"
    assert _normalizar_valor("ND") == "ND"
    assert _normalizar_valor("-") == ""
    assert _normalizar_valor("—") == ""
    assert _normalizar_valor("= Flanenpolvo 1") == "Flanenpolvo 1"


def test_tokens_numericos_separa_celdas_pegadas_por_lineas() -> None:
    assert _tokens_numericos("19/01 | 39") == ["19", "01", "39"]


def test_asignar_fraccion_de_cantidad_no_la_parte_entre_columnas() -> None:
    limites = _limites_columnas([0])
    columnas: list[list[str]] = [[] for _ in range(26)]
    palabra = PalabraOCR("1/2", x1=10, y1=10, x2=80, y2=30, confianza=90)

    _asignar_palabra(palabra, limites, columnas)

    assert columnas[1] == ["1/2"]
    assert all(not columna for columna in columnas[2:])


def test_paginas_solicitadas_acepta_rangos_y_listas() -> None:
    assert _paginas_solicitadas("16-18,20", 30) == [16, 17, 18, 20]
    assert _paginas_solicitadas(None, 3) == [1, 2, 3]
    assert _paginas_solicitadas("0,31", 30) == []


def test_fila_alimento_requiere_nombre_dato_y_confianza() -> None:
    assert _es_fila_alimento(_fila())
    assert not _es_fila_alimento(_fila(alimento="0"))
    assert not _es_fila_alimento(_fila(confianza_ocr=10))
    assert not _es_fila_alimento(_fila(energia_kcal=""))
    assert not _es_fila_alimento(
        _fila(alimento="SON", texto_ocr="SON 2 8 Energía (kcal)")
    )
