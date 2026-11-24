"""Servicio de autenticación y cuenta (RF01-RF03, RF09, RF12)."""
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from fastapi import Depends
from sqlalchemy.exc import IntegrityError

from nutrismart_back.core.config import settings
from nutrismart_back.core.deps import (
    get_bitacora_repo,
    get_email_sender,
    get_invitacion_repo,
    get_nutriologo_repo,
    get_paciente_repo,
    get_refresh_token_repo,
    get_token_recuperacion_repo,
    get_usuario_repo,
)
from nutrismart_back.core.exceptions import (
    Conflicto,
    NoAutorizado,
    Prohibido,
    Validacion,
)
from nutrismart_back.core.security import (
    create_access_token,
    expiracion_refresh,
    generate_refresh_token,
    hash_password,
    hash_token,
    verify_password,
)
from nutrismart_back.models.invitaciones import EstadoInvitacion
from nutrismart_back.models.nutriologos import Nutriologo
from nutrismart_back.models.pacientes import EstadoVinculo, Paciente
from nutrismart_back.models.usuarios import (
    EstadoUsuario,
    RefreshToken,
    RolUsuario,
    TokenRecuperacion,
    Usuario,
)
from nutrismart_back.repositories.bitacora import BitacoraRepository
from nutrismart_back.repositories.invitaciones import InvitacionRepository
from nutrismart_back.repositories.nutriologos import NutriologoRepository
from nutrismart_back.repositories.pacientes import PacienteRepository
from nutrismart_back.repositories.usuarios import (
    RefreshTokenRepository,
    TokenRecuperacionRepository,
    UsuarioRepository,
)
from nutrismart_back.schemas.invitaciones import RegistroPacienteRequest
from nutrismart_back.schemas.usuarios import (
    CambioContrasenaRequest,
    LoginRequest,
    LogoutRequest,
    MensajeRegistroRespuesta,
    RecuperarContrasenaRequest,
    RefreshRequest,
    RegistroNutriologoRequest,
    RestablecerContrasenaRequest,
    TokenRespuesta,
    UsuarioRespuesta,
)
from nutrismart_back.services.bitacora import BitacoraService
from nutrismart_back.services.email import EmailSender
from nutrismart_back.services.limites_autenticacion import LimiteAutenticacionService

_hash_contrasena_inexistente = hash_password(secrets.token_urlsafe(32))
_MENSAJE_REGISTRO_NUTRIOLOGO = (
    "Si la solicitud puede procesarse, continuará con la revisión de la cuenta."
)


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def _aware(fecha: datetime) -> datetime:
    return fecha if fecha.tzinfo is not None else fecha.replace(tzinfo=timezone.utc)


