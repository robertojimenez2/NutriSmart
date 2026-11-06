"""Autenticación: login, refresh, logout, registro y recuperación de contraseña (RF01-RF03, RF09)."""
from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response, status

from nutrismart_back.core.deps import get_current_user
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.schemas.invitaciones import RegistroPacienteRequest
from nutrismart_back.schemas.usuarios import (
    CambioContrasenaRequest,
    LoginRequest,
    LogoutRequest,
    MensajeRecuperacionRespuesta,
    MensajeRegistroRespuesta,
    RecuperarContrasenaRequest,
    RefreshRequest,
    RegistroNutriologoRequest,
    RestablecerContrasenaRequest,
    TokenRespuesta,
    UsuarioRespuesta,
)
from nutrismart_back.services.usuarios import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/registro/nutriologo",
    response_model=MensajeRegistroRespuesta,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Pre-registro de nutriólogo",
    description=(
        "Recibe una solicitud sin revelar si el correo ya tiene una cuenta. "
        "Las solicitudes nuevas quedan pendientes de aprobación (RF01)."
    ),
)
async def registrar_nutriologo(
    data: RegistroNutriologoRequest,
    service: AuthService = Depends(),
) -> MensajeRegistroRespuesta:
    return await service.registro_nutriologo(data)


@router.post(
    "/registro/paciente",
    response_model=UsuarioRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Registro de paciente por invitación",
    description="Registra la cuenta del paciente a partir de una invitación válida (RF12).",
)
async def registrar_paciente(
    data: RegistroPacienteRequest,
    service: AuthService = Depends(),
) -> UsuarioRespuesta:
    return await service.registro_paciente(data)


@router.post(
    "/login",
    response_model=TokenRespuesta,
    summary="Inicio de sesión",
    description="Autentica por correo y contraseña. Devuelve token de acceso y refresh token.",
    responses={
        429: {
            "description": "Límite de intentos alcanzado",
            "headers": {
                "Retry-After": {
                    "description": "Segundos hasta que se permita un nuevo intento",
                    "schema": {"type": "integer"},
                }
            },
        }
    },
)
async def login(
    data: LoginRequest, request: Request, service: AuthService = Depends()
) -> TokenRespuesta:
    ip = request.client.host if request.client is not None else None
    return await service.login(data, ip)


@router.post(
    "/refresh",
    response_model=TokenRespuesta,
    summary="Renovar sesión",
    description="Rota el refresh token y emite un nuevo par de tokens (RF03).",
)
async def refresh(data: RefreshRequest, service: AuthService = Depends()) -> TokenRespuesta:
    return await service.refresh(data)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cerrar sesión",
    description="Revoca el refresh token indicado (RF03).",
)
async def logout(data: LogoutRequest, service: AuthService = Depends()) -> Response:
    await service.logout(data)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/recuperar-contrasena",
    response_model=MensajeRecuperacionRespuesta,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Solicitar recuperación de contraseña",
    responses={
        429: {
            "description": "Límite de solicitudes alcanzado",
            "headers": {
                "Retry-After": {
                    "description": "Segundos hasta que se permita un nuevo intento",
                    "schema": {"type": "integer"},
                }
            },
        }
    },
)
async def recuperar_contrasena(
    data: RecuperarContrasenaRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    service: AuthService = Depends(),
) -> MensajeRecuperacionRespuesta:
    ip = request.client.host if request.client is not None else None
    correo = await service.solicitar_recuperacion(data, ip)
    if correo is not None:
        background_tasks.add_task(
            service.email_sender.enviar_recuperacion,
            correo[0],
            correo[1],
        )
    return MensajeRecuperacionRespuesta(
        mensaje=(
            "Si la cuenta existe y está activa, recibirás instrucciones "
            "para restablecer tu contraseña."
        )
    )


@router.post(
    "/restablecer-contrasena",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Restablecer contraseña con un enlace de un solo uso",
    responses={
        429: {
            "description": "Límite de intentos alcanzado",
            "headers": {
                "Retry-After": {
                    "description": "Segundos hasta que se permita un nuevo intento",
                    "schema": {"type": "integer"},
                }
            },
        },
        422: {"description": "Enlace de recuperación inválido, expirado o usado"},
    },
)
async def restablecer_contrasena(
    data: RestablecerContrasenaRequest,
    request: Request,
    service: AuthService = Depends(),
) -> Response:
    ip = request.client.host if request.client is not None else None
    await service.restablecer_contrasena(data, ip)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/me",
    response_model=UsuarioRespuesta,
    summary="Consultar mi cuenta",
)
async def me(
    user: Usuario = Depends(get_current_user),
    service: AuthService = Depends(),
) -> UsuarioRespuesta:
    return await service.me(user)


@router.put(
    "/me/contrasena",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cambiar contraseña",
    description="Cambia la contraseña y revoca las sesiones activas (RF09).",
)
async def cambiar_contrasena(
    data: CambioContrasenaRequest,
    user: Usuario = Depends(get_current_user),
    service: AuthService = Depends(),
) -> Response:
    await service.cambiar_contrasena(user, data)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
