#!/usr/bin/env python3
"""Copia el catálogo global de alimentos de MongoDB local a una MongoDB remota."""
import argparse
import os
import sys
from urllib.parse import urlsplit

from pymongo import MongoClient, UpdateOne
from pymongo.errors import PyMongoError


def _host(url: str) -> str:
    partes = urlsplit(url)
    host = partes.hostname or "host-desconocido"
    puerto = f":{partes.port}" if partes.port else ""
    return f"{partes.scheme}://{host}{puerto}"


def _argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--origen",
        default=os.getenv("MONGO_ORIGEN_URL", "mongodb://localhost:27017"),
        help="URI de MongoDB de origen (por defecto MONGO_ORIGEN_URL o localhost)",
    )
    parser.add_argument(
        "--origen-db",
        default=os.getenv("MONGO_ORIGEN_DB", "nutrismart"),
        help="Base de datos de origen (por defecto nutrismart)",
    )
    parser.add_argument(
        "--destino",
        default=os.getenv("MONGO_DESTINO_URL") or os.getenv("MONGO_URL"),
        help="URI de MongoDB destino (por defecto MONGO_DESTINO_URL o MONGO_URL)",
    )
    parser.add_argument(
        "--destino-db",
        default=os.getenv("MONGO_DESTINO_DB") or os.getenv("MONGO_DB", "nutrismart"),
        help="Base de datos destino (por defecto nutrismart)",
    )
    parser.add_argument(
        "--lote",
        type=int,
        default=500,
        help="Documentos por operación masiva (por defecto 500)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Lee y valida el origen sin escribir en el destino",
    )
    return parser.parse_args()


def _operacion(documento: dict) -> UpdateOne:
    datos = dict(documento)
    datos.pop("_id", None)
    fuente = datos.get("fuente") or {}
    id_externo = fuente.get("id_externo")
    if isinstance(id_externo, str) and id_externo:
        filtro = {"fuente.tipo": fuente.get("tipo"), "fuente.id_externo": id_externo}
    else:
        filtro = {"_id": documento["_id"]}
        datos["_id"] = documento["_id"]
    return UpdateOne(filtro, {"$setOnInsert": datos}, upsert=True)


def main() -> int:
    args = _argumentos()
    if not args.destino:
        print(
            "Falta el destino. Define MONGO_DESTINO_URL o MONGO_URL, "
            "o usa --destino.",
            file=sys.stderr,
        )
        return 2
    if _host(args.origen) == _host(args.destino):
        print(
            "Origen y destino apuntan al mismo servidor. Usa una MongoDB remota "
            "como destino.",
            file=sys.stderr,
        )
        return 2

    print(f"Origen:  {_host(args.origen)}/{args.origen_db}")
    print(f"Destino: {_host(args.destino)}/{args.destino_db}")

    try:
        with MongoClient(args.origen, serverSelectionTimeoutMS=8_000) as origen:
            documentos = list(
                origen[args.origen_db]["alimentos"].find(
                    {"propietario_id": None},
                    {"_id": 1, "fuente": 1, "propietario_id": 1},
                )
            )
    except PyMongoError as exc:
        print(f"No se pudo leer el origen: {exc}", file=sys.stderr)
        return 1

    if not documentos:
        print("El origen no tiene alimentos globales que copiar.", file=sys.stderr)
        return 1

    print(f"Alimentos globales en origen: {len(documentos)}")
    if args.dry_run:
        print("dry-run: no se escribió nada en el destino.")
        return 0

    try:
        with MongoClient(args.destino, serverSelectionTimeoutMS=15_000) as destino:
            coleccion = destino[args.destino_db]["alimentos"]
            origen = MongoClient(args.origen, serverSelectionTimeoutMS=8_000)
            with origen:
                ids = [doc["_id"] for doc in documentos]
                insertados = existentes = 0
                for inicio in range(0, len(ids), args.lote):
                    lote_ids = ids[inicio : inicio + args.lote]
                    lote = list(
                        origen[args.origen_db]["alimentos"].find({"_id": {"$in": lote_ids}})
                    )
                    resultado = coleccion.bulk_write(
                        [_operacion(doc) for doc in lote], ordered=False
                    )
                    insertados += resultado.upserted_count
                    existentes += resultado.matched_count
            print(f"Insertados: {insertados}")
            print(f"Ya existentes: {existentes}")
            print(f"Total en destino: {coleccion.count_documents({'propietario_id': None})}")
    except PyMongoError as exc:
        print(f"Error al escribir en el destino: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
