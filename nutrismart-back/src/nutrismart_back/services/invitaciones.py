"""Servicio de invitaciones de pacientes (RF11-RF12)."""
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import Depends

from nutrismart_back.core.config import settings
from nutrismart_back.core.deps import (
    get_invitacion_repo,
    get_nutriologo_repo,
    get_usuario_repo,
)
from nutrismart_back.core.exceptions import Conflicto, NoEncontrado
from nutrismart_back.core.security import generate_invitation_token, hash_token
from nutrismart_back.models.invitaciones import EstadoInvitacion, Invitacion
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.repositories.invitaciones import InvitacionRepository
from nutrismart_back.repositories.nutriologos import NutriologoRepository
from nutrismart_back.repositories.usuarios import UsuarioRepository
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.schemas.invitaciones import (
    InvitacionCrear,
    InvitacionRespuesta,
    InvitacionValidada,
)
from nutrismart_back.services.bitacora import BitacoraService


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def _aware(fecha: datetime) -> datetime:
    return fecha if fecha.tzinfo is not None else fecha.replace(tzinfo=timezone.utc)


class InvitacionService:
    def __init__(
        self,
        invitaciones: InvitacionRepository = Depends(get_invitacion_repo),
        nutriologos: NutriologoRepository = Depends(get_nutriologo_repo),
        usuarios: UsuarioRepository = Depends(get_usuario_repo),
        bitacora: BitacoraService = Depends(),
    ) -> None:
        self.invitaciones = invitaciones
        self.nutriologos = nutriologos
        self.usuarios = usuarios
        self.bitacora = bitacora

    async def _perfil(self, usuario: Usuario):
        nutriologo = await self.nutriologos.get_by_usuario_id(usuario.id)
        if nutriologo is None:
            raise NoEncontrado("Perfil de nutriólogo no encontrado")
        return nutriologo

    async def crear(
        self, usuario: Usuario, data: InvitacionCrear, *, ip: str | None = None
    ) -> InvitacionRespuesta:
        nutriologo = await self._perfil(usuario)
        correo = str(data.correo).lower()

        if await self.usuarios.get_by_correo(correo) is not None:
            raise Conflicto("Ya existe una cuenta con ese correo")
        if await self.invitaciones.get_pendiente(nutriologo.id, correo) is not None:
            raise Conflicto("Ya existe una invitación pendiente para ese correo")

        token = generate_invitation_token()
        invitacion = Invitacion(
            nutriologo_id=nutriologo.id,
            correo=correo,
            token_hash=hash_token(token),
            estado=EstadoInvitacion.pendiente,
            expira_en=_ahora() + timedelta(days=settings.invitacion_dias),
        )
        await self.invitaciones.crear(invitacion)
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion="crear",
            recurso="invitaciones",
            recurso_id=str(invitacion.id),
            ip=ip,
        )
        await self.invitaciones.commit()
        respuesta = InvitacionRespuesta.model_validate(invitacion)
        respuesta.token = token
        return respuesta

    async def listar(
        self, usuario: Usuario, *, page: int, size: int
    ) -> Page[InvitacionRespuesta]:
        nutriologo = await self._perfil(usuario)
        items = await self.invitaciones.listar_de_nutriologo(
            nutriologo.id, page=page, size=size
        )
        total = await self.invitaciones.contar_de_nutriologo(nutriologo.id)
        return Page(
            items=[InvitacionRespuesta.model_validate(item) for item in items],
            total=total,
            page=page,
            size=size,
        )

    async def cancelar(
        self, usuario: Usuario, invitacion_id: UUID, *, ip: str | None = None
    ) -> None:
        nutriologo = await self._perfil(usuario)
        invitacion = await self.invitaciones.get_by_id(invitacion_id)
        if invitacion is None or invitacion.nutriologo_id != nutriologo.id:
            raise NoEncontrado("Invitación no encontrada")
        if invitacion.estado != EstadoInvitacion.pendiente:
            raise Conflicto("Solo se pueden cancelar invitaciones pendientes")

        invitacion.estado = EstadoInvitacion.cancelada
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion="cancelar",
            recurso="invitaciones",
            recurso_id=str(invitacion.id),
            ip=ip,
        )
        await self.invitaciones.commit()

    async def validar(self, token: str) -> InvitacionValidada:
        invitacion = await self.invitaciones.get_by_hash(hash_token(token))
        if (
            invitacion is None
            or invitacion.estado != EstadoInvitacion.pendiente
            or _aware(invitacion.expira_en) <= _ahora()
        ):
            raise NoEncontrado("La invitación no es válida o expiró")
        return InvitacionValidada(
            correo=invitacion.correo,
            nutriologo_nombre=(
                f"{invitacion.nutriologo.nombre} {invitacion.nutriologo.apellidos}"
            ),
            expira_en=invitacion.expira_en,
        )
