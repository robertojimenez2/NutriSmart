"""Pruebas del ETL de ingredientes USDA FNDDS contra MongoDB real."""
from pathlib import Path

import pandas as pd
import pytest

from nutrismart_back.scripts.importar_usda_fndds import analizar_archivo, importar

ENCABEZADO = [
    "Ingredient code",
    "Ingredient description",
    "Nutrient code",
    "Nutrient description",
    "Nutrient value",
]


def _filas_arroz() -> list[list[object]]:
    valores = {
        "208": 130, "203": 2.7, "204": 0.3, "205": 28, "305": 115, "306": 35,
        "307": 1, "435": 3, "320": 0, "328": 0, "301": 10, "303": 0.2,
        "309": 1.1, "291": 0.4, "255": 68, "269": 0.1, "221": 0, "601": 0,
        "606": 0.1, "645": 0.1, "646": 0.1, "401": 0, "404": 0.02,
        "405": 0.01, "406": 0.4, "415": 0.01, "418": 0, "323": 0.1, "430": 0.1,
        "317": 1.1, "304": 25, "312": 0.2, "319": 0, "421": 1, "262": 0,
        "263": 0, "417": 3, "431": 0, "432": 3,
    }
    return [
        [20044, "Rice, white, long-grain, regular, enriched, cooked", code, "", valor]
        for code, valor in valores.items()
    ]


def _crear_archivo(path: Path) -> Path:
    filas: list[list[object]] = [
        ["Ingredient Nutrient Values 2021-2023", None, None, None, None],
        ENCABEZADO,
        *_filas_arroz(),
        [11215, "Garlic, raw", "208", "Energy", 149],
        [11215, "Garlic, raw", "203", "Protein", 6.36],
        [11215, "Garlic, raw", "305", "Phosphorus", 153],
        [11215, "Garlic, raw", "306", "Potassium", 401],
        [11215, "Garlic, raw", "307", "Sodium", 17],
        [11215, "Garlic, raw", "435", "Folate, DFE", 3],
        [11215, "Garlic, raw", "323", "Vitamin E (alpha-tocopherol)", -2],
        [999999, "Ingrediente no curado", "208", "Energy", 100],
    ]
    pd.DataFrame(filas).to_excel(path, sheet_name="Ingredient Nutrient Values", header=False, index=False)
    return path


async def test_mapeo_fndds_porcion_y_conversion_folato(tmp_path: Path):
    informe = analizar_archivo(_crear_archivo(tmp_path / "fndds.xlsx"))

    assert len(informe.documentos) == 2
    por_codigo = {documento.fuente.id_externo: documento for documento in informe.documentos}

    arroz = por_codigo["20044"]
    assert arroz.fuente.tipo == "usda_fndds"
    assert arroz.fuente.id_externo == "20044"
    assert arroz.fuente.version == "2021-2023"
    assert arroz.nombre_en == arroz.nombre
    assert arroz.grupo_smae is None
    assert arroz.estado == "activo"
    assert arroz.porcion.cantidad_sugerida == 100
    assert arroz.porcion.unidad == "g"
    assert arroz.porcion.peso_bruto_g == arroz.porcion.peso_neto_g == 100
    assert arroz.macronutrientes.energia_kcal == 130
    assert arroz.minerales.potasio_mg == 35
    assert arroz.minerales.sodio_mg == 1
    assert arroz.minerales.fosforo_mg == 115
    assert arroz.vitaminas.folato_b9_mcg == 3
    assert arroz.vitaminas.vitamina_b5_mg is None
    assert arroz.extra["folato_total_mcg"] == 3
    assert arroz.extra["acido_folico_mcg"] == 0
    assert arroz.extra["magnesio_mg"] == 25

    ajo = por_codigo["11215"]
    assert ajo.vitaminas.vitamina_e_mg is None
    assert any("11215" in alerta and "323" in alerta for alerta in informe.advertencias)
    assert all(documento.fuente.id_externo != "999999" for documento in informe.documentos)


async def test_dry_run_importacion_e_idempotencia(mongo_db, tmp_path: Path):
    informe = analizar_archivo(_crear_archivo(tmp_path / "fndds.xlsx"))

    assert await importar(informe, dry_run=True, database=mongo_db) == 0
    assert await mongo_db["alimentos"].count_documents({}) == 0

    assert await importar(informe, dry_run=False, database=mongo_db) == 2
    assert await importar(informe, dry_run=False, database=mongo_db) == 0
    assert await mongo_db["alimentos"].count_documents({}) == 2

    documento = await mongo_db["alimentos"].find_one({"fuente.id_externo": "20044"})
    assert documento["fuente"]["tipo"] == "usda_fndds"
    assert documento["minerales"]["sodio_mg"] == 1
    assert documento["porcion"]["unidad"] == "g"


def test_archivo_sin_encabezado_reconocible(tmp_path: Path):
    archivo = tmp_path / "invalido.xlsx"
    pd.DataFrame([["a", "b"], [1, 2]]).to_excel(archivo, header=False, index=False)
    with pytest.raises(ValueError, match="no contiene una hoja reconocible"):
        analizar_archivo(archivo)
