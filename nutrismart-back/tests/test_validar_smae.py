"""Pruebas del validador automático de filas SMAE en cuarentena."""
from datetime import datetime, timezone

import pytest

from nutrismart_back.scripts.validar_smae import (
    evaluar_documento,
    validar_y_activar,
)


def _documento(
    *,
    id_externo: str = "smae-2024-p016-f0002",
    energia: float = 19.0,
    proteina: float = 19.0,
    lipidos: float = 1.0,
    hidratos: float = 39.0,
    potasio: float | None = 654.5,
    confianza: float = 80.0,
    peso_bruto: float | None = 72.0,
    peso_neto: float | None = 72.0,
) -> dict[str, object]:
    return {
        "fuente": {"tipo": "smae", "id_externo": id_externo},
        "nombre": "Acelga cocida",
        "estado": "inactivo",
        "porcion": {
            "cantidad_sugerida": 0.5,
            "unidad": "taza",
            "peso_bruto_g": peso_bruto,
            "peso_neto_g": peso_neto,
        },
        "extra": {
            "confianza_ocr": confianza,
            "requiere_revision": True,
            "motivo_inactivo": "importación en cuarentena",
            "valores_porcion": {
                "energia_kcal": energia,
                "proteina_g": proteina,
                "lipidos_g": lipidos,
                "hidratos_carbono_g": hidratos,
                "ag_saturados_g": 0.0,
                "ag_monoinsaturados_g": 0.0,
                "ag_poliinsaturados_g": 0.0,
                "colesterol_mg": 0.0,
                "vitamina_a_mg_re": 275.8,
                "vitamina_c_mg": 17.9,
                "folato_mg": 10.1,
                "calcio_mg": 82.1,
                "hierro_mg": 1.4,
                "potasio_mg": potasio,
                "sodio_mg": 173.5,
                "fosforo_mg": 29.5,
                "azucar_g": 0.4,
                "fibra_g": 2.1,
                "etanol_g": 0.0,
                "carga_glicemica": None,
            },
        },
        "auditoria": {"version": 1, "actualizado_en": datetime.now(timezone.utc)},
    }


def test_evaluar_documento_corrige_decimales_y_activa():
    resultado = evaluar_documento(_documento())

    assert resultado.valido is True
    assert resultado.error_atwater is not None
    assert resultado.nutrimentos["macronutrientes.energia_kcal"] == pytest.approx(
        19 * 100 / 72
    )
    assert resultado.nutrimentos["macronutrientes.proteina_g"] == pytest.approx(
        1.9 * 100 / 72
    )
    assert resultado.nutrimentos["macronutrientes.lipidos_g"] == pytest.approx(
        0.1 * 100 / 72
    )
    assert resultado.nutrimentos["macronutrientes.hidratos_carbono_g"] == pytest.approx(
        3.9 * 100 / 72
    )
    assert {correccion.campo for correccion in resultado.correcciones} == {
        "macronutrientes.proteina_g",
        "macronutrientes.lipidos_g",
        "macronutrientes.hidratos_carbono_g",
    }


def test_evaluar_documento_rechaza_confianza_baja():
    resultado = evaluar_documento(_documento(confianza=50.0))

    assert resultado.valido is False
    assert any("confianza OCR" in motivo for motivo in resultado.motivos)


def test_evaluar_documento_rechaza_macros_inconsistentes():
    resultado = evaluar_documento(
        _documento(energia=1.0, proteina=100.0, lipidos=100.0, hidratos=100.0)
    )

    assert resultado.valido is False
    assert any("sin combinación" in motivo for motivo in resultado.motivos)


def test_evaluar_documento_usa_peso_bruto_si_el_neto_es_absurdo():
    resultado = evaluar_documento(
        _documento(
            energia=35.0,
            proteina=108.0,
            lipidos=2.0,
            hidratos=86.0,
            peso_bruto=99.0,
            peso_neto=9.0,
        )
    )

    assert resultado.valido is True
    assert resultado.peso_g == 99.0
    assert resultado.peso_origen == "bruto_por_neto_bajo"
    assert resultado.nutrimentos["macronutrientes.energia_kcal"] == pytest.approx(
        35 * 100 / 99
    )


def test_evaluar_documento_anula_opcionales_imposibles():
    resultado = evaluar_documento(_documento(potasio=65_451_735.0))

    assert resultado.valido is True
    assert resultado.nutrimentos["minerales.potasio_mg"] is None
    assert "minerales.potasio_mg" in resultado.omitidos


async def test_validar_y_activar_dry_run_y_escritura(mongo_db):
    await mongo_db["alimentos"].insert_many(
        [
            _documento(id_externo="valido"),
            _documento(id_externo="confianza-baja", confianza=50.0),
        ]
    )

    dry_run = await validar_y_activar(database=mongo_db, dry_run=True)
    assert dry_run["activados"] == 1
    assert dry_run["no_validos"] == 1
    assert (
        await mongo_db["alimentos"].count_documents({"estado": "activo"}) == 0
    )

    resultado = await validar_y_activar(database=mongo_db)
    assert resultado["activados"] == 1
    assert resultado["no_validos"] == 1
    assert resultado["motivos"] == {"confianza OCR menor que el mínimo": 1}

    activo = await mongo_db["alimentos"].find_one({"fuente.id_externo": "valido"})
    assert activo is not None
    assert activo["estado"] == "activo"
    assert activo["extra"]["validacion_automatica"] is True
    assert activo["extra"]["requiere_revision"] is True
    assert "motivo_inactivo" not in activo["extra"]
    assert activo["extra"]["correcciones_decimales"]
    assert activo["extra"]["valores_100g_validados"]
    assert all(
        "." not in clave for clave in activo["extra"]["valores_100g_validados"]
    )
    assert activo["auditoria"]["version"] == 2

    inactivo = await mongo_db["alimentos"].find_one(
        {"fuente.id_externo": "confianza-baja"}
    )
    assert inactivo is not None
    assert inactivo["estado"] == "inactivo"

    segunda = await validar_y_activar(database=mongo_db)
    assert segunda["activados"] == 0
