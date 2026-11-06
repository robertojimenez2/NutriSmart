"""Importa un archivo local de USDA FoodData Central a MongoDB, sin descargas."""
import argparse
import asyncio
import csv
import json
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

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
    Nutrimentos,
    Otros,
    Porcion,
    Vitaminas,
)
from nutrismart_back.scripts.crear_coleccion_alimentos import configurar_coleccion

# nutrient.number -> (ruta de salida, unidad esperada)
MAPEO_USDA: dict[str, tuple[str, str]] = {
    "208": ("macronutrientes.energia_kcal", "kcal"),
    "203": ("macronutrientes.proteina_g", "g"),
    "204": ("macronutrientes.lipidos_g", "g"),
    "205": ("macronutrientes.hidratos_carbono_g", "g"),
    "606": ("lipidos.ag_saturados_g", "g"),
    "645": ("lipidos.ag_monoinsaturados_g", "g"),
    "646": ("lipidos.ag_poliinsaturados_g", "g"),
    "601": ("lipidos.colesterol_mg", "mg"),
    "320": ("vitaminas.vitamina_a_mcg_rae", "mcg"),
    "404": ("vitaminas.vitamina_b1_mg", "mg"),
    "405": ("vitaminas.vitamina_b2_mg", "mg"),
    "406": ("vitaminas.vitamina_b3_mg", "mg"),
    "410": ("vitaminas.vitamina_b5_mg", "mg"),
    "415": ("vitaminas.vitamina_b6_mg", "mg"),
    "417": ("vitaminas.folato_b9_mcg", "mcg"),
    "418": ("vitaminas.vitamina_b12_mcg", "mcg"),
    "401": ("vitaminas.vitamina_c_mg", "mg"),
    "328": ("vitaminas.vitamina_d_mcg", "mcg"),
    "323": ("vitaminas.vitamina_e_mg", "mg"),
    "430": ("vitaminas.vitamina_k_mcg", "mcg"),
    "301": ("minerales.calcio_mg", "mg"),
    "303": ("minerales.hierro_mg", "mg"),
    "305": ("minerales.fosforo_mg", "mg"),
    "306": ("minerales.potasio_mg", "mg"),
    "307": ("minerales.sodio_mg", "mg"),
    "309": ("minerales.zinc_mg", "mg"),
    "317": ("minerales.selenio_mcg", "mcg"),
    "255": ("otros.agua_g", "g"),
    "269": ("otros.azucar_g", "g"),
    "291": ("otros.fibra_g", "g"),
    "221": ("otros.alcohol_g", "g"),
}
NOMBRES_USDA: dict[str, tuple[str, ...]] = {
    "208": ("energy",),
    "203": ("protein",),
    "204": ("total lipid", "total fat", "lipid"),
    "205": ("carbohydrate",),
    "606": ("fatty acids, total saturated", "saturated fatty acids"),
    "645": ("fatty acids, total monounsaturated", "monounsaturated fatty acids"),
    "646": ("fatty acids, total polyunsaturated", "polyunsaturated fatty acids"),
    "601": ("cholesterol",),
    "320": ("vitamin a, rae", "vitamin a"),
    "404": ("thiamin", "vitamin b-1", "vitamin b1"),
    "405": ("riboflavin", "vitamin b-2", "vitamin b2"),
    "406": ("niacin", "vitamin b-3", "vitamin b3"),
    "410": ("pantothenic acid", "vitamin b-5", "vitamin b5"),
    "415": ("vitamin b-6", "vitamin b6"),
    "417": ("folate",),
    "418": ("vitamin b-12", "vitamin b12", "cobalamin"),
    "401": ("vitamin c", "ascorbic acid"),
    "328": ("vitamin d",),
    "323": ("vitamin e", "alpha-tocopherol"),
    "430": ("vitamin k",),
    "301": ("calcium",),
    "303": ("iron",),
    "305": ("phosphorus",),
    "306": ("potassium",),
    "307": ("sodium",),
    "309": ("zinc",),
    "317": ("selenium",),
    "255": ("water",),
    "269": ("sugars", "total sugars"),
    "291": ("fiber", "fibre"),
    "221": ("alcohol, ethyl", "ethyl alcohol"),
}
UNIDADES = {
    "kcal": {"KCAL"},
    "g": {"G"},
    "mg": {"MG"},
    "mcg": {"UG", "MCG", "ΜG", "ΜCG"},
}


@dataclass
class InformeImportacion:
    documentos: list[AlimentoDocumento] = field(default_factory=list)
    pendientes: list[str] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)
    numeros_observados: set[str] = field(default_factory=set)
    numeros_no_mapeados: set[str] = field(default_factory=set)


def _normalizar_unidad(valor: str) -> str:
    return valor.strip().upper().replace("Μ", "Μ").replace("ΜG", "ΜG")


def _normalizar_nombre(valor: str) -> str:
    normalizado = unicodedata.normalize("NFKD", valor.casefold())
    return "".join(caracter for caracter in normalizado if not unicodedata.combining(caracter))


