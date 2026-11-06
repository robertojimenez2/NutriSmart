"""Pruebas de integración de antropometría (RF14) contra PostgreSQL real."""
from datetime import date, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select

from nutrismart_back.models.bitacora import Bitacora
from ayudantes import obtener_nutriologo_pendiente, paciente_vinculado

HOY = str(date.today())
MANANA = str(date.today() + timedelta(days=1))


async def _registrar(
    client: AsyncClient, headers: dict, paciente_id: str, **cambios
):
    datos = {"fecha": HOY, "peso_kg": 70.5, "talla_cm": 170.0, "cintura_cm": 80.5, "grasa_pct": 22.0}
    datos.update(cambios)
    return await client.post(
        f"/api/v1/pacientes/{paciente_id}/antropometria", headers=headers, json=datos
    )


async def _contar_bitacora(pg_sesion, paciente_id: str, recurso: str) -> int:
    async with pg_sesion() as session:
        resultado = await session.execute(
            select(func.count(Bitacora.id)).where(
                Bitacora.recurso == recurso, Bitacora.paciente_id == paciente_id
            )
        )
        return int(resultado.scalar_one())


async def test_crud_completo(pg_client, pg_admin_headers, pg_sesion):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    sid = paciente["id"]

    respuesta = await _registrar(pg_client, headers, sid)
    assert respuesta.status_code == 201, respuesta.text
    registro = respuesta.json()
    imc_esperado = 70.5 / (1.70**2)
    assert registro["imc"] == pytest.approx(imc_esperado, rel=1e-6)
    assert registro["fecha"] == HOY

    respuesta = await pg_client.get(
        f"/api/v1/pacientes/{sid}/antropometria", headers=headers
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["total"] == 1
    assert respuesta.json()["items"][0]["id"] == registro["id"]

    # Corrección: el IMC se recalcula
    respuesta = await pg_client.patch(
        f"/api/v1/pacientes/{sid}/antropometria/{registro['id']}",
        headers=headers,
        json={"peso_kg": 78.0},
    )
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["imc"] == pytest.approx(78.0 / 2.89, rel=1e-6)

    # Baja lógica: 204 y desaparece del listado
    respuesta = await pg_client.delete(
        f"/api/v1/pacientes/{sid}/antropometria/{registro['id']}", headers=headers
    )
    assert respuesta.status_code == 204

    respuesta = await pg_client.get(
        f"/api/v1/pacientes/{sid}/antropometria", headers=headers
    )
    assert respuesta.json()["total"] == 0

    # Bitácora: crear, leer, actualizar, eliminar y leer de nuevo (listado)
    assert await _contar_bitacora(pg_sesion, sid, "antropometria") == 5


async def test_fecha_futura_responde_422(pg_client, pg_admin_headers):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    respuesta = await _registrar(pg_client, headers, paciente["id"], fecha=MANANA)
    assert respuesta.status_code == 422


async def test_valores_invalidos_responden_422(pg_client, pg_admin_headers):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    for cambios in (
        {"peso_kg": 0},
        {"peso_kg": -3},
        {"talla_cm": 0},
        {"grasa_pct": 150},
        {"cintura_cm": 0},
    ):
        respuesta = await _registrar(pg_client, headers, paciente["id"], **cambios)
        assert respuesta.status_code == 422, cambios


async def test_aislamiento_entre_nutriologos(pg_client, pg_admin_headers):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    respuesta = await _registrar(pg_client, headers, paciente["id"])
    registro_id = respuesta.json()["id"]

    datos_otro = {
        "correo": "nutri2@test.mx",
        "contrasena": "Nutri1234",
        "nombre": "Beto",
        "apellidos": "Díaz",
    }
    otra_respuesta = await pg_client.post(
        "/api/v1/auth/registro/nutriologo", json=datos_otro
    )
    assert otra_respuesta.status_code == 202
    nutriologo_otro = await obtener_nutriologo_pendiente(
        pg_client, pg_admin_headers, datos_otro["correo"]
    )
    respuesta = await pg_client.post(
        f"/api/v1/admin/nutriologos/{nutriologo_otro['id']}/aprobar",
        headers=pg_admin_headers,
    )
    assert respuesta.status_code == 200
    login_otro = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": datos_otro["correo"], "contrasena": "Nutri1234"},
    )
    assert login_otro.status_code == 200
    headers_otro = {"Authorization": f"Bearer {login_otro.json()['access_token']}"}

    for metodo, ruta in (
        ("get", f"/api/v1/pacientes/{paciente['id']}"),
        ("get", f"/api/v1/pacientes/{paciente['id']}/antropometria"),
        (
            "patch",
            f"/api/v1/pacientes/{paciente['id']}/antropometria/{registro_id}",
        ),
        (
            "delete",
            f"/api/v1/pacientes/{paciente['id']}/antropometria/{registro_id}",
        ),
    ):
        llamada = getattr(pg_client, metodo)
        respuesta = await llamada(ruta, headers={"Authorization": headers_otro["Authorization"]})
        assert respuesta.status_code == 404, ruta


async def test_admin_sin_acceso_a_datos_clinicos(pg_client, pg_admin_headers):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    respuesta = await pg_client.get(
        f"/api/v1/pacientes/{paciente['id']}/antropometria", headers=pg_admin_headers
    )
    assert respuesta.status_code == 403


async def test_paciente_sin_rol_de_nutriologo(pg_client, pg_admin_headers):
    paciente, headers, headers_paciente = await paciente_vinculado(
        pg_client, pg_admin_headers
    )
    respuesta = await pg_client.get(
        f"/api/v1/pacientes/{paciente['id']}/antropometria", headers=headers_paciente
    )
    assert respuesta.status_code == 403


async def test_vinculo_revocado_pierde_acceso(pg_client, pg_admin_headers):
    paciente, headers, headers_paciente = await paciente_vinculado(
        pg_client, pg_admin_headers
    )
    respuesta = await pg_client.post(
        "/api/v1/pacientes/me/vinculo/revocar", headers=headers_paciente
    )
    assert respuesta.status_code == 200

    respuesta = await pg_client.get(
        f"/api/v1/pacientes/{paciente['id']}/antropometria", headers=headers
    )
    assert respuesta.status_code == 404


async def test_borrado_logico_no_aparece_en_listado(pg_client, pg_admin_headers):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    primera = await _registrar(pg_client, headers, paciente["id"])
    segunda = await _registrar(pg_client, headers, paciente["id"])
    await pg_client.delete(
        f"/api/v1/pacientes/{paciente['id']}/antropometria/{primera.json()['id']}",
        headers=headers,
    )
    respuesta = await pg_client.get(
        f"/api/v1/pacientes/{paciente['id']}/antropometria", headers=headers
    )
    assert respuesta.json()["total"] == 1
    assert respuesta.json()["items"][0]["id"] == segunda.json()["id"]


async def test_orden_por_fecha_descendente(pg_client, pg_admin_headers):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    viejo = await _registrar(
        pg_client, headers, paciente["id"], fecha=str(date.today() - timedelta(days=5))
    )
    nuevo = await _registrar(pg_client, headers, paciente["id"])
    respuesta = await pg_client.get(
        f"/api/v1/pacientes/{paciente['id']}/antropometria", headers=headers
    )
    ids = [i["id"] for i in respuesta.json()["items"]]
    assert ids == [nuevo.json()["id"], viejo.json()["id"]]
