"""Pruebas de integración de la evolución del paciente (RF26)."""
from datetime import date, timedelta

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import func, select

from nutrismart_back.models.bitacora import Bitacora
from nutrismart_back.models.laboratorios import Analito
from ayudantes import obtener_nutriologo_pendiente, paciente_vinculado

HOY = date.today()


@pytest_asyncio.fixture
async def catalogo(pg_sesion) -> dict[str, str]:
    async with pg_sesion() as session:
        glucosa = Analito(
            clave="glucosa_serica",
            nombre="Glucosa sérica",
            unidad="mg/dL",
            plausible_min=2.0,
            plausible_max=1500.0,
            ref_min=70.0,
            ref_max=100.0,
            activo=True,
        )
        potasio = Analito(
            clave="potasio_serico",
            nombre="Potasio sérico",
            unidad="mEq/L",
            plausible_min=1.0,
            plausible_max=9.0,
            ref_min=None,
            ref_max=None,
            activo=True,
        )
        session.add_all([glucosa, potasio])
        await session.commit()
        return {"glucosa_serica": str(glucosa.id), "potasio_serico": str(potasio.id)}


async def _antropometria(client: AsyncClient, headers: dict, paciente_id: str, **datos):
    cuerpo = {"fecha": str(HOY), "peso_kg": 70.0, "talla_cm": 170.0}
    cuerpo.update(datos)
    return await client.post(
        f"/api/v1/pacientes/{paciente_id}/antropometria",
        headers=headers,
        json=cuerpo,
    )


async def _laboratorio(
    client: AsyncClient,
    headers: dict,
    paciente_id: str,
    catalogo: dict[str, str],
    *,
    fecha: date,
    glucosa: float,
    potasio: float,
):
    return await client.post(
        f"/api/v1/pacientes/{paciente_id}/laboratorios",
        headers=headers,
        json={
            "fecha": str(fecha),
            "resultados": [
                {"analito_id": catalogo["glucosa_serica"], "valor": glucosa},
                {"analito_id": catalogo["potasio_serico"], "valor": potasio},
            ],
        },
    )



async def test_evolucion_ordena_series_y_marca_referencias(
    pg_client, pg_admin_headers, pg_sesion, catalogo
):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    sid = paciente["id"]

    # Se insertan en desorden a propósito; la respuesta debe ser cronológica.
    await _antropometria(pg_client, headers, sid, fecha=str(HOY - timedelta(days=10)), peso_kg=72.0)
    await _antropometria(pg_client, headers, sid, fecha=str(HOY), peso_kg=70.0, cintura_cm=82.0, grasa_pct=24.0)
    await _antropometria(pg_client, headers, sid, fecha=str(HOY - timedelta(days=20)), peso_kg=74.0)

    respuesta = await _laboratorio(
        pg_client,
        headers,
        sid,
        catalogo,
        fecha=HOY - timedelta(days=10),
        glucosa=110.0,
        potasio=4.2,
    )
    assert respuesta.status_code == 201, respuesta.text
    respuesta = await _laboratorio(
        pg_client, headers, sid, catalogo, fecha=HOY, glucosa=90.0, potasio=4.6
    )
    assert respuesta.status_code == 201, respuesta.text

    respuesta = await pg_client.get(
        f"/api/v1/pacientes/{sid}/evolucion", headers=headers
    )
    assert respuesta.status_code == 200, respuesta.text
    datos = respuesta.json()

    fechas = [registro["fecha"] for registro in datos["antropometria"]]
    assert fechas == [
        str(HOY - timedelta(days=20)),
        str(HOY - timedelta(days=10)),
        str(HOY),
    ]
    ultimo = datos["antropometria"][-1]
    assert ultimo["peso_kg"] == 70.0
    assert ultimo["imc"] == pytest.approx(70.0 / (1.70**2), rel=1e-6)
    assert ultimo["cintura_cm"] == 82.0

    series = {serie["analito_clave"]: serie for serie in datos["series_laboratorio"]}
    assert set(series) == {"glucosa_serica", "potasio_serico"}
    assert [p["fecha"] for p in series["glucosa_serica"]["puntos"]] == [
        str(HOY - timedelta(days=10)),
        str(HOY),
    ]
    assert series["glucosa_serica"]["ref_min"] == 70.0
    assert series["glucosa_serica"]["ref_max"] == 100.0
    assert [p["fuera_de_referencia"] for p in series["glucosa_serica"]["puntos"]] == [
        True,
        False,
    ]
    assert series["potasio_serico"]["ref_min"] is None
    assert all(
        not p["fuera_de_referencia"] for p in series["potasio_serico"]["puntos"]
    )

    async with pg_sesion() as session:
        total = await session.execute(
            select(func.count(Bitacora.id)).where(
                Bitacora.recurso == "evolucion", Bitacora.paciente_id == sid
            )
        )
        assert int(total.scalar_one()) == 1


