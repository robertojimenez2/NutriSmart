"""Importa un subconjunto de ingredientes de USDA FNDDS 2021-2023 para México."""
import argparse
import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
from pymongo.asynchronous.database import AsyncDatabase

from nutrismart_back.db.mongo import db
from nutrismart_back.repositories.alimentos import AlimentoRepository
from nutrismart_back.schemas.alimentos import (
    AlimentoDocumento,
    Auditoria,
    BaseNutrimental,
    Fuente,
    Indices,
    Lipidos,
    Macronutrientes,
    Minerales,
    Otros,
    Porcion,
    Vitaminas,
)
from nutrismart_back.scripts.crear_coleccion_alimentos import configurar_coleccion

COLUMNAS_OBLIGATORIAS = {"ingredient_code", "nutrient_code", "nutrient_value"}

MAPEO_NUTRIMENTOS: dict[str, tuple[str, str]] = {
    "208": ("macronutrientes.energia_kcal", "Energy"),
    "203": ("macronutrientes.proteina_g", "Protein"),
    "204": ("macronutrientes.lipidos_g", "Total Fat"),
    "205": ("macronutrientes.hidratos_carbono_g", "Carbohydrate"),
    "606": ("lipidos.ag_saturados_g", "Fatty acids, total saturated"),
    "645": ("lipidos.ag_monoinsaturados_g", "Fatty acids, total monounsaturated"),
    "646": ("lipidos.ag_poliinsaturados_g", "Fatty acids, total polyunsaturated"),
    "601": ("lipidos.colesterol_mg", "Cholesterol"),
    "320": ("vitaminas.vitamina_a_mcg_rae", "Vitamin A, RAE"),
    "404": ("vitaminas.vitamina_b1_mg", "Thiamin"),
    "405": ("vitaminas.vitamina_b2_mg", "Riboflavin"),
    "406": ("vitaminas.vitamina_b3_mg", "Niacin"),
    "415": ("vitaminas.vitamina_b6_mg", "Vitamin B-6"),
    "435": ("vitaminas.folato_b9_mcg", "Folate, DFE"),
    "418": ("vitaminas.vitamina_b12_mcg", "Vitamin B-12"),
    "401": ("vitaminas.vitamina_c_mg", "Vitamin C"),
    "328": ("vitaminas.vitamina_d_mcg", "Vitamin D (D2 + D3)"),
    "323": ("vitaminas.vitamina_e_mg", "Vitamin E (alpha-tocopherol)"),
    "430": ("vitaminas.vitamina_k_mcg", "Vitamin K (phylloquinone)"),
    "301": ("minerales.calcio_mg", "Calcium"),
    "303": ("minerales.hierro_mg", "Iron"),
    "305": ("minerales.fosforo_mg", "Phosphorus"),
    "306": ("minerales.potasio_mg", "Potassium"),
    "307": ("minerales.sodio_mg", "Sodium"),
    "309": ("minerales.zinc_mg", "Zinc"),
    "317": ("minerales.selenio_mcg", "Selenium"),
    "255": ("otros.agua_g", "Water"),
    "269": ("otros.azucar_g", "Sugars, total"),
    "291": ("otros.fibra_g", "Fiber, total dietary"),
    "221": ("otros.alcohol_g", "Alcohol"),
}
NUTRIMENTOS_ADICIONALES: dict[str, str] = {
    "304": "magnesio_mg",
    "312": "cobre_mg",
    "319": "retinol_mcg",
    "421": "colina_mg",
    "262": "cafeina_mg",
    "263": "teobromina_mg",
    "417": "folato_total_mcg",
    "431": "acido_folico_mcg",
    "432": "folato_alimento_mcg",
}

