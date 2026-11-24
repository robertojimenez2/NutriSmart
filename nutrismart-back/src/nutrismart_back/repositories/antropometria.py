"""Repositorio de antropometría: acceso con filtro de pertenencia al paciente."""
import uuid

from sqlalchemy import func, select

from nutrismart_back.models.antropometria import Antropometria
from nutrismart_back.repositories.base import RepositoryBase


class AntropometriaRepository(RepositoryBase):
    async def get_del_paciente(
        self, registro_id: uuid.UUID, paciente_id: uuid.UUID
    ) -> Antropometria | None:
        """Registro vivo (sin borrado lógico) y del paciente indicado."""
        resultado = await self.session.execute(
            select(Antropometria).where(
                Antropometria.id == registro_id,
                Antropometria.paciente_id == paciente_id,
                Antropometria.eliminado_en.is_(None),
            )
        )
        return resultado.scalar_one_or_none()

    async def listar(self, paciente_id: uuid.UUID, *, page: int, size: int) -> list[Antropometria]:
        resultado = await self.session.execute(
            select(Antropometria)
            .where(
                Antropometria.paciente_id == paciente_id,
                Antropometria.eliminado_en.is_(None),
            )
            .order_by(Antropometria.fecha.desc(), Antropometria.creado_en.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
        return list(resultado.scalars().all())

    async def listar_evolucion(
        self,
        paciente_id: uuid.UUID,
        *,
        desde=None,
        hasta=None,
        limite: int = 500,
    ) -> list[Antropometria]:
        """Registros recientes para la gráfica de evolución, del más nuevo al más viejo."""
        consulta = select(Antropometria).where(
            Antropometria.paciente_id == paciente_id,
            Antropometria.eliminado_en.is_(None),
        )
        if desde is not None:
            consulta = consulta.where(Antropometria.fecha >= desde)
        if hasta is not None:
            consulta = consulta.where(Antropometria.fecha <= hasta)
        consulta = consulta.order_by(
            Antropometria.fecha.desc(), Antropometria.creado_en.desc()
        ).limit(limite)
        resultado = await self.session.execute(consulta)
        return list(resultado.scalars().all())

    async def contar(self, paciente_id: uuid.UUID) -> int:
        resultado = await self.session.execute(
            select(func.count(Antropometria.id)).where(
                Antropometria.paciente_id == paciente_id,
                Antropometria.eliminado_en.is_(None),
            )
        )
        return int(resultado.scalar_one())

    async def crear(self, registro: Antropometria) -> Antropometria:
        self.session.add(registro)
        await self.session.flush()
        return registro

    async def eliminar_logico(self, registro: Antropometria) -> None:
        registro.eliminado_en = func.now()
        await self.session.flush()
