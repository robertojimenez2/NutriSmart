"""Importa la Base de Alimentos de México (BAM) desde un archivo xlsx local."""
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

COLUMNAS_OBLIGATORIAS = {"codigomex2", "nombre_del_alimento"}

MAPEO_BAM: dict[str, str] = {
    "energ_kcal": "macronutrientes.energia_kcal",
    "protein": "macronutrientes.proteina_g",
    "lipid_tot": "macronutrientes.lipidos_g",
    "carbohydrt": "macronutrientes.hidratos_carbono_g",
    "fa_sat": "lipidos.ag_saturados_g",
    "fa_mono": "lipidos.ag_monoinsaturados_g",
    "fa_poly": "lipidos.ag_poliinsaturados_g",
    "chole": "lipidos.colesterol_mg",
    "vit_a_rae": "vitaminas.vitamina_a_mcg_rae",
    "thiamin": "vitaminas.vitamina_b1_mg",
    "riboflavin": "vitaminas.vitamina_b2_mg",
    "niacin": "vitaminas.vitamina_b3_mg",
    "panto_acid": "vitaminas.vitamina_b5_mg",
    "vit_b6": "vitaminas.vitamina_b6_mg",
    "folate_dfe": "vitaminas.folato_b9_mcg",
    "vit_b12": "vitaminas.vitamina_b12_mcg",
    "vit_c": "vitaminas.vitamina_c_mg",
    "vit_e": "vitaminas.vitamina_e_mg",
    "vit_k": "vitaminas.vitamina_k_mcg",
    "calcium": "minerales.calcio_mg",
    "iron": "minerales.hierro_mg",
    "zinc": "minerales.zinc_mg",
    "fiber_td": "otros.fibra_g",
}
CAMPOS_EXTRA = {
    "hierro_hem_mg": "ironhem",
    "hierro_no_hem_mg": "ironnohem",
    "acido_folico_mcg": "folic_acid",
    "folato_alimento_mcg": "food_folate",
    "folato_dfe_mcg": "folate_dfe",
    "vitamina_d_ui": "vit_d_iu",
}
UNIDADES_VITAMINA_D_POR_MCG = 40


@dataclass
class InformeImportacion:
    documentos: list[AlimentoDocumento] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)
    valores_ignorados: set[tuple[str, str]] = field(default_factory=set)


def _normalizar_nombre_columna(valor: Any) -> str:
    return str(valor).strip().lower().replace(" ", "_")


def _leer_hoja(archivo: Path) -> pd.DataFrame:
    hojas = pd.read_excel(archivo, sheet_name=None, header=None)
    for hoja in hojas.values():
        for posicion, (_, fila) in enumerate(hoja.iterrows()):
            nombres = {_normalizar_nombre_columna(valor) for valor in fila.tolist()}
            if COLUMNAS_OBLIGATORIAS <= nombres:
                datos = hoja.iloc[posicion + 1 :].copy()
                datos.columns = [
                    _normalizar_nombre_columna(valor) for valor in fila.tolist()
                ]
                return datos.reset_index(drop=True)
    raise ValueError("El archivo no contiene una hoja reconocible de BAM")


def _numero(valor: Any, *, columna: str, informe: InformeImportacion) -> float | None:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None
    if isinstance(valor, str):
        texto = valor.strip()
        if not texto or texto == ".":
            return None
        try:
            numero = float(texto)
        except ValueError:
            informe.valores_ignorados.add((columna, texto))
            return None
    else:
        try:
            numero = float(valor)
        except (TypeError, ValueError):
            informe.valores_ignorados.add((columna, str(valor)))
            return None
    if pd.isna(numero):
        return None
    if numero < 0:
        informe.valores_ignorados.add((columna, str(numero)))
        return None
    return numero


def _codigo_externo(valor: Any, informe: InformeImportacion) -> str | None:
    numero = _numero(valor, columna="codigomex2", informe=informe)
    if numero is None or not numero.is_integer():
        return None
    return str(int(numero))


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


def _extra(fila: pd.Series, informe: InformeImportacion) -> dict[str, object]:
    extra: dict[str, object] = {}
    for destino, columna in CAMPOS_EXTRA.items():
        if columna in fila.index:
            valor = _numero(fila[columna], columna=columna, informe=informe)
            if valor is not None:
                extra[destino] = valor
    return extra


def analizar_archivo(archivo: Path) -> InformeImportacion:
    datos = _leer_hoja(archivo)
    informe = InformeImportacion()
    ahora = datetime.now(timezone.utc)
    codigos_vistos: set[str] = set()

    for _, fila in datos.iterrows():
        nombre = fila.get("nombre_del_alimento")
        if not isinstance(nombre, str) or not nombre.strip():
            continue
        codigo = _codigo_externo(fila.get("codigomex2"), informe)
        if codigo is None:
            informe.advertencias.append(
                f"Alimento omitido: codigomex2 inválido en {nombre.strip()}."
            )
            continue
        if codigo in codigos_vistos:
            informe.advertencias.append(
                f"Alimento omitido: codigomex2 duplicado {codigo} ({nombre.strip()})."
            )
            continue
        codigos_vistos.add(codigo)
        nombre = nombre.strip()

        nutrimentos = _nutrimentos_base()
        for columna, ruta in MAPEO_BAM.items():
            if columna in fila.index:
                _anidar_valor(
                    nutrimentos,
                    ruta,
                    _numero(fila[columna], columna=columna, informe=informe),
                )
        if "vit_d_iu" in fila.index:
            vitamina_d_ui = _numero(
                fila["vit_d_iu"], columna="vit_d_iu", informe=informe
            )
            nutrimentos["vitaminas"]["vitamina_d_mcg"] = (
                vitamina_d_ui / UNIDADES_VITAMINA_D_POR_MCG
                if vitamina_d_ui is not None
                else None
            )

        informe.documentos.append(
            AlimentoDocumento(
                nombre=nombre,
                nombre_en=nombre,
                grupo_smae=None,
                categoria_usda=None,
                fuente=Fuente(
                    tipo="bam",
                    id_externo=codigo,
                    dataset="Base de Alimentos de México (BAM)",
                    version="18.1.1",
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
                extra=_extra(fila, informe),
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

    for columna, valor in sorted(informe.valores_ignorados):
        informe.advertencias.append(
            f"Valor ignorado en {columna}: {valor!r} (se deja null)."
        )
    if informe.documentos:
        informe.advertencias.append(
            "BAM no aporta sodio, potasio ni fósforo; esos nutrimentos quedan null "
            "en todos los alimentos."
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
    parser.add_argument("--archivo", required=True, type=Path, help="Archivo xlsx de BAM")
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
