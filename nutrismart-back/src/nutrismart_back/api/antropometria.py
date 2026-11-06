"""Antropometría anidada en pacientes (RF14). Sub-router con prefijo /pacientes.

Router delgado: valida la entrada, aplica dependencias de rol y delega en el
servicio. El acceso a datos de un paciente exige vínculo activo (RNF03).
"""
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status

from nutrismart_back.core.deps import get_paciente_del_nutriologo, require_role
from nutrismart_back.models.pacientes import Paciente
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.schemas.antropometria import (
    AntropometriaActualizar,
    AntropometriaRegistrar,
    AntropometriaRespuesta,
)
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.services.antropometria import AntropometriaService

router = APIRouter(prefix="/pacientes", tags=["antropometria"])


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get(
    "/{paciente_id}/antropometria",
    response_model=Page[AntropometriaRespuesta],
    summary="Listar antropometría de un paciente propio",
    description="Ordenado por fecha descendente e incluye el IMC calculado (RF14).",
)
async def listar_antropometria(
    request: Request,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    user: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: AntropometriaService = Depends(),
) -> Page[AntropometriaRespuesta]:
    return await service.listar(user, paciente, page=page, size=size, ip=_ip(request))


@router.post(
    "/{paciente_id}/antropometria",
    response_model=AntropometriaRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar antropometría de un paciente propio",
    description="Peso y talla obligatorios; el IMC se calcula, nunca se guarda (RF14).",
)
async def registrar_antropometria(
    data: AntropometriaRegistrar,
    request: Request,
    user: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: AntropometriaService = Depends(),
) -> AntropometriaRespuesta:
    return await service.registrar(user, paciente, data, ip=_ip(request))


@router.patch(
    "/{paciente_id}/antropometria/{registro_id}",
    response_model=AntropometriaRespuesta,
    summary="Corregir un registro antropométrico (RF15)",
)
async def actualizar_antropometria(
    registro_id: UUID,
    data: AntropometriaActualizar,
    request: Request,
    user: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: AntropometriaService = Depends(),
) -> AntropometriaRespuesta:
    return await service.actualizar(user, paciente, registro_id, data, ip=_ip(request))


@router.delete(
    "/{paciente_id}/antropometria/{registro_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar un registro antropométrico (baja lógica)",
)
async def eliminar_antropometria(
    registro_id: UUID,
    request: Request,
    user: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: AntropometriaService = Depends(),
) -> Response:
    await service.eliminar(user, paciente, registro_id, ip=_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
