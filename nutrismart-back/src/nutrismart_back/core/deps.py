"""Dependencias reutilizables de autorización (RNF03).

La identidad sale del token; un recurso ajeno o inexistente responde 404.
"""
from collections.abc import Awaitable, Callable
from uuid import UUID

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from pymongo.asynchronous.database import AsyncDatabase

from nutrismart_back.core.config import settings
from nutrismart_back.core.exceptions import NoAutorizado, NoEncontrado, Prohibido
from nutrismart_back.core.security import decode_token
from nutrismart_back.db.postgres import get_session
from nutrismart_back.db.mongo import db as mongo_database
from nutrismart_back.repositories.alimentos import AlimentoRepository
from nutrismart_back.models.nutriologos import Nutriologo
from nutrismart_back.models.pacientes import EstadoVinculo, Paciente
from nutrismart_back.models.usuarios import EstadoUsuario, RolUsuario, Usuario
from nutrismart_back.repositories.analitos import AnalitoRepository
from nutrismart_back.repositories.asistente import AsistenteRepository
from nutrismart_back.repositories.antropometria import AntropometriaRepository
from nutrismart_back.repositories.bitacora import BitacoraRepository
from nutrismart_back.repositories.consentimientos import ConsentimientoRepository
from nutrismart_back.repositories.importaciones import ImportacionRepository
from nutrismart_back.repositories.invitaciones import InvitacionRepository
from nutrismart_back.repositories.laboratorios import LaboratorioRepository
from nutrismart_back.repositories.limites_autenticacion import (
    LimiteAutenticacionRepository,
)
from nutrismart_back.repositories.menus import MenuRepository
from nutrismart_back.repositories.nutriologos import (
    NutriologoRepository,
    SolicitudCambioRepository,
)
from nutrismart_back.repositories.pacientes import PacienteRepository
from nutrismart_back.repositories.restricciones import RestriccionRepository
from nutrismart_back.repositories.usuarios import (
    RefreshTokenRepository,
    TokenRecuperacionRepository,
    UsuarioRepository,
)

_bearer = HTTPBearer(auto_error=False)


def get_usuario_repo(session: AsyncSession = Depends(get_session)) -> UsuarioRepository:
    return UsuarioRepository(session)


def get_refresh_token_repo(session: AsyncSession = Depends(get_session)) -> RefreshTokenRepository:
    return RefreshTokenRepository(session)


def get_token_recuperacion_repo(
    session: AsyncSession = Depends(get_session),
) -> TokenRecuperacionRepository:
    return TokenRecuperacionRepository(session)


def get_email_sender():
    from nutrismart_back.services.email import ConsolaEmailSender, SmtpEmailSender

    if settings.email_sender == "smtp":
        return SmtpEmailSender()
    return ConsolaEmailSender()


def get_nutriologo_repo(session: AsyncSession = Depends(get_session)) -> NutriologoRepository:
    return NutriologoRepository(session)


def get_solicitud_cambio_repo(
    session: AsyncSession = Depends(get_session),
) -> SolicitudCambioRepository:
    return SolicitudCambioRepository(session)


def get_paciente_repo(session: AsyncSession = Depends(get_session)) -> PacienteRepository:
    return PacienteRepository(session)


def get_invitacion_repo(session: AsyncSession = Depends(get_session)) -> InvitacionRepository:
    return InvitacionRepository(session)


def get_bitacora_repo(session: AsyncSession = Depends(get_session)) -> BitacoraRepository:
    return BitacoraRepository(session)


def get_consentimiento_repo(
    session: AsyncSession = Depends(get_session),
) -> ConsentimientoRepository:
    return ConsentimientoRepository(session)


def get_analito_repo(session: AsyncSession = Depends(get_session)) -> AnalitoRepository:
    return AnalitoRepository(session)


def get_antropometria_repo(
    session: AsyncSession = Depends(get_session),
) -> AntropometriaRepository:
    return AntropometriaRepository(session)


