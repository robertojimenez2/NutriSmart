"""Pruebas de los CRUD de nutriólogos, pacientes y admin."""
from datetime import datetime, timedelta, timezone

import jwt
from httpx import AsyncClient

from ayudantes import obtener_nutriologo_pendiente
from nutrismart_back.core.config import settings
from nutrismart_back.core.security import create_access_token, hash_token
from nutrismart_back.models.usuarios import EstadoUsuario, RefreshToken, Usuario
from sqlalchemy import select

NUTRIOLOGO = {
    "correo": "nutri@test.mx",
    "contrasena": "Nutri1234",
    "nombre": "Ana",
    "apellidos": "López",
    "cedula_profesional": "CED-001",
    "telefono": "5555555555",
}


async def _login(client: AsyncClient, correo: str, contrasena: str) -> dict[str, str]:
    respuesta = await client.post(
        "/api/v1/auth/login", json={"correo": correo, "contrasena": contrasena}
    )
    assert respuesta.status_code == 200, respuesta.text
    return {"Authorization": f"Bearer {respuesta.json()['access_token']}"}


async def _registrar_nutriologo(
    client: AsyncClient, admin_headers: dict[str, str], datos: dict | None = None
) -> dict:
    datos = datos or NUTRIOLOGO
    respuesta = await client.post(
        "/api/v1/auth/registro/nutriologo", json=datos
    )
    assert respuesta.status_code == 202, respuesta.text
    return await obtener_nutriologo_pendiente(client, admin_headers, datos["correo"])


async def _aprobar_nutriologo(
    client: AsyncClient, admin_headers: dict[str, str], nutriologo_id: str
) -> None:
    respuesta = await client.post(
        f"/api/v1/admin/nutriologos/{nutriologo_id}/aprobar", headers=admin_headers
    )
    assert respuesta.status_code == 200, respuesta.text


async def _nutriologo_activo(
    client: AsyncClient, admin_headers: dict[str, str], datos: dict | None = None
) -> tuple[dict, dict[str, str]]:
    nutriologo = await _registrar_nutriologo(client, admin_headers, datos)
    await _aprobar_nutriologo(client, admin_headers, nutriologo["id"])
    headers = await _login(client, nutriologo["correo"], (datos or NUTRIOLOGO)["contrasena"])
    return nutriologo, headers


async def test_sin_token_responde_401(client: AsyncClient):
    respuesta = await client.get("/api/v1/pacientes")
    assert respuesta.status_code == 401


async def test_refresh_rota_tokens_rechaza_replay_y_logout(
    pg_client: AsyncClient, pg_sesion
):
    inicio = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "Admin1234"},
    )
    assert inicio.status_code == 200
    token_original = inicio.json()["refresh_token"]
    payload_inicial = jwt.decode(
        inicio.json()["access_token"],
        settings.jwt_secret,
        algorithms=["HS256"],
    )
    async with pg_sesion() as db:
        registro_original = await db.scalar(
            select(RefreshToken).where(
                RefreshToken.token_hash == hash_token(token_original)
            )
        )
        assert registro_original is not None
        fin_sesion = registro_original.expira_en
    assert abs(
        payload_inicial["sesion_exp"]
        - payload_inicial["iat"]
        - settings.jwt_session_hours * 60 * 60
    ) <= 1

    rotacion = await pg_client.post(
        "/api/v1/auth/refresh", json={"refresh_token": token_original}
    )
    assert rotacion.status_code == 200
    token_rotado = rotacion.json()["refresh_token"]
    assert token_rotado != token_original
    async with pg_sesion() as db:
        registro_rotado = await db.scalar(
            select(RefreshToken).where(
                RefreshToken.token_hash == hash_token(token_rotado)
            )
        )
        assert registro_rotado is not None
        assert registro_rotado.expira_en == fin_sesion
    payload_rotado = jwt.decode(
        rotacion.json()["access_token"],
        settings.jwt_secret,
        algorithms=["HS256"],
    )
    assert payload_rotado["sesion_exp"] == int(fin_sesion.timestamp())

    replay = await pg_client.post(
        "/api/v1/auth/refresh", json={"refresh_token": token_original}
    )
    assert replay.status_code == 401

    segunda_rotacion = await pg_client.post(
        "/api/v1/auth/refresh", json={"refresh_token": token_rotado}
    )
    assert segunda_rotacion.status_code == 200
    token_sesion = segunda_rotacion.json()["refresh_token"]
    payload_segunda_rotacion = jwt.decode(
        segunda_rotacion.json()["access_token"],
        settings.jwt_secret,
        algorithms=["HS256"],
    )
    assert payload_segunda_rotacion["sesion_exp"] == payload_inicial["sesion_exp"]

    logout = await pg_client.post(
        "/api/v1/auth/logout", json={"refresh_token": token_sesion}
    )
    assert logout.status_code == 204
    revocado = await pg_client.post(
        "/api/v1/auth/refresh", json={"refresh_token": token_sesion}
    )
    assert revocado.status_code == 401


