"""Repositorio de restricciones nutrimentales por paciente (RF27)."""
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from nutrismart_back.models.restricciones import RestriccionPaciente
from nutrismart_back.repositories.base import RepositoryBase


class RestriccionRepository(RepositoryBase):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def listar_de_paciente(
        self, paciente_id: UUID
    ) -> list[RestriccionPaciente]:
        resultado = await self.session.execute(
            select(RestriccionPaciente)
            .where(RestriccionPaciente.paciente_id == paciente_id)
            .order_by(RestriccionPaciente.nutrimento)
        )
        return list(resultado.scalars().all())

    async def obtener_de_paciente(
        self,
        restriccion_id: UUID,
        paciente_id: UUID,
        *,
        bloquear: bool = False,
    ) -> RestriccionPaciente | None:
        consulta = select(RestriccionPaciente).where(
            RestriccionPaciente.id == restriccion_id,
            RestriccionPaciente.paciente_id == paciente_id,
        )
        if bloquear:
            consulta = consulta.with_for_update()
        resultado = await self.session.execute(consulta)
        return resultado.scalar_one_or_none()

    async def obtener_por_nutrimento(
        self, paciente_id: UUID, nutrimento: str
    ) -> RestriccionPaciente | None:
        resultado = await self.session.execute(
            select(RestriccionPaciente).where(
                RestriccionPaciente.paciente_id == paciente_id,
                RestriccionPaciente.nutrimento == nutrimento,
            )
        )
        return resultado.scalar_one_or_none()

    async def crear(self, restriccion: RestriccionPaciente) -> RestriccionPaciente:
        self.session.add(restriccion)
        await self.session.flush()
        return restriccion

    async def eliminar(self, restriccion: RestriccionPaciente) -> None:
        await self.session.delete(restriccion)
