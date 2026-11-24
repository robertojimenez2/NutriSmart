"""Repositorio de laboratorios: acceso con filtro de pertenencia al paciente."""
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from nutrismart_back.models.laboratorios import (
    Analito,
    Laboratorio,
    ResultadoLaboratorio,
)
from nutrismart_back.repositories.base import RepositoryBase


class LaboratorioRepository(RepositoryBase):
    async def get_del_paciente(
        self, laboratorio_id: uuid.UUID, paciente_id: uuid.UUID
    ) -> Laboratorio | None:
        """Estudio vivo (sin borrado lógico) y del paciente indicado."""
        resultado = await self.session.execute(
            select(Laboratorio).where(
                Laboratorio.id == laboratorio_id,
                Laboratorio.paciente_id == paciente_id,
                Laboratorio.eliminado_en.is_(None),
            )
        )
        return resultado.scalar_one_or_none()

    async def get_con_resultados(
        self, laboratorio_id: uuid.UUID, paciente_id: uuid.UUID
    ) -> Laboratorio | None:
        """Estudio con sus resultados y analitos cargados por adelantado."""
        resultado = await self.session.execute(
            select(Laboratorio)
            .options(selectinload(Laboratorio.resultados))
            .where(
                Laboratorio.id == laboratorio_id,
                Laboratorio.paciente_id == paciente_id,
                Laboratorio.eliminado_en.is_(None),
            )
        )
        return resultado.scalar_one_or_none()

    async def listar(
        self,
        paciente_id: uuid.UUID,
        *,
        page: int,
        size: int,
        analito_clave: str | None = None,
        desde=None,
        hasta=None,
    ) -> list[Laboratorio]:
        consulta = (
            select(Laboratorio)
            .where(
                Laboratorio.paciente_id == paciente_id,
                Laboratorio.eliminado_en.is_(None),
            )
            .distinct()
        )
        consulta = self._aplicar_filtros(consulta, analito_clave, desde, hasta)
        consulta = (
            consulta.order_by(Laboratorio.fecha.desc(), Laboratorio.creado_en.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
        resultado = await self.session.execute(consulta)
        return list(resultado.scalars().all())

    async def contar(
        self,
        paciente_id: uuid.UUID,
        *,
        analito_clave: str | None = None,
        desde=None,
        hasta=None,
    ) -> int:
        consulta = select(func.count(func.distinct(Laboratorio.id))).where(
            Laboratorio.paciente_id == paciente_id,
            Laboratorio.eliminado_en.is_(None),
        )
        consulta_consulta = self._aplicar_filtros(consulta, analito_clave, desde, hasta)
        resultado = await self.session.execute(consulta_consulta)
        return int(resultado.scalar_one())

    @staticmethod
    def _aplicar_filtros(consulta, analito_clave: str | None, desde, hasta):
        if desde is not None:
            consulta = consulta.where(Laboratorio.fecha >= desde)
        if hasta is not None:
            consulta = consulta.where(Laboratorio.fecha <= hasta)
        if analito_clave:
            consulta = consulta.where(
                Laboratorio.id.in_(
                    select(ResultadoLaboratorio.laboratorio_id)
                    .join(Analito, ResultadoLaboratorio.analito_id == Analito.id)
                    .where(Analito.clave == analito_clave)
                )
            )
        return consulta

    async def listar_evolucion(
        self,
        paciente_id: uuid.UUID,
        *,
        desde=None,
        hasta=None,
        limite: int = 500,
    ) -> list[Laboratorio]:
        """Estudios recientes con sus resultados y analitos, para la gráfica (RF26)."""
        consulta = (
            select(Laboratorio)
            .options(
                selectinload(Laboratorio.resultados).selectinload(
                    ResultadoLaboratorio.analito
                )
            )
            .where(
                Laboratorio.paciente_id == paciente_id,
                Laboratorio.eliminado_en.is_(None),
            )
        )
        if desde is not None:
            consulta = consulta.where(Laboratorio.fecha >= desde)
        if hasta is not None:
            consulta = consulta.where(Laboratorio.fecha <= hasta)
        consulta = consulta.order_by(
            Laboratorio.fecha.desc(), Laboratorio.creado_en.desc()
        ).limit(limite)
        resultado = await self.session.execute(consulta)
        return list(resultado.scalars().all())

    async def crear(self, laboratorio: Laboratorio) -> Laboratorio:
        self.session.add(laboratorio)
        await self.session.flush()
        return laboratorio

    async def eliminar_logico(self, laboratorio: Laboratorio) -> None:
        laboratorio.eliminado_en = func.now()
        await self.session.flush()
