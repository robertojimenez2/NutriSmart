"""Asistente de IA: conversaciones, propuestas y memoria (RF28)."""
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status

from nutrismart_back.core.deps import require_role
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.schemas.asistente import (
    ConversacionCrear,
    ConversacionResumen,
    ConversacionRespuesta,
    DecisionPropuesta,
    EnvioMensajeRespuesta,
    EstadoPropuesta,
    MemoriaActualizar,
    MemoriaCrear,
    MemoriaRespuesta,
    MensajeCrear,
    PropuestaResumen,
    PropuestaRespuesta,
)
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.services.asistente import AsistenteService
from nutrismart_back.services.asistente_llm import ProveedorLLM, get_proveedor_llm

router = APIRouter(prefix="/asistente", tags=["asistente"])


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get(
    "/conversaciones",
    response_model=Page[ConversacionResumen],
    summary="Listar mis conversaciones con el asistente",
)
async def listar_conversaciones(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    paciente_id: UUID | None = Query(default=None),
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: AsistenteService = Depends(),
) -> Page[ConversacionResumen]:
    return await service.listar_conversaciones(
        usuario, page=page, size=size, paciente_id=paciente_id
    )


@router.post(
    "/conversaciones",
    response_model=ConversacionRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Crear una conversación con el asistente",
)
async def crear_conversacion(
    data: ConversacionCrear,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: AsistenteService = Depends(),
) -> ConversacionRespuesta:
    return await service.crear_conversacion(
        usuario,
        paciente_id=data.paciente_id,
        titulo=data.titulo,
        ip=_ip(request),
    )


@router.get(
    "/conversaciones/{conversacion_id}",
    response_model=ConversacionRespuesta,
    summary="Consultar una conversación",
)
async def obtener_conversacion(
    conversacion_id: UUID,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: AsistenteService = Depends(),
) -> ConversacionRespuesta:
    return await service.obtener_conversacion(
        usuario, conversacion_id, ip=_ip(request)
    )


@router.delete(
    "/conversaciones/{conversacion_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar una conversación",
)
async def eliminar_conversacion(
    conversacion_id: UUID,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: AsistenteService = Depends(),
) -> Response:
    await service.eliminar_conversacion(
        usuario, conversacion_id, ip=_ip(request)
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/conversaciones/{conversacion_id}/mensajes",
    response_model=EnvioMensajeRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Enviar un mensaje y recibir una propuesta (sin aplicarla)",
)
async def enviar_mensaje(
    conversacion_id: UUID,
    data: MensajeCrear,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: AsistenteService = Depends(),
    proveedor: ProveedorLLM = Depends(get_proveedor_llm),
) -> EnvioMensajeRespuesta:
    return await service.enviar_mensaje(
        usuario,
        conversacion_id,
        contenido=data.contenido,
        proveedor=proveedor,
        ip=_ip(request),
    )


@router.get(
    "/propuestas",
    response_model=Page[PropuestaResumen],
    summary="Listar propuestas del asistente",
)
async def listar_propuestas(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    estado: EstadoPropuesta | None = Query(default=None),
    paciente_id: UUID | None = Query(default=None),
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: AsistenteService = Depends(),
) -> Page[PropuestaResumen]:
    return await service.listar_propuestas(
        usuario,
        page=page,
        size=size,
        estado=estado,
        paciente_id=paciente_id,
    )


@router.get(
    "/propuestas/{propuesta_id}",
    response_model=PropuestaRespuesta,
    summary="Consultar una propuesta",
)
async def obtener_propuesta(
    propuesta_id: UUID,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: AsistenteService = Depends(),
) -> PropuestaRespuesta:
    return await service.obtener_propuesta(
        usuario, propuesta_id, ip=_ip(request)
    )


@router.post(
    "/propuestas/{propuesta_id}/aceptar",
    response_model=PropuestaRespuesta,
    summary="Aceptar una propuesta y crear el menú en borrador",
)
async def aceptar_propuesta(
    propuesta_id: UUID,
    request: Request,
    data: DecisionPropuesta | None = None,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: AsistenteService = Depends(),
) -> PropuestaRespuesta:
    return await service.aceptar_propuesta(
        usuario,
        propuesta_id,
        motivo=data.motivo if data else None,
        ip=_ip(request),
    )


@router.post(
    "/propuestas/{propuesta_id}/rechazar",
    response_model=PropuestaRespuesta,
    summary="Rechazar una propuesta sin crear el menú",
)
async def rechazar_propuesta(
    propuesta_id: UUID,
    request: Request,
    data: DecisionPropuesta | None = None,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: AsistenteService = Depends(),
) -> PropuestaRespuesta:
    return await service.rechazar_propuesta(
        usuario,
        propuesta_id,
        motivo=data.motivo if data else None,
        ip=_ip(request),
    )


@router.get(
    "/memoria",
    response_model=Page[MemoriaRespuesta],
    summary="Listar la memoria revisable del asistente",
)
async def listar_memoria(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    paciente_id: UUID | None = Query(default=None),
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: AsistenteService = Depends(),
) -> Page[MemoriaRespuesta]:
    return await service.listar_memoria(
        usuario, page=page, size=size, paciente_id=paciente_id
    )


@router.post(
    "/memoria",
    response_model=MemoriaRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Agregar una nota a la memoria del asistente",
)
async def crear_memoria(
    data: MemoriaCrear,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: AsistenteService = Depends(),
) -> MemoriaRespuesta:
    return await service.crear_memoria(
        usuario,
        paciente_id=data.paciente_id,
        contenido=data.contenido,
        ip=_ip(request),
    )


@router.put(
    "/memoria/{memoria_id}",
    response_model=MemoriaRespuesta,
    summary="Actualizar una nota de memoria",
)
async def actualizar_memoria(
    memoria_id: UUID,
    data: MemoriaActualizar,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: AsistenteService = Depends(),
) -> MemoriaRespuesta:
    return await service.actualizar_memoria(
        usuario, memoria_id, contenido=data.contenido, ip=_ip(request)
    )


@router.delete(
    "/memoria/{memoria_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar una nota de memoria",
)
async def eliminar_memoria(
    memoria_id: UUID,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: AsistenteService = Depends(),
) -> Response:
    await service.eliminar_memoria(usuario, memoria_id, ip=_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
