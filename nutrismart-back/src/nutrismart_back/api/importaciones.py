"""Plantillas y estado de importaciones de menús (RF29)."""
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, Request, Response, UploadFile, status

from nutrismart_back.core.config import settings
from nutrismart_back.core.deps import require_role
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.schemas.importaciones import ImportacionRespuesta
from nutrismart_back.services.exportacion import ArchivoExportado
from nutrismart_back.services.importaciones import ImportacionService

router = APIRouter(prefix="/importaciones", tags=["importaciones"])

RESPUESTAS_PLANTILLA: dict[int | str, dict[str, Any]] = {
    200: {
        "description": "Plantilla para capturar menús completos.",
        "content": {
            "text/csv": {},
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": {},
        },
    }
}


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _archivo(archivo: ArchivoExportado) -> Response:
    return Response(
        content=archivo.contenido,
        media_type=archivo.media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{archivo.nombre}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get(
    "/plantilla",
    response_class=Response,
    responses=RESPUESTAS_PLANTILLA,
    summary="Descargar la plantilla de importación",
)
async def descargar_plantilla(
    formato: Literal["csv", "xlsx"] = Query(
        description="Formato de la plantilla: csv o xlsx."
    ),
    _: Usuario = Depends(require_role("nutriologo")),
    service: ImportacionService = Depends(),
) -> Response:
    return _archivo(await service.plantilla(formato))


@router.post(
    "",
    response_model=ImportacionRespuesta,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Importar menús desde CSV o XLSX",
)
async def crear_importacion(
    request: Request,
    archivo: UploadFile = File(description="Archivo .xlsx o .csv con la plantilla."),
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: ImportacionService = Depends(),
) -> ImportacionRespuesta:
    contenido = await archivo.read(settings.importacion_max_bytes + 1)
    return await service.crear(
        usuario,
        nombre_archivo=archivo.filename or "",
        contenido=contenido,
        ip=_ip(request),
    )


@router.get(
    "",
    response_model=Page[ImportacionRespuesta],
    summary="Listar mis importaciones",
)
async def listar_importaciones(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: ImportacionService = Depends(),
) -> Page[ImportacionRespuesta]:
    items, total = await service.listar(usuario, page=page, size=size)
    return Page(items=items, total=total, page=page, size=size)


@router.get(
    "/{importacion_id}",
    response_model=ImportacionRespuesta,
    summary="Consultar una importación",
)
async def obtener_importacion(
    importacion_id: UUID,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: ImportacionService = Depends(),
) -> ImportacionRespuesta:
    return await service.obtener(usuario, importacion_id)
