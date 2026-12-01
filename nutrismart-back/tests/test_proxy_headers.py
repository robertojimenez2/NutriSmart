"""Comportamiento de cabeceras proxy y límites compartidos en PostgreSQL."""
import pytest

from nutrismart_back.core.config import settings
from nutrismart_back.core.exceptions import DemasiadosIntentos
from nutrismart_back.core.middleware import IPConfiableMiddleware
from nutrismart_back.repositories.limites_autenticacion import (
    LimiteAutenticacionRepository,
)
from nutrismart_back.services.limites_autenticacion import (
    LimiteAutenticacionService,
)

SECRETO_BFF = "secreto-bff-de-prueba-con-mas-de-32-bytes"


async def _cliente_observado(
    cabeceras: dict[str, str], client: tuple[str, int] = ("10.0.0.5", 8000)
) -> str:
    observado: list[str] = []

    async def aplicacion(scope, receive, send):
        observado.append(scope["client"][0])
        await send({"type": "http.response.start", "status": 204, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    middleware = IPConfiableMiddleware(aplicacion)
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": "/",
        "raw_path": b"/",
        "query_string": b"",
        "root_path": "",
        "headers": [(k.lower().encode(), v.encode()) for k, v in cabeceras.items()],
        "client": client,
        "server": ("test", 80),
    }

    async def recibir():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def enviar(_mensaje):
        return None

    await middleware(scope, recibir, enviar)
    return observado[0]


async def test_bff_confiable_usa_la_ultima_ip_valida_de_xff(monkeypatch):
    monkeypatch.setattr(settings, "bff_shared_secret", SECRETO_BFF)
    assert await _cliente_observado(
        {
            "X-BFF-Secret": SECRETO_BFF,
            "X-Forwarded-For": "203.0.113.9, 198.51.100.27",
        }
    ) == "198.51.100.27"


async def test_bff_sin_secreto_ignora_x_forwarded_for(monkeypatch):
    monkeypatch.setattr(settings, "bff_shared_secret", SECRETO_BFF)
    assert (
        await _cliente_observado({"X-Forwarded-For": "198.51.100.27"})
    ) == "10.0.0.5"


async def test_bff_con_secreto_incorrecto_ignora_x_forwarded_for(monkeypatch):
    monkeypatch.setattr(settings, "bff_shared_secret", SECRETO_BFF)
    assert await _cliente_observado(
        {
            "X-BFF-Secret": "secreto-equivocado",
            "X-Forwarded-For": "198.51.100.27",
        }
    ) == "10.0.0.5"


async def test_bff_acepta_el_secreto_anterior_durante_la_rotacion(monkeypatch):
    monkeypatch.setattr(settings, "bff_shared_secret", SECRETO_BFF)
    monkeypatch.setattr(
        settings, "bff_shared_secret_anterior", "secreto-anterior-con-mas-de-32-bytes"
    )
    assert await _cliente_observado(
        {
            "X-BFF-Secret": "secreto-anterior-con-mas-de-32-bytes",
            "X-Forwarded-For": "198.51.100.28",
        }
    ) == "198.51.100.28"


async def test_login_limita_por_ip_real_del_navegador_recibida_del_bff(
    pg_proxy_client, monkeypatch
):
    from nutrismart_back.core.config import settings

    monkeypatch.setattr(settings, "auth_login_ip_max_attempts", 1)
    monkeypatch.setattr(settings, "auth_login_failure_max_attempts", 20)

    ip_uno = {"X-Forwarded-For": "198.51.100.27"}
    ip_dos = {"X-Forwarded-For": "198.51.100.28"}
    invalidas = {"correo": "admin@test.mx", "contrasena": "Incorrecta123"}

    primera = await pg_proxy_client.post(
        "/api/v1/auth/login", json=invalidas, headers=ip_uno
    )
    assert primera.status_code == 401

    bloqueada = await pg_proxy_client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "Admin1234"},
        headers=ip_uno,
    )
    assert bloqueada.status_code == 429

    otra_ip = await pg_proxy_client.post(
        "/api/v1/auth/login",
        json={"correo": "admin@test.mx", "contrasena": "Admin1234"},
        headers=ip_dos,
    )
    assert otra_ip.status_code == 200


async def test_recuperacion_limita_por_ip_real_del_navegador_recibida_del_bff(
    pg_proxy_client, monkeypatch
):
    from nutrismart_back.core.config import settings

    monkeypatch.setattr(settings, "recuperacion_email_max_intentos", 10)
    monkeypatch.setattr(settings, "recuperacion_ip_max_intentos", 1)

    ip_uno = {"X-Forwarded-For": "203.0.113.10"}
    ip_dos = {"X-Forwarded-For": "203.0.113.11"}

    async def solicitar(correo: str, headers: dict[str, str]):
        return await pg_proxy_client.post(
            "/api/v1/auth/recuperar-contrasena",
            json={"correo": correo},
            headers=headers,
        )

    assert (await solicitar("uno@test.mx", ip_uno)).status_code == 202
    assert (await solicitar("dos@test.mx", ip_uno)).status_code == 429
    assert (await solicitar("dos@test.mx", ip_dos)).status_code == 202


async def test_contador_de_ip_se_comparte_entre_instancias_de_servicio(pg_dbs):
    async with pg_dbs["sesion"]() as sesion_primera:
        primera = LimiteAutenticacionService(
            LimiteAutenticacionRepository(sesion_primera)
        )
        await primera.verificar_limite(
            alcance="test_proxy_ip",
            valor="198.51.100.27",
            max_intentos=1,
            ventana_segundos=3600,
        )

    async with pg_dbs["sesion"]() as sesion_segunda:
        segunda = LimiteAutenticacionService(
            LimiteAutenticacionRepository(sesion_segunda)
        )
        with pytest.raises(DemasiadosIntentos):
            await segunda.verificar_limite(
                alcance="test_proxy_ip",
                valor="198.51.100.27",
                max_intentos=1,
                ventana_segundos=3600,
            )
