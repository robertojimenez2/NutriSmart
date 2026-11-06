"""Pruebas de integración de laboratorios (RF15) contra PostgreSQL real."""
from datetime import date, timedelta
from uuid import uuid4

import pytest_asyncio
from sqlalchemy import func, select

from nutrismart_back.models.bitacora import Bitacora
from nutrismart_back.models.laboratorios import Analito
from ayudantes import obtener_nutriologo_pendiente, paciente_vinculado

HOY = str(date.today())
MANANA = str(date.today() + timedelta(days=1))


# (clave, nombre, unidad, plausible_min, plausible_max, ref_min, ref_max)
ANALITOS_PRUEBA = [
    ("creatinina_serica", "Creatinina sérica", "mg/dL", 0.1, 30.0, None, None),
    ("potasio_serico", "Potasio sérico", "mEq/L", 1.0, 9.0, None, None),
    ("glucosa_serica", "Glucosa sérica", "mg/dL", 2.0, 1500.0, 70.0, 100.0),
]


@pytest_asyncio.fixture
async def catalogo(pg_sesion) -> dict[str, str]:
    """Catálogo mínimo en la base de esta prueba; devuelve clave → id."""
    async with pg_sesion() as session:
        instancias = [
            Analito(
                clave=clave,
                nombre=nombre,
                unidad=unidad,
                plausible_min=pmin,
                plausible_max=pmax,
                ref_min=rmin,
                ref_max=rmax,
                activo=True,
            )
            for clave, nombre, unidad, pmin, pmax, rmin, rmax in ANALITOS_PRUEBA
        ]
        session.add_all(instancias)
        await session.commit()
        return {analito.clave: str(analito.id) for analito in instancias}


def _resultado(analito_id: str, valor: float, unidad: str | None = None) -> dict:
    datos: dict = {"analito_id": analito_id, "valor": valor}
    if unidad is not None:
        datos["unidad"] = unidad
    return datos


def _estudio_de_control(base: dict[str, str], **cambios) -> dict:
    datos = {
        "fecha": HOY,
        "notas": "Estudio de control",
        "resultados": [
            _resultado(base["glucosa_serica"], 96.0),
            _resultado(base["potasio_serico"], 4.5),
        ],
    }
    datos.update(cambios)
    return datos


async def _cuenta_bitacora(pg_sesion, paciente_id: str, recurso: str) -> int:
    async with pg_sesion() as session:
        resultado = await session.execute(
            select(func.count(Bitacora.id)).where(
                Bitacora.recurso == recurso, Bitacora.paciente_id == paciente_id
            )
        )
        return int(resultado.scalar_one())


# ------------------------------------------------------------------- feliz

async def test_registrar_consultar_y_filtrar(pg_client, pg_admin_headers, pg_sesion, catalogo):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    sid = paciente["id"]
    url = f"/api/v1/pacientes/{sid}/laboratorios"

    respuesta = await pg_client.post(
        url, headers=headers, json=_estudio_de_control(catalogo)
    )
    assert respuesta.status_code == 201, respuesta.text
    estudio = respuesta.json()
    assert estudio["notas"] == "Estudio de control"
    kémia = {r["analito_clave"]: r for r in estudio["resultados"]}
    assert kémia["potasio_serico"]["unidad"] == "mEq/L"          # snapshot del catálogo
    assert kémia["potasio_serico"]["valor"] == 4.5
    assert kémia["glucosa_serica"]["fuera_de_referencia"] is False  # 96 está en [70, 100]

    # Detalle
    respuesta = await pg_client.get(f"{url}/{estudio['id']}", headers=headers)
    assert respuesta.status_code == 200
    assert len(respuesta.json()["resultados"]) == 2

    # Listado paginado y filtros
    respuesta = await pg_client.get(url, headers=headers)
    assert respuesta.json()["total"] == 1

    respuesta = await pg_client.get(url, headers=headers, params={"analito": "potasio_serico"})
    assert respuesta.json()["total"] == 1
    respuesta = await pg_client.get(url, headers=headers, params={"analito": "creatinina_serica"})
    assert respuesta.json()["total"] == 0

    respuesta = await pg_client.get(
        url, headers=headers, params={"desde": str(date.today()), "hasta": str(date.today())}
    )
    assert respuesta.json()["total"] == 1
    respuesta = await pg_client.get(
        url, headers=headers, params={"desde": str(date.today() + timedelta(days=1))}
    )
    assert respuesta.json()["total"] == 0


