"""Flujo de consentimiento de privacidad contra PostgreSQL real."""
import asyncio
from datetime import date
from hashlib import sha256
from uuid import UUID

from sqlalchemy import func, select

from nutrismart_back.core.config import settings
from nutrismart_back.models.bitacora import Bitacora
from nutrismart_back.models.consentimientos import Consentimiento
from nutrismart_back.models.pacientes import EstadoVinculo
from ayudantes import NUTRIOLOGO_BASE, login, nutriologo_activo


async def test_registros_concurrentes_con_invitacion_solo_crean_un_paciente(
    pg_client, pg_admin_headers
):
    _, nutriologo_headers = await nutriologo_activo(
        pg_client,
        pg_admin_headers,
        {**NUTRIOLOGO_BASE, "correo": "nutri-concurrencia@test.mx"},
    )
    invitacion = await pg_client.post(
        "/api/v1/invitaciones",
        headers=nutriologo_headers,
        json={"correo": "registro-concurrente@test.mx"},
    )
    assert invitacion.status_code == 201
    registro = {
        "token": invitacion.json()["token"],
        "contrasena": "Paciente1234",
        "nombre": "Prueba",
        "apellidos": "Concurrente",
        "fecha_nacimiento": date(1990, 1, 1).isoformat(),
    }

    primero, segundo = await asyncio.gather(
        pg_client.post("/api/v1/auth/registro/paciente", json=registro),
        pg_client.post("/api/v1/auth/registro/paciente", json=registro),
    )
    assert sorted((primero.status_code, segundo.status_code)) == [201, 401]


def _aceptacion(version: str = "test-v1") -> dict[str, object]:
    return {
        "aviso_version": version,
        "acepto_aviso_privacidad": True,
        "consiento_datos_sensibles": True,
    }


async def _crear_paciente_pendiente(
    client,
    admin_headers,
    *,
    correo: str,
    fecha_nacimiento: date | None = date(1990, 1, 1),
):
    _, nutriologo_headers = await nutriologo_activo(
        client,
        admin_headers,
        {**NUTRIOLOGO_BASE, "correo": f"nutri-{correo}"},
    )
    invitacion = await client.post(
        "/api/v1/invitaciones",
        headers=nutriologo_headers,
        json={"correo": correo},
    )
    assert invitacion.status_code == 201, invitacion.text
    registro = {
        "token": invitacion.json()["token"],
        "contrasena": "Paciente1234",
        "nombre": "Prueba",
        "apellidos": "Consentimiento",
        "fecha_nacimiento": (
            fecha_nacimiento.isoformat() if fecha_nacimiento is not None else None
        ),
    }
    respuesta = await client.post("/api/v1/auth/registro/paciente", json=registro)
    assert respuesta.status_code == 201, respuesta.text
    paciente_headers = await login(client, correo, "Paciente1234")
    return nutriologo_headers, paciente_headers


async def test_aceptar_vinculo_guarda_evidencia_versionada_y_bitacora(
    pg_client, pg_admin_headers, pg_sesion
):
    _, paciente_headers = await _crear_paciente_pendiente(
        pg_client, pg_admin_headers, correo="consentir@test.mx"
    )
    aviso = await pg_client.get(
        "/api/v1/pacientes/me/consentimientos/aviso-vigente",
        headers=paciente_headers,
    )
    assert aviso.status_code == 200
    texto = aviso.json()["texto"]
    assert aviso.json()["version"] == "test-v1"
    assert aviso.json()["sha256"] == sha256(texto.encode("utf-8")).hexdigest()

    rechazo = await pg_client.post(
        "/api/v1/pacientes/me/vinculo/aceptar",
        headers=paciente_headers,
        json={
            "aviso_version": "test-v1",
            "acepto_aviso_privacidad": False,
            "consiento_datos_sensibles": True,
        },
    )
    assert rechazo.status_code == 422

    obsoleto = await pg_client.post(
        "/api/v1/pacientes/me/vinculo/aceptar",
        headers=paciente_headers,
        json=_aceptacion("version-obsoleta"),
    )
    assert obsoleto.status_code == 409

    aceptado = await pg_client.post(
        "/api/v1/pacientes/me/vinculo/aceptar",
        headers=paciente_headers,
        json=_aceptacion(),
    )
    assert aceptado.status_code == 200, aceptado.text
    assert aceptado.json()["estado_vinculo"] == EstadoVinculo.activo

    historial = await pg_client.get(
        "/api/v1/pacientes/me/consentimientos", headers=paciente_headers
    )
    assert historial.status_code == 200
    assert len(historial.json()) == 1
    consentimiento = historial.json()[0]
    assert consentimiento["aviso_version"] == "test-v1"
    assert consentimiento["aviso_texto"] == texto
    assert consentimiento["aviso_sha256"] == aviso.json()["sha256"]
    assert consentimiento["acepto_aviso_privacidad"] is True
    assert consentimiento["consintio_datos_sensibles"] is True
    assert consentimiento["revocado_en"] is None

    async with pg_sesion() as session:
        auditado = await session.scalar(
            select(Bitacora).where(
                Bitacora.recurso == "consentimientos",
                Bitacora.recurso_id == consentimiento["id"],
            )
        )
    assert auditado is not None
    assert auditado.paciente_id == UUID(aceptado.json()["id"])
    assert auditado.accion == "aceptar_aviso_y_vinculo"


