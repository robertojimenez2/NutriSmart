"""Generación automática de menús diarios con restricciones (RF27)."""
from uuid import uuid4

from ayudantes import paciente_vinculado
from test_menus import _crear_alimento


def _peticion(paciente_id: str, alimentos: list[str], **cambios) -> dict:
    data = {
        "paciente_id": paciente_id,
        "nombre": "Menú generado",
        "descripcion": "Propuesta automática para revisión",
        "energia_kcal": 400,
        "comidas": [
            {"nombre": "Desayuno", "porcentaje_energia": 50},
            {"nombre": "Comida", "porcentaje_energia": 50},
        ],
        "alimentos": alimentos,
        "alimentos_por_comida": 2,
        "peso_min_g": 10,
        "peso_max_g": 300,
        "semilla": 7,
    }
    data.update(cambios)
    return data


async def test_genera_menu_diario_calculado_y_devuelve_evaluacion(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    paciente, headers, _ = await paciente_vinculado(
        client,
        pg_admin_headers,
        correo_nutriologo="generar-menu@test.mx",
        correo_paciente="generar-menu-paciente@test.mx",
    )
    primero = await _crear_alimento(client, headers)
    segundo = await _crear_alimento(client, headers)
    assert primero.status_code == segundo.status_code == 201
    restriccion = await client.post(
        f"/api/v1/pacientes/{paciente['id']}/restricciones",
        headers=headers,
        json={"nutrimento": "sodio_mg", "maximo": 100, "estricta": True},
    )
    assert restriccion.status_code == 201, restriccion.text

    respuesta = await client.post(
        "/api/v1/menus/generar",
        headers=headers,
        json=_peticion(
            paciente["id"],
            [primero.json()["id"], segundo.json()["id"]],
        ),
    )
    assert respuesta.status_code == 201, respuesta.text
    cuerpo = respuesta.json()
    menu = cuerpo["menu"]
    assert menu["estado"] == "calculado"
    assert menu["tipo"] == "diario"
    assert menu["version"] == 1
    assert len(menu["estructura"]["dias"]) == 1
    comidas = menu["estructura"]["dias"][0]["comidas"]
    assert [comida["nombre"] for comida in comidas] == ["Desayuno", "Comida"]
    assert all(
        len(platillo["ingredientes"]) == 2
        for comida in comidas
        for platillo in comida["platillos"]
    )
    assert cuerpo["evaluacion_restricciones"]["cumple"] is True
    assert cuerpo["evaluacion_restricciones"]["bloqueada"] is False
    assert len(cuerpo["evaluacion_restricciones"]["restricciones"]) == 1
    assert cuerpo["evaluacion_restricciones"]["restricciones"][0]["estricta"] is True
    assert cuerpo["evaluacion_restricciones"]["restricciones"][0]["estado"] == "cumple"
    assert cuerpo["objetivo"]["energia_kcal"] == 400
    assert cuerpo["logrado"]["energia_kcal"] is not None
    assert abs(cuerpo["logrado"]["energia_kcal"] - 400) < 20
    assert cuerpo["error_objetivo"] >= 0

    detalle = await client.get(f"/api/v1/menus/{menu['id']}", headers=headers)
    assert detalle.status_code == 200, detalle.text
    assert detalle.json()["totales"]["nutrimentos"]["energia_kcal"] > 0


async def test_rechaza_generacion_si_restriccion_estricta_no_se_puede_cumplir(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    paciente, headers, _ = await paciente_vinculado(
        client,
        pg_admin_headers,
        correo_nutriologo="generar-bloqueado@test.mx",
        correo_paciente="generar-bloqueado-paciente@test.mx",
    )
    primero = await _crear_alimento(client, headers)
    segundo = await _crear_alimento(client, headers)
    restriccion = await client.post(
        f"/api/v1/pacientes/{paciente['id']}/restricciones",
        headers=headers,
        json={"nutrimento": "sodio_mg", "maximo": 0.1, "estricta": True},
    )
    assert restriccion.status_code == 201, restriccion.text

    antes = await client.get("/api/v1/menus", headers=headers)
    respuesta = await client.post(
        "/api/v1/menus/generar",
        headers=headers,
        json=_peticion(
            paciente["id"],
            [primero.json()["id"], segundo.json()["id"]],
            comidas=[{"nombre": "Comida", "porcentaje_energia": 100}],
            alimentos_por_comida=1,
        ),
    )
    assert respuesta.status_code == 409, respuesta.text
    despues = await client.get("/api/v1/menus", headers=headers)
    assert despues.json()["total"] == antes.json()["total"]


async def test_rechaza_alimentos_sin_datos_para_restriccion_estricta(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    paciente, headers, _ = await paciente_vinculado(
        client,
        pg_admin_headers,
        correo_nutriologo="generar-sin-datos@test.mx",
        correo_paciente="generar-sin-datos-paciente@test.mx",
    )
    primero = await _crear_alimento(client, headers, incompleto=True)
    segundo = await _crear_alimento(client, headers, incompleto=True)
    restriccion = await client.post(
        f"/api/v1/pacientes/{paciente['id']}/restricciones",
        headers=headers,
        json={"nutrimento": "proteina_g", "minimo": 10, "estricta": True},
    )
    assert restriccion.status_code == 201, restriccion.text

    respuesta = await client.post(
        "/api/v1/menus/generar",
        headers=headers,
        json=_peticion(
            paciente["id"],
            [primero.json()["id"], segundo.json()["id"]],
        ),
    )
    assert respuesta.status_code == 422, respuesta.text
    assert "datos completos" in respuesta.json()["detail"]


async def test_generacion_valida_acceso_a_paciente_y_alimentos(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    paciente, headers, _ = await paciente_vinculado(
        client,
        pg_admin_headers,
        correo_nutriologo="generar-acceso@test.mx",
        correo_paciente="generar-acceso-paciente@test.mx",
    )
    primero = await _crear_alimento(client, headers)
    segundo = await _crear_alimento(client, headers)

    paciente_ajeno = await client.post(
        "/api/v1/menus/generar",
        headers=headers,
        json=_peticion(
            str(uuid4()),
            [primero.json()["id"], segundo.json()["id"]],
        ),
    )
    assert paciente_ajeno.status_code == 404

    alimento_ajeno = await client.post(
        "/api/v1/menus/generar",
        headers=headers,
        json=_peticion(
            paciente["id"],
            [primero.json()["id"], str(uuid4()).replace("-", "")[:24]],
        ),
    )
    assert alimento_ajeno.status_code == 422
