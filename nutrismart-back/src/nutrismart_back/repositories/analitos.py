"""Repositorio del catálogo de analitos (RF15)."""
import uuid

from sqlalchemy import func, select

from nutrismart_back.models.laboratorios import Analito
from nutrismart_back.repositories.base import RepositoryBase


class AnalitoRepository(RepositoryBase):
    async def get_by_ids(self, ids: list[uuid.UUID]) -> list[Analito]:
        """Consulta por lote: una sola consulta para N analitos."""
        if not ids:
            return []
        resultado = await self.session.execute(select(Analito).where(Analito.id.in_(ids)))
        return list(resultado.scalars().all())

    async def get_by_clave(self, clave: str) -> Analito | None:
        resultado = await self.session.execute(select(Analito).where(Analito.clave == clave))
        return resultado.scalar_one_or_none()

    async def listar(self, *, page: int, size: int) -> list[Analito]:
        resultado = await self.session.execute(
            select(Analito).where(Analito.activo.is_(True)).order_by(Analito.clave)
            .offset((page - 1) * size).limit(size)
        )
        return list(resultado.scalars().all())

    async def contar(self) -> int:
        resultado = await self.session.execute(
            select(func.count(Analito.id)).where(Analito.activo.is_(True))
        )
        return int(resultado.scalar_one())

    async def crear(self, analito: Analito) -> Analito:
        self.session.add(analito)
        await self.session.flush()
        return analito
