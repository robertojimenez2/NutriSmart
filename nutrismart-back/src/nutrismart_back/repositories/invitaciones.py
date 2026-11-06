"""Repositorio de invitaciones de pacientes."""
from __future__ import annotations

import uuid

from sqlalchemy import func, select

from nutrismart_back.models.invitaciones import EstadoInvitacion, Invitacion
from nutrismart_back.repositories.base import RepositoryBase


class InvitacionRepository(RepositoryBase):
    async def get_by_id(self, invitacion_id: uuid.UUID) -> Invitacion | None:
        return await self.session.get(Invitacion, invitacion_id)

    async def get_by_hash(
        self, token_hash: str, *, bloquear: bool = False
    ) -> Invitacion | None:
        consulta = select(Invitacion).where(Invitacion.token_hash == token_hash)
        if bloquear:
            consulta = consulta.with_for_update()
        resultado = await self.session.execute(consulta)
        return resultado.scalar_one_or_none()

    async def get_pendiente(
        self, nutriologo_id: uuid.UUID, correo: str
    ) -> Invitacion | None:
        resultado = await self.session.execute(
            select(Invitacion).where(
                Invitacion.nutriologo_id == nutriologo_id,
                func.lower(Invitacion.correo) == correo.lower(),
                Invitacion.estado == EstadoInvitacion.pendiente,
            )
        )
        return resultado.scalar_one_or_none()

    async def listar_de_nutriologo(
        self, nutriologo_id: uuid.UUID, *, page: int, size: int
    ) -> list[Invitacion]:
        resultado = await self.session.execute(
            select(Invitacion)
            .where(Invitacion.nutriologo_id == nutriologo_id)
            .order_by(Invitacion.creado_en.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
        return list(resultado.scalars().all())

    async def contar_de_nutriologo(self, nutriologo_id: uuid.UUID) -> int:
        resultado = await self.session.execute(
            select(func.count(Invitacion.id)).where(Invitacion.nutriologo_id == nutriologo_id)
        )
        return int(resultado.scalar_one())

    async def crear(self, invitacion: Invitacion) -> Invitacion:
        self.session.add(invitacion)
        await self.session.flush()
        return invitacion
