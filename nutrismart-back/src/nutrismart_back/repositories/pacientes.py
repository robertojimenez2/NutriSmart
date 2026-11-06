"""Repositorio de pacientes con filtros de pertenencia."""
from __future__ import annotations

import uuid

from sqlalchemy import func, select

from nutrismart_back.models.nutriologos import Nutriologo
from nutrismart_back.models.pacientes import EstadoVinculo, Paciente
from nutrismart_back.repositories.base import RepositoryBase


class PacienteRepository(RepositoryBase):
    async def get_by_id(self, paciente_id: uuid.UUID) -> Paciente | None:
        return await self.session.get(Paciente, paciente_id)

    async def get_por_id_bloqueado(self, paciente_id: uuid.UUID) -> Paciente | None:
        resultado = await self.session.execute(
            select(Paciente)
            .where(Paciente.id == paciente_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return resultado.scalar_one_or_none()

    async def get_by_usuario_id(self, usuario_id: uuid.UUID) -> Paciente | None:
        resultado = await self.session.execute(
            select(Paciente).where(Paciente.usuario_id == usuario_id)
        )
        return resultado.scalar_one_or_none()

    async def get_activo_de_nutriologo(
        self, paciente_id: uuid.UUID, usuario_id: uuid.UUID
    ) -> Paciente | None:
        resultado = await self.session.execute(
            select(Paciente)
            .join(Nutriologo, Paciente.nutriologo_id == Nutriologo.id)
            .where(
                Paciente.id == paciente_id,
                Nutriologo.usuario_id == usuario_id,
                Paciente.estado_vinculo == EstadoVinculo.activo,
            )
        )
        return resultado.scalar_one_or_none()

    async def listar_de_nutriologo(
        self,
        usuario_id: uuid.UUID,
        *,
        page: int,
        size: int,
        busqueda: str | None = None,
    ) -> list[Paciente]:
        consulta = (
            select(Paciente)
            .join(Nutriologo, Paciente.nutriologo_id == Nutriologo.id)
            .where(
                Nutriologo.usuario_id == usuario_id,
                Paciente.estado_vinculo == EstadoVinculo.activo,
            )
        )
        if busqueda:
            patron = f"%{busqueda.strip()}%"
            consulta = consulta.where(
                func.lower(Paciente.nombre).like(func.lower(patron))
                | func.lower(Paciente.apellidos).like(func.lower(patron))
            )
        consulta = (
            consulta.order_by(Paciente.apellidos, Paciente.nombre)
            .offset((page - 1) * size)
            .limit(size)
        )
        resultado = await self.session.execute(consulta)
        return list(resultado.scalars().unique().all())

    async def contar_de_nutriologo(
        self, usuario_id: uuid.UUID, *, busqueda: str | None = None
    ) -> int:
        consulta = (
            select(func.count(Paciente.id))
            .join(Nutriologo, Paciente.nutriologo_id == Nutriologo.id)
            .where(
                Nutriologo.usuario_id == usuario_id,
                Paciente.estado_vinculo == EstadoVinculo.activo,
            )
        )
        if busqueda:
            patron = f"%{busqueda.strip()}%"
            consulta = consulta.where(
                func.lower(Paciente.nombre).like(func.lower(patron))
                | func.lower(Paciente.apellidos).like(func.lower(patron))
            )
        resultado = await self.session.execute(consulta)
        return int(resultado.scalar_one())

    async def crear(self, paciente: Paciente) -> Paciente:
        self.session.add(paciente)
        await self.session.flush()
        return paciente
