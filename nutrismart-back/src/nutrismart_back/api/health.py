"""Verificación de salud del servicio."""
import logging

from fastapi import APIRouter, Depends, Response, status
from pymongo.errors import PyMongoError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from nutrismart_back.core.deps import get_mongo_database
from nutrismart_back.db.postgres import get_session
from pymongo.asynchronous.database import AsyncDatabase


logger = logging.getLogger(__name__)
router = APIRouter(tags=["sistema"])


@router.get(
    "/health",
    summary="Estado del servicio y sus bases de datos",
    responses={503: {"description": "Una o más bases de datos no están disponibles"}},
)
async def health(
    response: Response,
    session: AsyncSession = Depends(get_session),
    database: AsyncDatabase = Depends(get_mongo_database),
) -> dict[str, object]:
    servicios = {"postgres": "ok", "mongo": "ok"}
    try:
        await session.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError):
        logger.exception("La verificación de PostgreSQL falló")
        servicios["postgres"] = "no_disponible"

    try:
        await database.command("ping")
    except (PyMongoError, OSError):
        logger.exception("La verificación de MongoDB falló")
        servicios["mongo"] = "no_disponible"

    saludable = all(estado == "ok" for estado in servicios.values())
    if not saludable:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {
        "estado": "ok" if saludable else "no_disponible",
        "servicios": servicios,
    }
