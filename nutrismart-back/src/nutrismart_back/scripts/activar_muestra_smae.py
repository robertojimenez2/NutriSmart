"""Activa una muestra curada de alimentos SMAE para pruebas de integración.

No activa todo el catálogo SMAE: la extracción OCR todavía requiere revisión
clínica. Esta muestra sirve para validar el filtro por fuente, el catálogo y los
menús sin exponer filas con valores evidentemente inconsistentes.
"""
import argparse
import asyncio
from datetime import datetime, timezone

from pymongo.asynchronous.database import AsyncDatabase

from nutrismart_back.db.mongo import db

IDS_MUESTRA = (
    "smae-2024-p066-f0775",  # Papa cocida sin cáscara
    "smae-2024-p028-f0184",  # Agua de coco
    "smae-2024-p210-f2820",  # Galletas Danesas
    "smae-2024-p210-f2828",  # Kibis
    "smae-2024-p139-f1883",  # Activia natural sólido
    "smae-2024-p211-f2836",  # Frijol xpelón
)
MOTIVO_ACTIVACION = (
    "Muestra curada para pruebas de integración; no sustituye la revisión "
    "clínica ni la validación contra el PDF del SMAE."
)


async def activar_muestra(
    *,
    ids: tuple[str, ...] = IDS_MUESTRA,
    database: AsyncDatabase | None = None,
    dry_run: bool = False,
) -> tuple[int, list[str], list[str]]:
    if database is None:
        database = db
    coleccion = database["alimentos"]
    activados = 0
    faltantes: list[str] = []
    omitidos: list[str] = []
    ahora = datetime.now(timezone.utc)
    for id_externo in ids:
        documento = await coleccion.find_one(
            {"fuente.tipo": "smae", "fuente.id_externo": id_externo}
        )
        if documento is None:
            faltantes.append(id_externo)
            continue
        if documento.get("extra", {}).get("valores_fuera_de_rango"):
            omitidos.append(id_externo)
            continue
        if dry_run:
            activados += 1
            continue
        resultado = await coleccion.update_one(
            {
                "_id": documento["_id"],
                "fuente.tipo": "smae",
                "fuente.id_externo": id_externo,
            },
            {
                "$set": {
                    "estado": "activo",
                    "extra.muestra_prueba": True,
                    "extra.requiere_revision": True,
                    "extra.motivo_activacion": MOTIVO_ACTIVACION,
                    "auditoria.actualizado_en": ahora,
                },
                "$unset": {"extra.motivo_inactivo": ""},
                "$inc": {"auditoria.version": 1},
            },
        )
        if resultado.modified_count:
            activados += 1
        else:
            omitidos.append(id_externo)
    return activados, faltantes, omitidos


async def _main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dry-run", action="store_true", help="Informa sin escribir en MongoDB"
    )
    args = parser.parse_args()
    activados, faltantes, omitidos = await activar_muestra(dry_run=args.dry_run)
    modo = "dry-run" if args.dry_run else "activación"
    print(f"{modo}: {activados} activados, {len(faltantes)} faltantes, {len(omitidos)} omitidos.")
    for id_externo in faltantes:
        print(f"FALTANTE: {id_externo}")
    for id_externo in omitidos:
        print(f"OMITIDO: {id_externo}")


if __name__ == "__main__":
    asyncio.run(_main())
