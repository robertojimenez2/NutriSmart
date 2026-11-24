"""Cola de trabajos en segundo plano (ARQ + Redis)."""
from __future__ import annotations

from uuid import UUID

from arq.connections import ArqRedis, RedisSettings, create_pool
from redis.exceptions import RedisError

from nutrismart_back.core.config import settings
from nutrismart_back.core.exceptions import ServicioNoDisponible

NOMBRE_FUNCION_IMPORTACION = "procesar_importacion"


def configuracion_redis() -> RedisSettings:
    return RedisSettings.from_dsn(settings.redis_url)


async def encolar_importacion(importacion_id: UUID) -> None:
    """Encola el procesamiento; si Redis no responde la API devuelve 503."""
    cola: ArqRedis | None = None
    try:
        cola = await create_pool(configuracion_redis())
        await cola.enqueue_job(
            NOMBRE_FUNCION_IMPORTACION,
            str(importacion_id),
            _job_id=f"importacion:{importacion_id}",
        )
    except (OSError, RedisError) as exc:
        raise ServicioNoDisponible(
            "No se pudo iniciar el procesamiento de la importación. "
            "Intenta de nuevo en unos minutos."
        ) from exc
    finally:
        if cola is not None:
            await cola.aclose()
