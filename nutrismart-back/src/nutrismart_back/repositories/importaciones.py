"""Repositorio PostgreSQL de importaciones de menús."""
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import undefer
from sqlalchemy.ext.asyncio import AsyncSession

from nutrismart_back.models.importaciones import Importacion
from nutrismart_back.models.nutriologos import Nutriologo
from nutrismart_back.repositories.base import RepositoryBase


class ImportacionRepository(RepositoryBase):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def crear(self, importacion: Importacion) -> Importacion:
        self.session.add(importacion)
        await self.session.flush()
        return importacion

    async def get_propietario(
        self, importacion_id: UUID, usuario_id: UUID, *, bloquear: bool = False
    ) -> Importacion | None:
        consulta = (
            select(Importacion)
            .join(Nutriologo, Nutriologo.id == Importacion.nutriologo_id)
            .where(
                Importacion.id == importacion_id,
                Nutriologo.usuario_id == usuario_id,
            )
        )
        if bloquear:
            consulta = consulta.with_for_update()
        resultado = await self.session.execute(consulta)
        return resultado.scalar_one_or_none()

    async def listar(
        self, usuario_id: UUID, *, page: int, size: int
    ) -> tuple[list[Importacion], int]:
        filtro = (
            select(Importacion)
            .join(Nutriologo, Nutriologo.id == Importacion.nutriologo_id)
            .where(Nutriologo.usuario_id == usuario_id)
        )
        total = await self.session.execute(
            select(func.count(Importacion.id))
            .join(Nutriologo, Nutriologo.id == Importacion.nutriologo_id)
            .where(Nutriologo.usuario_id == usuario_id)
        )
        resultado = await self.session.execute(
            filtro.order_by(Importacion.creado_en.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
        return list(resultado.scalars().all()), int(total.scalar_one())

    async def get_con_archivo(
        self, importacion_id: UUID, *, bloquear: bool = False
    ) -> Importacion | None:
        consulta = (
            select(Importacion)
            .options(undefer(Importacion.contenido))
            .where(Importacion.id == importacion_id)
        )
        if bloquear:
            consulta = consulta.with_for_update()
        resultado = await self.session.execute(consulta)
        return resultado.scalar_one_or_none()

    async def obtener_nutriologo_id(self, usuario_id: UUID) -> UUID | None:
        resultado = await self.session.execute(
            select(Nutriologo.id).where(Nutriologo.usuario_id == usuario_id)
        )
        return resultado.scalar_one_or_none()
