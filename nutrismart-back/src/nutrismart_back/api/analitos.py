"""Catálogo de analitos (RF15). Roles: nutriólogo y admin.

El admin puede consultar el catálogo pero NO los datos clínicos: aquí solo se
expone la referencia de claves, unidades y rangos.
"""
from fastapi import APIRouter, Depends, Query

from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.core.deps import require_role
from nutrismart_back.schemas.analitos import AnalitoRespuesta
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.services.analitos import AnalitoService

router = APIRouter(prefix="/analitos", tags=["analitos"])


@router.get(
    "",
    response_model=Page[AnalitoRespuesta],
    summary="Listar el catálogo de analitos activos",
    description="Catálogo con clave, unidad y rangos. `ref_min`/`ref_max` pueden ser null.",
)
async def listar_analitos(
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=100),
    user: Usuario = Depends(require_role("nutriologo", "admin")),
    service: AnalitoService = Depends(),
) -> Page[AnalitoRespuesta]:
    return await service.listar(page=page, size=size)