def _nombre_coincide(numero: str, nombre: str) -> bool:
    nombre_normalizado = _normalizar_nombre(nombre)
    return any(
        _normalizar_nombre(alias) in nombre_normalizado
        for alias in NOMBRES_USDA[numero]
    )


def _foods_json(data: Any) -> list[dict[str, Any]]:
    foods: list[Any] | None
    if isinstance(data, list):
        foods = data
    elif isinstance(data, dict):
        candidatos: list[Any] | None = None
        for key in ("FoundationFoods", "SRLegacyFoods", "SurveyFoods", "foods"):
            candidate = data.get(key)
            if isinstance(candidate, list):
                candidatos = candidate
                break
        foods = candidatos
        if foods is None:
            foods = [data] if "fdcId" in data else None
    else:
        foods = None
    if not isinstance(foods, list) or not all(isinstance(item, dict) for item in foods):
        raise ValueError("El archivo no contiene una lista reconocible de alimentos USDA")
    return foods


def _leer_incluidos(path: Path | None) -> tuple[set[str], set[str]] | None:
    if path is None:
        return None
    ids: set[str] = set()
    nombres: set[str] = set()
    with path.open(encoding="utf-8-sig", newline="") as archivo:
        if path.suffix.lower() == ".csv":
            for fila in csv.DictReader(archivo):
                if fila.get("fdcId"):
                    ids.add(fila["fdcId"].strip())
                if fila.get("description"):
                    nombres.add(fila["description"].strip().casefold())
        else:
            for linea in archivo:
                valor = linea.strip()
                if valor:
                    (ids if valor.isdigit() else nombres).add(valor if valor.isdigit()
                                                               else valor.casefold())
    return ids, nombres


def _leer_porciones(path: Path | None) -> dict[str, dict[str, str]]:
    if path is None:
        return {}
    with path.open(encoding="utf-8-sig", newline="") as archivo:
        filas = csv.DictReader(archivo)
        return {
            str(fila.get("fdcId", "")).strip(): fila
            for fila in filas
            if fila.get("fdcId")
        }


def _anidar_valor(destino: dict[str, Any], ruta: str, valor: float) -> None:
    grupo, campo = ruta.split(".", 1)
    destino[grupo][campo] = valor