async def test_aceptaciones_concurrentes_crean_un_solo_consentimiento(
    pg_client, pg_admin_headers, pg_sesion
):
    _, paciente_headers = await _crear_paciente_pendiente(
        pg_client, pg_admin_headers, correo="consentimiento-concurrente@test.mx"
    )
    primero, segundo = await asyncio.gather(
        pg_client.post(
            "/api/v1/pacientes/me/vinculo/aceptar",
            headers=paciente_headers,
            json=_aceptacion(),
        ),
        pg_client.post(
            "/api/v1/pacientes/me/vinculo/aceptar",
            headers=paciente_headers,
            json=_aceptacion(),
        ),
    )
    assert primero.status_code == segundo.status_code == 200
    async with pg_sesion() as db:
        cantidad = await db.scalar(select(func.count(Consentimiento.id)))
    assert cantidad == 1


async def test_no_habilita_vinculo_sin_aviso_configurado(
    pg_client, pg_admin_headers, monkeypatch
):
    _, paciente_headers = await _crear_paciente_pendiente(
        pg_client, pg_admin_headers, correo="sinaviso@test.mx"
    )
    monkeypatch.setattr(settings, "aviso_privacidad_version", None)
    monkeypatch.setattr(settings, "aviso_privacidad_texto", None)

    aviso = await pg_client.get(
        "/api/v1/pacientes/me/consentimientos/aviso-vigente",
        headers=paciente_headers,
    )
    assert aviso.status_code == 503
    aceptado = await pg_client.post(
        "/api/v1/pacientes/me/vinculo/aceptar",
        headers=paciente_headers,
        json=_aceptacion(),
    )
    assert aceptado.status_code == 503
    perfil = await pg_client.get("/api/v1/pacientes/me", headers=paciente_headers)
    assert perfil.status_code == 200
    assert perfil.json()["estado_vinculo"] == EstadoVinculo.pendiente


async def test_requiere_mayoria_de_edad_y_fecha_valida(
    pg_client, pg_admin_headers
):
    hoy = date.today()
    _, sin_fecha_headers = await _crear_paciente_pendiente(
        pg_client, pg_admin_headers, correo="sinfecha@test.mx", fecha_nacimiento=None
    )
    sin_fecha = await pg_client.post(
        "/api/v1/pacientes/me/vinculo/aceptar",
        headers=sin_fecha_headers,
        json=_aceptacion(),
    )
    assert sin_fecha.status_code == 422

    _, menor_headers = await _crear_paciente_pendiente(
        pg_client,
        pg_admin_headers,
        correo="menor@test.mx",
        fecha_nacimiento=date(hoy.year - 17, hoy.month, hoy.day),
    )
    menor = await pg_client.post(
        "/api/v1/pacientes/me/vinculo/aceptar",
        headers=menor_headers,
        json=_aceptacion(),
    )
    assert menor.status_code == 403

    _, futuro_headers = await _crear_paciente_pendiente(
        pg_client,
        pg_admin_headers,
        correo="futuro@test.mx",
        fecha_nacimiento=date(hoy.year + 1, hoy.month, hoy.day),
    )
    futuro = await pg_client.post(
        "/api/v1/pacientes/me/vinculo/aceptar",
        headers=futuro_headers,
        json=_aceptacion(),
    )
    assert futuro.status_code == 422


async def test_revocar_consentimiento_revoca_vinculo_y_acceso_clinico(
    pg_client, pg_admin_headers
):
    nutriologo_headers, paciente_headers = await _crear_paciente_pendiente(
        pg_client, pg_admin_headers, correo="revocar@test.mx"
    )
    aceptado = await pg_client.post(
        "/api/v1/pacientes/me/vinculo/aceptar",
        headers=paciente_headers,
        json=_aceptacion(),
    )
    assert aceptado.status_code == 200
    historial = await pg_client.get(
        "/api/v1/pacientes/me/consentimientos", headers=paciente_headers
    )
    consentimiento_id = historial.json()[0]["id"]

    revocado = await pg_client.post(
        f"/api/v1/pacientes/me/consentimientos/{consentimiento_id}/revocar",
        headers=paciente_headers,
    )
    assert revocado.status_code == 200
    assert revocado.json()["revocado_en"] is not None
    perfil = await pg_client.get("/api/v1/pacientes/me", headers=paciente_headers)
    assert perfil.json()["estado_vinculo"] == EstadoVinculo.revocado
    assert perfil.json()["nutriologo_id"] is None
    assert (
        await pg_client.get(
            f"/api/v1/pacientes/{aceptado.json()['id']}",
            headers=nutriologo_headers,
        )
    ).status_code == 404


async def test_no_puede_revocar_consentimiento_de_otro_paciente(
    pg_client, pg_admin_headers
):
    _, primera_headers = await _crear_paciente_pendiente(
        pg_client, pg_admin_headers, correo="primera@test.mx"
    )
    await pg_client.post(
        "/api/v1/pacientes/me/vinculo/aceptar",
        headers=primera_headers,
        json=_aceptacion(),
    )
    consentimiento = (
        await pg_client.get(
            "/api/v1/pacientes/me/consentimientos", headers=primera_headers
        )
    ).json()[0]
    _, segunda_headers = await _crear_paciente_pendiente(
        pg_client, pg_admin_headers, correo="segunda@test.mx"
    )

    ajeno = await pg_client.post(
        f"/api/v1/pacientes/me/consentimientos/{consentimiento['id']}/revocar",
        headers=segunda_headers,
    )
    assert ajeno.status_code == 404
