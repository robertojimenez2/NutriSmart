"""Pruebas del importador en cuarentena del SMAE contra MongoDB real."""
from pathlib import Path

import pandas as pd
import pytest

from nutrismart_back.scripts.importar_smae import analizar_archivo, importar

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


def _fila(**cambios: object) -> dict[str, object]:
    fila: dict[str, object] = {
        "pagina_pdf": 16,
        "alimento": "Acelga cocida",
        "cantidad_sugerida": "1/2",
        "unidad": "taza",
        "peso_bruto_g": "72",
        "peso_neto_g": "72",
        "energia_kcal": "19",
        "proteina_g": "1.9",
        "lipidos_g": "0.1",
        "hidratos_carbono_g": "3.9",
        "ag_saturados_g": "0",
        "ag_monoinsaturados_g": "0",
        "ag_poliinsaturados_g": "0",
        "colesterol_mg": "0",
        "azucar_g": "0.4",
        "fibra_g": "2.1",
        "vitamina_a_mg_re": "275.8",
        "vitamina_c_mg": "17.9",
        "folato_mg": "10.1",
        "calcio_mg": "82.1",
        "hierro_mg": "1.4",
        "potasio_mg": "654.5",
        "sodio_mg": "173.5",
        "fosforo_mg": "29.5",
        "etanol_g": "0",
        "indice_glicemico": "3",
        "carga_glicemica": "ND",
        "confianza_ocr": 80.0,
        "texto_ocr": "Acelga cocida 1/2 taza 72 72 19",
    }
    fila.update(cambios)
    return fila


def _crear_archivo(path: Path, filas: list[dict[str, object]]) -> Path:
    pd.DataFrame(filas, columns=COLUMNAS).to_excel(
        path, sheet_name="SMAE", index=False
    )
    return path


def test_conversion_por_100g_y_cuarentena(tmp_path: Path):
    archivo = _crear_archivo(
        tmp_path / "smae.xlsx",
        [
            _fila(),
            _fila(
                alimento="Alimento con confianza baja",
                confianza_ocr=50.0,
                peso_neto_g="50",
                energia_kcal="100",
            ),
            _fila(
                alimento="Alimento sin peso neto",
                peso_neto_g=None,
                peso_bruto_g="50",
                energia_kcal="100",
            ),
            _fila(
                alimento="Alimento sin peso",
                peso_neto_g=None,
                peso_bruto_g=None,
                energia_kcal="100",
            ),
            _fila(
                alimento="Alimento con potasio imposible",
                potasio_mg="1373288",
                confianza_ocr=90.0,
            ),
        ],
    )

    informe = analizar_archivo(archivo)

    assert len(informe.documentos) == 5
    assert all(documento.estado == "inactivo" for documento in informe.documentos)
    assert all(
        documento.extra["requiere_revision"] is True
        for documento in informe.documentos
    )

    acelga = informe.documentos[0]
    assert acelga.fuente.tipo == "smae"
    assert acelga.fuente.id_externo == "smae-2024-p016-f0002"
    assert acelga.fuente.version == "5a edición 2.0 (2024)"
    assert acelga.nombre == "Acelga cocida"
    assert acelga.grupo_smae is None
    assert acelga.porcion.cantidad_sugerida == 0.5
    assert acelga.porcion.unidad == "taza"
    assert acelga.porcion.peso_bruto_g == 72
    assert acelga.porcion.peso_neto_g == 72
    assert acelga.macronutrientes.energia_kcal == pytest.approx(19 * 100 / 72)
    assert acelga.macronutrientes.proteina_g == pytest.approx(1.9 * 100 / 72)
    assert acelga.vitaminas.vitamina_a_mcg_rae == pytest.approx(275.8 * 100 / 72)
    assert acelga.vitaminas.folato_b9_mcg == pytest.approx(10.1 * 100 / 72)
    assert acelga.minerales.potasio_mg == pytest.approx(654.5 * 100 / 72)
    assert acelga.indices.carga_glicemica is None
    assert acelga.extra["indice_glicemico"] == 3
    assert acelga.extra["acido_folico_mcg"] == 10.1
    assert acelga.extra["vitamina_a_mg_re"] == 275.8
    assert acelga.extra["peso_conversion_g"] == 72
    assert acelga.extra["peso_neto_asumido_de_bruto"] is False
    assert acelga.extra["valores_porcion"]["folato_mg"] == 10.1
    assert "cuarentena" in acelga.extra["motivo_inactivo"]

    baja_confianza = informe.documentos[1]
    assert "confianza OCR" in baja_confianza.extra["motivo_inactivo"]

    sin_neto = informe.documentos[2]
    assert sin_neto.porcion.peso_neto_g is None
    assert sin_neto.porcion.peso_bruto_g == 50
    assert sin_neto.macronutrientes.energia_kcal == pytest.approx(200)
    assert sin_neto.extra["peso_neto_asumido_de_bruto"] is True

    sin_peso = informe.documentos[3]
    assert sin_peso.macronutrientes.energia_kcal is None
    assert "sin peso" in sin_peso.extra["motivo_inactivo"]

    imposible = informe.documentos[4]
    assert imposible.minerales.potasio_mg is None
    assert "fuera del rango" in imposible.extra["motivo_inactivo"]
    assert imposible.extra["valores_fuera_de_rango"]


