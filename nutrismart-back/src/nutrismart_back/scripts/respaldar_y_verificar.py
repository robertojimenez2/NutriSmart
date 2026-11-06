"""Respalda PostgreSQL y MongoDB y verifica restauraciones en bases vacías."""
import asyncio
import json
import os
import shutil
# Solo se invocan las herramientas oficiales de respaldo con argumentos separados.
import subprocess  # nosec B404
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, unquote, urlsplit

import asyncpg  # type: ignore[import-untyped]
from bson import json_util
from pymongo import MongoClient

from nutrismart_back.core.config import settings


def _postgres_url(url: str) -> str:
    return url.replace("postgresql+asyncpg://", "postgresql://", 1)


def _postgres_args(url: str) -> tuple[list[str], dict[str, str]]:
    partes = urlsplit(_postgres_url(url))
    if not partes.hostname or not partes.path.strip("/"):
        raise ValueError("La URI PostgreSQL debe incluir host y base de datos")
    argumentos = [
        "--host",
        partes.hostname,
        "--port",
        str(partes.port or 5432),
        "--username",
        unquote(partes.username or ""),
        "--dbname",
        unquote(partes.path.lstrip("/")),
    ]
    entorno = os.environ.copy()
    if partes.password:
        entorno["PGPASSWORD"] = unquote(partes.password)
    else:
        entorno.pop("PGPASSWORD", None)
    variables_libpq = {
        "sslmode": "PGSSLMODE",
        "sslrootcert": "PGSSLROOTCERT",
        "sslcert": "PGSSLCERT",
        "sslkey": "PGSSLKEY",
        "connect_timeout": "PGCONNECT_TIMEOUT",
        "application_name": "PGAPPNAME",
    }
    for clave, valor in parse_qsl(partes.query):
        if clave in variables_libpq:
            entorno[variables_libpq[clave]] = valor
    return argumentos, entorno


