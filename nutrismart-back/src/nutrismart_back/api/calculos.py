"""Cálculo nutrimental en vivo, sin guardar (RF21)."""
from fastapi import APIRouter, Depends

from nutrismart_back.core.deps import require_role
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.schemas.menus import CalculoPreviewCrear
from nutrismart_back.services.menus import MenuService

router = APIRouter(prefix="/calculos", tags=["calculos"])


@router.post("/preview", summary="Previsualizar un cálculo sin guardarlo")
async def previsualizar_calculo(
    data: CalculoPreviewCrear,
    usuario: Usuario = Depends(require_role("nutriologo")),
    service: MenuService = Depends(),
) -> dict:
    return await service.previsualizar(usuario, data)