async def test_estudio_atomico_no_guarda_nada_si_hay_error(pg_client, pg_admin_headers, catalogo):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    url = f"/api/v1/pacientes/{paciente['id']}/laboratorios"

    # Un analito inexistente invalida todo el estudio
    mal = _estudio_de_control(catalogo)
    mal["resultados"].append(_resultado(str(uuid4()), 1.0))
    respuesta = await pg_client.post(url, headers=headers, json=mal)
    assert respuesta.status_code == 422, respuesta.text

    respuesta = await pg_client.get(url, headers=headers)
    assert respuesta.json()["total"] == 0

    # El mismo analito dos veces → 422
    duplicado = _estudio_de_control(
        catalogo,
        resultados=[_resultado(catalogo["potasio_serico"], 4.5)] * 2,
    )
    respuesta = await pg_client.post(url, headers=headers, json=duplicado)
    assert respuesta.status_code == 422


async def test_valores_implausibles_rechazados(pg_client, pg_admin_headers, catalogo):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    url = f"/api/v1/pacientes/{paciente['id']}/laboratorios"

    for valor in (100.0, 0.05):  # creatinina: max plausible 30, min plausible 0.1
        datos = _estudio_de_control(
            catalogo,
            resultados=[_resultado(catalogo["creatinina_serica"], valor)],
        )
        respuesta = await pg_client.post(url, headers=headers, json=datos)
        assert respuesta.status_code == 422, valor


async def test_unidad_incorrecta_rechazada(pg_client, pg_admin_headers, catalogo):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    url = f"/api/v1/pacientes/{paciente['id']}/laboratorios"

    datos = _estudio_de_control(
        catalogo,
        resultados=[_resultado(catalogo["potasio_serico"], 4.5, unidad="mmol/L")],
    )
    respuesta = await pg_client.post(url, headers=headers, json=datos)
    assert respuesta.status_code == 422
    assert "unidad" in respuesta.json()["detail"].lower()


async def test_fuera_de_referencia_se_guarda_y_se_marca(pg_client, pg_admin_headers, catalogo):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    url = f"/api/v1/pacientes/{paciente['id']}/laboratorios"

    for valor, esperado in ((55.0, True), (250.0, True), (90.0, False)):
        datos = _estudio_de_control(
            catalogo,
            resultados=[_resultado(catalogo["glucosa_serica"], valor)],
        )
        respuesta = await pg_client.post(url, headers=headers, json=datos)
        assert respuesta.status_code == 201, valor
        assert respuesta.json()["resultados"][0]["fuera_de_referencia"] is esperado, valor


async def test_resultado_negativo_responde_422(pg_client, pg_admin_headers, catalogo):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    datos = _estudio_de_control(
        catalogo, resultados=[_resultado(catalogo["potasio_serico"], -1.0)]
    )
    respuesta = await pg_client.post(
        f"/api/v1/pacientes/{paciente['id']}/laboratorios", headers=headers, json=datos
    )
    assert respuesta.status_code == 422


async def test_fecha_futura_responde_422(pg_client, pg_admin_headers, catalogo):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    respuesta = await pg_client.post(
        f"/api/v1/pacientes/{paciente['id']}/laboratorios",
        headers=headers,
        json=_estudio_de_control(catalogo, fecha=MANANA),
    )
    assert respuesta.status_code == 422


# -------------------------------------------------------------- actualización

