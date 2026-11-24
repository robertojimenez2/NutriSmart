"""Repositorio PostgreSQL de menús. Filtra por usuario propietario del token."""
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from nutrismart_back.models.menus import AsignacionMenu, ComidaGuardada, Menu
from nutrismart_back.models.nutriologos import Nutriologo
from nutrismart_back.repositories.base import RepositoryBase


class MenuRepository(RepositoryBase):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def get_propietario(
        self, menu_id: UUID, usuario_id: UUID, *, bloquear: bool = False
    ) -> Menu | None:
        consulta = (
            select(Menu)
            .join(Nutriologo, Nutriologo.id == Menu.nutriologo_id)
            .where(
                Menu.id == menu_id,
                Menu.eliminado_en.is_(None),
                Nutriologo.usuario_id == usuario_id,
            )
        )
        if bloquear:
            consulta = consulta.with_for_update()
        resultado = await self.session.execute(consulta)
        return resultado.scalar_one_or_none()

    async def listar(
        self, usuario_id: UUID, *, page: int, size: int
    ) -> list[Menu]:
        resultado = await self.session.execute(
            select(Menu)
            .join(Nutriologo, Nutriologo.id == Menu.nutriologo_id)
            .where(
                Nutriologo.usuario_id == usuario_id,
                Menu.eliminado_en.is_(None),
            )
            .order_by(Menu.actualizado_en.desc(), Menu.nombre)
            .offset((page - 1) * size)
            .limit(size)
        )
        return list(resultado.scalars().all())

    async def contar(self, usuario_id: UUID) -> int:
        resultado = await self.session.execute(
            select(func.count(Menu.id))
            .join(Nutriologo, Nutriologo.id == Menu.nutriologo_id)
            .where(
                Nutriologo.usuario_id == usuario_id,
                Menu.eliminado_en.is_(None),
            )
        )
        return int(resultado.scalar_one())

    async def crear(self, menu: Menu) -> Menu:
        self.session.add(menu)
        await self.session.flush()
        return menu

    async def asignaciones_de_menu(self, menu_id: UUID) -> int:
        resultado = await self.session.execute(
            select(func.count(AsignacionMenu.id)).where(
                AsignacionMenu.menu_id == menu_id
            )
        )
        return int(resultado.scalar_one())

    async def crear_asignacion(self, asignacion: AsignacionMenu) -> AsignacionMenu:
        self.session.add(asignacion)
        await self.session.flush()
        return asignacion

    async def listar_asignaciones_de_nutriologo(
        self,
        paciente_id: UUID,
        usuario_id: UUID,
        *,
        page: int,
        size: int,
    ) -> tuple[list[AsignacionMenu], int]:
        filtro = (
            select(AsignacionMenu)
            .join(Menu, Menu.id == AsignacionMenu.menu_id)
            .join(Nutriologo, Nutriologo.id == Menu.nutriologo_id)
            .where(
                AsignacionMenu.paciente_id == paciente_id,
                Nutriologo.usuario_id == usuario_id,
            )
        )
        total_result = await self.session.execute(
            select(func.count(AsignacionMenu.id))
            .join(Menu, Menu.id == AsignacionMenu.menu_id)
            .join(Nutriologo, Nutriologo.id == Menu.nutriologo_id)
            .where(
                AsignacionMenu.paciente_id == paciente_id,
                Nutriologo.usuario_id == usuario_id,
            )
        )
        resultado = await self.session.execute(
            filtro.order_by(
                AsignacionMenu.fecha_inicio.desc(),
                AsignacionMenu.asignado_en.desc(),
            )
            .offset((page - 1) * size)
            .limit(size)
        )
        return list(resultado.scalars().all()), int(total_result.scalar_one())

    async def listar_asignaciones_de_paciente(
        self, paciente_id: UUID, *, page: int, size: int
    ) -> tuple[list[AsignacionMenu], int]:
        filtro = select(AsignacionMenu).where(
            AsignacionMenu.paciente_id == paciente_id
        )
        total_result = await self.session.execute(
            select(func.count(AsignacionMenu.id)).where(
                AsignacionMenu.paciente_id == paciente_id
            )
        )
        resultado = await self.session.execute(
            filtro.order_by(
                AsignacionMenu.fecha_inicio.desc(),
                AsignacionMenu.asignado_en.desc(),
            )
            .offset((page - 1) * size)
            .limit(size)
        )
        return list(resultado.scalars().all()), int(total_result.scalar_one())

    async def obtener_asignacion_paciente(
        self, asignacion_id: UUID, paciente_id: UUID
    ) -> AsignacionMenu | None:
        resultado = await self.session.execute(
            select(AsignacionMenu).where(
                AsignacionMenu.id == asignacion_id,
                AsignacionMenu.paciente_id == paciente_id,
            )
        )
        return resultado.scalar_one_or_none()

    async def obtener_asignacion_de_nutriologo(
        self, asignacion_id: UUID, paciente_id: UUID, usuario_id: UUID
    ) -> AsignacionMenu | None:
        resultado = await self.session.execute(
            select(AsignacionMenu)
            .join(Menu, Menu.id == AsignacionMenu.menu_id)
            .join(Nutriologo, Nutriologo.id == Menu.nutriologo_id)
            .where(
                AsignacionMenu.id == asignacion_id,
                AsignacionMenu.paciente_id == paciente_id,
                Nutriologo.usuario_id == usuario_id,
            )
        )
        return resultado.scalar_one_or_none()

    async def get_comida_guardada(
        self,
        comida_id: UUID,
        usuario_id: UUID,
        *,
        bloquear: bool = False,
    ) -> ComidaGuardada | None:
        consulta = (
            select(ComidaGuardada)
            .join(Nutriologo, Nutriologo.id == ComidaGuardada.nutriologo_id)
            .where(
                ComidaGuardada.id == comida_id,
                ComidaGuardada.eliminado_en.is_(None),
                Nutriologo.usuario_id == usuario_id,
            )
        )
        if bloquear:
            consulta = consulta.with_for_update()
        resultado = await self.session.execute(consulta)
        return resultado.scalar_one_or_none()

    async def listar_comidas_guardadas(
        self, usuario_id: UUID, *, page: int, size: int
    ) -> tuple[list[ComidaGuardada], int]:
        filtro = (
            select(ComidaGuardada)
            .join(Nutriologo, Nutriologo.id == ComidaGuardada.nutriologo_id)
            .where(
                ComidaGuardada.eliminado_en.is_(None),
                Nutriologo.usuario_id == usuario_id,
            )
        )
        total_result = await self.session.execute(
            select(func.count(ComidaGuardada.id))
            .join(Nutriologo, Nutriologo.id == ComidaGuardada.nutriologo_id)
            .where(
                ComidaGuardada.eliminado_en.is_(None),
                Nutriologo.usuario_id == usuario_id,
            )
        )
        resultado = await self.session.execute(
            filtro.order_by(
                ComidaGuardada.actualizado_en.desc(),
                ComidaGuardada.nombre,
            )
            .offset((page - 1) * size)
            .limit(size)
        )
        return list(resultado.scalars().all()), int(total_result.scalar_one())

    async def crear_comida_guardada(
        self, comida: ComidaGuardada
    ) -> ComidaGuardada:
        self.session.add(comida)
        await self.session.flush()
        return comida