async def test_login_no_enumera_correo_inexistente_y_cuenta_no_activa(
    pg_client: AsyncClient, pg_sesion
):
    incorrecta = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "Incorrecta123"},
    )
    inexistente = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": "nadie@test.mx", "contrasena": "Incorrecta123"},
    )
    assert incorrecta.status_code == inexistente.status_code == 401
    assert incorrecta.content == inexistente.content

    async with pg_sesion() as db:
        admin = await db.scalar(
            select(Usuario).where(Usuario.correo == "admin@test.mx")
        )
        assert admin is not None
        admin.estado = EstadoUsuario.suspendido
        await db.commit()
    suspendida = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "Admin1234"},
    )
    assert suspendida.status_code == inexistente.status_code
    assert suspendida.content == inexistente.content


async def test_jwt_expirado_manipulado_clave_incorrecta_y_alg_none_son_401(
    pg_client: AsyncClient,
):
    inicio = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "Admin1234"},
    )
    assert inicio.status_code == 200
    token = inicio.json()["access_token"]
    payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    expirado = {**payload, "exp": int((datetime.now(timezone.utc) - timedelta(minutes=1)).timestamp())}
    tokens_invalidos = [
        jwt.encode(expirado, settings.jwt_secret, algorithm="HS256"),
        token[:-1] + ("a" if token[-1] != "a" else "b"),
        jwt.encode(payload, "clave-distinta-de-la-aplicacion-larga", algorithm="HS256"),
        jwt.encode(payload, key="", algorithm="none"),
    ]

    for token_invalido in tokens_invalidos:
        respuesta = await pg_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token_invalido}"},
        )
        assert respuesta.status_code == 401


async def test_access_token_sigue_vigente_hasta_expirar_tras_cambio_y_logout(
    pg_client: AsyncClient,
):
    inicio = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "Admin1234"},
    )
    headers = {"Authorization": f"Bearer {inicio.json()['access_token']}"}

    cambio = await pg_client.put(
        "/api/v1/auth/me/contrasena",
        headers=headers,
        json={
            "contrasena_actual": "Admin1234",
            "contrasena_nueva": "NuevaClave123",
        },
    )
    assert cambio.status_code == 204
    assert (await pg_client.get("/api/v1/auth/me", headers=headers)).status_code == 200
    assert (
        await pg_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": inicio.json()["refresh_token"]},
        )
    ).status_code == 401

    nueva_sesion = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "NuevaClave123"},
    )
    assert nueva_sesion.status_code == 200
    cerrar = await pg_client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": nueva_sesion.json()["refresh_token"]},
    )
    assert cerrar.status_code == 204
    assert (await pg_client.get("/api/v1/auth/me", headers=headers)).status_code == 200