async def test_dry_run_importacion_e_idempotencia(mongo_db, tmp_path: Path):
    archivo = _crear_archivo(tmp_path / "smae.xlsx", [_fila()])
    informe = analizar_archivo(archivo)

    assert await importar(informe, dry_run=True, database=mongo_db) == 0
    assert await mongo_db["alimentos"].count_documents({}) == 0

    assert await importar(informe, dry_run=False, database=mongo_db) == 1
    assert await importar(informe, dry_run=False, database=mongo_db) == 0
    assert await mongo_db["alimentos"].count_documents({}) == 1

    documento = await mongo_db["alimentos"].find_one({"fuente.tipo": "smae"})
    assert documento is not None
    assert documento["estado"] == "inactivo"
    assert documento["porcion"]["unidad"] == "taza"
    assert documento["extra"]["acido_folico_mcg"] == 10.1


def test_archivo_sin_encabezado_reconocible(tmp_path: Path):
    archivo = tmp_path / "invalido.xlsx"
    pd.DataFrame([["a", "b"], [1, 2]]).to_excel(archivo, header=False, index=False)
    with pytest.raises(ValueError, match="no contiene una hoja reconocible"):
        analizar_archivo(archivo)


async def test_activar_muestra_solo_alimentos_curados(mongo_db):
    from datetime import datetime, timezone

    from nutrismart_back.scripts.activar_muestra_smae import activar_muestra

    ahora = datetime.now(timezone.utc)
    base = {
        "fuente": {"tipo": "smae"},
        "estado": "inactivo",
        "extra": {"requiere_revision": True, "motivo_inactivo": "cuarentena"},
        "auditoria": {"version": 1, "actualizado_en": ahora},
    }
    await mongo_db["alimentos"].insert_many(
        [
            {**base, "fuente": {"tipo": "smae", "id_externo": "ok"}},
            {
                **base,
                "fuente": {"tipo": "smae", "id_externo": "fuera"},
                "extra": {
                    "requiere_revision": True,
                    "valores_fuera_de_rango": [{"campo": "sodio_mg"}],
                },
            },
        ]
    )

    activados, faltantes, omitidos = await activar_muestra(
        ids=("ok", "fuera", "falta"), database=mongo_db
    )

    assert activados == 1
    assert faltantes == ["falta"]
    assert omitidos == ["fuera"]
    activo = await mongo_db["alimentos"].find_one({"fuente.id_externo": "ok"})
    assert activo["estado"] == "activo"
    assert activo["extra"]["muestra_prueba"] is True
    assert activo["extra"]["requiere_revision"] is True
    assert "motivo_inactivo" not in activo["extra"]
    assert activo["auditoria"]["version"] == 2
