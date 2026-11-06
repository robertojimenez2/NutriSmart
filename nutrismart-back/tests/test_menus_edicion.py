"""Cobertura de edición de menús: listado, comidas, errores y archivado."""
from uuid import uuid4

from test_menus import (
    _crear_alimento,
    _crear_menu,
    _estructura,
)
from ayudantes import NUTRIOLOGO_BASE, nutriologo_activo, paciente_vinculado


async def test_listar_y_editar_metadatos_de_menu(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    _, headers = await nutriologo_activo(
        client,
        pg_admin_headers,
        {**NUTRIOLOGO_BASE, "correo": "menus-edicion@test.mx"},
    )
    alimento = await _crear_alimento(client, headers)
    menu = await _crear_menu(client, headers, alimento.json()["id"])
    assert menu.status_code == 201, menu.text
    menu_id = menu.json()["id"]

    listado = await client.get("/api/v1/menus", headers=headers)
    assert listado.status_code == 200
    assert listado.json()["total"] == 1

    detalle = await client.get(f"/api/v1/menus/{menu_id}", headers=headers)
    assert detalle.status_code == 200
    assert detalle.json()["descripcion"] == "Nota interna del nutriólogo"

    solo_nombre = await client.patch(
        f"/api/v1/menus/{menu_id}",
        headers=headers,
        json={"version": 1, "nombre": "Plan renombrado"},
    )
    assert solo_nombre.status_code == 200, solo_nombre.text
    assert solo_nombre.json()["nombre"] == "Plan renombrado"
    assert solo_nombre.json()["version"] == 2

    sin_cambios = await client.patch(
        f"/api/v1/menus/{menu_id}", headers=headers, json={"version": 2}
    )
    assert sin_cambios.status_code == 422

    diario_con_dos_dias = await client.post(
        "/api/v1/menus",
        headers=headers,
        json={
            "nombre": "Diario inválido",
            "tipo": "diario",
            "estructura": {
                "dias": [
                    _estructura(alimento.json()["id"])["dias"][0],
                    {
                        **_estructura(alimento.json()["id"])["dias"][0],
                        "dia": 2,
                    },
                ]
            },
        },
    )
    assert diario_con_dos_dias.status_code == 422

    inexistente = await client.get(
        "/api/v1/menus/00000000-0000-0000-0000-000000000001",
        headers=headers,
    )
    assert inexistente.status_code == 404

    ajuste_sin_calcular = await client.patch(
        f"/api/v1/menus/{menu_id}/ajustes",
        headers=headers,
        json={
            "version": 2,
            "nutrimento": "proteina_g",
            "valor_nuevo": 10,
            "motivo": "Aún sin cálculo",
        },
    )
    assert ajuste_sin_calcular.status_code == 409


async def test_agregar_mover_y_eliminar_comidas(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    _, headers = await nutriologo_activo(
        client,
        pg_admin_headers,
        {**NUTRIOLOGO_BASE, "correo": "menus-comidas@test.mx"},
    )
    alimento = await _crear_alimento(client, headers)
    menu = await client.post(
        "/api/v1/menus",
        headers=headers,
        json={
            "nombre": "Semanal editable",
            "tipo": "semanal",
            "estructura": _estructura(alimento.json()["id"]),
        },
    )
    assert menu.status_code == 201, menu.text
    menu_id = menu.json()["id"]
    comida = _estructura(alimento.json()["id"])["dias"][0]["comidas"][0]

    agregada = await client.post(
        f"/api/v1/menus/{menu_id}/comidas",
        headers=headers,
        json={"version": 1, "dia": 2, "comida": comida},
    )
    assert agregada.status_code == 200, agregada.text
    assert len(agregada.json()["estructura"]["dias"]) == 2
    nueva_comida = agregada.json()["estructura"]["dias"][1]["comidas"][0]
    comida_id = nueva_comida["id"]

    actualizada = await client.put(
        f"/api/v1/menus/{menu_id}/comidas/{comida_id}",
        headers=headers,
        json={
            "version": 2,
            "dia": 1,
            "comida": {**comida, "nombre": "Comida movida"},
        },
    )
    assert actualizada.status_code == 200, actualizada.text
    dias = actualizada.json()["estructura"]["dias"]
    assert len(dias) == 1
    assert dias[0]["comidas"][-1]["nombre"] == "Comida movida"

    no_encontrada = await client.put(
        f"/api/v1/menus/{menu_id}/comidas/{uuid4()}",
        headers=headers,
        json={"version": 3, "dia": 1, "comida": comida},
    )
    assert no_encontrada.status_code == 404

    eliminada = await client.delete(
        f"/api/v1/menus/{menu_id}/comidas/{comida_id}",
        headers=headers,
        params={"version": 3},
    )
    assert eliminada.status_code == 204

    eliminar_inexistente = await client.delete(
        f"/api/v1/menus/{menu_id}/comidas/{comida_id}",
        headers=headers,
        params={"version": 4},
    )
    assert eliminar_inexistente.status_code == 404


async def test_no_permite_dejar_menu_sin_dias_y_archivado_no_se_edita(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    paciente, headers, _ = await paciente_vinculado(
        client,
        pg_admin_headers,
        correo_nutriologo="menus-archivo@test.mx",
        correo_paciente="menus-archivo-paciente@test.mx",
    )
    alimento = await _crear_alimento(client, headers)
    menu = await client.post(
        "/api/v1/menus",
        headers=headers,
        json={
            "nombre": "Semanal de un día",
            "tipo": "semanal",
            "estructura": _estructura(alimento.json()["id"]),
        },
    )
    assert menu.status_code == 201, menu.text
    menu_id = menu.json()["id"]
    comida_id = menu.json()["estructura"]["dias"][0]["comidas"][0]["id"]

    unico_dia = await client.delete(
        f"/api/v1/menus/{menu_id}/comidas/{comida_id}",
        headers=headers,
        params={"version": 1},
    )
    assert unico_dia.status_code == 422

    await client.post(f"/api/v1/menus/{menu_id}/calcular", headers=headers)
    asignacion = await client.post(
        f"/api/v1/menus/{menu_id}/asignar",
        headers=headers,
        json={
            "paciente_id": paciente["id"],
            "fecha_inicio": "2026-01-01",
        },
    )
    assert asignacion.status_code == 201, asignacion.text
    await client.delete(f"/api/v1/menus/{menu_id}", headers=headers)
    archivado = await client.get(f"/api/v1/menus/{menu_id}", headers=headers)
    assert archivado.json()["estado"] == "archivado"

    edicion = await client.patch(
        f"/api/v1/menus/{menu_id}",
        headers=headers,
        json={"version": 1, "nombre": "No permitido"},
    )
    assert edicion.status_code == 409