async def test_login_bloquea_tras_intentos_fallidos(client: AsyncClient, monkeypatch):
    from nutrismart_back.core.config import settings

    monkeypatch.setattr(settings, "auth_login_ip_max_attempts", 30)
    monkeypatch.setattr(settings, "auth_login_failure_max_attempts", 2)

    for esperado in (401, 429):
        respuesta = await client.post(
            "/api/v1/auth/login",
            json={"correo": "admin@test.mx", "contrasena": "Incorrecta123"},
        )
        assert respuesta.status_code == esperado

    assert int(respuesta.headers["Retry-After"]) > 0
    bloqueado = await client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "Admin1234"},
    )
    assert bloqueado.status_code == 429


async def test_login_correcto_reinicia_fallos_de_identidad(
    client: AsyncClient, monkeypatch
):
    from nutrismart_back.core.config import settings

    monkeypatch.setattr(settings, "auth_login_ip_max_attempts", 30)
    monkeypatch.setattr(settings, "auth_login_failure_max_attempts", 3)
    datos_incorrectos = {
        "correo": "admin@test.mx",
        "contrasena": "Incorrecta123",
    }

    for _ in range(2):
        respuesta = await client.post("/api/v1/auth/login", json=datos_incorrectos)
        assert respuesta.status_code == 401

    correcto = await client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "Admin1234"},
    )
    assert correcto.status_code == 200

    for _ in range(2):
        respuesta = await client.post("/api/v1/auth/login", json=datos_incorrectos)
        assert respuesta.status_code == 401
    respuesta = await client.post("/api/v1/auth/login", json=datos_incorrectos)
    assert respuesta.status_code == 429


