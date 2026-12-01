"""Comprobaciones de salud de PostgreSQL, MongoDB y configuración."""
import pytest
from httpx import AsyncClient
from pymongo.errors import ServerSelectionTimeoutError
from sqlalchemy.exc import SQLAlchemyError

from nutrismart_back.core.config import Settings, settings
from nutrismart_back.core.deps import get_mongo_database
from nutrismart_back.db.postgres import get_session
from nutrismart_back.main import app
import nutrismart_back.main as main_module


async def test_health_confirma_postgres_y_mongo(pg_mongo_client: AsyncClient):
    respuesta = await pg_mongo_client.get("/api/v1/health")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "estado": "ok",
        "servicios": {"postgres": "ok", "mongo": "ok"},
    }


@pytest.mark.parametrize(
    "error",
    [SQLAlchemyError("fallo de prueba"), ConnectionRefusedError(111, "conexión rechazada")],
)
async def test_health_reporta_postgres_no_disponible(
    pg_mongo_client: AsyncClient, error: Exception
):
    class SesionNoDisponible:
        async def execute(self, _consulta):
            raise error

    async def get_sesion_fallida():
        return SesionNoDisponible()

    app.dependency_overrides[get_session] = get_sesion_fallida
    try:
        respuesta = await pg_mongo_client.get("/api/v1/health")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert respuesta.status_code == 503
    assert respuesta.json() == {
        "estado": "no_disponible",
        "servicios": {"postgres": "no_disponible", "mongo": "ok"},
    }


async def test_health_reporta_mongo_no_disponible(pg_mongo_client: AsyncClient):
    class BaseMongoNoDisponible:
        async def command(self, _comando):
            raise ServerSelectionTimeoutError("fallo de prueba")

    app.dependency_overrides[get_mongo_database] = lambda: BaseMongoNoDisponible()
    try:
        respuesta = await pg_mongo_client.get("/api/v1/health")
    finally:
        app.dependency_overrides.pop(get_mongo_database, None)

    assert respuesta.status_code == 503
    assert respuesta.json() == {
        "estado": "no_disponible",
        "servicios": {"postgres": "ok", "mongo": "no_disponible"},
    }


def test_configuracion_produccion_rechaza_secreto_conocido():
    config = Settings(
        _env_file=None,
        app_env="production",
        postgres_url="postgresql+asyncpg://user:pass@localhost/nutrismart",
        mongo_url="mongodb://localhost:27017",
        mongo_db="nutrismart",
        jwt_secret="cambia-esto-en-produccion-minimo-32-bytes",
        bff_shared_secret="b" * 32,
    )

    with pytest.raises(ValueError, match="JWT_SECRET debe cambiarse"):
        config.validar_inicio()


