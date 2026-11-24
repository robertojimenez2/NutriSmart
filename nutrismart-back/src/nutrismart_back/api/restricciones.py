"""Restricciones nutrimentales configurables por paciente (RF27)."""
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response, status

from nutrismart_back.core.deps import get_paciente_del_nutriologo, require_role
from nutrismart_back.models.pacientes import Paciente
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.schemas.restricciones import (
    RestriccionActualizar,
    RestriccionCrear,
    RestriccionRespuesta,
)
from nutrismart_back.services.restricciones import RestriccionService

router = APIRouter(prefix="/pacientes", tags=["restricciones"])


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get(
    "/{paciente_id}/restricciones",
    response_model=list[RestriccionRespuesta],
    summary="Consultar restricciones de un paciente propio",
)
async def listar_restricciones(
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: RestriccionService = Depends(),
) -> list[RestriccionRespuesta]:
    return await service.listar(usuario, paciente, ip=_ip(request))


@router.post(
    "/{paciente_id}/restricciones",
    response_model=RestriccionRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Configurar una restricción nutrimental",
)
async def crear_restriccion(
    data: RestriccionCrear,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: RestriccionService = Depends(),
) -> RestriccionRespuesta:
    return await service.crear(usuario, paciente, data, ip=_ip(request))


@router.patch(
    "/{paciente_id}/restricciones/{restriccion_id}",
    response_model=RestriccionRespuesta,
    summary="Actualizar una restricción nutrimental",
)
async def actualizar_restriccion(
    restriccion_id: UUID,
    data: RestriccionActualizar,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: RestriccionService = Depends(),
) -> RestriccionRespuesta:
    return await service.actualizar(
        usuario, paciente, restriccion_id, data, ip=_ip(request)
    )


@router.delete(
    "/{paciente_id}/restricciones/{restriccion_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar una restricción nutrimental",
)
async def eliminar_restriccion(
    restriccion_id: UUID,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: RestriccionService = Depends(),
) -> Response:
    await service.eliminar(
        usuario, paciente, restriccion_id, ip=_ip(request)
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
