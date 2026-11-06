"""Repositorios de nutriólogos y solicitudes de cambio."""
from __future__ import annotations

import uuid

from sqlalchemy import func, select

from nutrismart_back.models.nutriologos import EstadoSolicitud, Nutriologo, SolicitudCambio
from nutrismart_back.models.usuarios import EstadoUsuario, Usuario
from nutrismart_back.repositories.base import RepositoryBase


class NutriologoRepository(RepositoryBase):
    async def get_by_id(self, nutriologo_id: uuid.UUID) -> Nutriologo | None:
        return await self.session.get(Nutriologo, nutriologo_id)

    async def get_by_usuario_id(self, usuario_id: uuid.UUID) -> Nutriologo | None:
        resultado = await self.session.execute(
            select(Nutriologo).where(Nutriologo.usuario_id == usuario_id)
        )
        return resultado.scalar_one_or_none()

    async def get_by_cedula(self, cedula: str) -> Nutriologo | None:
        resultado = await self.session.execute(
            select(Nutriologo).where(Nutriologo.cedula_profesional == cedula)
        )
        return resultado.scalar_one_or_none()

    async def listar(
        self,
        *,
        page: int,
        size: int,
        estado: EstadoUsuario | None = None,
        busqueda: str | None = None,
    ) -> list[Nutriologo]:
        consulta = select(Nutriologo).join(Usuario)
        if estado is not None:
            consulta = consulta.where(Usuario.estado == estado)
        if busqueda:
            patron = f"%{busqueda.strip()}%"
            consulta = consulta.where(
                func.lower(Nutriologo.nombre).like(func.lower(patron))
                | func.lower(Nutriologo.apellidos).like(func.lower(patron))
                | func.lower(Usuario.correo).like(func.lower(patron))
            )
        consulta = consulta.order_by(Nutriologo.apellidos, Nutriologo.nombre)
        consulta = consulta.offset((page - 1) * size).limit(size)
        resultado = await self.session.execute(consulta)
        return list(resultado.scalars().unique().all())

    async def contar(
        self, *, estado: EstadoUsuario | None = None, busqueda: str | None = None
    ) -> int:
        consulta = select(func.count(Nutriologo.id)).join(Usuario)
        if estado is not None:
            consulta = consulta.where(Usuario.estado == estado)
        if busqueda:
            patron = f"%{busqueda.strip()}%"
            consulta = consulta.where(
                func.lower(Nutriologo.nombre).like(func.lower(patron))
                | func.lower(Nutriologo.apellidos).like(func.lower(patron))
                | func.lower(Usuario.correo).like(func.lower(patron))
            )
        resultado = await self.session.execute(consulta)
        return int(resultado.scalar_one())

    async def crear(self, nutriologo: Nutriologo) -> Nutriologo:
        self.session.add(nutriologo)
        await self.session.flush()
        return nutriologo


class SolicitudCambioRepository(RepositoryBase):
    async def get_by_id(self, solicitud_id: uuid.UUID) -> SolicitudCambio | None:
        return await self.session.get(SolicitudCambio, solicitud_id)

    async def get_pendiente_de_nutriologo(
        self, nutriologo_id: uuid.UUID
    ) -> SolicitudCambio | None:
        resultado = await self.session.execute(
            select(SolicitudCambio).where(
                SolicitudCambio.nutriologo_id == nutriologo_id,
                SolicitudCambio.estado == EstadoSolicitud.pendiente,
            )
        )
        return resultado.scalar_one_or_none()

    async def listar_de_nutriologo(
        self, nutriologo_id: uuid.UUID, *, page: int, size: int
    ) -> list[SolicitudCambio]:
        resultado = await self.session.execute(
            select(SolicitudCambio)
            .where(SolicitudCambio.nutriologo_id == nutriologo_id)
            .order_by(SolicitudCambio.creado_en.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
        return list(resultado.scalars().all())

    async def contar_de_nutriologo(self, nutriologo_id: uuid.UUID) -> int:
        resultado = await self.session.execute(
            select(func.count(SolicitudCambio.id)).where(
                SolicitudCambio.nutriologo_id == nutriologo_id
            )
        )
        return int(resultado.scalar_one())

    async def listar(
        self, *, page: int, size: int, estado: EstadoSolicitud | None = None
    ) -> list[SolicitudCambio]:
        consulta = select(SolicitudCambio)
        if estado is not None:
            consulta = consulta.where(SolicitudCambio.estado == estado)
        consulta = (
            consulta.order_by(SolicitudCambio.creado_en.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
        resultado = await self.session.execute(consulta)
        return list(resultado.scalars().all())

    async def contar(self, *, estado: EstadoSolicitud | None = None) -> int:
        consulta = select(func.count(SolicitudCambio.id))
        if estado is not None:
            consulta = consulta.where(SolicitudCambio.estado == estado)
        resultado = await self.session.execute(consulta)
        return int(resultado.scalar_one())

    async def crear(self, solicitud: SolicitudCambio) -> SolicitudCambio:
        self.session.add(solicitud)
        await self.session.flush()
        return solicitud

    async def eliminar(self, solicitud: SolicitudCambio) -> None:
        await self.session.delete(solicitud)
        await self.session.flush()