async def test_nutriologo_pendiente_no_puede_operar(
    client: AsyncClient, admin_headers: dict[str, str]
):
    nutriologo = await _registrar_nutriologo(client, admin_headers)
    login_pendiente = await client.post(
        "/api/v1/auth/login",
        json={
            "correo": NUTRIOLOGO["correo"],
            "contrasena": NUTRIOLOGO["contrasena"],
        },
    )
    assert login_pendiente.status_code == 401
    headers = {
        "Authorization": (
            "Bearer "
            + create_access_token(nutriologo["usuario_id"], "nutriologo")
        )
    }

    respuesta = await client.get("/api/v1/nutriologo/perfil", headers=headers)
    assert respuesta.status_code == 403

    respuesta = await client.get(
        f"/api/v1/admin/nutriologos/{nutriologo['id']}", headers=admin_headers
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "pendiente"


async def test_admin_aprueba_y_nutriologo_consulta_perfil(
    client: AsyncClient, admin_headers: dict[str, str]
):
    nutriologo, headers = await _nutriologo_activo(client, admin_headers)

    respuesta = await client.get("/api/v1/nutriologo/perfil", headers=headers)
    assert respuesta.status_code == 200
    assert respuesta.json()["correo"] == NUTRIOLOGO["correo"]
    assert respuesta.json()["estado"] == "activo"

    respuesta = await client.patch(
        "/api/v1/nutriologo/perfil", headers=headers, json={"telefono": "9999999999"}
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["telefono"] == "9999999999"

    respuesta = await client.get(
        f"/api/v1/admin/nutriologos/{nutriologo['id']}", headers=admin_headers
    )
    assert respuesta.status_code == 200


async def test_admin_suspende_y_reactiva(
    client: AsyncClient, admin_headers: dict[str, str]
):
    nutriologo, headers = await _nutriologo_activo(client, admin_headers)

    respuesta = await client.post(
        f"/api/v1/admin/nutriologos/{nutriologo['id']}/suspender", headers=admin_headers
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "suspendido"

    respuesta = await client.get("/api/v1/nutriologo/perfil", headers=headers)
    assert respuesta.status_code == 403

    respuesta = await client.post(
        f"/api/v1/admin/nutriologos/{nutriologo['id']}/reactivar", headers=admin_headers
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "activo"


async def test_nutriologo_rechazado_con_access_token_no_puede_operar(
    client: AsyncClient, admin_headers: dict[str, str]
):
    nutriologo = await _registrar_nutriologo(client, admin_headers)
    headers = {
        "Authorization": (
            "Bearer "
            + create_access_token(nutriologo["usuario_id"], "nutriologo")
        )
    }

    rechazo = await client.post(
        f"/api/v1/admin/nutriologos/{nutriologo['id']}/rechazar",
        headers=admin_headers,
        json={"motivo": "Solicitud de prueba"},
    )
    assert rechazo.status_code == 200

    acceso = await client.get("/api/v1/nutriologo/perfil", headers=headers)
    assert acceso.status_code == 403


async def test_solicitud_de_cambio_aprobada_actualiza_perfil(
    client: AsyncClient, admin_headers: dict[str, str]
):
    _, headers = await _nutriologo_activo(client, admin_headers)

    respuesta = await client.post(
        "/api/v1/nutriologo/solicitudes-cambio",
        headers=headers,
        json={"nombre": "Ana María"},
    )
    assert respuesta.status_code == 201, respuesta.text
    solicitud_id = respuesta.json()["id"]

    respuesta = await client.get(
        "/api/v1/admin/solicitudes-cambio", headers=admin_headers
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["total"] == 1

    respuesta = await client.post(
        f"/api/v1/admin/solicitudes-cambio/{solicitud_id}/aprobar",
        headers=admin_headers,
    )
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["estado"] == "aprobada"

    respuesta = await client.get("/api/v1/nutriologo/perfil", headers=headers)
    assert respuesta.json()["nombre"] == "Ana María"


async def test_flujo_paciente_por_invitacion_y_aislamiento(
    client: AsyncClient, admin_headers: dict[str, str]
):
    _, headers = await _nutriologo_activo(client, admin_headers)

    respuesta = await client.post(
        "/api/v1/invitaciones",
        headers=headers,
        json={"correo": "paciente@test.mx"},
    )
    assert respuesta.status_code == 201, respuesta.text
    token = respuesta.json()["token"]
    assert token

    respuesta = await client.get(f"/api/v1/invitaciones/validar/{token}")
    assert respuesta.status_code == 200
    assert respuesta.json()["correo"] == "paciente@test.mx"

    respuesta = await client.post(
        "/api/v1/auth/registro/paciente",
        json={
            "token": token,
            "contrasena": "Paciente1234",
            "nombre": "Pepito",
            "apellidos": "Pérez",
            "fecha_nacimiento": "1990-01-01",
        },
    )
    assert respuesta.status_code == 201, respuesta.text

    paciente_headers = await _login(client, "paciente@test.mx", "Paciente1234")
    respuesta = await client.get("/api/v1/pacientes/me", headers=paciente_headers)
    assert respuesta.status_code == 200
    assert respuesta.json()["estado_vinculo"] == "pendiente"

    respuesta = await client.post(
        "/api/v1/pacientes/me/vinculo/aceptar",
        headers=paciente_headers,
        json={
            "aviso_version": "test-v1",
            "acepto_aviso_privacidad": True,
            "consiento_datos_sensibles": True,
        },
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["estado_vinculo"] == "activo"

    respuesta = await client.get("/api/v1/pacientes", headers=headers)
    assert respuesta.status_code == 200
    assert respuesta.json()["total"] == 1
    paciente_id = respuesta.json()["items"][0]["id"]

    respuesta = await client.patch(
        f"/api/v1/pacientes/{paciente_id}", headers=headers, json={"telefono": "7777777777"}
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["telefono"] == "7777777777"

    otro = {
        "correo": "nutri2@test.mx",
        "contrasena": "Nutri1234",
        "nombre": "Beto",
        "apellidos": "Díaz",
    }
    _, headers_otro = await _nutriologo_activo(client, admin_headers, otro)
    respuesta = await client.get(f"/api/v1/pacientes/{paciente_id}", headers=headers_otro)
    assert respuesta.status_code == 404

    respuesta = await client.delete(f"/api/v1/pacientes/{paciente_id}", headers=headers)
    assert respuesta.status_code == 204

    respuesta = await client.get(f"/api/v1/pacientes/{paciente_id}", headers=headers)
    assert respuesta.status_code == 404