CODIGOS_MEXICO: frozenset[str] = frozenset("""
20044 20045 20036 20037 20089 20006 20081 20022 20027 20030 20017 18363 18364
28295 18360 19056 18069 18075 18064 18029 18033 18041 18042 18060 18955 28397
20121 20120 20110 20134 8120 8122 20137 11352 11674 11367 11507 100286 11512
9277 11134 11518 16014 16015 16316 16043 16347 16033 16028 16050 16053 16072
16056 16057 16069 16070 16109 16103 16403 36418 11052 11061 11304 11313 16360
11529 100261 11531 11282 100252 100253 100255 11291 11215 11979 11977 11333
11821 11819 11963 11149 11603 9037 11124 11422 11467 11477 11644 11457 11252
100281 11109 11112 11090 11135 11205 11429 11080 11569 11260 11143 11209 11165
11297 9003 9040 9200 9150 9159 9112 9326 9181 9184 9266 9316 100280 100279
9236 9252 9279 9291 9298 9050 9070 9148 9139 9176 9226 9322 12104 1077 1079
1082 1085 1096 1095 1154 1106 1009 1209 1165 100300 1227 100301 100299 1029
1032 1015 1016 1017 1036 1116 1117 100295 1293 1287 1256 1053 1050 1056 1001
1145 4610 1123 1124 1125 1129 23572 23573 23562 23563 13442 23394 13367 23090
13327 10220 10978 10060 10061 10064 10193 10081 10862 10136 100173 7064 5062
5746 5098 5073 5028 5167 5168 5666 5220 17169 17002 17224 17225 15261 15016
15121 15088 15236 15002 15101 15091 15240 15149 15151 4063 4582 4518 100262
4511 4044 4002 4025 16087 16390 16398 12061 12155 12016 12201 12037 12006
12220 12117 19335 19334 19296 19297 6164 27047 11966 2046 16123 2048 2053
2047 2030 2010 2027 2014 2009 27063 36411 36412 36417 14209 14355 9206 9016
9128 9273 9160 14090 16222 14091
""".split())


@dataclass
class InformeImportacion:
    documentos: list[AlimentoDocumento] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)
    codigos_ausentes: list[str] = field(default_factory=list)
    valores_ignorados: set[tuple[str, str]] = field(default_factory=set)


def _normalizar_columna(valor: Any) -> str:
    return str(valor).strip().lower().replace(" ", "_")


def _leer_hoja(archivo: Path) -> pd.DataFrame:
    hojas = pd.read_excel(archivo, sheet_name=None, header=None)
    for hoja in hojas.values():
        for posicion, (_, fila) in enumerate(hoja.iterrows()):
            nombres = {_normalizar_columna(valor) for valor in fila.tolist()}
            if COLUMNAS_OBLIGATORIAS <= nombres:
                datos = hoja.iloc[posicion + 1 :].copy()
                datos.columns = [
                    _normalizar_columna(valor) for valor in fila.tolist()
                ]
                return datos.reset_index(drop=True)
    raise ValueError("El archivo no contiene una hoja reconocible de ingredientes FNDDS")


def _numero(valor: Any, *, ingrediente: str, nutriente: str, informe: InformeImportacion) -> float | None:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        informe.valores_ignorados.add((ingrediente, nutriente))
        return None
    if pd.isna(numero):
        return None
    if numero < 0:
        informe.valores_ignorados.add((ingrediente, nutriente))
        return None
    return numero


def _anidar_valor(destino: dict[str, Any], ruta: str, valor: float | None) -> None:
    grupo, campo = ruta.split(".", 1)
    destino[grupo][campo] = valor


def _nutrimentos_base() -> dict[str, dict[str, float | None]]:
    return {
        "macronutrientes": {campo: None for campo in Macronutrientes.model_fields},
        "lipidos": {campo: None for campo in Lipidos.model_fields},
        "vitaminas": {campo: None for campo in Vitaminas.model_fields},
        "minerales": {campo: None for campo in Minerales.model_fields},
        "otros": {campo: None for campo in Otros.model_fields},
        "indices": {campo: None for campo in Indices.model_fields},
    }


