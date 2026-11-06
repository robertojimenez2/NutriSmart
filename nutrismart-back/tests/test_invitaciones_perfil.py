"""Cobertura de perfil de contacto e invitaciones (ramas de error y cancelación)."""
from datetime import datetime, timedelta, timezone

from httpx import AsyncClient
from sqlalchemy import select

from ayudantes import NUTRIOLOGO_BASE, login, nutriologo_activo
from nutrismart_back.models.invitaciones import Invitacion


async def test_perfil_contacto_actualiza_y_rechaza_correo_ajeno(
    pg_client: AsyncClient, pg_admin_headers: dict[str, str]
):
    _, headers = await nutriologo_activo(
        pg_client,
        pg_admin_headers,
        {**NUTRIOLOGO_BASE, "correo": "perfil-contacto@test.mx"},
    )

    vacio = await pg_client.patch(
        "/api/v1/nutriologo/perfil", headers=headers, json={}
    )
    assert vacio.status_code == 422

    correo_ajeno = await pg_client.patch(
        "/api/v1/nutriologo/perfil",
        headers=headers,
        json={"correo": "admin@test.mx"},
    )
    assert correo_ajeno.status_code == 409

    actualizado = await pg_client.patch(
        "/api/v1/nutriologo/perfil",
        headers=headers,
        json={"correo": "perfil-nuevo@test.mx", "telefono": "5551234567"},
    )
    assert actualizado.status_code == 200, actualizado.text
    assert actualizado.json()["correo"] == "perfil-nuevo@test.mx"
    assert actualizado.json()["telefono"] == "5551234567"

    sesion = await login(pg_client, "perfil-nuevo@test.mx", NUTRIOLOGO_BASE["contrasena"])
    assert (await pg_client.get("/api/v1/auth/me", headers=sesion)).status_code == 200


async def test_invitaciones_listan_cancelan_y_rechazan_duplicados(
    pg_client: AsyncClient, pg_admin_headers: dict[str, str]
):
    _, headers = await nutriologo_activo(
        pg_client,
        pg_admin_headers,
        {**NUTRIOLOGO_BASE, "correo": "invita@test.mx", "nombre": "Irene", "apellidos": "Nava"},
    )

    correo_existente = await pg_client.post(
        "/api/v1/invitaciones", headers=headers, json={"correo": "admin@test.mx"}
    )
    assert correo_existente.status_code == 409

    creada = await pg_client.post(
        "/api/v1/invitaciones", headers=headers, json={"correo": "nuevo-paciente@test.mx"}
    )
    assert creada.status_code == 201, creada.text
    token = creada.json()["token"]
    assert token

    duplicada = await pg_client.post(
        "/api/v1/invitaciones", headers=headers, json={"correo": "nuevo-paciente@test.mx"}
    )
    assert duplicada.status_code == 409

    listado = await pg_client.get("/api/v1/invitaciones", headers=headers)
    assert listado.status_code == 200
    assert listado.json()["total"] == 1

    validada = await pg_client.get(f"/api/v1/invitaciones/validar/{token}")
    assert validada.status_code == 200
    assert validada.json()["correo"] == "nuevo-paciente@test.mx"
    assert validada.json()["nutriologo_nombre"] == "Irene Nava"

    token_invalido = await pg_client.get("/api/v1/invitaciones/validar/no-existe")
    assert token_invalido.status_code == 404

    cancelada = await pg_client.delete(
        f"/api/v1/invitaciones/{creada.json()['id']}", headers=headers
    )
    assert cancelada.status_code == 204

    cancelada_validacion = await pg_client.get(
        f"/api/v1/invitaciones/validar/{token}"
    )
    assert cancelada_validacion.status_code == 404

    cancelar_de_nuevo = await pg_client.delete(
        f"/api/v1/invitaciones/{creada.json()['id']}", headers=headers
    )
    assert cancelar_de_nuevo.status_code == 409

    ajena = await pg_client.delete(
        "/api/v1/invitaciones/00000000-0000-0000-0000-000000000001",
        headers=headers,
    )
    assert ajena.status_code == 404


async def test_invitacion_expirada_no_valida_ni_registra(
    pg_client: AsyncClient, pg_admin_headers: dict[str, str], pg_sesion
):
    _, headers = await nutriologo_activo(
        pg_client,
        pg_admin_headers,
        {**NUTRIOLOGO_BASE, "correo": "invita-expira@test.mx"},
    )
    creada = await pg_client.post(
        "/api/v1/invitaciones",
        headers=headers,
        json={"correo": "expirado@test.mx"},
    )
    assert creada.status_code == 201, creada.text
    token = creada.json()["token"]

    async with pg_sesion() as db:
        invitacion = await db.scalar(
            select(Invitacion).where(Invitacion.correo == "expirado@test.mx")
        )
        assert invitacion is not None
        invitacion.expira_en = datetime.now(timezone.utc) - timedelta(minutes=1)
        await db.commit()

    assert (
        await pg_client.get(f"/api/v1/invitaciones/validar/{token}")
    ).status_code == 404
    registro = await pg_client.post(
        "/api/v1/auth/registro/paciente",
        json={
            "token": token,
            "contrasena": "Paciente1234",
            "nombre": "Expira",
            "apellidos": "Prueba",
            "fecha_nacimiento": "1990-01-01",
        },
    )
    assert registro.status_code == 401

    registro_invalido = await pg_client.post(
        "/api/v1/auth/registro/paciente",
        json={
            "token": "no-existe",
            "contrasena": "Paciente1234",
            "nombre": "Sin",
            "apellidos": "Invitación",
            "fecha_nacimiento": "1990-01-01",
        },
    )
    assert registro_invalido.status_code == 401
