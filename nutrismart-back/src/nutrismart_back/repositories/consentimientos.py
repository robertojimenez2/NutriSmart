"""Acceso a la evidencia de consentimiento almacenada en PostgreSQL."""
from __future__ import annotations

import uuid

from sqlalchemy import select

from nutrismart_back.models.consentimientos import Consentimiento
from nutrismart_back.repositories.base import RepositoryBase


class ConsentimientoRepository(RepositoryBase):
    async def crear(self, consentimiento: Consentimiento) -> Consentimiento:
        self.session.add(consentimiento)
        await self.session.flush()
        return consentimiento

    async def listar_de_paciente(
        self, paciente_id: uuid.UUID
    ) -> list[Consentimiento]:
        resultado = await self.session.execute(
            select(Consentimiento)
            .where(Consentimiento.paciente_id == paciente_id)
            .order_by(Consentimiento.aceptado_en.desc(), Consentimiento.id.desc())
        )
        return list(resultado.scalars().all())

    async def obtener_de_paciente(
        self, consentimiento_id: uuid.UUID, paciente_id: uuid.UUID
    ) -> Consentimiento | None:
        resultado = await self.session.execute(
            select(Consentimiento).where(
                Consentimiento.id == consentimiento_id,
                Consentimiento.paciente_id == paciente_id,
            )
        )
        return resultado.scalar_one_or_none()

    async def obtener_vigente(
        self, paciente_id: uuid.UUID, aviso_version: str
    ) -> Consentimiento | None:
        resultado = await self.session.execute(
            select(Consentimiento)
            .where(
                Consentimiento.paciente_id == paciente_id,
                Consentimiento.aviso_version == aviso_version,
                Consentimiento.revocado_en.is_(None),
            )
            .order_by(Consentimiento.aceptado_en.desc())
            .limit(1)
        )
        return resultado.scalar_one_or_none()

    async def obtener_ultimo_no_revocado(
        self, paciente_id: uuid.UUID
    ) -> Consentimiento | None:
        resultado = await self.session.execute(
            select(Consentimiento)
            .where(
                Consentimiento.paciente_id == paciente_id,
                Consentimiento.revocado_en.is_(None),
            )
            .order_by(Consentimiento.aceptado_en.desc(), Consentimiento.id.desc())
            .limit(1)
        )
        return resultado.scalar_one_or_none()
