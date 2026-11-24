"""Worker ARQ para procesar importaciones de menús (RF29)."""
from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

from nutrismart_back.core.cola import configuracion_redis
from nutrismart_back.core.config import settings
from nutrismart_back.db.mongo import db
from nutrismart_back.db.postgres import SessionLocal
from nutrismart_back.repositories.alimentos import AlimentoRepository
from nutrismart_back.repositories.bitacora import BitacoraRepository
from nutrismart_back.repositories.importaciones import ImportacionRepository
from nutrismart_back.repositories.menus import MenuRepository
from nutrismart_back.repositories.nutriologos import NutriologoRepository
from nutrismart_back.repositories.usuarios import UsuarioRepository
from nutrismart_back.scripts.crear_coleccion_alimentos import configurar_coleccion
from nutrismart_back.services.alimentos import AlimentoService
from nutrismart_back.services.bitacora import BitacoraService
from nutrismart_back.services.importaciones import ImportacionService

logger = logging.getLogger(__name__)


async def iniciar_worker(_: dict[str, Any]) -> None:
    settings.validar_inicio()
    await configurar_coleccion(db)


async def procesar_importacion(_: dict[str, Any], importacion_id: str) -> None:
    async with SessionLocal() as session:
        bitacora = BitacoraService(BitacoraRepository(session))
        alimentos = AlimentoService(AlimentoRepository(db["alimentos"]), bitacora)
        service = ImportacionService(
            repo=ImportacionRepository(session),
            menus=MenuRepository(session),
            usuarios=UsuarioRepository(session),
            nutriologos=NutriologoRepository(session),
            alimentos=alimentos,
            bitacora=bitacora,
        )
        await service.procesar(UUID(importacion_id))
        logger.info("Importación %s procesada", importacion_id)


class WorkerSettings:
    functions = [procesar_importacion]
    redis_settings = configuracion_redis()
    on_startup = iniciar_worker
    max_tries = 1
    job_timeout = 300
    keep_result = 3600
    health_check_interval = 30
