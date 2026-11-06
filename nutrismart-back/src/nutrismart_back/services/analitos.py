"""Servicio del catálogo de analitos (RF15).

Es un catálogo de referencia: solo lectura y paginado. No registra lecturas
en bitácora porque no es dato clínico del paciente.
"""
from fastapi import Depends

from nutrismart_back.core.deps import get_analito_repo
from nutrismart_back.repositories.analitos import AnalitoRepository
from nutrismart_back.schemas.analitos import AnalitoRespuesta
from nutrismart_back.schemas.comunes import Page


class AnalitoService:
    def __init__(
        self, repo: AnalitoRepository = Depends(get_analito_repo)
    ) -> None:
        self.repo = repo

    async def listar(self, *, page: int, size: int) -> Page[AnalitoRespuesta]:
        items = await self.repo.listar(page=page, size=size)
        total = await self.repo.contar()
        return Page(
            items=[AnalitoRespuesta.model_validate(item) for item in items],
            total=total,
            page=page,
            size=size,
        )
