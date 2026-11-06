"""Verificación de migraciones sobre PostgreSQL real.

Los casos crean bases efímeras para no alterar la base de desarrollo.
"""
import uuid
from uuid import uuid4

import asyncpg
import pytest

from conftest import TEST_POSTGRES_URL, _ejecutar_alembic, _url_servidor

pytestmark = pytest.mark.asyncio


async def _crear_base(nombre: str) -> str:
    servidor = _url_servidor(TEST_POSTGRES_URL)
    conexion = await asyncpg.connect(servidor)
    try:
        await conexion.execute(f'CREATE DATABASE "{nombre}"')
    finally:
        await conexion.close()
    return TEST_POSTGRES_URL.rsplit("/", 1)[0] + f"/{nombre}"


async def _eliminar_base(nombre: str) -> None:
    conexion = await asyncpg.connect(_url_servidor(TEST_POSTGRES_URL))
    try:
        await conexion.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            "WHERE datname = $1 AND pid <> pg_backend_pid()",
            nombre,
        )
        await conexion.execute(f'DROP DATABASE "{nombre}"')
    finally:
        await conexion.close()


async def test_migraciones_upgrade_y_downgrade_limpio():
    nombre = f"nutrismart_mig_{uuid.uuid4().hex[:12]}"
    url = await _crear_base(nombre)
    try:
        _ejecutar_alembic(url, "upgrade", "head")
        _ejecutar_alembic(url, "check")
        _ejecutar_alembic(url, "downgrade", "0001_identidad")
        _ejecutar_alembic(url, "upgrade", "head")
        _ejecutar_alembic(url, "check")
        _ejecutar_alembic(url, "downgrade", "base")
        _ejecutar_alembic(url, "upgrade", "head")
    finally:
        await _eliminar_base(nombre)


async def test_migracion_consulta_nuevamente_vinculos_activos_anteriores():
    nombre = f"nutrismart_consent_{uuid.uuid4().hex[:12]}"
    url = await _crear_base(nombre)
    url_asyncpg = url.replace("+asyncpg", "")
    usuario_nutri, nutriologo_id = uuid4(), uuid4()
    usuario_paciente, paciente_id = uuid4(), uuid4()
    try:
        _ejecutar_alembic(url, "upgrade", "0003_menus")
        conexion = await asyncpg.connect(url_asyncpg)
        try:
            await conexion.execute(
                """
                INSERT INTO usuarios (id, correo, hash_password, rol, estado)
                VALUES ($1, 'nutri@migration.test', 'hash', 'nutriologo', 'activo'),
                       ($2, 'paciente@migration.test', 'hash', 'paciente', 'activo')
                """,
                usuario_nutri,
                usuario_paciente,
            )
            await conexion.execute(
                """
                INSERT INTO nutriologos (id, usuario_id, nombre, apellidos)
                VALUES ($1, $2, 'Nutri', 'Prueba')
                """,
                nutriologo_id,
                usuario_nutri,
            )
            await conexion.execute(
                """
                INSERT INTO pacientes (
                    id, usuario_id, nutriologo_id, nombre, apellidos, estado_vinculo
                )
                VALUES ($1, $2, $3, 'Paciente', 'Prueba', 'activo')
                """,
                paciente_id,
                usuario_paciente,
                nutriologo_id,
            )
        finally:
            await conexion.close()

        _ejecutar_alembic(url, "upgrade", "head")
        conexion = await asyncpg.connect(url_asyncpg)
        try:
            estado, pendiente = await conexion.fetchrow(
                "SELECT estado_vinculo, consentimiento_pendiente "
                "FROM pacientes WHERE id = $1",
                paciente_id,
            )
            assert estado == "pendiente"
            assert pendiente is True
        finally:
            await conexion.close()

        _ejecutar_alembic(url, "downgrade", "0003_menus")
        conexion = await asyncpg.connect(url_asyncpg)
        try:
            estado = await conexion.fetchval(
                "SELECT estado_vinculo FROM pacientes WHERE id = $1", paciente_id
            )
            assert estado == "activo"
        finally:
            await conexion.close()
    finally:
        await _eliminar_base(nombre)
