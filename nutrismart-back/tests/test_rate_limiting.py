"""Rate limiting de autenticación con PostgreSQL real."""
from sqlalchemy import text
from httpx import AsyncClient


async def test_login_bloquea_y_permite_reintentar_al_expirar(
    pg_client: AsyncClient, pg_dbs, monkeypatch
):
    from nutrismart_back.core.config import settings

    monkeypatch.setattr(settings, "auth_login_ip_max_attempts", 30)
    monkeypatch.setattr(settings, "auth_login_failure_max_attempts", 2)

    credenciales_invalidas = {
        "correo": "admin@test.mx",
        "contrasena": "Incorrecta123",
    }
    for codigo in (401, 429):
        respuesta = await pg_client.post(
            "/api/v1/auth/login", json=credenciales_invalidas
        )
        assert respuesta.status_code == codigo

    assert int(respuesta.headers["Retry-After"]) > 0
    bloqueado = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "Admin1234"},
    )
    assert bloqueado.status_code == 429

    async with pg_dbs["sesion"]() as session:
        filas = (
            await session.execute(
                text("SELECT alcance, intentos FROM limites_autenticacion")
            )
        ).all()
        assert {fila.alcance for fila in filas} == {
            "login_ip",
            "login_identidad",
        }

        await session.execute(
            text(
                "UPDATE limites_autenticacion "
                "SET bloqueado_hasta = now() - interval '1 second', "
                "ventana_iniciada_en = now() - interval '1 hour' "
                "WHERE alcance = 'login_identidad'"
            )
        )
        await session.commit()

    reintento = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "Admin1234"},
    )
    assert reintento.status_code == 200, reintento.text


async def test_login_exitoso_limpia_bloqueo_de_identidad(
    pg_client: AsyncClient, monkeypatch
):
    from nutrismart_back.core.config import settings

    monkeypatch.setattr(settings, "auth_login_ip_max_attempts", 30)
    monkeypatch.setattr(settings, "auth_login_failure_max_attempts", 3)
    credenciales_invalidas = {
        "correo": "admin@test.mx",
        "contrasena": "Incorrecta123",
    }

    for _ in range(2):
        respuesta = await pg_client.post(
            "/api/v1/auth/login", json=credenciales_invalidas
        )
        assert respuesta.status_code == 401

    correcto = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "Admin1234"},
    )
    assert correcto.status_code == 200

    for _ in range(2):
        respuesta = await pg_client.post(
            "/api/v1/auth/login", json=credenciales_invalidas
        )
        assert respuesta.status_code == 401
    respuesta = await pg_client.post(
        "/api/v1/auth/login", json=credenciales_invalidas
    )
    assert respuesta.status_code == 429


async def test_login_limita_por_ip(pg_client: AsyncClient, monkeypatch):
    from nutrismart_back.core.config import settings

    monkeypatch.setattr(settings, "auth_login_ip_max_attempts", 1)
    monkeypatch.setattr(settings, "auth_login_failure_max_attempts", 20)

    respuesta = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "Incorrecta123"},
    )
    assert respuesta.status_code == 401

    bloqueado = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "Admin1234"},
    )
    assert bloqueado.status_code == 429
    assert int(bloqueado.headers["Retry-After"]) > 0
