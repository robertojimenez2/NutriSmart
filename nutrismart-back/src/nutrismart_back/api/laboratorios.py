"""Laboratorios anidados en pacientes (RF15). Sub-router con prefijo /pacientes.

Router delgado: valida la entrada, aplica dependencias de rol y delega en el
servicio. El acceso a datos de un paciente exige vínculo activo (RNF03).
"""
from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status

from nutrismart_back.core.deps import get_paciente_del_nutriologo, require_role
from nutrismart_back.models.pacientes import Paciente
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.schemas.laboratorios import (
    LaboratorioActualizar,
    LaboratorioRegistrar,
    LaboratorioRespuesta,
    LaboratorioResumenRespuesta,
)
from nutrismart_back.services.laboratorios import LaboratorioService

router = APIRouter(prefix="/pacientes", tags=["laboratorios"])


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get(
    "/{paciente_id}/laboratorios",
    response_model=Page[LaboratorioResumenRespuesta],
    summary="Listar estudios de laboratorio de un paciente propio",
    description=(
        "Paginado por fecha descendente. Filtros: `analito` (clave), "
        "`desde` y `hasta` (fechas del estudio)."
    ),
)
async def listar_laboratorios(
    request: Request,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    analito: str | None = Query(None, max_length=50),
    desde: date | None = Query(None),
    hasta: date | None = Query(None),
    user: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: LaboratorioService = Depends(),
) -> Page[LaboratorioResumenRespuesta]:
    return await service.listar(
        user, paciente, page=page, size=size, analito=analito, desde=desde, hasta=hasta,
        ip=_ip(request),
    )


@router.post(
    "/{paciente_id}/laboratorios",
    response_model=LaboratorioRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar un estudio de laboratorio con N resultados",
    description=(
        "Atómico: si un resultado es inválido (analito inexistente, unidad "
        "distinta o valor implausible) no se guarda ninguno (RNF17, RNF18)."
    ),
)
async def registrar_laboratorio(
    data: LaboratorioRegistrar,
    request: Request,
    user: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: LaboratorioService = Depends(),
) -> LaboratorioRespuesta:
    return await service.registrar(user, paciente, data, ip=_ip(request))


@router.get(
    "/{paciente_id}/laboratorios/{laboratorio_id}",
    response_model=LaboratorioRespuesta,
    summary="Consultar un estudio con sus resultados",
    description=(
        "Cada resultado incluye `fuera_de_referencia`; los valores fuera del "
        "rango de referencia se guardan, nunca se rechazan."
    ),
)
async def obtener_laboratorio(
    laboratorio_id: UUID,
    request: Request,
    user: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: LaboratorioService = Depends(),
) -> LaboratorioRespuesta:
    return await service.obtener(user, paciente, laboratorio_id, ip=_ip(request))


@router.patch(
    "/{paciente_id}/laboratorios/{laboratorio_id}",
    response_model=LaboratorioRespuesta,
    summary="Corregir un estudio (fecha, notas o resultados)",
    description=(
        "Si se envían `resultados` sustituyen el set completo, con validación "
        "atómica. `notas: null` borra las notas (RF15)."
    ),
)
async def actualizar_laboratorio(
    laboratorio_id: UUID,
    data: LaboratorioActualizar,
    request: Request,
    user: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: LaboratorioService = Depends(),
) -> LaboratorioRespuesta:
    return await service.actualizar(user, paciente, laboratorio_id, data, ip=_ip(request))


@router.delete(
    "/{paciente_id}/laboratorios/{laboratorio_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar un estudio de laboratorio (baja lógica)",
)
async def eliminar_laboratorio(
    laboratorio_id: UUID,
    request: Request,
    user: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: LaboratorioService = Depends(),
) -> Response:
    await service.eliminar(user, paciente, laboratorio_id, ip=_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
