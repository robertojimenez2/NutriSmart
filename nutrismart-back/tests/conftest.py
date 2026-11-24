"""Fixtures de pruebas.

- SQLite en memoria para pruebas unitarias de lógica pura y del CRUD existente.
- PostgreSQL y MongoDB reales para pruebas de integración (TEST_POSTGRES_URL y
  TEST_MONGO_URL). Levanta las bases con el docker-compose.yml de la raíz.
"""
import os
import subprocess
import sys
import uuid
from collections.abc import AsyncGenerator
from pathlib import Path

import asyncpg
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from nutrismart_back.core.security import hash_password
from nutrismart_back.core.config import settings
from nutrismart_back.core.deps import get_mongo_database
from nutrismart_back.db.postgres import get_session
from nutrismart_back.main import app
from nutrismart_back.models import Base
from nutrismart_back.models.usuarios import EstadoUsuario, RolUsuario, Usuario

CARPETA_PROYECTO = Path(__file__).resolve().parents[1]

ADMIN_CORREO = "admin@test.mx"
ADMIN_CONTRASENA = "Admin1234"

TEST_POSTGRES_URL = os.getenv(
    "TEST_POSTGRES_URL",
    "postgresql+asyncpg://nutrismart:nutrismart@localhost:5432/nutrismart",
)
TEST_MONGO_URL = os.getenv("TEST_MONGO_URL", "mongodb://localhost:27018")


@pytest.fixture(autouse=True)
def configurar_aviso_privacidad_de_prueba(monkeypatch):
    monkeypatch.setattr(settings, "aviso_privacidad_version", "test-v1")
    monkeypatch.setattr(
        settings,
        "aviso_privacidad_texto",
        "Aviso de privacidad de prueba; no válido para producción.",
    )


# ---------------------------------------------------------------- PostgreSQL

def _url_servidor(url: str) -> str:
    """URL de la base 'postgres' del mismo servidor, para crear/borrar bases."""
    sin_esquema = url.replace("+asyncpg", "")
    partes = sin_esquema.rsplit("/", 1)
    return f"{partes[0]}/postgres"


def _ejecutar_alembic(url: str, *comando: str) -> None:
    """Corre alembic en un subproceso con la URL de la base de esta prueba."""
    resultado = subprocess.run(
        [sys.executable, "-m", "alembic", *comando],
        cwd=CARPETA_PROYECTO,
        env={**os.environ, "POSTGRES_URL": url},
        capture_output=True,
        text=True,
    )
    if resultado.returncode != 0:
        raise RuntimeError(
            f"alembic {' '.join(comando)} falló:\n{resultado.stdout}\n{resultado.stderr}"
        )


@pytest_asyncio.fixture
async def pg_dbs():
    """Base de datos PostgreSQL real por prueba, migrada con alembic.

    Devuelve un dict con la sesión fabricada y la URL, para que las pruebas
    puedan consultar tablas (p. ej. bitácora) directamente.
    """
    servidor = _url_servidor(TEST_POSTGRES_URL)
    nombre_bd = f"nutrismart_test_{uuid.uuid4().hex[:12]}"

    try:
        conexion = await asyncpg.connect(servidor)
    except (OSError, asyncpg.PostgresError):
        pytest.skip("PostgreSQL no está disponible; levántalo con docker compose up -d")

    try:
        await conexion.execute(f'CREATE DATABASE "{nombre_bd}"')
    finally:
        await conexion.close()

    url_prueba = TEST_POSTGRES_URL.rsplit("/", 1)[0] + f"/{nombre_bd}"

    _ejecutar_alembic(url_prueba, "upgrade", "head")
    engine = create_async_engine(url_prueba)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with session_factory() as session:
        session.add(
            Usuario(
                correo=ADMIN_CORREO,
                hash_password=hash_password(ADMIN_CONTRASENA),
                rol=RolUsuario.admin,
                estado=EstadoUsuario.activo,
            )
        )
        await session.commit()

    yield {"url": url_prueba, "sesion": session_factory, "engine": engine}

    await engine.dispose()
    conexion = await asyncpg.connect(servidor)
    try:
        await conexion.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            "WHERE datname = $1 AND pid <> pg_backend_pid()",
            nombre_bd,
        )
        await conexion.execute(f'DROP DATABASE "{nombre_bd}"')
    finally:
        await conexion.close()