async def test_actualizar_notas_y_resultados(pg_client, pg_admin_headers, pg_sesion, catalogo):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    sid = paciente["id"]
    url = f"/api/v1/pacientes/{sid}/laboratorios"

    respuesta = await pg_client.post(
        url, headers=headers, json=_estudio_de_control(catalogo)
    )
    estudio_id = respuesta.json()["id"]

    # Sustituye el set de resultados y cambia notas
    respuesta = await pg_client.patch(
        f"{url}/{estudio_id}",
        headers=headers,
        json={
            "notas": "Ayuno de 8 horas",
            "resultados": [_resultado(catalogo["creatinina_serica"], 0.9)],
        },
    )
    assert respuesta.status_code == 200, respuesta.text
    estudio = respuesta.json()
    assert estudio["notas"] == "Ayuno de 8 horas"
    assert [r["analito_clave"] for r in estudio["resultados"]] == ["creatinina_serica"]

    # `notas: null` borra las notas
    respuesta = await pg_client.patch(
        f"{url}/{estudio_id}", headers=headers, json={"notas": None}
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["notas"] is None

    # Bitácora: crear + actualizar resultadost + actualizar notas = 3
    assert await _cuenta_bitacora(pg_sesion, sid, "laboratorios") == 3


async def test_eliminar_estudio_logicamente(pg_client, pg_admin_headers, catalogo):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    url = f"/api/v1/pacientes/{paciente['id']}/laboratorios"

    respuesta = await pg_client.post(
        url, headers=headers, json=_estudio_de_control(catalogo)
    )
    estudio_id = respuesta.json()["id"]

    respuesta = await pg_client.delete(f"{url}/{estudio_id}", headers=headers)
    assert respuesta.status_code == 204

    respuesta = await pg_client.get(url, headers=headers)
    assert respuesta.json()["total"] == 0

    respuesta = await pg_client.get(f"{url}/{estudio_id}", headers=headers)
    assert respuesta.status_code == 404

    # Segunda eliminación: ya no existe para este nutriólogo
    respuesta = await pg_client.delete(f"{url}/{estudio_id}", headers=headers)
    assert respuesta.status_code == 404


# ------------------------------------------------- autorización y aislamiento

async def test_aislamiento_entre_nutriologos(pg_client, pg_admin_headers, catalogo):
    paciente1, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    url1 = f"/api/v1/pacientes/{paciente1['id']}/laboratorios"
    respuesta = await pg_client.post(
        url1, headers=headers, json=_estudio_de_control(catalogo)
    )
    estudio_id = respuesta.json()["id"]

    # Segundo nutriólogo con su propio paciente
    datos_otro = {
        "correo": "nutri2@test.mx",
        "contrasena": "Nutri1234",
        "nombre": "Beto",
        "apellidos": "Díaz",
    }
    registro = await pg_client.post("/api/v1/auth/registro/nutriologo", json=datos_otro)
    assert registro.status_code == 202
    nutriologo_otro = await obtener_nutriologo_pendiente(
        pg_client, pg_admin_headers, datos_otro["correo"]
    )
    respuesta = await pg_client.post(
        f"/api/v1/admin/nutriologos/{nutriologo_otro['id']}/aprobar",
        headers=pg_admin_headers,
    )
    assert respuesta.status_code == 200
    login = await pg_client.post(
        "/api/v1/auth/login",
        json={"correo": "nutri2@test.mx", "contrasena": "Nutri1234"},
    )
    headers_otro = {"Authorization": f"Bearer {login.json()['access_token']}"}

    for metodo, ruta, json in (
        ("get", url1, None),
        ("get", f"{url1}/{estudio_id}", None),
        ("patch", f"{url1}/{estudio_id}", {"notas": "intento ajeno"}),
        ("delete", f"{url1}/{estudio_id}", None),
    ):
        llamada = getattr(pg_client, metodo)
        if json is None:
            respuesta = await llamada(ruta, headers=headers_otro)
        else:
            respuesta = await llamada(ruta, headers=headers_otro, json=json)
        assert respuesta.status_code == 404, ruta


async def test_admin_no_accede_a_datos_clinicos(pg_client, pg_admin_headers, catalogo):
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    url = f"/api/v1/pacientes/{paciente['id']}/laboratorios"
    respuesta = await pg_client.post(url, headers=headers, json=_estudio_de_control(catalogo))
    estudio_id = respuesta.json()["id"]

    assert (
        await pg_client.get(url, headers=pg_admin_headers)
    ).status_code == 403
    assert (
        await pg_client.get(f"{url}/{estudio_id}", headers=pg_admin_headers)
    ).status_code == 403

    # El catálogo de analitos sí es accesible para el admin
    respuesta = await pg_client.get("/api/v1/analitos", headers=pg_admin_headers)
    assert respuesta.status_code == 200
    assert respuesta.json()["total"] == len(ANALITOS_PRUEBA)


async def test_vinculo_revocado_pierde_acceso_y_analito_catalogo_nutriologo(
    pg_client, pg_admin_headers, catalogo
):
    paciente, headers, headers_paciente = await paciente_vinculado(
        pg_client, pg_admin_headers
    )
    url = f"/api/v1/pacientes/{paciente['id']}/laboratorios"
    await pg_client.post(url, headers=headers, json=_estudio_de_control(catalogo))

    respuesta = await pg_client.post(
        "/api/v1/pacientes/me/vinculo/revocar", headers=headers_paciente
    )
    assert respuesta.status_code == 200

    respuesta = await pg_client.get(url, headers=headers)
    assert respuesta.status_code == 404

    # El catálogo también está disponible para el nutriólogo
    respuesta = await pg_client.get("/api/v1/analitos", headers=headers)
    assert respuesta.status_code == 200
    assert respuesta.json()["total"] == len(ANALITOS_PRUEBA)


async def test_analito_inexistente_o_inactivo_responde_422(pg_client, pg_admin_headers):
    """Un analito inexistente no acepta capturas (RNF17)."""
    paciente, headers, _ = await paciente_vinculado(pg_client, pg_admin_headers)
    url = f"/api/v1/pacientes/{paciente['id']}/laboratorios"

    respuesta = await pg_client.post(
        url,
        headers=headers,
        json={
            "fecha": HOY,
            "resultados": [{"analito_id": str(uuid4()), "valor": 5.0}],
        },
    )
    assert respuesta.status_code == 422
    assert "analito" in respuesta.json()["detail"].lower()