@pytest.mark.asyncio
async def test_lifespan_valida_configuracion_antes_de_arrancar(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret", "secreto-corto")

    with pytest.raises(ValueError, match="JWT_SECRET"):
        async with app.router.lifespan_context(app):
            pytest.fail("La aplicación no debe iniciar con un secreto débil")


@pytest.mark.asyncio
async def test_lifespan_inicia_y_configura_mongo_desde_cero(mongo_db, monkeypatch):
    monkeypatch.setattr(main_module, "db", mongo_db)

    assert await mongo_db.list_collection_names() == []
    async with app.router.lifespan_context(app):
        pass
    async with app.router.lifespan_context(app):
        pass

    indices = await mongo_db["alimentos"].index_information()
    assert {
        "ix_alimentos_texto",
        "ix_alimentos_propietario_estado_grupo",
        "uq_alimentos_fuente_externa",
    } <= indices.keys()


def test_configuracion_rechaza_uri_de_mongo_invalida():
    config = Settings(
        _env_file=None,
        postgres_url="postgresql+asyncpg://user:pass@localhost/nutrismart",
        mongo_url="http://localhost:27017",
        mongo_db="nutrismart",
        jwt_secret="s" * 32,
    )

    with pytest.raises(ValueError, match="MONGO_URL"):
        config.validar_inicio()


def test_configuracion_produccion_exige_aviso_aprobado():
    config = Settings(
        _env_file=None,
        app_env="production",
        postgres_url="postgresql+asyncpg://user:pass@localhost/nutrismart",
        mongo_url="mongodb://localhost:27017",
        mongo_db="nutrismart",
        jwt_secret="s" * 32,
        bff_shared_secret="b" * 32,
        email_sender="smtp",
        smtp_host="smtp.example",
        smtp_remitente="noreply@example",
        frontend_url="https://nutrismart.example",
        aviso_privacidad_version=None,
        aviso_privacidad_texto=None,
    )

    with pytest.raises(ValueError, match="aviso de privacidad"):
        config.validar_inicio()


@pytest.mark.parametrize(
    ("aviso_privacidad_demo", "aviso_privacidad_texto"),
    [
        (True, "Aviso de demostración para pruebas"),
        (False, "Aviso de privacidad SIN VALOR LEGAL"),
    ],
)
@pytest.mark.asyncio
async def test_lifespan_no_inicia_con_aviso_de_demostracion(
    monkeypatch, aviso_privacidad_demo, aviso_privacidad_texto
):
    config = Settings(
        _env_file=None,
        app_env="production",
        postgres_url=settings.postgres_url,
        mongo_url="mongodb://localhost:27017",
        mongo_db="nutrismart",
        jwt_secret="s" * 32,
        bff_shared_secret="b" * 32,
        aviso_privacidad_version="demo-v1",
        aviso_privacidad_texto=aviso_privacidad_texto,
        aviso_privacidad_demo=aviso_privacidad_demo,
        email_sender="smtp",
        smtp_host="smtp.example",
        smtp_remitente="noreply@example",
        frontend_url="https://nutrismart.example",
    )
    monkeypatch.setattr(main_module, "settings", config)

    with pytest.raises(ValueError, match="aviso de demostración"):
        async with app.router.lifespan_context(app):
            pytest.fail("La aplicación no debe iniciar con un aviso de demostración")


def test_produccion_rechaza_remitente_de_consola():
    config = Settings(
        _env_file=None,
        app_env="production",
        postgres_url="postgresql+asyncpg://test:test@localhost/nutrismart",
        mongo_url="mongodb://localhost:27017",
        mongo_db="nutrismart",
        jwt_secret="s" * 32,
        bff_shared_secret="b" * 32,
        aviso_privacidad_version="legal-v1",
        aviso_privacidad_texto="Aviso aprobado para esta prueba",
        email_sender="consola",
        frontend_url="https://nutrismart.example",
    )
    config.postgres_url = settings.postgres_url

    with pytest.raises(ValueError, match="EMAIL_SENDER debe ser smtp"):
        config.validar_inicio()


def test_staging_exige_bff_secret_y_permite_aviso_demo():
    config = Settings(
        _env_file=None,
        app_env="staging",
        postgres_url="postgresql+asyncpg://user:pass@localhost/nutrismart",
        mongo_url="mongodb://localhost:27017",
        mongo_db="nutrismart",
        jwt_secret="s" * 32,
        bff_shared_secret="b" * 32,
        aviso_privacidad_version="demo-v1",
        aviso_privacidad_texto="Aviso de demostración SIN VALOR LEGAL",
        aviso_privacidad_demo=True,
        email_sender="consola",
        allow_log_email=True,
        frontend_url="https://nutrismart.example",
        cors_origins=["https://nutrismart.example"],
    )

    config.validar_inicio()

    config.bff_shared_secret = None
    with pytest.raises(ValueError, match="BFF_SHARED_SECRET"):
        config.validar_inicio()


def test_postgres_url_normaliza_render_y_sslmode():
    config = Settings(
        _env_file=None,
        postgres_url=(
            "postgresql://user:pass@db.example:5432/nutrismart"
            "?sslmode=require&channel_binding=require"
        ),
        mongo_url="mongodb://localhost:27017",
        mongo_db="nutrismart",
        jwt_secret="s" * 32,
    )

    assert config.postgres_url == (
        "postgresql+asyncpg://user:pass@db.example:5432/nutrismart?ssl=require"
    )
    config.validar_inicio()


def test_cors_acepta_url_suelta_y_lista_separada_por_comas():
    suelta = Settings(_env_file=None, cors_origins="https://nutrismart.example")
    varias = Settings(
        _env_file=None,
        cors_origins="https://nutrismart.example, https://admin.example",
    )

    assert suelta.cors_origins == ["https://nutrismart.example"]
    assert varias.cors_origins == [
        "https://nutrismart.example",
        "https://admin.example",
    ]


def test_cors_desde_entorno_acepta_url_suelta(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://nutrismart.example")
    config = Settings(_env_file=None)

    assert config.cors_origins == ["https://nutrismart.example"]
