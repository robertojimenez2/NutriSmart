"""Punto de entrada de NutriSmart (FastAPI)."""
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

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
from nutrismart_back.core.middleware import SeguridadHTTPMiddleware
from nutrismart_back.db.mongo import db
from nutrismart_back.scripts.configurar_asistente import configurar_colecciones_asistente
from nutrismart_back.scripts.crear_coleccion_alimentos import configurar_coleccion

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.validar_inicio()
    await configurar_coleccion(db)
    await configurar_colecciones_asistente(db)
    logger.info("Configuración de inicio validada para entorno %s", settings.app_env)
    logger.info("Colecciones e índices de MongoDB asegurados")
    yield


app = FastAPI(title="NutriSmart API", version="0.1.0", lifespan=lifespan)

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
    production=settings.app_env == "production",
)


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
