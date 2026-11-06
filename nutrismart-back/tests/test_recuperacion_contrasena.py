"""Flujo de recuperación de contraseña con PostgreSQL real."""
import asyncio
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit

import pytest
from httpx import AsyncClient
from sqlalchemy import delete, select, text

from nutrismart_back.core.config import settings
from nutrismart_back.core.deps import get_email_sender
from nutrismart_back.core.security import hash_token
from nutrismart_back.main import app
from nutrismart_back.models.bitacora import Bitacora
from nutrismart_back.models.limites_autenticacion import LimiteAutenticacion
from nutrismart_back.models.usuarios import EstadoUsuario, TokenRecuperacion, Usuario

NUTRIOLOGO_REGISTRO = {
    "correo": "nutri@test.mx",
    "contrasena": "Nutri1234",
    "nombre": "Ana",
    "apellidos": "López",
}


class RemitenteFalso:
    def __init__(self) -> None:
        self.correos: list[tuple[str, str]] = []

    async def enviar_recuperacion(self, destinatario: str, enlace: str) -> None:
        self.correos.append((destinatario, enlace))


@pytest.fixture
def remitente_falso():
    remitente = RemitenteFalso()
    app.dependency_overrides[get_email_sender] = lambda: remitente
    yield remitente
    app.dependency_overrides.pop(get_email_sender, None)


async def _solicitar(client: AsyncClient, correo: str):
    return await client.post(
        "/api/v1/auth/recuperar-contrasena",
        json={"correo": correo},
    )


def _token_del_enlace(enlace: str) -> str:
    return parse_qs(urlsplit(enlace).query)["token"][0]


async def test_recuperacion_completa_revoca_sesiones_y_no_registra_token(
    pg_client: AsyncClient, pg_sesion, remitente_falso: RemitenteFalso, caplog
):
    caplog.set_level("DEBUG")
    sesion = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "Admin1234"},
    )
    refresh_anterior = sesion.json()["refresh_token"]

    respuesta = await _solicitar(pg_client, "admin@test.mx")
    assert respuesta.status_code == 202
    assert respuesta.json() == {
        "mensaje": (
            "Si la cuenta existe y está activa, recibirás instrucciones "
            "para restablecer tu contraseña."
        )
    }
    assert len(remitente_falso.correos) == 1
    destinatario, enlace = remitente_falso.correos[0]
    assert destinatario == "admin@test.mx"
    token = _token_del_enlace(enlace)

    restablecer = await pg_client.post(
        "/api/v1/auth/restablecer-contrasena",
        json={"token": token, "nueva_contrasena": "NuevaClave123"},
    )
    assert restablecer.status_code == 204
    replay = await pg_client.post(
        "/api/v1/auth/restablecer-contrasena",
        json={"token": token, "nueva_contrasena": "OtraClave123"},
    )
    assert replay.status_code == 422
    assert replay.json() == {"detail": "El enlace de recuperación no es válido o expiró"}

    inicio_nuevo = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "NuevaClave123"},
    )
    assert inicio_nuevo.status_code == 200
    refresh_revocado = await pg_client.post(
        "/api/v1/auth/refresh", json={"refresh_token": refresh_anterior}
    )
    assert refresh_revocado.status_code == 401

    async with pg_sesion() as db:
        registro = await db.scalar(
            select(TokenRecuperacion).where(
                TokenRecuperacion.token_hash == hash_token(token)
            )
        )
        assert registro is not None
        assert registro.usado_en is not None
        resultado_eventos = await db.execute(
            text("SELECT accion FROM bitacora WHERE accion = 'restablecer_contrasena'")
        )
        eventos = resultado_eventos.scalars().all()
        auditoria = (
            await db.scalars(
                select(Bitacora).where(Bitacora.accion == "restablecer_contrasena")
            )
        ).all()
        assert eventos == ["restablecer_contrasena"]
        assert token not in repr(auditoria)
    assert token not in caplog.text
    assert destinatario not in caplog.text
    assert "Admin1234" not in caplog.text
    assert "NuevaClave123" not in caplog.text


@pytest.mark.parametrize(
    "estado",
    [EstadoUsuario.pendiente, EstadoUsuario.rechazado, EstadoUsuario.suspendido],
)
async def test_respuesta_uniforme_para_cuenta_inexistente_y_no_activa(
    pg_client: AsyncClient,
    pg_sesion,
    remitente_falso: RemitenteFalso,
    estado: EstadoUsuario,
):
    async with pg_sesion() as db:
        admin = await db.scalar(
            select(Usuario).where(Usuario.correo == "admin@test.mx")
        )
        assert admin is not None
        admin.estado = estado
        await db.commit()

    inexistente = await _solicitar(pg_client, "nadie@test.mx")
    suspendida = await _solicitar(pg_client, "admin@test.mx")
    assert inexistente.status_code == suspendida.status_code == 202
    assert inexistente.content == suspendida.content
    assert remitente_falso.correos == []


