"""Pacientes vistos por el nutriólogo (RF14) y vista propia del paciente (RF16, RF24)."""
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status

from nutrismart_back.core.deps import (
    get_paciente_actual,
    get_paciente_del_nutriologo,
    require_role,
)
from nutrismart_back.models.pacientes import Paciente
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.schemas.consentimientos import (
    AvisoPrivacidadRespuesta,
    ConsentimientoAceptar,
    ConsentimientoRespuesta,
)
from nutrismart_back.schemas.pacientes import (
    PacienteActualizar,
    PacientePropioActualizar,
    PacienteRespuesta,
    VinculoRespuesta,
)
from nutrismart_back.services.pacientes import PacienteService
from nutrismart_back.services.consentimientos import ConsentimientoService

router = APIRouter(prefix="/pacientes", tags=["pacientes"])


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get(
    "",
    response_model=Page[PacienteRespuesta],
    summary="Listar mis pacientes vinculados",
    description="Solo devuelve pacientes propios con vínculo activo (RNF03).",
)
async def listar_pacientes(
    request: Request,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    busqueda: str | None = Query(None, max_length=120),
    user: Usuario = Depends(require_role("nutriologo")),
    service: PacienteService = Depends(),
) -> Page[PacienteRespuesta]:
    return await service.listar(
        user, page=page, size=size, busqueda=busqueda, ip=_ip(request)
    )


@router.get(
    "/me",
    response_model=PacienteRespuesta,
    summary="Consultar mi perfil de paciente",
)
async def mi_perfil(
    request: Request,
    user: Usuario = Depends(require_role("paciente")),
    paciente: Paciente = Depends(get_paciente_actual),
    service: PacienteService = Depends(),
) -> PacienteRespuesta:
    return await service.mi_perfil(user, paciente, ip=_ip(request))


@router.patch(
    "/me",
    response_model=PacienteRespuesta,
    summary="Actualizar mi información personal básica",
    description="El paciente solo puede modificar sus datos personales básicos (RF16).",
)
async def actualizar_mi_perfil(
    data: PacientePropioActualizar,
    request: Request,
    user: Usuario = Depends(require_role("paciente")),
    paciente: Paciente = Depends(get_paciente_actual),
    service: PacienteService = Depends(),
) -> PacienteRespuesta:
    return await service.actualizar_mi_perfil(user, paciente, data, ip=_ip(request))


@router.get(
    "/me/vinculo",
    response_model=VinculoRespuesta,
    summary="Consultar mi vínculo con el nutriólogo",
)
async def mi_vinculo(
    request: Request,
    user: Usuario = Depends(require_role("paciente")),
    paciente: Paciente = Depends(get_paciente_actual),
    service: PacienteService = Depends(),
) -> VinculoRespuesta:
    return await service.mi_vinculo(user, paciente, ip=_ip(request))


@router.post(
    "/me/vinculo/aceptar",
    response_model=PacienteRespuesta,
    summary="Aceptar el vínculo con mi nutriólogo",
    description=(
        "Activa el vínculo solo con mayoría de edad y aceptación expresa de la versión "
        "vigente del aviso de privacidad y del tratamiento de datos sensibles (RF12, RF13)."
    ),
)
async def aceptar_vinculo(
    data: ConsentimientoAceptar,
    request: Request,
    user: Usuario = Depends(require_role("paciente")),
    paciente: Paciente = Depends(get_paciente_actual),
    service: ConsentimientoService = Depends(),
) -> PacienteRespuesta:
    return await service.aceptar_vinculo(user, paciente, data, ip=_ip(request))


@router.get(
    "/me/consentimientos/aviso-vigente",
    response_model=AvisoPrivacidadRespuesta,
    summary="Consultar el aviso de privacidad vigente",
)
async def aviso_privacidad_vigente(
    _: Usuario = Depends(require_role("paciente")),
    service: ConsentimientoService = Depends(),
) -> AvisoPrivacidadRespuesta:
    return service.aviso_vigente()


@router.get(
    "/me/consentimientos",
    response_model=list[ConsentimientoRespuesta],
    summary="Consultar mi historial de consentimientos",
)
async def listar_consentimientos(
    request: Request,
    user: Usuario = Depends(require_role("paciente")),
    paciente: Paciente = Depends(get_paciente_actual),
    service: ConsentimientoService = Depends(),
) -> list[ConsentimientoRespuesta]:
    return await service.listar(user, paciente, ip=_ip(request))


@router.post(
    "/me/consentimientos/{consentimiento_id}/revocar",
    response_model=ConsentimientoRespuesta,
    summary="Revocar mi consentimiento",
    description="Revoca el consentimiento y el vínculo; el nutriólogo pierde acceso clínico.",
)
async def revocar_consentimiento(
    consentimiento_id: UUID,
    request: Request,
    user: Usuario = Depends(require_role("paciente")),
    paciente: Paciente = Depends(get_paciente_actual),
    service: ConsentimientoService = Depends(),
) -> ConsentimientoRespuesta:
    return await service.revocar(
        user, paciente, consentimiento_id, ip=_ip(request)
    )


@router.post(
    "/me/vinculo/revocar",
    response_model=PacienteRespuesta,
    summary="Revocar el vínculo con mi nutriólogo",
    description="Al revocar, el nutriólogo pierde acceso de inmediato (RNF12).",
)
async def revocar_vinculo(
    request: Request,
    user: Usuario = Depends(require_role("paciente")),
    paciente: Paciente = Depends(get_paciente_actual),
    service: PacienteService = Depends(),
) -> PacienteRespuesta:
    return await service.revocar_vinculo(user, paciente, ip=_ip(request))


@router.get(
    "/{paciente_id}",
    response_model=PacienteRespuesta,
    summary="Consultar un paciente propio",
)
async def obtener_paciente(
    request: Request,
    user: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: PacienteService = Depends(),
) -> PacienteRespuesta:
    return await service.obtener(user, paciente, ip=_ip(request))


@router.patch(
    "/{paciente_id}",
    response_model=PacienteRespuesta,
    summary="Actualizar datos generales de un paciente propio",
)
async def actualizar_paciente(
    data: PacienteActualizar,
    request: Request,
    user: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: PacienteService = Depends(),
) -> PacienteRespuesta:
    return await service.actualizar(user, paciente, data, ip=_ip(request))


@router.delete(
    "/{paciente_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revocar el vínculo con un paciente",
    description="No borra datos clínicos: revoca el vínculo y el nutriólogo pierde acceso (RNF12).",
)
async def eliminar_paciente(
    request: Request,
    user: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: PacienteService = Depends(),
) -> Response:
    await service.eliminar(user, paciente, ip=_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
