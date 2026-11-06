"""Invitaciones y vínculo nutriólogo-paciente (RF11-RF13)."""
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status

from nutrismart_back.core.deps import require_role
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.schemas.invitaciones import (
    InvitacionCrear,
    InvitacionRespuesta,
    InvitacionValidada,
)
from nutrismart_back.services.invitaciones import InvitacionService

router = APIRouter(prefix="/invitaciones", tags=["invitaciones"])


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post(
    "",
    response_model=InvitacionRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Invitar a un paciente",
    description="Crea una invitación de un solo uso. El token se devuelve una única vez (RF11).",
)
async def crear_invitacion(
    data: InvitacionCrear,
    request: Request,
    user: Usuario = Depends(require_role("nutriologo")),
    service: InvitacionService = Depends(),
) -> InvitacionRespuesta:
    return await service.crear(user, data, ip=_ip(request))


@router.get(
    "",
    response_model=Page[InvitacionRespuesta],
    summary="Listar mis invitaciones",
)
async def listar_invitaciones(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    user: Usuario = Depends(require_role("nutriologo")),
    service: InvitacionService = Depends(),
) -> Page[InvitacionRespuesta]:
    return await service.listar(user, page=page, size=size)


@router.get(
    "/validar/{token}",
    response_model=InvitacionValidada,
    summary="Validar una invitación",
    description="Endpoint público para que el paciente verifique el token antes de registrarse.",
)
async def validar_invitacion(
    token: str,
    service: InvitacionService = Depends(),
) -> InvitacionValidada:
    return await service.validar(token)


@router.delete(
    "/{invitacion_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cancelar una invitación pendiente",
)
async def cancelar_invitacion(
    invitacion_id: UUID,
    request: Request,
    user: Usuario = Depends(require_role("nutriologo")),
    service: InvitacionService = Depends(),
) -> Response:
    await service.cancelar(user, invitacion_id, ip=_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