async def test_solicitud_nueva_invalida_token_anterior(
    pg_client: AsyncClient, remitente_falso: RemitenteFalso
):
    assert (await _solicitar(pg_client, "admin@test.mx")).status_code == 202
    token_anterior = _token_del_enlace(remitente_falso.correos[-1][1])
    assert (await _solicitar(pg_client, "admin@test.mx")).status_code == 202
    token_nuevo = _token_del_enlace(remitente_falso.correos[-1][1])

    anterior = await pg_client.post(
        "/api/v1/auth/restablecer-contrasena",
        json={"token": token_anterior, "nueva_contrasena": "NuevaClave123"},
    )
    nuevo = await pg_client.post(
        "/api/v1/auth/restablecer-contrasena",
        json={"token": token_nuevo, "nueva_contrasena": "NuevaClave123"},
    )
    assert anterior.status_code == 422
    assert nuevo.status_code == 204


@pytest.mark.parametrize("token", ["no-existe", "token-manipulado"])
async def test_token_desconocido_o_manipulado_mensaje_generico(
    pg_client: AsyncClient, token: str
):
    respuesta = await pg_client.post(
        "/api/v1/auth/restablecer-contrasena",
        json={"token": token, "nueva_contrasena": "NuevaClave123"},
    )
    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": "El enlace de recuperación no es válido o expiró"}


async def test_token_expirado_responde_422(
    pg_client: AsyncClient, pg_sesion, remitente_falso: RemitenteFalso
):
    await _solicitar(pg_client, "admin@test.mx")
    token = _token_del_enlace(remitente_falso.correos[-1][1])
    async with pg_sesion() as db:
        registro = await db.scalar(
            select(TokenRecuperacion).where(
                TokenRecuperacion.token_hash == hash_token(token)
            )
        )
        assert registro is not None
        registro.expira_en = datetime.now(timezone.utc) - timedelta(seconds=1)
        await db.commit()

    respuesta = await pg_client.post(
        "/api/v1/auth/restablecer-contrasena",
        json={"token": token, "nueva_contrasena": "NuevaClave123"},
    )
    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": "El enlace de recuperación no es válido o expiró"}


async def test_dos_canjes_simultaneos_solo_permiten_uno(
    pg_client: AsyncClient, remitente_falso: RemitenteFalso, monkeypatch
):
    monkeypatch.setattr(settings, "recuperacion_canjes_ip_max_intentos", 10)
    await _solicitar(pg_client, "admin@test.mx")
    token = _token_del_enlace(remitente_falso.correos[-1][1])

    async def canjear(contrasena: str):
        return await pg_client.post(
            "/api/v1/auth/restablecer-contrasena",
            json={"token": token, "nueva_contrasena": contrasena},
        )

    primero, segundo = await asyncio.gather(
        canjear("NuevaClave123"),
        canjear("OtraClave123"),
    )
    assert sorted([primero.status_code, segundo.status_code]) == [204, 422]


async def test_limites_de_solicitud_por_correo_y_por_ip(
    pg_client: AsyncClient, pg_sesion, monkeypatch
):
    monkeypatch.setattr(settings, "recuperacion_email_max_intentos", 1)
    monkeypatch.setattr(settings, "recuperacion_ip_max_intentos", 10)
    assert (await _solicitar(pg_client, "nadie@test.mx")).status_code == 202
    limite_correo = await _solicitar(pg_client, "nadie@test.mx")
    assert limite_correo.status_code == 429
    assert int(limite_correo.headers["Retry-After"]) > 0

    async with pg_sesion() as db:
        await db.execute(delete(LimiteAutenticacion))
        await db.commit()

    monkeypatch.setattr(settings, "recuperacion_email_max_intentos", 10)
    monkeypatch.setattr(settings, "recuperacion_ip_max_intentos", 1)
    primera_ip = await _solicitar(pg_client, "uno@test.mx")
    segunda_ip = await _solicitar(pg_client, "dos@test.mx")
    assert primera_ip.status_code == 202
    assert segunda_ip.status_code == 429


async def test_limite_de_canjes_por_ip(pg_client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "recuperacion_canjes_ip_max_intentos", 1)
    for token in ("token-uno", "token-dos"):
        respuesta = await pg_client.post(
            "/api/v1/auth/restablecer-contrasena",
            json={"token": token, "nueva_contrasena": "NuevaClave123"},
        )
    assert respuesta.status_code == 429


async def test_registro_nutriologo_no_enumera_correos(
    pg_client: AsyncClient,
):
    endpoint = "/api/v1/auth/registro/nutriologo"
    primero = await pg_client.post(endpoint, json=NUTRIOLOGO_REGISTRO)
    duplicado = await pg_client.post(endpoint, json=NUTRIOLOGO_REGISTRO)

    assert primero.status_code == duplicado.status_code == 202
    assert primero.content == duplicado.content
    assert primero.json() == {
        "mensaje": (
            "Si la solicitud puede procesarse, continuará con la revisión de la cuenta."
        )
    }


async def test_registros_concurrentes_con_correo_igual_responden_igual(
    pg_client: AsyncClient,
):
    endpoint = "/api/v1/auth/registro/nutriologo"
    primero, segundo = await asyncio.gather(
        pg_client.post(endpoint, json=NUTRIOLOGO_REGISTRO),
        pg_client.post(endpoint, json=NUTRIOLOGO_REGISTRO),
    )
    assert primero.status_code == segundo.status_code == 202
    assert primero.content == segundo.content


async def test_contrasena_debil_rechazada(pg_client: AsyncClient):
    respuesta = await pg_client.post(
        "/api/v1/auth/restablecer-contrasena",
        json={"token": "token-valido-formato", "nueva_contrasena": "password123"},
    )
    assert respuesta.status_code == 422
