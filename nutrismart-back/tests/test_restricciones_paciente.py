"""Restricciones nutrimentales configurables y evaluación de menús (RF27)."""
from uuid import uuid4

from ayudantes import (
    NUTRIOLOGO_BASE,
    nutriologo_activo,
    paciente_vinculado,
)
from test_menus import _crear_alimento, _crear_menu


async def test_crud_de_restricciones_validacion_y_autorizacion(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    paciente, headers, headers_paciente = await paciente_vinculado(
        client,
        pg_admin_headers,
        correo_nutriologo="restricciones-crud@test.mx",
        correo_paciente="restricciones-crud-paciente@test.mx",
    )
    ruta = f"/api/v1/pacientes/{paciente['id']}/restricciones"

    vacio = await client.get(ruta, headers=headers)
    assert vacio.status_code == 200
    assert vacio.json() == []

    sin_limites = await client.post(
        ruta,
        headers=headers,
        json={"nutrimento": "sodio_mg"},
    )
    assert sin_limites.status_code == 422

    invertida = await client.post(
        ruta,
        headers=headers,
        json={"nutrimento": "sodio_mg", "minimo": 10, "maximo": 1},
    )
    assert invertida.status_code == 422

    invalido = await client.post(
        ruta,
        headers=headers,
        json={"nutrimento": "nutrimento_inventado", "maximo": 10},
    )
    assert invalido.status_code == 422

    creada = await client.post(
        ruta,
        headers=headers,
        json={
            "nutrimento": "sodio_mg",
            "minimo": 2,
            "maximo": 10,
            "estricta": False,
            "nota": "  Definido por el nutriólogo  ",
        },
    )
    assert creada.status_code == 201, creada.text
    cuerpo = creada.json()
    assert cuerpo["minimo"] == 2
    assert cuerpo["nota"] == "Definido por el nutriólogo"
    restriccion_id = cuerpo["id"]

    duplicada = await client.post(
        ruta,
        headers=headers,
        json={"nutrimento": "sodio_mg", "maximo": 10},
    )
    assert duplicada.status_code == 409

    actualizada = await client.patch(
        f"{ruta}/{restriccion_id}",
        headers=headers,
        json={"maximo": 5, "estricta": True, "nota": None},
    )
    assert actualizada.status_code == 200, actualizada.text
    assert actualizada.json()["minimo"] == 2
    assert actualizada.json()["maximo"] == 5
    assert actualizada.json()["estricta"] is True
    assert actualizada.json()["nota"] is None

    invertida_en_patch = await client.patch(
        f"{ruta}/{restriccion_id}",
        headers=headers,
        json={"minimo": 6},
    )
    assert invertida_en_patch.status_code == 422

    sin_limites_en_patch = await client.patch(
        f"{ruta}/{restriccion_id}",
        headers=headers,
        json={"minimo": None, "maximo": None},
    )
    assert sin_limites_en_patch.status_code == 422

    paciente_no_autorizado = await client.get(ruta, headers=headers_paciente)
    assert paciente_no_autorizado.status_code == 403

    _, headers_otro = await nutriologo_activo(
        client,
        pg_admin_headers,
        {**NUTRIOLOGO_BASE, "correo": "restricciones-otro@test.mx"},
    )
    ajeno = await client.get(ruta, headers=headers_otro)
    assert ajeno.status_code == 404

    inexistente = await client.patch(
        f"{ruta}/{uuid4()}",
        headers=headers,
        json={"maximo": 8},
    )
    assert inexistente.status_code == 404

    eliminada = await client.delete(
        f"{ruta}/{restriccion_id}", headers=headers
    )
    assert eliminada.status_code == 204
    assert (await client.get(ruta, headers=headers)).json() == []


async def test_evaluacion_bloquea_estrictas_y_snapshotea_el_resultado(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    paciente, headers, _ = await paciente_vinculado(
        client,
        pg_admin_headers,
        correo_nutriologo="restricciones-menu@test.mx",
        correo_paciente="restricciones-menu-paciente@test.mx",
    )
    alimento = await _crear_alimento(client, headers)
    menu = await _crear_menu(client, headers, alimento.json()["id"])
    menu_id = menu.json()["id"]
    calculo = await client.post(
        f"/api/v1/menus/{menu_id}/calcular", headers=headers
    )
    assert calculo.status_code == 200, calculo.text

    ruta = f"/api/v1/pacientes/{paciente['id']}/restricciones"
    creada = await client.post(
        ruta,
        headers=headers,
        json={"nutrimento": "sodio_mg", "maximo": 1},
    )
    assert creada.status_code == 201, creada.text
    restriccion_id = creada.json()["id"]

    evaluacion = await client.post(
        f"/api/v1/menus/{menu_id}/evaluar",
        headers=headers,
        json={"paciente_id": paciente["id"]},
    )
    assert evaluacion.status_code == 200, evaluacion.text
    resultado = evaluacion.json()
    assert resultado["cumple"] is False
    assert resultado["bloqueada"] is False
    assert resultado["incumplidas"] == 1
    assert resultado["restricciones"][0]["estado"] == "alto"
    assert "Sodio" in resultado["restricciones"][0]["mensaje"]

    estricta = await client.patch(
        f"{ruta}/{restriccion_id}",
        headers=headers,
        json={"estricta": True},
    )
    assert estricta.status_code == 200

    bloqueada = await client.post(
        f"/api/v1/menus/{menu_id}/asignar",
        headers=headers,
        json={
            "paciente_id": paciente["id"],
            "fecha_inicio": "2026-01-01",
        },
    )
    assert bloqueada.status_code == 409
    assert "restricciones estrictas" in bloqueada.json()["detail"]

    evaluacion_estricta = await client.post(
        f"/api/v1/menus/{menu_id}/evaluar",
        headers=headers,
        json={"paciente_id": paciente["id"]},
    )
    assert evaluacion_estricta.status_code == 200
    assert evaluacion_estricta.json()["bloqueada"] is True

    holgada = await client.patch(
        f"{ruta}/{restriccion_id}",
        headers=headers,
        json={"maximo": 100},
    )
    assert holgada.status_code == 200

    asignada = await client.post(
        f"/api/v1/menus/{menu_id}/asignar",
        headers=headers,
        json={
            "paciente_id": paciente["id"],
            "fecha_inicio": "2026-01-01",
        },
    )
    assert asignada.status_code == 201, asignada.text
    asignacion = asignada.json()
    assert asignacion["evaluacion_restricciones"]["cumple"] is True
    assert asignacion["evaluacion_restricciones"]["bloqueada"] is False
    assert (
        asignacion["snapshot"]["evaluacion_restricciones"]["cumple"] is True
    )


async def test_restriccion_estricta_no_verifica_totales_sin_dato(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    paciente, headers, _ = await paciente_vinculado(
        client,
        pg_admin_headers,
        correo_nutriologo="restricciones-null@test.mx",
        correo_paciente="restricciones-null-paciente@test.mx",
    )
    incompleto = await _crear_alimento(client, headers, incompleto=True)
    menu = await _crear_menu(client, headers, incompleto.json()["id"])
    menu_id = menu.json()["id"]
    calculo = await client.post(
        f"/api/v1/menus/{menu_id}/calcular", headers=headers
    )
    assert calculo.status_code == 200, calculo.text

    creada = await client.post(
        f"/api/v1/pacientes/{paciente['id']}/restricciones",
        headers=headers,
        json={
            "nutrimento": "proteina_g",
            "maximo": 100,
            "estricta": True,
        },
    )
    assert creada.status_code == 201, creada.text

    evaluacion = await client.post(
        f"/api/v1/menus/{menu_id}/evaluar",
        headers=headers,
        json={"paciente_id": paciente["id"]},
    )
    assert evaluacion.status_code == 200, evaluacion.text
    resultado = evaluacion.json()
    assert resultado["no_verificables"] == 1
    assert resultado["cumple"] is False
    assert resultado["bloqueada"] is True
    assert resultado["restricciones"][0]["valor"] is None
    assert resultado["restricciones"][0]["estado"] == "sin_dato"