def _ejecutar_herramienta(nombre: str, argumentos: list[str], entorno: dict[str, str]) -> None:
    ejecutable = shutil.which(nombre)
    if ejecutable is None:
        raise RuntimeError(f"No se encontró la herramienta requerida: {nombre}")
    try:
        # El ejecutable proviene de shutil.which y los argumentos no usan shell.
        resultado = subprocess.run(  # nosec B603
            [ejecutable, *argumentos],
            env=entorno,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        raise RuntimeError(f"No se pudo ejecutar {nombre}") from None
    if resultado.returncode != 0:
        raise RuntimeError(f"{nombre} terminó con error; salida omitida por seguridad")


def _config_mongo(uri: str, carpeta_temporal: Path) -> Path:
    ruta = carpeta_temporal / "mongo-config.json"
    ruta.write_text(json.dumps({"uri": uri}), encoding="utf-8")
    ruta.chmod(0o600)
    return ruta


def _argumentos_mongorestore(
    carpeta_dump: Path, base_origen: str, base_destino: str
) -> list[str]:
    return [
        "--nsFrom",
        f"{base_origen}.*",
        "--nsTo",
        f"{base_destino}.*",
        "--stopOnError",
        str(carpeta_dump),
    ]


def _identidad_postgres(url: str) -> tuple[str | None, int | None, str]:
    partes = urlsplit(_postgres_url(url))
    return (
        partes.hostname.lower() if partes.hostname else None,
        partes.port or 5432,
        unquote(partes.path.lstrip("/")),
    )


async def _snapshot_postgres(url: str) -> dict[str, tuple[int, list[str]]]:
    conexion = await asyncpg.connect(_postgres_url(url))
    try:
        tablas = await conexion.fetch(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_type = 'BASE TABLE' "
            "ORDER BY table_name"
        )
        resultado: dict[str, tuple[int, list[str]]] = {}
        for fila in tablas:
            tabla = fila["table_name"].replace('"', '""')
            # El identificador viene de information_schema y se escapa como SQL.
            cantidad = await conexion.fetchval(
                f'SELECT count(*) FROM "{tabla}"'  # nosec B608
            )
            muestras = await conexion.fetch(
                f'SELECT to_jsonb(t)::text AS documento FROM "{tabla}" AS t '  # nosec B608
                "ORDER BY to_jsonb(t)::text LIMIT 5"
            )
            resultado[tabla] = (
                cantidad,
                [fila_muestra["documento"] for fila_muestra in muestras],
            )
        return resultado
    finally:
        await conexion.close()


async def _identidad_servidor_postgres(url: str) -> tuple[str | None, int, str]:
    conexion = await asyncpg.connect(_postgres_url(url))
    try:
        fila = await conexion.fetchrow(
            "SELECT inet_server_addr()::text, inet_server_port(), current_database()"
        )
        return fila[0], fila[1], fila[2]
    finally:
        await conexion.close()


def _snapshot_mongo(uri: str, nombre_db: str) -> dict[str, tuple[int, list[str]]]:
    with MongoClient[dict[str, Any]](
        uri, serverSelectionTimeoutMS=5000
    ) as cliente:
        base = cliente[nombre_db]
        resultado: dict[str, tuple[int, list[str]]] = {}
        for nombre in sorted(base.list_collection_names()):
            coleccion = base[nombre]
            cantidad = coleccion.count_documents({})
            muestras = coleccion.find().sort("_id", 1).limit(5)
            resultado[nombre] = (
                cantidad,
                [json_util.dumps(documento, sort_keys=True) for documento in muestras],
            )
        return resultado


async def _validar_destinos_vacios(
    postgres_url: str, mongo_url: str, mongo_db: str
) -> None:
    if _identidad_postgres(postgres_url) == _identidad_postgres(settings.postgres_url):
        raise ValueError("La base PostgreSQL de restauración debe ser distinta de la fuente")
    identidad_origen, identidad_destino = await asyncio.gather(
        _identidad_servidor_postgres(settings.postgres_url),
        _identidad_servidor_postgres(postgres_url),
    )
    if identidad_origen == identidad_destino:
        raise ValueError("La base PostgreSQL de restauración debe ser distinta de la fuente")
    conexion = await asyncpg.connect(_postgres_url(postgres_url))
    try:
        tablas = await conexion.fetchval(
            "SELECT count(*) FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_type = 'BASE TABLE'"
        )
    finally:
        await conexion.close()
    if tablas:
        raise ValueError("La base PostgreSQL de restauración debe estar vacía")

    with (
        MongoClient[dict[str, Any]](
            settings.mongo_url, serverSelectionTimeoutMS=5000
        ) as origen,
        MongoClient[dict[str, Any]](
            mongo_url, serverSelectionTimeoutMS=5000
        ) as destino,
    ):
        origen.admin.command("ping")
        destino.admin.command("ping")
        if mongo_db == settings.mongo_db and origen.address == destino.address:
            raise ValueError("La base MongoDB de restauración debe ser distinta de la fuente")
        if destino[mongo_db].list_collection_names():
            raise ValueError("La base MongoDB de restauración debe estar vacía")


async def main() -> None:
    destino_respaldo = os.getenv("BACKUP_DIR")
    postgres_restauracion = os.getenv("RESTORE_POSTGRES_URL")
    mongo_restauracion = os.getenv("RESTORE_MONGO_URL")
    mongo_db_restauracion = os.getenv("RESTORE_MONGO_DB")
    if not isinstance(destino_respaldo, str) or not destino_respaldo:
        raise ValueError("BACKUP_DIR es obligatorio")
    if not isinstance(postgres_restauracion, str) or not postgres_restauracion:
        raise ValueError("RESTORE_POSTGRES_URL es obligatorio")
    if not isinstance(mongo_restauracion, str) or not mongo_restauracion:
        raise ValueError("RESTORE_MONGO_URL es obligatorio")
    if not isinstance(mongo_db_restauracion, str) or not mongo_db_restauracion:
        raise ValueError("RESTORE_MONGO_DB es obligatorio")

    os.umask(0o077)
    await _validar_destinos_vacios(
        postgres_restauracion,
        mongo_restauracion,
        mongo_db_restauracion,
    )
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    carpeta = Path(destino_respaldo).expanduser() / f"nutrismart-{stamp}"
    carpeta.mkdir(mode=0o700, parents=True, exist_ok=False)
    carpeta.chmod(0o700)
    postgres_dump = carpeta / "postgres.dump"
    mongo_dump = carpeta / "mongo"

    argumentos_pg, entorno_pg = _postgres_args(settings.postgres_url)
    _ejecutar_herramienta(
        "pg_dump",
        ["--format=custom", "--file", str(postgres_dump), *argumentos_pg],
        entorno_pg,
    )

    with tempfile.TemporaryDirectory(prefix="nutrismart-backup-") as temporal:
        config_mongo_fuente = _config_mongo(settings.mongo_url, Path(temporal))
        _ejecutar_herramienta(
            "mongodump",
            [
                "--config",
                str(config_mongo_fuente),
                "--db",
                settings.mongo_db,
                "--out",
                str(mongo_dump),
            ],
            os.environ.copy(),
        )

        args_destino_pg, entorno_destino_pg = _postgres_args(postgres_restauracion)
        _ejecutar_herramienta(
            "pg_restore",
            ["--exit-on-error", "--no-owner", "--no-privileges", *args_destino_pg, str(postgres_dump)],
            entorno_destino_pg,
        )

        config_mongo_destino = _config_mongo(mongo_restauracion, Path(temporal))
        _ejecutar_herramienta(
            "mongorestore",
            [
                "--config",
                str(config_mongo_destino),
                *_argumentos_mongorestore(
                    mongo_dump,
                    settings.mongo_db,
                    mongo_db_restauracion,
                ),
            ],
            os.environ.copy(),
        )

    postgres_original, postgres_restaura = await asyncio.gather(
        _snapshot_postgres(settings.postgres_url),
        _snapshot_postgres(postgres_restauracion),
    )
    mongo_original, mongo_restaura = await asyncio.gather(
        asyncio.to_thread(_snapshot_mongo, settings.mongo_url, settings.mongo_db),
        asyncio.to_thread(_snapshot_mongo, mongo_restauracion, mongo_db_restauracion),
    )
    if postgres_original != postgres_restaura:
        raise RuntimeError("La restauración PostgreSQL no coincide en conteos/muestras")
    if mongo_original != mongo_restaura:
        raise RuntimeError("La restauración MongoDB no coincide en conteos/muestras")

    filas_postgres = sum(cantidad for cantidad, _ in postgres_original.values())
    documentos_mongo = sum(cantidad for cantidad, _ in mongo_original.values())
    print(
        "Respaldo y restauración verificados. "
        f"PostgreSQL: {filas_postgres} filas; MongoDB: {documentos_mongo} documentos. "
        f"Artefactos: {carpeta}"
    )


if __name__ == "__main__":
    asyncio.run(main())