def analizar_archivo(archivo: Path) -> InformeImportacion:
    datos = _leer_hoja(archivo)
    datos["ingredient_code"] = datos["ingredient_code"].astype(str).str.strip()
    datos["nutrient_code"] = datos["nutrient_code"].astype(str).str.strip()
    datos = datos[datos["ingredient_code"].isin(CODIGOS_MEXICO)].copy()
    informe = InformeImportacion()
    ahora = datetime.now(timezone.utc)
    codigos_presentes = set(datos["ingredient_code"])
    informe.codigos_ausentes = sorted(CODIGOS_MEXICO - codigos_presentes)

    for codigo_crudo, filas in datos.groupby("ingredient_code", sort=True):
        codigo = str(codigo_crudo).strip()
        descripcion = str(filas["ingredient_description"].iloc[0]).strip()
        if not descripcion:
            informe.advertencias.append(
                f"Ingrediente {codigo} omitido: descripción vacía."
            )
            continue
        nutrimentos = _nutrimentos_base()
        extra: dict[str, object] = {}
        for _, fila in filas.iterrows():
            nutriente = str(fila["nutrient_code"]).strip()
            valor = _numero(
                fila["nutrient_value"],
                ingrediente=codigo,
                nutriente=nutriente,
                informe=informe,
            )
            if valor is None:
                continue
            if nutriente in MAPEO_NUTRIMENTOS:
                _anidar_valor(nutrimentos, MAPEO_NUTRIMENTOS[nutriente][0], valor)
            elif nutriente in NUTRIMENTOS_ADICIONALES:
                extra[NUTRIMENTOS_ADICIONALES[nutriente]] = valor

        informe.documentos.append(
            AlimentoDocumento(
                nombre=descripcion,
                nombre_en=descripcion,
                grupo_smae=None,
                categoria_usda=None,
                fuente=Fuente(
                    tipo="usda_fndds",
                    id_externo=codigo,
                    dataset="FNDDS 2021-2023 At A Glance - Ingredient Nutrient Values",
                    version="2021-2023",
                ),
                porcion=Porcion(
                    cantidad_sugerida=100,
                    unidad="g",
                    peso_bruto_g=100,
                    peso_neto_g=100,
                ),
                base_nutrimental=BaseNutrimental(),
                macronutrientes=Macronutrientes(**nutrimentos["macronutrientes"]),
                lipidos=Lipidos(**nutrimentos["lipidos"]),
                vitaminas=Vitaminas(**nutrimentos["vitaminas"]),
                minerales=Minerales(**nutrimentos["minerales"]),
                otros=Otros(**nutrimentos["otros"]),
                indices=Indices(**nutrimentos["indices"]),
                extra=extra,
                propietario_id=None,
                estado="activo",
                auditoria=Auditoria(
                    creado_en=ahora,
                    creado_por=None,
                    actualizado_en=ahora,
                    version=1,
                ),
            )
        )

    if informe.codigos_ausentes:
        informe.advertencias.append(
            f"{len(informe.codigos_ausentes)} códigos curados no están en el archivo: "
            + ", ".join(informe.codigos_ausentes[:20])
            + ("..." if len(informe.codigos_ausentes) > 20 else "")
        )
    for ingrediente, nutriente in sorted(informe.valores_ignorados):
        informe.advertencias.append(
            f"Ingrediente {ingrediente}: valor inválido en nutrimento {nutriente} "
            "(se deja null)."
        )
    if informe.documentos:
        informe.advertencias.append(
            "FNDDS no aporta ácido pantoténico (B5); ese nutrimento queda null en "
            "todos los ingredientes."
        )
    return informe


async def importar(
    informe: InformeImportacion,
    *,
    dry_run: bool,
    database: AsyncDatabase | None = None,
) -> int:
    if dry_run:
        return 0
    if database is None:
        database = db
    await configurar_coleccion(database)
    repo = AlimentoRepository(database["alimentos"])
    return sum([await repo.insertar_si_nuevo(documento) for documento in informe.documentos])


def _argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archivo", required=True, type=Path,
        help="xlsx de FNDDS Ingredient Nutrient Values",
    )
    parser.add_argument("--dry-run", action="store_true", help="Analiza e informa sin escribir")
    return parser.parse_args()


async def _main() -> None:
    args = _argumentos()
    informe = analizar_archivo(args.archivo)
    insertados = await importar(informe, dry_run=args.dry_run)
    modo = "dry-run" if args.dry_run else "importación"
    print(
        f"{modo}: {len(informe.documentos)} procesados, {insertados} insertados, "
        f"{len(informe.advertencias)} advertencias."
    )
    for advertencia in informe.advertencias:
        print(f"ADVERTENCIA: {advertencia}")


def main() -> None:
    asyncio.run(_main())


if __name__ == "__main__":
    main()