def analizar_archivo(
    archivo: Path,
    *,
    lista_inclusion: Path | None = None,
    csv_porciones: Path | None = None,
) -> InformeImportacion:
    with archivo.open(encoding="utf-8") as archivo_json:
        foods = _foods_json(json.load(archivo_json))
    incluidos = _leer_incluidos(lista_inclusion)
    porciones = _leer_porciones(csv_porciones)
    informe = InformeImportacion()
    numeros_por_unidad: dict[str, set[str]] = defaultdict(set)
    numeros_con_valor: set[str] = set()
    ahora = datetime.now(timezone.utc)

    for food in foods:
        fdc_id = str(food.get("fdcId", ""))
        nombre = str(food.get("description", "")).strip()
        if not fdc_id or not nombre:
            informe.advertencias.append("Alimento omitido: falta fdcId o description.")
            continue
        if incluidos is not None and fdc_id not in incluidos[0] and nombre.casefold() not in incluidos[1]:
            continue

        nutrimentos: dict[str, dict[str, float | None]] = {
            "macronutrientes": {key: None for key in Macronutrientes.model_fields},
            "lipidos": {key: None for key in Lipidos.model_fields},
            "vitaminas": {key: None for key in Vitaminas.model_fields},
            "minerales": {key: None for key in Minerales.model_fields},
            "otros": {key: None for key in Otros.model_fields},
            "indices": {key: None for key in Indices.model_fields},
        }
        for item in food.get("foodNutrients", []):
            nutrient = item.get("nutrient") or {}
            numero = str(nutrient.get("number", "")).strip()
            if not numero:
                informe.advertencias.append(f"{fdc_id}: nutrimento sin nutrient.number.")
                continue
            informe.numeros_observados.add(numero)
            if numero not in MAPEO_USDA:
                informe.numeros_no_mapeados.add(numero)
                continue
            ruta, unidad_esperada = MAPEO_USDA[numero]
            nombre_nutriente = str(nutrient.get("name", "")).strip()
            if not nombre_nutriente or not _nombre_coincide(numero, nombre_nutriente):
                informe.advertencias.append(
                    f"{fdc_id}: nutrient.number {numero} no coincide con el nombre "
                    f"{nombre_nutriente or 'ausente'}; se deja null."
                )
                continue
            unidad = _normalizar_unidad(str(nutrient.get("unitName", "")))
            numeros_por_unidad[numero].add(unidad)
            if unidad not in UNIDADES[unidad_esperada]:
                informe.advertencias.append(
                    f"{fdc_id}: nutrient.number {numero}, unidad {unidad or 'ausente'} "
                    f"no coincide con {unidad_esperada}; se deja null."
                )
                continue
            valor = item.get("amount")
            if valor is None:
                continue
            valor = float(valor)
            if valor < 0:
                informe.advertencias.append(
                    f"{fdc_id}: valor negativo para nutrient.number {numero}; se deja null."
                )
                continue
            _anidar_valor(nutrimentos, ruta, valor)
            numeros_con_valor.add(numero)

        porcion_csv = porciones.get(fdc_id)
        campos_porcion = (
            "grupo_smae",
            "cantidad_sugerida",
            "unidad",
            "peso_bruto_g",
            "peso_neto_g",
        )
        faltan_datos_smae = porcion_csv is None or any(
            not (porcion_csv.get(campo) or "").strip() for campo in campos_porcion
        )
        if faltan_datos_smae:
            informe.pendientes.append(
                f"{fdc_id}: {nombre} requiere grupo_smae y porción completa."
            )
        categoria = food.get("foodCategory") or {}
        fuente_documento = Fuente(
            tipo="usda",
            id_externo=fdc_id,
            dataset=str(food.get("dataType") or "FoodData Central"),
            version=None,
        )
        nutrimentos_documento = Nutrimentos.model_validate(nutrimentos)
        informe.documentos.append(
            AlimentoDocumento(
                nombre=nombre,
                nombre_en=nombre,
                grupo_smae=(
                    porcion_csv.get("grupo_smae") if porcion_csv else None
                ),
                categoria_usda=(
                    categoria.get("description") if isinstance(categoria, dict) else None
                ),
                fuente=fuente_documento,
                porcion=Porcion(
                    cantidad_sugerida=_decimal_csv(porcion_csv, "cantidad_sugerida"),
                    unidad=(porcion_csv or {}).get("unidad", "").strip() or "pendiente",
                    peso_bruto_g=_decimal_csv(porcion_csv, "peso_bruto_g"),
                    peso_neto_g=_decimal_csv(porcion_csv, "peso_neto_g"),
                ),
                base_nutrimental=BaseNutrimental(),
                macronutrientes=nutrimentos_documento.macronutrientes,
                lipidos=nutrimentos_documento.lipidos,
                vitaminas=nutrimentos_documento.vitaminas,
                minerales=nutrimentos_documento.minerales,
                otros=nutrimentos_documento.otros,
                indices=nutrimentos_documento.indices,
                extra={},
                propietario_id=None,
                estado="inactivo" if faltan_datos_smae else "activo",
                auditoria=Auditoria(
                    creado_en=ahora,
                    creado_por=None,
                    actualizado_en=ahora,
                    version=1,
                ),
            )
        )

    for numero in sorted(set(MAPEO_USDA) & informe.numeros_observados):
        unidades_observadas = sorted(numeros_por_unidad[numero])
        if len(unidades_observadas) > 1:
            informe.advertencias.append(
                f"nutrient.number {numero} aparece con varias unidades: "
                f"{', '.join(unidades_observadas)}."
            )
    informe.advertencias.extend(
        f"nutrient.number {numero} del mapeo no aparece en el archivo."
        for numero in sorted(set(MAPEO_USDA) - informe.numeros_observados)
    )
    if informe.numeros_no_mapeados:
        informe.advertencias.append(
            "Números nutrient.number sin mapeo en el esquema: "
            + ", ".join(sorted(informe.numeros_no_mapeados))
        )
    return informe


def _decimal_csv(fila: dict[str, str] | None, campo: str) -> float | None:
    if not fila or not fila.get(campo, "").strip():
        return None
    try:
        valor = float(fila[campo])
    except ValueError as exc:
        raise ValueError(f"El CSV de porciones contiene un {campo} inválido") from exc
    if valor < 0:
        raise ValueError(f"El CSV de porciones contiene un {campo} negativo")
    return valor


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
    parser.add_argument("--archivo", required=True, type=Path, help="Archivo JSON local de USDA")
    parser.add_argument("--lista", type=Path, help="Lista opcional CSV o texto de fdcId/descripción")
    parser.add_argument("--csv-porcion", type=Path, help="CSV local con porciones y grupo_smae")
    parser.add_argument("--dry-run", action="store_true", help="Analiza e informa sin escribir")
    return parser.parse_args()


async def _main() -> None:
    args = _argumentos()
    informe = analizar_archivo(
        args.archivo,
        lista_inclusion=args.lista,
        csv_porciones=args.csv_porcion,
    )
    insertados = await importar(informe, dry_run=args.dry_run)
    modo = "dry-run" if args.dry_run else "importación"
    print(
        f"{modo}: {len(informe.documentos)} procesados, {insertados} insertados, "
        f"{len(informe.pendientes)} pendientes, {len(informe.advertencias)} advertencias."
    )
    for pendiente in informe.pendientes:
        print(f"PENDIENTE: {pendiente}")
    for advertencia in informe.advertencias:
        print(f"ADVERTENCIA: {advertencia}")


def main() -> None:
    asyncio.run(_main())


if __name__ == "__main__":
    main()