def get_laboratorio_repo(session: AsyncSession = Depends(get_session)) -> LaboratorioRepository:
    return LaboratorioRepository(session)


def get_mongo_database() -> AsyncDatabase:
    return mongo_database


def get_alimento_repo(
    database: AsyncDatabase = Depends(get_mongo_database),
) -> AlimentoRepository:
    return AlimentoRepository(database["alimentos"])


def get_menu_repo(session: AsyncSession = Depends(get_session)) -> MenuRepository:
    return MenuRepository(session)


def get_asistente_repo(
    database: AsyncDatabase = Depends(get_mongo_database),
) -> AsistenteRepository:
    return AsistenteRepository(database)


def get_importacion_repo(
    session: AsyncSession = Depends(get_session),
) -> ImportacionRepository:
    return ImportacionRepository(session)


def get_restriccion_repo(
    session: AsyncSession = Depends(get_session),
) -> RestriccionRepository:
    return RestriccionRepository(session)


def get_limite_autenticacion_repo(
    session: AsyncSession = Depends(get_session),
) -> LimiteAutenticacionRepository:
    return LimiteAutenticacionRepository(session)


async def get_current_user(
    credenciales: HTTPAuthorizationCredentials | None = Depends(_bearer),
    repo: UsuarioRepository = Depends(get_usuario_repo),
) -> Usuario:
    """Valida el token y carga el usuario. Responde 401 si no hay sesión válida."""
    if credenciales is None:
        raise NoAutorizado("Debes iniciar sesión")
    try:
        payload = decode_token(credenciales.credentials)
        usuario_id = UUID(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
        raise NoAutorizado("La sesión no es válida o expiró") from exc

    usuario = await repo.get_by_id(usuario_id)
    if usuario is None:
        raise NoAutorizado("La sesión no es válida o expiró")
    if usuario.estado in (EstadoUsuario.suspendido, EstadoUsuario.rechazado):
        raise Prohibido("Tu cuenta está suspendida o fue rechazada")
    return usuario


def require_role(*roles: str) -> Callable[..., Awaitable[Usuario]]:
    """Restringe el endpoint a los roles indicados (403 si no corresponde)."""

    async def dependencia(user: Usuario = Depends(get_current_user)) -> Usuario:
        if user.rol.value not in roles:
            raise Prohibido("No tienes permiso para realizar esta acción")
        if user.rol == RolUsuario.nutriologo and user.estado != EstadoUsuario.activo:
            raise Prohibido("Tu cuenta de nutriólogo aún no está aprobada o está suspendida")
        return user

    return dependencia


async def get_nutriologo_del_usuario(
    user: Usuario = Depends(require_role("nutriologo")),
    repo: NutriologoRepository = Depends(get_nutriologo_repo),
) -> Nutriologo:
    nutriologo = await repo.get_by_usuario_id(user.id)
    if nutriologo is None:
        raise NoEncontrado("Perfil de nutriólogo no encontrado")
    return nutriologo


async def get_paciente_del_nutriologo(
    paciente_id: UUID,
    user: Usuario = Depends(require_role("nutriologo")),
    repo: PacienteRepository = Depends(get_paciente_repo),
) -> Paciente:
    """Devuelve el paciente solo si pertenece al nutriólogo del token con vínculo activo."""
    paciente = await repo.get_activo_de_nutriologo(paciente_id, user.id)
    if paciente is None:
        raise NoEncontrado("Paciente no encontrado")
    return paciente


async def get_paciente_actual(
    user: Usuario = Depends(require_role("paciente")),
    repo: PacienteRepository = Depends(get_paciente_repo),
) -> Paciente:
    paciente = await repo.get_by_usuario_id(user.id)
    if paciente is None:
        raise NoEncontrado("Perfil de paciente no encontrado")
    return paciente


async def get_vinculo_activo(
    paciente: Paciente = Depends(get_paciente_actual),
) -> Paciente:
    if paciente.estado_vinculo != EstadoVinculo.activo:
        raise Prohibido("Tu vínculo con el nutriólogo no está activo")
    return paciente
