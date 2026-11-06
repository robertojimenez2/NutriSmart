"""Administración: altas, suspensión, solicitudes de cambio y catálogo global (RF04, RF07, RF10, RF19)."""
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status

from nutrismart_back.core.deps import require_role
from nutrismart_back.models.nutriologos import EstadoSolicitud
from nutrismart_back.models.usuarios import EstadoUsuario, Usuario
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.schemas.nutriologos import (
    NutriologoAdminActualizar,
    NutriologoRespuesta,
    RechazoRequest,
    SolicitudCambioRespuesta,
)
from nutrismart_back.services.admin import AdminService

router = APIRouter(prefix="/admin", tags=["admin"])


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get(
    "/nutriologos",
    response_model=Page[NutriologoRespuesta],
    summary="Listar nutriólogos",
    description="Lista paginada con filtro opcional por estado y búsqueda por nombre, apellidos o correo.",
)
async def listar_nutriologos(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    estado: EstadoUsuario | None = Query(None),
    busqueda: str | None = Query(None, max_length=120),
    user: Usuario = Depends(require_role("admin")),
    service: AdminService = Depends(),
) -> Page[NutriologoRespuesta]:
    return await service.listar_nutriologos(
        page=page, size=size, estado=estado, busqueda=busqueda
    )


@router.get(
    "/nutriologos/{nutriologo_id}",
    response_model=NutriologoRespuesta,
    summary="Consultar un nutriólogo",
)
async def obtener_nutriologo(
    nutriologo_id: UUID,
    user: Usuario = Depends(require_role("admin")),
    service: AdminService = Depends(),
) -> NutriologoRespuesta:
    return await service.obtener_nutriologo(nutriologo_id)


@router.patch(
    "/nutriologos/{nutriologo_id}",
    response_model=NutriologoRespuesta,
    summary="Actualizar datos de un nutriólogo",
)
async def actualizar_nutriologo(
    nutriologo_id: UUID,
    data: NutriologoAdminActualizar,
    request: Request,
    user: Usuario = Depends(require_role("admin")),
    service: AdminService = Depends(),
) -> NutriologoRespuesta:
    return await service.actualizar_nutriologo(
        nutriologo_id, data, user, ip=_ip(request)
    )


@router.delete(
    "/nutriologos/{nutriologo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Suspender un nutriólogo (baja lógica)",
)
async def eliminar_nutriologo(
    nutriologo_id: UUID,
    request: Request,
    user: Usuario = Depends(require_role("admin")),
    service: AdminService = Depends(),
) -> Response:
    await service.suspender(nutriologo_id, user, ip=_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/nutriologos/{nutriologo_id}/aprobar",
    response_model=NutriologoRespuesta,
    summary="Aprobar el alta de un nutriólogo",
    description="Activa la cuenta para que el nutriólogo pueda operar (RF04).",
)
async def aprobar_nutriologo(
    nutriologo_id: UUID,
    request: Request,
    user: Usuario = Depends(require_role("admin")),
    service: AdminService = Depends(),
) -> NutriologoRespuesta:
    return await service.aprobar(nutriologo_id, user, ip=_ip(request))


@router.post(
    "/nutriologos/{nutriologo_id}/rechazar",
    response_model=NutriologoRespuesta,
    summary="Rechazar el alta de un nutriólogo",
    description="Rechaza el alta e indica el motivo (RF04).",
)
async def rechazar_nutriologo(
    nutriologo_id: UUID,
    data: RechazoRequest,
    request: Request,
    user: Usuario = Depends(require_role("admin")),
    service: AdminService = Depends(),
) -> NutriologoRespuesta:
    return await service.rechazar(nutriologo_id, data.motivo, user, ip=_ip(request))


@router.post(
    "/nutriologos/{nutriologo_id}/suspender",
    response_model=NutriologoRespuesta,
    summary="Suspender un nutriólogo",
    description="Suspende la cuenta y revoca sus sesiones (RF10).",
)
async def suspender_nutriologo(
    nutriologo_id: UUID,
    request: Request,
    user: Usuario = Depends(require_role("admin")),
    service: AdminService = Depends(),
) -> NutriologoRespuesta:
    return await service.suspender(nutriologo_id, user, ip=_ip(request))


@router.post(
    "/nutriologos/{nutriologo_id}/reactivar",
    response_model=NutriologoRespuesta,
    summary="Reactivar un nutriólogo",
)
async def reactivar_nutriologo(
    nutriologo_id: UUID,
    request: Request,
    user: Usuario = Depends(require_role("admin")),
    service: AdminService = Depends(),
) -> NutriologoRespuesta:
    return await service.reactivar(nutriologo_id, user, ip=_ip(request))


@router.get(
    "/solicitudes",
    response_model=Page[NutriologoRespuesta],
    summary="Listar solicitudes de alta pendientes",
    description="Cuentas de nutriólogos en estado pendiente de aprobación (RF04).",
)
async def listar_solicitudes_alta(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    user: Usuario = Depends(require_role("admin")),
    service: AdminService = Depends(),
) -> Page[NutriologoRespuesta]:
    return await service.listar_solicitudes_alta(page=page, size=size)


@router.get(
    "/solicitudes-cambio",
    response_model=Page[SolicitudCambioRespuesta],
    summary="Listar solicitudes de cambio de datos",
)
async def listar_solicitudes_cambio(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    estado: EstadoSolicitud | None = Query(None),
    user: Usuario = Depends(require_role("admin")),
    service: AdminService = Depends(),
) -> Page[SolicitudCambioRespuesta]:
    return await service.listar_solicitudes_cambio(page=page, size=size, estado=estado)


@router.get(
    "/solicitudes-cambio/{solicitud_id}",
    response_model=SolicitudCambioRespuesta,
    summary="Consultar una solicitud de cambio",
)
async def obtener_solicitud_cambio(
    solicitud_id: UUID,
    user: Usuario = Depends(require_role("admin")),
    service: AdminService = Depends(),
) -> SolicitudCambioRespuesta:
    return await service.obtener_solicitud_cambio(solicitud_id)


@router.post(
    "/solicitudes-cambio/{solicitud_id}/aprobar",
    response_model=SolicitudCambioRespuesta,
    summary="Aprobar una solicitud de cambio",
    description="Aplica los datos solicitados al perfil del nutriólogo (RF07).",
)
async def aprobar_solicitud_cambio(
    solicitud_id: UUID,
    request: Request,
    user: Usuario = Depends(require_role("admin")),
    service: AdminService = Depends(),
) -> SolicitudCambioRespuesta:
    return await service.aprobar_solicitud_cambio(
        solicitud_id, user, ip=_ip(request)
    )


@router.post(
    "/solicitudes-cambio/{solicitud_id}/rechazar",
    response_model=SolicitudCambioRespuesta,
    summary="Rechazar una solicitud de cambio",
)
async def rechazar_solicitud_cambio(
    solicitud_id: UUID,
    data: RechazoRequest,
    request: Request,
    user: Usuario = Depends(require_role("admin")),
    service: AdminService = Depends(),
) -> SolicitudCambioRespuesta:
    return await service.rechazar_solicitud_cambio(
        solicitud_id, data.motivo, user, ip=_ip(request)
    )