class AuthService:
    def __init__(
        self,
        usuarios: UsuarioRepository = Depends(get_usuario_repo),
        refresh_tokens: RefreshTokenRepository = Depends(get_refresh_token_repo),
        nutriologos: NutriologoRepository = Depends(get_nutriologo_repo),
        pacientes: PacienteRepository = Depends(get_paciente_repo),
        invitaciones: InvitacionRepository = Depends(get_invitacion_repo),
        limites: LimiteAutenticacionService = Depends(),
        tokens_recuperacion: TokenRecuperacionRepository = Depends(
            get_token_recuperacion_repo
        ),
        bitacora: BitacoraRepository = Depends(get_bitacora_repo),
        email_sender: EmailSender = Depends(get_email_sender),
    ) -> None:
        self.usuarios = usuarios
        self.refresh_tokens = refresh_tokens
        self.nutriologos = nutriologos
        self.pacientes = pacientes
        self.invitaciones = invitaciones
        self.limites = limites
        self.tokens_recuperacion = tokens_recuperacion
        self.bitacora = BitacoraService(bitacora)
        self.email_sender = email_sender

    async def _crear_tokens(
        self, usuario: Usuario, *, sesion_expira_en: datetime | None = None
    ) -> TokenRespuesta:
        fin_sesion = sesion_expira_en or expiracion_refresh()
        access_token = create_access_token(
            str(usuario.id),
            usuario.rol.value,
            sesion_expira_en=fin_sesion,
        )
        refresh_token = generate_refresh_token()
        await self.refresh_tokens.crear(
            RefreshToken(
                usuario_id=usuario.id,
                token_hash=hash_token(refresh_token),
                expira_en=fin_sesion,
            )
        )
        return TokenRespuesta(
            access_token=access_token,
            refresh_token=refresh_token,
            expira_en=min(
                _ahora() + timedelta(minutes=settings.jwt_access_minutes),
                fin_sesion,
            ),
        )

    async def login(
        self, data: LoginRequest, ip: str | None = None
    ) -> TokenRespuesta:
        await self.limites.verificar_ip_y_registrar(ip)
        bucket_identidad = await self.limites.verificar_identidad(
            str(data.correo), ip
        )
        usuario = await self.usuarios.get_by_correo(str(data.correo))
        hash_a_verificar = (
            usuario.hash_password if usuario is not None else _hash_contrasena_inexistente
        )
        contrasena_valida = verify_password(data.contrasena, hash_a_verificar)
        if (
            usuario is None
            or not contrasena_valida
            or usuario.estado != EstadoUsuario.activo
        ):
            await self.limites.registrar_fallo(bucket_identidad)
            raise NoAutorizado("Correo o contraseña incorrectos")

        await self.limites.limpiar_fallos(bucket_identidad)
        respuesta = await self._crear_tokens(usuario)
        await self.usuarios.commit()
        return respuesta

    async def refresh(self, data: RefreshRequest) -> TokenRespuesta:
        token = await self.refresh_tokens.get_por_hash(hash_token(data.refresh_token))
        if token is None or token.revocado or _aware(token.expira_en) <= _ahora():
            raise NoAutorizado("La sesión no es válida o expiró")

        usuario = await self.usuarios.get_by_id(token.usuario_id)
        if usuario is None:
            raise NoAutorizado("La sesión no es válida o expiró")
        if usuario.estado in (EstadoUsuario.suspendido, EstadoUsuario.rechazado):
            raise Prohibido("Tu cuenta está suspendida o fue rechazada")

        fin_sesion = min(
            _aware(token.expira_en),
            _aware(token.creado_en) + timedelta(hours=settings.jwt_session_hours),
        )
        if fin_sesion <= _ahora():
            raise NoAutorizado("La sesión no es válida o expiró")

        await self.refresh_tokens.revocar(token)
        respuesta = await self._crear_tokens(usuario, sesion_expira_en=fin_sesion)
        await self.usuarios.commit()
        return respuesta

    async def logout(self, data: LogoutRequest) -> None:
        token = await self.refresh_tokens.get_por_hash(hash_token(data.refresh_token))
        if token is not None and not token.revocado:
            await self.refresh_tokens.revocar(token)
            await self.usuarios.commit()

    async def registro_nutriologo(
        self, data: RegistroNutriologoRequest
    ) -> MensajeRegistroRespuesta:
        correo = str(data.correo).lower()
        hash_contrasena = hash_password(data.contrasena)
        if await self.usuarios.get_by_correo(correo) is not None:
            return MensajeRegistroRespuesta(mensaje=_MENSAJE_REGISTRO_NUTRIOLOGO)
        if data.cedula_profesional and await self.nutriologos.get_by_cedula(
            data.cedula_profesional
        ):
            raise Conflicto("La cédula profesional ya está registrada")

        usuario = Usuario(
            correo=correo,
            hash_password=hash_contrasena,
            rol=RolUsuario.nutriologo,
            estado=EstadoUsuario.pendiente,
        )
        nutriologo = Nutriologo(
            usuario=usuario,
            nombre=data.nombre,
            apellidos=data.apellidos,
            cedula_profesional=data.cedula_profesional,
            telefono=data.telefono,
        )
        try:
            await self.nutriologos.crear(nutriologo)
            await self.usuarios.commit()
        except IntegrityError as exc:
            await self.usuarios.rollback()
            if await self.usuarios.get_by_correo(correo) is not None:
                return MensajeRegistroRespuesta(
                    mensaje=_MENSAJE_REGISTRO_NUTRIOLOGO
                )
            if data.cedula_profesional and await self.nutriologos.get_by_cedula(
                data.cedula_profesional
            ):
                raise Conflicto("La cédula profesional ya está registrada") from exc
            raise
        return MensajeRegistroRespuesta(mensaje=_MENSAJE_REGISTRO_NUTRIOLOGO)

    async def registro_paciente(self, data: RegistroPacienteRequest) -> UsuarioRespuesta:
        invitacion = await self.invitaciones.get_by_hash(
            hash_token(data.token), bloquear=True
        )
        if (
            invitacion is None
            or invitacion.estado != EstadoInvitacion.pendiente
            or _aware(invitacion.expira_en) <= _ahora()
        ):
            raise NoAutorizado("La invitación no es válida o expiró")

        correo = invitacion.correo.lower()
        if await self.usuarios.get_by_correo(correo) is not None:
            raise Conflicto("Ya existe una cuenta con ese correo")

        usuario = Usuario(
            correo=correo,
            hash_password=hash_password(data.contrasena),
            rol=RolUsuario.paciente,
            estado=EstadoUsuario.activo,
        )
        paciente = Paciente(
            usuario=usuario,
            nutriologo_id=invitacion.nutriologo_id,
            nombre=data.nombre,
            apellidos=data.apellidos,
            fecha_nacimiento=data.fecha_nacimiento,
            sexo=data.sexo,
            telefono=data.telefono,
            estado_vinculo=EstadoVinculo.pendiente,
        )
        await self.pacientes.crear(paciente)
        invitacion.estado = EstadoInvitacion.aceptada
        invitacion.aceptada_en = _ahora()
        await self.usuarios.commit()
        return UsuarioRespuesta.model_validate(usuario)

    async def cambiar_contrasena(
        self, usuario: Usuario, data: CambioContrasenaRequest
    ) -> None:
        if not verify_password(data.contrasena_actual, usuario.hash_password):
            raise NoAutorizado("La contraseña actual no es correcta")
        usuario.hash_password = hash_password(data.contrasena_nueva)
        await self.refresh_tokens.revocar_todos_de_usuario(usuario.id)
        await self.usuarios.commit()

    async def solicitar_recuperacion(
        self,
        data: RecuperarContrasenaRequest,
        ip: str | None,
    ) -> tuple[str, str] | None:
        correo = str(data.correo).strip().lower()
        await self.limites.verificar_limite(
            alcance="recuperacion_correo",
            valor=correo,
            max_intentos=settings.recuperacion_email_max_intentos,
            ventana_segundos=settings.recuperacion_ventana_segundos,
        )
        await self.limites.verificar_limite(
            alcance="recuperacion_ip",
            valor=self.limites._normalizar_ip(ip),
            max_intentos=settings.recuperacion_ip_max_intentos,
            ventana_segundos=settings.recuperacion_ventana_segundos,
        )

        usuario = await self.usuarios.get_by_correo(correo)
        if usuario is None or usuario.estado != EstadoUsuario.activo:
            await self.usuarios.commit()
            return None

        ahora = _ahora()
        await self.tokens_recuperacion.invalidar_pendientes(usuario.id, ahora)
        token = secrets.token_urlsafe(32)
        await self.tokens_recuperacion.crear(
            TokenRecuperacion(
                usuario_id=usuario.id,
                token_hash=hash_token(token),
                expira_en=ahora + timedelta(minutes=settings.recuperacion_token_minutos),
            )
        )
        await self.usuarios.commit()
        base_url = (settings.frontend_url or "http://localhost:3000").rstrip("/")
        enlace = f"{base_url}/restablecer-contrasena?{urlencode({'token': token})}"
        return usuario.correo, enlace

    async def restablecer_contrasena(
        self,
        data: RestablecerContrasenaRequest,
        ip: str | None,
    ) -> None:
        await self.limites.verificar_limite(
            alcance="recuperacion_canjes_ip",
            valor=self.limites._normalizar_ip(ip),
            max_intentos=settings.recuperacion_canjes_ip_max_intentos,
            ventana_segundos=settings.recuperacion_ventana_segundos,
        )
        token = await self.tokens_recuperacion.get_vigente_por_hash(
            hash_token(data.token), bloquear=True
        )
        ahora = _ahora()
        if (
            token is None
            or token.usado_en is not None
            or token.invalidado_en is not None
            or _aware(token.expira_en) <= ahora
        ):
            raise Validacion("El enlace de recuperación no es válido o expiró")

        usuario = await self.usuarios.get_by_id(token.usuario_id)
        if usuario is None or usuario.estado != EstadoUsuario.activo:
            raise Validacion("El enlace de recuperación no es válido o expiró")

        usuario.hash_password = hash_password(data.nueva_contrasena)
        token.usado_en = ahora
        await self.refresh_tokens.revocar_todos_de_usuario(usuario.id)
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion="restablecer_contrasena",
            recurso="usuarios",
            recurso_id=str(usuario.id),
            ip=ip,
        )
        await self.usuarios.commit()

    async def me(self, usuario: Usuario) -> UsuarioRespuesta:
        return UsuarioRespuesta.model_validate(usuario)
