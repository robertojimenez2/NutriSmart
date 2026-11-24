"""Catálogo de alimentos en MongoDB (RF17-RF19)."""
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request, Response, status

from nutrismart_back.core.deps import require_role
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.schemas.alimentos import (
    AlimentoActualizar,
    AlimentoCrear,
    AlimentoRespuesta,
)
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.services.alimentos import AlimentoService

router = APIRouter(prefix="/alimentos", tags=["alimentos"])


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("", response_model=Page[AlimentoRespuesta], summary="Listar alimentos accesibles")
async def listar_alimentos(
    q: str | None = Query(None, max_length=120),
    grupo: str | None = Query(None, max_length=80),
    fuente: Literal["usda", "smae", "bam"] | None = Query(None),
    alcance: str | None = Query(None, pattern="^(global|propios)$"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    usuario: Usuario = Depends(require_role("nutriologo", "admin")),
    service: AlimentoService = Depends(),
) -> Page[AlimentoRespuesta]:
    return await service.listar(
        usuario,
        q=q,
        grupo=grupo,
        fuente=fuente,
        alcance=alcance,
        page=page,
        size=size,
    )


@router.get("/grupos", response_model=list[str], summary="Listar grupos disponibles")
async def listar_grupos(
    usuario: Usuario = Depends(require_role("nutriologo", "admin")),
    service: AlimentoService = Depends(),
) -> list[str]:
    return await service.grupos(usuario)


@router.post(
    "",
    response_model=AlimentoRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Crear alimento propio o global",
)
async def crear_alimento(
    data: AlimentoCrear,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo", "admin")),
    service: AlimentoService = Depends(),
) -> AlimentoRespuesta:
    return await service.crear(usuario, data, ip=_ip(request))


@router.get(
    "/{alimento_id}",
    response_model=AlimentoRespuesta,
    summary="Consultar un alimento accesible",
)
async def obtener_alimento(
    alimento_id: str,
    usuario: Usuario = Depends(require_role("nutriologo", "admin")),
    service: AlimentoService = Depends(),
) -> AlimentoRespuesta:
    return await service.obtener(usuario, alimento_id)


@router.patch(
    "/{alimento_id}",
    response_model=AlimentoRespuesta,
    summary="Actualizar un alimento propio o global",
)
async def actualizar_alimento(
    alimento_id: str,
    data: AlimentoActualizar,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo", "admin")),
    service: AlimentoService = Depends(),
) -> AlimentoRespuesta:
    return await service.actualizar(usuario, alimento_id, data, ip=_ip(request))


@router.delete(
    "/{alimento_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Desactivar lógicamente un alimento",
)
async def eliminar_alimento(
    alimento_id: str,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo", "admin")),
    service: AlimentoService = Depends(),
) -> Response:
    await service.eliminar(usuario, alimento_id, ip=_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