async def test_filtros_de_fecha(pg_client, pg_admin_headers, catalogo):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    sid = paciente["id"]
    for dias in (20, 10, 0):
        await _antropometria(
            pg_client, headers, sid, fecha=str(HOY - timedelta(days=dias))
        )
        respuesta = await _laboratorio(
            pg_client,
            headers,
            sid,
            catalogo,
            fecha=HOY - timedelta(days=dias),
            glucosa=90.0,
            potasio=4.5,
        )
        assert respuesta.status_code == 201, respuesta.text

    respuesta = await pg_client.get(
        f"/api/v1/pacientes/{sid}/evolucion",
        headers=headers,
        params={
            "desde": str(HOY - timedelta(days=10)),
            "hasta": str(HOY),
        },
    )
    assert respuesta.status_code == 200, respuesta.text
    datos = respuesta.json()
    assert [r["fecha"] for r in datos["antropometria"]] == [
        str(HOY - timedelta(days=10)),
        str(HOY),
    ]
    glucosa = next(
        serie for serie in datos["series_laboratorio"] if serie["analito_clave"] == "glucosa_serica"
    )
    assert len(glucosa["puntos"]) == 2


async def test_sin_datos_devuelve_series_vacias(pg_client, pg_admin_headers):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    respuesta = await pg_client.get(
        f"/api/v1/pacientes/{paciente['id']}/evolucion", headers=headers
    )
    assert respuesta.status_code == 200
    assert respuesta.json() == {"antropometria": [], "series_laboratorio": []}


async def test_autorizacion_y_aislamiento(pg_client, pg_admin_headers):
    paciente, headers, headers_paciente = await paciente_vinculado(
        pg_client, pg_admin_headers
    )
    ruta = f"/api/v1/pacientes/{paciente['id']}/evolucion"

    assert (await pg_client.get(ruta, headers=pg_admin_headers)).status_code == 403
    assert (await pg_client.get(ruta, headers=headers_paciente)).status_code == 403

    datos_otro = {
        "correo": "nutri2@test.mx",
        "contrasena": "Nutri1234",
        "nombre": "Beto",
        "apellidos": "Díaz",
    }
    await pg_client.post("/api/v1/auth/registro/nutriologo", json=datos_otro)
    otro = await obtener_nutriologo_pendiente(
        pg_client, pg_admin_headers, datos_otro["correo"]
    )
    await pg_client.post(
        f"/api/v1/admin/nutriologos/{otro['id']}/aprobar", headers=pg_admin_headers
    )
    login = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": datos_otro["correo"], "contrasena": "Nutri1234"},
    )
    headers_otro = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert (await pg_client.get(ruta, headers=headers_otro)).status_code == 404

    await pg_client.post(
        "/api/v1/pacientes/me/vinculo/revocar", headers=headers_paciente
    )
    assert (await pg_client.get(ruta, headers=headers)).status_code == 404
