"""Recursos del nutriólogo: perfil y solicitudes de cambio (RF06, RF08)."""
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status

from nutrismart_back.core.deps import require_role
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.schemas.nutriologos import (
    NutriologoContactoActualizar,
    NutriologoRespuesta,
    SolicitudCambioCrear,
    SolicitudCambioRespuesta,
)
from nutrismart_back.services.nutriologos import NutriologoService

router = APIRouter(prefix="/nutriologo", tags=["nutriologo"])


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get(
    "/perfil",
    response_model=NutriologoRespuesta,
    summary="Consultar mi perfil de nutriólogo",
)
async def obtener_perfil(
    user: Usuario = Depends(require_role("nutriologo")),
    service: NutriologoService = Depends(),
) -> NutriologoRespuesta:
    return await service.obtener_perfil(user)


@router.patch(
    "/perfil",
    response_model=NutriologoRespuesta,
    summary="Actualizar datos de contacto",
    description="El correo y el teléfono se editan directamente; nombre y cédula requieren solicitud (RF08).",
)
async def actualizar_perfil(
    data: NutriologoContactoActualizar,
    request: Request,
    user: Usuario = Depends(require_role("nutriologo")),
    service: NutriologoService = Depends(),
) -> NutriologoRespuesta:
    return await service.actualizar_contacto(user, data, ip=_ip(request))


@router.post(
    "/solicitudes-cambio",
    response_model=SolicitudCambioRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Solicitar cambio de datos de identidad",
    description="Solicita al administrador modificar nombre, apellidos o cédula profesional (RF06).",
)
async def crear_solicitud_cambio(
    data: SolicitudCambioCrear,
    request: Request,
    user: Usuario = Depends(require_role("nutriologo")),
    service: NutriologoService = Depends(),
) -> SolicitudCambioRespuesta:
    return await service.crear_solicitud(user, data, ip=_ip(request))


@router.get(
    "/solicitudes-cambio",
    response_model=Page[SolicitudCambioRespuesta],
    summary="Listar mis solicitudes de cambio",
)
async def listar_solicitudes_cambio(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    user: Usuario = Depends(require_role("nutriologo")),
    service: NutriologoService = Depends(),
) -> Page[SolicitudCambioRespuesta]:
    return await service.listar_solicitudes(user, page, size)


@router.get(
    "/solicitudes-cambio/{solicitud_id}",
    response_model=SolicitudCambioRespuesta,
    summary="Consultar una solicitud de cambio",
)
async def obtener_solicitud_cambio(
    solicitud_id: UUID,
    user: Usuario = Depends(require_role("nutriologo")),
    service: NutriologoService = Depends(),
) -> SolicitudCambioRespuesta:
    return await service.obtener_solicitud(user, solicitud_id)


@router.delete(
    "/solicitudes-cambio/{solicitud_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cancelar una solicitud de cambio pendiente",
)
async def cancelar_solicitud_cambio(
    solicitud_id: UUID,
    request: Request,
    user: Usuario = Depends(require_role("nutriologo")),
    service: NutriologoService = Depends(),
) -> Response:
    await service.cancelar_solicitud(user, solicitud_id, ip=_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
