"""Evolución clínica del paciente (RF26).

Router delgado: delega en el servicio y exige rol de nutriólogo con vínculo
activo, igual que antropometría y laboratorios.
"""
from datetime import date

from fastapi import APIRouter, Depends, Query, Request

from nutrismart_back.core.deps import get_paciente_del_nutriologo, require_role
from nutrismart_back.models.pacientes import Paciente
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.schemas.evolucion import EvolucionRespuesta
from nutrismart_back.services.evolucion import EvolucionService

router = APIRouter(prefix="/pacientes", tags=["evolucion"])


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get(
    "/{paciente_id}/evolucion",
    response_model=EvolucionRespuesta,
    summary="Consultar la evolución clínica de un paciente propio",
    description=(
        "Series de antropometría y resultados de laboratorio agrupados por "
        "analito, en orden cronológico ascendente. Incluye el IMC calculado y "
        "la marca de referencia de cada punto; no agrega categorías clínicas."
    ),
)
async def consultar_evolucion(
    request: Request,
    desde: date | None = Query(None),
    hasta: date | None = Query(None),
    user: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: EvolucionService = Depends(),
) -> EvolucionRespuesta:
    return await service.consultar(
        user,
        paciente,
        desde=desde,
        hasta=hasta,
        ip=_ip(request),
    )
