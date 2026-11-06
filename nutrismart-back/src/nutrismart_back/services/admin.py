"""Servicio de administración: altas, suspensión y solicitudes de cambio (RF04, RF07, RF10)."""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import Depends

from nutrismart_back.core.deps import (
    get_nutriologo_repo,
    get_refresh_token_repo,
    get_solicitud_cambio_repo,
    get_usuario_repo,
)
from nutrismart_back.core.exceptions import Conflicto, NoEncontrado
from nutrismart_back.models.nutriologos import (
    EstadoSolicitud,
    Nutriologo,
)
from nutrismart_back.models.usuarios import EstadoUsuario, Usuario
from nutrismart_back.repositories.nutriologos import (
    NutriologoRepository,
    SolicitudCambioRepository,
)
from nutrismart_back.repositories.usuarios import RefreshTokenRepository, UsuarioRepository
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.schemas.nutriologos import (
    NutriologoAdminActualizar,
    NutriologoRespuesta,
    SolicitudCambioRespuesta,
)
from nutrismart_back.services.bitacora import BitacoraService


class AdminService:
    def __init__(
        self,
        nutriologos: NutriologoRepository = Depends(get_nutriologo_repo),
        solicitudes: SolicitudCambioRepository = Depends(get_solicitud_cambio_repo),
        usuarios: UsuarioRepository = Depends(get_usuario_repo),
        refresh_tokens: RefreshTokenRepository = Depends(get_refresh_token_repo),
        bitacora: BitacoraService = Depends(),
    ) -> None:
        self.nutriologos = nutriologos
        self.solicitudes = solicitudes
        self.usuarios = usuarios
        self.refresh_tokens = refresh_tokens
        self.bitacora = bitacora

    async def _obtener(self, nutriologo_id: UUID) -> Nutriologo:
        nutriologo = await self.nutriologos.get_by_id(nutriologo_id)
        if nutriologo is None:
            raise NoEncontrado("Nutriólogo no encontrado")
        return nutriologo

    async def _auditar(
        self,
        admin: Usuario,
        accion: str,
        recurso: str,
        recurso_id: UUID,
        *,
        ip: str | None = None,
    ) -> None:
        await self.bitacora.registrar(
            usuario_id=admin.id,
            accion=accion,
            recurso=recurso,
            recurso_id=str(recurso_id),
            ip=ip,
        )

    async def listar_nutriologos(
        self,
        *,
        page: int,
        size: int,
        estado: EstadoUsuario | None = None,
        busqueda: str | None = None,
    ) -> Page[NutriologoRespuesta]:
        items = await self.nutriologos.listar(
            page=page, size=size, estado=estado, busqueda=busqueda
        )
        total = await self.nutriologos.contar(estado=estado, busqueda=busqueda)
        return Page(
            items=[NutriologoRespuesta.model_validate(item) for item in items],
            total=total,
            page=page,
            size=size,
        )

    async def obtener_nutriologo(self, nutriologo_id: UUID) -> NutriologoRespuesta:
        return NutriologoRespuesta.model_validate(await self._obtener(nutriologo_id))

    async def actualizar_nutriologo(
        self,
        nutriologo_id: UUID,
        data: NutriologoAdminActualizar,
        admin: Usuario,
        *,
        ip: str | None = None,
    ) -> NutriologoRespuesta:
        nutriologo = await self._obtener(nutriologo_id)

        if data.cedula_profesional is not None:
            existente = await self.nutriologos.get_by_cedula(data.cedula_profesional)
            if existente is not None and existente.id != nutriologo.id:
                raise Conflicto("La cédula profesional ya está registrada")
            nutriologo.cedula_profesional = data.cedula_profesional
        if data.nombre is not None:
            nutriologo.nombre = data.nombre
        if data.apellidos is not None:
            nutriologo.apellidos = data.apellidos
        if data.telefono is not None:
            nutriologo.telefono = data.telefono

        await self._auditar(admin, "actualizar", "nutriologos", nutriologo.id, ip=ip)
        await self.usuarios.commit()
        return NutriologoRespuesta.model_validate(nutriologo)

    async def aprobar(
        self, nutriologo_id: UUID, admin: Usuario, *, ip: str | None = None
    ) -> NutriologoRespuesta:
        nutriologo = await self._obtener(nutriologo_id)
        if nutriologo.usuario.estado == EstadoUsuario.activo:
            raise Conflicto("El nutriólogo ya está activo")
        nutriologo.usuario.estado = EstadoUsuario.activo
        nutriologo.aprobado_en = datetime.now(timezone.utc)
        nutriologo.motivo_rechazo = None
        await self._auditar(admin, "aprobar", "nutriologos", nutriologo.id, ip=ip)
        await self.usuarios.commit()
        return NutriologoRespuesta.model_validate(nutriologo)

    async def rechazar(
        self,
        nutriologo_id: UUID,
        motivo: str,
        admin: Usuario,
        *,
        ip: str | None = None,
    ) -> NutriologoRespuesta:
        nutriologo = await self._obtener(nutriologo_id)
        nutriologo.usuario.estado = EstadoUsuario.rechazado
        nutriologo.aprobado_en = None
        nutriologo.motivo_rechazo = motivo
        await self.refresh_tokens.revocar_todos_de_usuario(nutriologo.usuario_id)
        await self._auditar(admin, "rechazar", "nutriologos", nutriologo.id, ip=ip)
        await self.usuarios.commit()
        return NutriologoRespuesta.model_validate(nutriologo)

    async def suspender(
        self, nutriologo_id: UUID, admin: Usuario, *, ip: str | None = None
    ) -> NutriologoRespuesta:
        nutriologo = await self._obtener(nutriologo_id)
        nutriologo.usuario.estado = EstadoUsuario.suspendido
        await self.refresh_tokens.revocar_todos_de_usuario(nutriologo.usuario_id)
        await self._auditar(admin, "suspender", "nutriologos", nutriologo.id, ip=ip)
        await self.usuarios.commit()
        return NutriologoRespuesta.model_validate(nutriologo)

    async def reactivar(
        self, nutriologo_id: UUID, admin: Usuario, *, ip: str | None = None
    ) -> NutriologoRespuesta:
        nutriologo = await self._obtener(nutriologo_id)
        nutriologo.usuario.estado = EstadoUsuario.activo
        nutriologo.aprobado_en = nutriologo.aprobado_en or datetime.now(timezone.utc)
        nutriologo.motivo_rechazo = None
        await self._auditar(admin, "reactivar", "nutriologos", nutriologo.id, ip=ip)
        await self.usuarios.commit()
        return NutriologoRespuesta.model_validate(nutriologo)

    async def listar_solicitudes_alta(
        self, *, page: int, size: int
    ) -> Page[NutriologoRespuesta]:
        return await self.listar_nutriologos(
            page=page, size=size, estado=EstadoUsuario.pendiente
        )

    async def listar_solicitudes_cambio(
        self, *, page: int, size: int, estado: EstadoSolicitud | None = None
    ) -> Page[SolicitudCambioRespuesta]:
        items = await self.solicitudes.listar(page=page, size=size, estado=estado)
        total = await self.solicitudes.contar(estado=estado)
        return Page(
            items=[SolicitudCambioRespuesta.model_validate(item) for item in items],
            total=total,
            page=page,
            size=size,
        )

    async def obtener_solicitud_cambio(
        self, solicitud_id: UUID
    ) -> SolicitudCambioRespuesta:
        solicitud = await self.solicitudes.get_by_id(solicitud_id)
        if solicitud is None:
            raise NoEncontrado("Solicitud no encontrada")
        return SolicitudCambioRespuesta.model_validate(solicitud)

    async def aprobar_solicitud_cambio(
        self, solicitud_id: UUID, admin: Usuario, *, ip: str | None = None
    ) -> SolicitudCambioRespuesta:
        solicitud = await self.solicitudes.get_by_id(solicitud_id)
        if solicitud is None:
            raise NoEncontrado("Solicitud no encontrada")
        if solicitud.estado != EstadoSolicitud.pendiente:
            raise Conflicto("La solicitud ya fue resuelta")

        nutriologo = await self._obtener(solicitud.nutriologo_id)
        datos = solicitud.datos_solicitados or {}

        if "cedula_profesional" in datos:
            existente = await self.nutriologos.get_by_cedula(datos["cedula_profesional"])
            if existente is not None and existente.id != nutriologo.id:
                raise Conflicto("La cédula profesional ya está registrada")

        for campo in ("nombre", "apellidos", "cedula_profesional"):
            if campo in datos:
                setattr(nutriologo, campo, datos[campo])

        solicitud.estado = EstadoSolicitud.aprobada
        solicitud.resuelto_en = datetime.now(timezone.utc)
        solicitud.resuelto_por = admin.id
        await self._auditar(
            admin, "aprobar", "solicitud_cambio", solicitud.id, ip=ip
        )
        await self.usuarios.commit()
        return SolicitudCambioRespuesta.model_validate(solicitud)

    async def rechazar_solicitud_cambio(
        self,
        solicitud_id: UUID,
        motivo: str,
        admin: Usuario,
        *,
        ip: str | None = None,
    ) -> SolicitudCambioRespuesta:
        solicitud = await self.solicitudes.get_by_id(solicitud_id)
        if solicitud is None:
            raise NoEncontrado("Solicitud no encontrada")
        if solicitud.estado != EstadoSolicitud.pendiente:
            raise Conflicto("La solicitud ya fue resuelta")

        solicitud.estado = EstadoSolicitud.rechazada
        solicitud.motivo_rechazo = motivo
        solicitud.resuelto_en = datetime.now(timezone.utc)
        solicitud.resuelto_por = admin.id
        await self._auditar(
            admin, "rechazar", "solicitud_cambio", solicitud.id, ip=ip
        )
        await self.usuarios.commit()
        return SolicitudCambioRespuesta.model_validate(solicitud)