@pytest_asyncio.fixture
async def pg_client(pg_dbs) -> AsyncGenerator[AsyncClient, None]:
    """Cliente HTTP con base PostgreSQL real migrada y un admin de prueba."""
    session_factory: async_sessionmaker[AsyncSession] = pg_dbs["sesion"]

    async def override_session():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http:
        yield http

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def pg_proxy_client(pg_dbs) -> AsyncGenerator[AsyncClient, None]:
    """Cliente ASGI detrás de un proxy confiable (el BFF de Next.js).

    El middleware de Uvicorn solo reemplaza la IP de conexión cuando el origen
    inmediato está en `trusted_hosts`; así se prueba que el BFF puede enviar
    `X-Forwarded-For` sin abrir la puerta a orígenes no confiables.
    """
    from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

    session_factory: async_sessionmaker[AsyncSession] = pg_dbs["sesion"]

    async def override_session():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session

    aplicacion = ProxyHeadersMiddleware(app, trusted_hosts="127.0.0.1")
    transport = ASGITransport(app=aplicacion)
    async with AsyncClient(transport=transport, base_url="http://bff") as http:
        yield http

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def pg_admin_headers(pg_client: AsyncClient) -> dict[str, str]:
    respuesta = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": ADMIN_CORREO, "contrasena": ADMIN_CONTRASENA},
    )
    assert respuesta.status_code == 200
    return {"Authorization": f"Bearer {respuesta.json()['access_token']}"}


@pytest_asyncio.fixture
async def pg_sesion(pg_dbs) -> async_sessionmaker[AsyncSession]:
    """Session factory directa para verificar la BD (bitácora, estados)."""
    return pg_dbs["sesion"]


# ------------------------------------------------------------------ MongoDB

@pytest_asyncio.fixture
async def mongo_db():
    """Base de datos MongoDB real, única por prueba, sin datos previos."""
    import pymongo

    cliente = pymongo.AsyncMongoClient(TEST_MONGO_URL, uuidRepresentation="standard")
    try:
        await cliente.admin.command("ping")
    except (pymongo.errors.PyMongoError, OSError):
        await cliente.close()
        pytest.skip("MongoDB no está disponible; levántalo con docker compose up -d")

    nombre_bd = f"nutrismart_test_{uuid.uuid4().hex[:12]}"
    db = cliente[nombre_bd]
    yield db
    await cliente.drop_database(nombre_bd)
    await cliente.close()


@pytest_asyncio.fixture
async def pg_mongo_client(
    pg_client: AsyncClient, mongo_db
) -> AsyncGenerator[AsyncClient, None]:
    """Cliente HTTP conectado a PostgreSQL y a MongoDB reales y efímeros."""
    from nutrismart_back.scripts.configurar_asistente import (
        configurar_colecciones_asistente,
    )
    from nutrismart_back.scripts.crear_coleccion_alimentos import configurar_coleccion

    app.dependency_overrides[get_mongo_database] = lambda: mongo_db
    await configurar_coleccion(mongo_db)
    await configurar_colecciones_asistente(mongo_db)
    yield pg_client
    app.dependency_overrides.pop(get_mongo_database, None)


# ------------------------------------------------------ SQLite (lógica pura)

@pytest_asyncio.fixture
async def client():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conexion:
        await conexion.run_sync(Base.metadata.create_all)

    async def override_session():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session

    async with session_factory() as session:
        session.add(
            Usuario(
                correo=ADMIN_CORREO,
                hash_password=hash_password(ADMIN_CONTRASENA),
                rol=RolUsuario.admin,
                estado=EstadoUsuario.activo,
            )
        )
        await session.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http:
        yield http

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest_asyncio.fixture
async def admin_headers(client: AsyncClient) -> dict[str, str]:
    respuesta = await client.post(
        "/api/v1/auth/login",
        json={"correo": ADMIN_CORREO, "contrasena": ADMIN_CONTRASENA},
    )
    assert respuesta.status_code == 200
    return {"Authorization": f"Bearer {respuesta.json()['access_token']}"}
