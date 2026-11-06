"""Utilidades compartidas para pruebas de integración (auth y vínculo)."""
from datetime import date

from httpx import AsyncClient


async def login(client: AsyncClient, correo: str, contrasena: str) -> dict[str, str]:
    respuesta = await client.post(
        "/api/v1/auth/login", json={"correo": correo, "contrasena": contrasena}
    )
    assert respuesta.status_code == 200, respuesta.text
    return {"Authorization": f"Bearer {respuesta.json()['access_token']}"}


async def obtener_nutriologo_pendiente(
    client: AsyncClient, admin_headers: dict[str, str], correo: str
) -> dict:
    respuesta = await client.get(
        "/api/v1/admin/nutriologos",
        headers=admin_headers,
        params={"estado": "pendiente", "busqueda": correo},
    )
    assert respuesta.status_code == 200, respuesta.text
    perfiles = [
        perfil
        for perfil in respuesta.json()["items"]
        if perfil["correo"].casefold() == correo.casefold()
    ]
    assert len(perfiles) == 1
    return perfiles[0]


async def nutriologo_activo(
    client: AsyncClient, admin_headers: dict[str, str], datos: dict
) -> tuple[dict, dict[str, str]]:
    """Registra y aprueba un nutriólogo; devuelve (perfil, headers)."""
    respuesta = await client.post("/api/v1/auth/registro/nutriologo", json=datos)
    assert respuesta.status_code == 202, respuesta.text
    perfil = await obtener_nutriologo_pendiente(
        client, admin_headers, datos["correo"]
    )

    respuesta = await client.post(
        f"/api/v1/admin/nutriologos/{perfil['id']}/aprobar", headers=admin_headers
    )
    assert respuesta.status_code == 200, respuesta.text

    headers = await login(client, datos["correo"], datos["contrasena"])
    return perfil, headers


NUTRIOLOGO_BASE = {
    "correo": "nutri@test.mx",
    "contrasena": "Nutri1234",
    "nombre": "Ana",
    "apellidos": "López",
    "telefono": "5555555555",
}


async def paciente_vinculado(
    client: AsyncClient,
    admin_headers: dict[str, str],
    *,
    correo_nutriologo: str = "nutri@test.mx",
    correo_paciente: str = "paciente@test.mx",
) -> tuple[dict, dict[str, str], dict[str, str]]:
    """Crea nutriólogo aprobado + paciente con vínculo activo.

    Devuelve (paciente, headers_nutriologo, headers_paciente).
    """
    _, headers_nutriologo = await nutriologo_activo(
        client,
        admin_headers,
        {**NUTRIOLOGO_BASE, "correo": correo_nutriologo},
    )

    respuesta = await client.post(
        "/api/v1/invitaciones", headers=headers_nutriologo, json={"correo": correo_paciente}
    )
    assert respuesta.status_code == 201, respuesta.text
    token = respuesta.json()["token"]

    respuesta = await client.post(
        "/api/v1/auth/registro/paciente",
        json={
            "token": token,
            "contrasena": "Paciente1234",
            "nombre": "Pepito",
            "apellidos": "Pérez",
            "fecha_nacimiento": date(1990, 1, 1).isoformat(),
        },
    )
    assert respuesta.status_code == 201, respuesta.text

    headers_paciente = await login(client, correo_paciente, "Paciente1234")
    respuesta = await client.post(
        "/api/v1/pacientes/me/vinculo/aceptar",
        headers=headers_paciente,
        json={
            "aviso_version": "test-v1",
            "acepto_aviso_privacidad": True,
            "consiento_datos_sensibles": True,
        },
    )
    assert respuesta.status_code == 200, respuesta.text

    respuesta = await client.get("/api/v1/pacientes", headers=headers_nutriologo)
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["total"] == 1
    return respuesta.json()["items"][0], headers_nutriologo, headers_paciente
