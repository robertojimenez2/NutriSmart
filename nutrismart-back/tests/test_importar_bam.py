"""Pruebas del ETL local de BAM contra MongoDB real."""
from pathlib import Path

import pandas as pd
import pytest

from nutrismart_back.scripts.importar_bam import analizar_archivo, importar


def _encabezado() -> list[str]:
    return [
        "codigomex2",
        "nombre_del_alimento",
        "energ_kcal",
        "carbohydrt",
        "lipid_tot",
        "protein",
        "fiber_td",
        "calcium",
        "iron",
        "ironhem",
        "ironnohem",
        "zinc",
        "vit_c",
        "thiamin",
        "riboflavin",
        "niacin",
        "panto_acid",
        "vit_b6",
        "folic_acid",
        "food_folate",
        "folate_dfe",
        "vit_b12",
        "vit_a_rae",
        "vit_e",
        "vit_d_iu",
        "vit_k",
        "fa_sat",
        "fa_mono",
        "fa_poly",
        "chole",
    ]


def _crear_archivo(path: Path) -> Path:
    filas: list[list[object]] = [[None] * 30 for _ in range(12)]
    filas.append(_encabezado())
    filas.append([
        1000, "ACEITE, DE AJONJOLI", 884, 0, 100, 0, 0, 0, 1.5, 1, 0.5, 0.02,
        0, 0, 0, 0, 0, 0, None, 0, 0, 0, 0, 1.4, 40, 13.6, 14.2, 39.7, 41.7, 0,
    ])
    filas.append([
        1001, "ALIMENTO CON DATOS FALTANTES", 100, 10, 2, 3, None, 5, None, None,
        None, None, -2, None, None, None, None, None, None, None, ".", None,
        None, None, None, None, None, None, None, None,
    ])
    filas.append([
        1001, "DUPLICADO, SE OMITE", 1, 1, 1, 1, 1, 1, 1, None, None, 1, 1, 1,
        1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
    ])
    filas.append([None, "SIN CODIGO, SE OMITE", *([1] * 28)])
    pd.DataFrame(filas).to_excel(path, sheet_name="BAM 18.1.1", header=False, index=False)
    return path


async def test_mapeo_valores_faltantes_y_porcion_por_defecto(tmp_path: Path):
    informe = analizar_archivo(_crear_archivo(tmp_path / "bam.xlsx"))

    assert len(informe.documentos) == 2
    assert any("duplicado 1001" in alerta for alerta in informe.advertencias)
    assert any("SIN CODIGO" in alerta for alerta in informe.advertencias)
    assert any("vit_c" in alerta for alerta in informe.advertencias)

    aceite = informe.documentos[0]
    assert aceite.fuente.tipo == "bam"
    assert aceite.fuente.id_externo == "1000"
    assert aceite.fuente.version == "18.1.1"
    assert aceite.nombre_en == aceite.nombre
    assert aceite.grupo_smae is None
    assert aceite.categoria_usda is None
    assert aceite.estado == "activo"
    assert aceite.porcion.cantidad_sugerida == 100
    assert aceite.porcion.unidad == "g"
    assert aceite.porcion.peso_bruto_g == aceite.porcion.peso_neto_g == 100
    assert aceite.macronutrientes.energia_kcal == 884
    assert aceite.macronutrientes.proteina_g == 0
    assert aceite.minerales.hierro_mg == 1.5
    assert aceite.minerales.potasio_mg is None
    assert aceite.minerales.sodio_mg is None
    assert aceite.minerales.fosforo_mg is None
    assert aceite.vitaminas.vitamina_d_mcg == 1
    assert aceite.vitaminas.folato_b9_mcg == 0
    assert aceite.extra == {
        "hierro_hem_mg": 1.0,
        "hierro_no_hem_mg": 0.5,
        "folato_alimento_mcg": 0.0,
        "folato_dfe_mcg": 0.0,
        "vitamina_d_ui": 40.0,
    }

    incompleto = informe.documentos[1]
    assert incompleto.vitaminas.vitamina_c_mg is None
    assert incompleto.vitaminas.folato_b9_mcg is None
    assert incompleto.vitaminas.vitamina_d_mcg is None
    assert incompleto.otros.fibra_g is None


async def test_dry_run_importacion_e_idempotencia(mongo_db, tmp_path: Path):
    informe = analizar_archivo(_crear_archivo(tmp_path / "bam.xlsx"))

    assert await importar(informe, dry_run=True, database=mongo_db) == 0
    assert await mongo_db["alimentos"].count_documents({}) == 0

    assert await importar(informe, dry_run=False, database=mongo_db) == 2
    assert await importar(informe, dry_run=False, database=mongo_db) == 0
    assert await mongo_db["alimentos"].count_documents({}) == 2

    documento = await mongo_db["alimentos"].find_one({"fuente.id_externo": "1000"})
    assert documento["fuente"]["tipo"] == "bam"
    assert documento["minerales"]["sodio_mg"] is None
    assert documento["porcion"]["unidad"] == "g"


def test_archivo_sin_encabezado_reconocible(tmp_path: Path):
    archivo = tmp_path / "invalido.xlsx"
    pd.DataFrame([["a", "b"], [1, 2]]).to_excel(archivo, header=False, index=False)
    with pytest.raises(ValueError, match="no contiene una hoja reconocible"):
        analizar_archivo(archivo)
