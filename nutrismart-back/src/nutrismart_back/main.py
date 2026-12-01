"""Punto de entrada de NutriSmart (FastAPI)."""
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

from nutrismart_back.api import (
    admin,
    alimentos,
    asistente,
    analitos,
    antropometria,
    auth,
    calculos,
    evolucion,
    health,
    importaciones,
    invitaciones,
    laboratorios,
    menus,
    nutriologo,
    paciente,
    restricciones,
)
from nutrismart_back.core.config import settings
from nutrismart_back.core.exceptions import NutriSmartError
from nutrismart_back.core.middleware import (
    IPConfiableMiddleware,
    SeguridadHTTPMiddleware,
)
from nutrismart_back.db.mongo import db
from nutrismart_back.scripts.configurar_asistente import configurar_colecciones_asistente
from nutrismart_back.scripts.crear_coleccion_alimentos import configurar_coleccion

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.validar_inicio()
    try:
        await configurar_coleccion(db)
        await configurar_colecciones_asistente(db)
        logger.info("Colecciones e índices de MongoDB asegurados")
    except PyMongoError:
        logger.exception(
            "No se pudieron asegurar las colecciones de MongoDB; "
            "la API seguirá en pie y /health reportará el fallo"
        )
    if settings.allow_log_email:
        logger.warning(
            "ALLOW_LOG_EMAIL=true: los enlaces de recuperación pueden aparecer "
            "en los logs de Render; úsalo solo en staging con datos ficticios"
        )
    logger.info("Configuración de inicio validada para entorno %s", settings.app_env)
    yield


entorno_estricto = settings.app_env in {"staging", "production"}
app = FastAPI(
    title="NutriSmart API",
    version="0.1.0",
    lifespan=lifespan,
    docs_url=None if entorno_estricto else "/docs",
    redoc_url=None if entorno_estricto else "/redoc",
    openapi_url=None if entorno_estricto else "/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(
    SeguridadHTTPMiddleware,
    max_body_bytes=settings.request_body_max_bytes,
    production=entorno_estricto,
)
app.add_middleware(IPConfiableMiddleware)


@app.exception_handler(NutriSmartError)
async def manejar_error_dominio(_: Request, exc: NutriSmartError) -> JSONResponse:
    headers = (
        {"Retry-After": str(exc.retry_after)}
        if exc.retry_after is not None
        else None
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.mensaje},
        headers=headers,
    )

API_PREFIX = "/api/v1"
for modulo in (health, auth, admin, invitaciones, nutriologo):
    app.include_router(modulo.router, prefix=API_PREFIX)

app.include_router(menus.paciente_router, prefix=API_PREFIX)
app.include_router(menus.comidas_router, prefix=API_PREFIX)
for modulo in (
    paciente,
    restricciones,
    analitos,
    antropometria,
    laboratorios,
    evolucion,
    alimentos,
    menus,
    importaciones,
    calculos,
    asistente,
):
    app.include_router(modulo.router, prefix=API_PREFIX)
