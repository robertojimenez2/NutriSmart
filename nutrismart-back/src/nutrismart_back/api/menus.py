"""Menús, cálculo, ajustes y asignación (RF20-RF24)."""
from typing import Any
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
from nutrismart_back.schemas.restricciones import (
    EvaluacionRestricciones,
    EvaluacionSolicitud,
)
from nutrismart_back.schemas.menus import (
    AjusteManualCrear,
    AsignacionMenuRespuesta,
    ComidaActualizar,
    ComidaCrear,
    ComidaGuardadaActualizar,
    ComidaGuardadaCrear,
    ComidaGuardadaRespuesta,
    FormatoExportacion,
    MenuActualizar,
    MenuAsignar,
    MenuCrear,
    MenuGeneradoRespuesta,
    MenuGenerar,
    MenuPacienteRespuesta,
    MenuRespuesta,
)
from nutrismart_back.services.exportacion import ArchivoExportado
from nutrismart_back.services.menus import MenuService

router = APIRouter(prefix="/menus", tags=["menus"])
comidas_router = APIRouter(prefix="/comidas", tags=["comidas guardadas"])
paciente_router = APIRouter(prefix="/pacientes", tags=["menús de paciente"])

RESPUESTAS_EXPORTACION: dict[int | str, dict[str, Any]] = {
    200: {
        "description": "Archivo del plan de alimentación y sus cálculos.",
        "content": {
            "application/pdf": {},
            "text/csv": {},
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": {},
        },
    }
}


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _respuesta_exportacion(archivo: ArchivoExportado) -> Response:
    disposicion = "inline" if archivo.inline else "attachment"
    return Response(
        content=archivo.contenido,
        media_type=archivo.media_type,
        headers={
            "Content-Disposition": f'{disposicion}; filename="{archivo.nombre}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("", response_model=Page[MenuRespuesta], summary="Listar mis menús")
async def listar_menus(
    request: Request,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> Page[MenuRespuesta]:
    return await service.listar(usuario, page=page, size=size, ip=_ip(request))


@router.post(
    "",
    response_model=MenuRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Crear un menú",
)
async def crear_menu(
    data: MenuCrear,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> MenuRespuesta:
    return await service.crear(usuario, data, ip=_ip(request))


@router.post(
    "/generar",
    response_model=MenuGeneradoRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Generar automáticamente un menú diario",
)
async def generar_menu(
    data: MenuGenerar,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> MenuGeneradoRespuesta:
    return await service.generar(usuario, data, ip=_ip(request))


@router.get("/{menu_id}", response_model=MenuRespuesta, summary="Consultar un menú propio")
async def obtener_menu(
    menu_id: UUID,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> MenuRespuesta:
    return await service.obtener(usuario, menu_id, ip=_ip(request))


@router.get(
    "/{menu_id}/exportar",
    response_class=Response,
    responses=RESPUESTAS_EXPORTACION,
    summary="Exportar un menú y sus cálculos",
)
async def exportar_menu(
    menu_id: UUID,
    request: Request,
    formato: FormatoExportacion = Query(
        description="Formato del archivo: csv, xlsx o pdf."
    ),
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> Response:
    archivo = await service.exportar_menu(usuario, menu_id, formato, ip=_ip(request))
    return _respuesta_exportacion(archivo)


@router.patch("/{menu_id}", response_model=MenuRespuesta, summary="Actualizar un menú")
async def actualizar_menu(
    menu_id: UUID,
    data: MenuActualizar,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> MenuRespuesta:
    return await service.actualizar(usuario, menu_id, data, ip=_ip(request))


@router.delete(
    "/{menu_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Archivar o eliminar lógicamente un menú",
)
async def eliminar_menu(
    menu_id: UUID,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> Response:
    await service.eliminar(usuario, menu_id, ip=_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{menu_id}/comidas",
    response_model=MenuRespuesta,
    summary="Agregar una comida al menú",
)
async def agregar_comida(
    menu_id: UUID,
    data: ComidaCrear,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> MenuRespuesta:
    return await service.agregar_comida(usuario, menu_id, data, ip=_ip(request))


@router.put(
    "/{menu_id}/comidas/{comida_id}",
    response_model=MenuRespuesta,
    summary="Reemplazar una comida del menú",
)
async def actualizar_comida(
    menu_id: UUID,
    comida_id: UUID,
    data: ComidaActualizar,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> MenuRespuesta:
    return await service.actualizar_comida(
        usuario, menu_id, comida_id, data, ip=_ip(request)
    )


@router.delete(
    "/{menu_id}/comidas/{comida_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar una comida del menú",
)
async def eliminar_comida(
    menu_id: UUID,
    comida_id: UUID,
    request: Request,
    version: int = Query(ge=1),
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> Response:
    await service.eliminar_comida(
        usuario, menu_id, comida_id, version, ip=_ip(request)
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@comidas_router.get(
    "",
    response_model=Page[ComidaGuardadaRespuesta],
    summary="Listar mis comidas guardadas",
)
async def listar_comidas_guardadas(
    request: Request,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> Page[ComidaGuardadaRespuesta]:
    return await service.listar_comidas_guardadas(
        usuario, page=page, size=size, ip=_ip(request)
    )


@comidas_router.post(
    "",
    response_model=ComidaGuardadaRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Guardar una comida reutilizable",
)
async def crear_comida_guardada(
    data: ComidaGuardadaCrear,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> ComidaGuardadaRespuesta:
    return await service.crear_comida_guardada(usuario, data, ip=_ip(request))


@comidas_router.get(
    "/{comida_id}",
    response_model=ComidaGuardadaRespuesta,
    summary="Consultar una comida guardada propia",
)
async def obtener_comida_guardada(
    comida_id: UUID,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> ComidaGuardadaRespuesta:
    return await service.obtener_comida_guardada(
        usuario, comida_id, ip=_ip(request)
    )


@comidas_router.patch(
    "/{comida_id}",
    response_model=ComidaGuardadaRespuesta,
    summary="Actualizar una comida guardada",
)
async def actualizar_comida_guardada(
    comida_id: UUID,
    data: ComidaGuardadaActualizar,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> ComidaGuardadaRespuesta:
    return await service.actualizar_comida_guardada(
        usuario, comida_id, data, ip=_ip(request)
    )


@comidas_router.delete(
    "/{comida_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar lógicamente una comida guardada",
)
async def eliminar_comida_guardada(
    comida_id: UUID,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> Response:
    await service.eliminar_comida_guardada(usuario, comida_id, ip=_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{menu_id}/calcular",
    response_model=MenuRespuesta,
    summary="Calcular la composición nutrimental de un menú",
)
async def calcular_menu(
    menu_id: UUID,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> MenuRespuesta:
    return await service.calcular(usuario, menu_id, ip=_ip(request))


@router.patch(
    "/{menu_id}/ajustes",
    response_model=MenuRespuesta,
    summary="Registrar un ajuste manual con motivo",
)
async def ajustar_menu(
    menu_id: UUID,
    data: AjusteManualCrear,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> MenuRespuesta:
    return await service.ajustar(usuario, menu_id, data, ip=_ip(request))


@router.post(
    "/{menu_id}/evaluar",
    response_model=EvaluacionRestricciones,
    summary="Evaluar un menú contra las restricciones de un paciente",
)
async def evaluar_menu(
    menu_id: UUID,
    data: EvaluacionSolicitud,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> EvaluacionRestricciones:
    return await service.evaluar(usuario, menu_id, data, ip=_ip(request))


@router.post(
    "/{menu_id}/asignar",
    response_model=AsignacionMenuRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Asignar un menú vigente a un paciente vinculado",
)
async def asignar_menu(
    menu_id: UUID,
    data: MenuAsignar,
    request: Request,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> AsignacionMenuRespuesta:
    return await service.asignar(usuario, menu_id, data, ip=_ip(request))


@paciente_router.get(
    "/me/menus",
    response_model=Page[MenuPacienteRespuesta],
    summary="Consultar mis menús asignados",
)
async def listar_mis_menus(
    request: Request,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    usuario: Usuario = Depends(require_role("paciente")),
    paciente: Paciente = Depends(get_paciente_actual),
    service: MenuService = Depends(),
) -> Page[MenuPacienteRespuesta]:
    return await service.listar_mis_menus(
        usuario, paciente, page=page, size=size, ip=_ip(request)
    )


@paciente_router.get(
    "/me/menus/{asignacion_id}",
    response_model=MenuPacienteRespuesta,
    summary="Consultar un menú asignado desde su snapshot",
)
async def obtener_mi_menu(
    asignacion_id: UUID,
    request: Request,
    usuario: Usuario = Depends(require_role("paciente")),
    paciente: Paciente = Depends(get_paciente_actual),
    service: MenuService = Depends(),
) -> MenuPacienteRespuesta:
    return await service.obtener_mi_menu(
        usuario, paciente, asignacion_id, ip=_ip(request)
    )


@paciente_router.get(
    "/me/menus/{asignacion_id}/exportar",
    response_class=Response,
    responses=RESPUESTAS_EXPORTACION,
    summary="Exportar uno de mis menús asignados",
)
async def exportar_mi_menu(
    asignacion_id: UUID,
    request: Request,
    formato: FormatoExportacion = Query(
        description="Formato del archivo: csv, xlsx o pdf."
    ),
    usuario: Usuario = Depends(require_role("paciente")),
    paciente: Paciente = Depends(get_paciente_actual),
    service: MenuService = Depends(),
) -> Response:
    archivo = await service.exportar_mi_menu(
        usuario, paciente, asignacion_id, formato, ip=_ip(request)
    )
    return _respuesta_exportacion(archivo)


@paciente_router.get(
    "/{paciente_id}/menus/{asignacion_id}/exportar",
    response_class=Response,
    responses=RESPUESTAS_EXPORTACION,
    summary="Exportar un menú asignado a un paciente propio",
)
async def exportar_menu_de_paciente(
    paciente_id: UUID,
    asignacion_id: UUID,
    request: Request,
    formato: FormatoExportacion = Query(
        description="Formato del archivo: csv, xlsx o pdf."
    ),
    usuario: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: MenuService = Depends(),
) -> Response:
    archivo = await service.exportar_menu_de_paciente(
        usuario, paciente, asignacion_id, formato, ip=_ip(request)
    )
    return _respuesta_exportacion(archivo)


@paciente_router.get(
    "/{paciente_id}/menus",
    response_model=Page[AsignacionMenuRespuesta],
    summary="Consultar asignaciones de un paciente propio",
)
async def listar_menus_de_paciente(
    request: Request,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    usuario: Usuario = Depends(require_role("nutriologo")),
    paciente: Paciente = Depends(get_paciente_del_nutriologo),
    service: MenuService = Depends(),
) -> Page[AsignacionMenuRespuesta]:
    return await service.listar_menus_paciente(
        usuario, paciente, page=page, size=size, ip=_ip(request)
    )

# TODO: implementar endpoints (ver AGENTS.md, sección 8). Router delgado: sin lógica de negocio.
