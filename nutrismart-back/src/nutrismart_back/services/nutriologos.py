"""Servicio del nutriólogo: perfil y solicitudes de cambio (RF06, RF08)."""
from uuid import UUID

from fastapi import Depends

from nutrismart_back.core.deps import (
    get_nutriologo_repo,
    get_solicitud_cambio_repo,
    get_usuario_repo,
)
from nutrismart_back.core.exceptions import Conflicto, NoEncontrado
from nutrismart_back.models.nutriologos import EstadoSolicitud, Nutriologo, SolicitudCambio
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.repositories.nutriologos import (
    NutriologoRepository,
    SolicitudCambioRepository,
)
from nutrismart_back.repositories.usuarios import UsuarioRepository
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.schemas.nutriologos import (
    NutriologoContactoActualizar,
    NutriologoRespuesta,
    SolicitudCambioCrear,
    SolicitudCambioRespuesta,
)
from nutrismart_back.services.bitacora import BitacoraService


class NutriologoService:
    def __init__(
        self,
        nutriologos: NutriologoRepository = Depends(get_nutriologo_repo),
        solicitudes: SolicitudCambioRepository = Depends(get_solicitud_cambio_repo),
        usuarios: UsuarioRepository = Depends(get_usuario_repo),
        bitacora: BitacoraService = Depends(),
    ) -> None:
        self.nutriologos = nutriologos
        self.solicitudes = solicitudes
        self.usuarios = usuarios
        self.bitacora = bitacora

    async def _perfil(self, usuario_id: UUID) -> Nutriologo:
        nutriologo = await self.nutriologos.get_by_usuario_id(usuario_id)
        if nutriologo is None:
            raise NoEncontrado("Perfil de nutriólogo no encontrado")
        return nutriologo

    async def obtener_perfil(self, usuario: Usuario) -> NutriologoRespuesta:
        nutriologo = await self._perfil(usuario.id)
        return NutriologoRespuesta.model_validate(nutriologo)

    async def actualizar_contacto(
        self, usuario: Usuario, data: NutriologoContactoActualizar, *, ip: str | None = None
    ) -> NutriologoRespuesta:
        nutriologo = await self._perfil(usuario.id)

        if data.correo is not None:
            correo = str(data.correo).lower()
            existente = await self.usuarios.get_by_correo(correo)
            if existente is not None and existente.id != usuario.id:
                raise Conflicto("Ya existe una cuenta con ese correo")
            usuario.correo = correo

        if data.telefono is not None:
            nutriologo.telefono = data.telefono

        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion="actualizar",
            recurso="nutriologo_perfil",
            recurso_id=str(nutriologo.id),
            ip=ip,
        )
        await self.usuarios.commit()
        return NutriologoRespuesta.model_validate(nutriologo)

    async def crear_solicitud(
        self, usuario: Usuario, data: SolicitudCambioCrear, *, ip: str | None = None
    ) -> SolicitudCambioRespuesta:
        nutriologo = await self._perfil(usuario.id)
        if await self.solicitudes.get_pendiente_de_nutriologo(nutriologo.id) is not None:
            raise Conflicto("Ya tienes una solicitud de cambio pendiente")

        solicitud = SolicitudCambio(
            nutriologo_id=nutriologo.id,
            datos_solicitados=data.como_datos(),
            estado=EstadoSolicitud.pendiente,
        )
        await self.solicitudes.crear(solicitud)
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion="crear",
            recurso="solicitud_cambio",
            recurso_id=str(solicitud.id),
            ip=ip,
        )
        await self.usuarios.commit()
        return SolicitudCambioRespuesta.model_validate(solicitud)

    async def listar_solicitudes(
        self, usuario: Usuario, page: int, size: int
    ) -> Page[SolicitudCambioRespuesta]:
        nutriologo = await self._perfil(usuario.id)
        items = await self.solicitudes.listar_de_nutriologo(
            nutriologo.id, page=page, size=size
        )
        total = await self.solicitudes.contar_de_nutriologo(nutriologo.id)
        return Page(
            items=[SolicitudCambioRespuesta.model_validate(item) for item in items],
            total=total,
            page=page,
            size=size,
        )

    async def obtener_solicitud(
        self, usuario: Usuario, solicitud_id: UUID
    ) -> SolicitudCambioRespuesta:
        nutriologo = await self._perfil(usuario.id)
        solicitud = await self.solicitudes.get_by_id(solicitud_id)
        if solicitud is None or solicitud.nutriologo_id != nutriologo.id:
            raise NoEncontrado("Solicitud no encontrada")
        return SolicitudCambioRespuesta.model_validate(solicitud)

    async def cancelar_solicitud(
        self, usuario: Usuario, solicitud_id: UUID, *, ip: str | None = None
    ) -> None:
        nutriologo = await self._perfil(usuario.id)
        solicitud = await self.solicitudes.get_by_id(solicitud_id)
        if solicitud is None or solicitud.nutriologo_id != nutriologo.id:
            raise NoEncontrado("Solicitud no encontrada")
        if solicitud.estado != EstadoSolicitud.pendiente:
            raise Conflicto("Solo se pueden cancelar solicitudes pendientes")

        await self.solicitudes.eliminar(solicitud)
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion="eliminar",
            recurso="solicitud_cambio",
            recurso_id=str(solicitud_id),
            ip=ip,
        )
        await self.usuarios.commit()
