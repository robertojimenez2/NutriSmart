"""Patrón de menús cíclicos, fechas y snapshots (RF27)."""
from copy import deepcopy
from datetime import date

from ayudantes import NUTRIOLOGO_BASE, nutriologo_activo, paciente_vinculado
from test_menus import _crear_alimento, _estructura


def _estructura_ciclo(alimento_id: str, dias: int) -> dict:
    dia = _estructura(alimento_id)["dias"][0]
    return {
        "dias": [
            {**deepcopy(dia), "dia": numero}
            for numero in range(1, dias + 1)
        ]
    }


async def test_crea_y_edita_patron_ciclico_con_fecha_referencia(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    _, headers = await nutriologo_activo(
        client,
        pg_admin_headers,
        {**NUTRIOLOGO_BASE, "correo": "menus-ciclicos@test.mx"},
    )
    alimento = await _crear_alimento(client, headers)
    creado = await client.post(
        "/api/v1/menus",
        headers=headers,
        json={
            "nombre": "Ciclo mensual",
            "tipo": "ciclico",
            "fecha_inicio": "2026-01-01",
            "estructura": _estructura_ciclo(alimento.json()["id"], 3),
        },
    )
    assert creado.status_code == 201, creado.text
    cuerpo = creado.json()
    assert cuerpo["tipo"] == "ciclico"
    assert cuerpo["ciclo_dias"] == 3
    assert cuerpo["fecha_inicio"] == "2026-01-01"
    assert len(cuerpo["estructura"]["dias"]) == 3
    menu_id = cuerpo["id"]

    detalle = await client.get(f"/api/v1/menus/{menu_id}", headers=headers)
    assert detalle.status_code == 200
    assert detalle.json()["ciclo_dias"] == 3

    extendido = await client.patch(
        f"/api/v1/menus/{menu_id}",
        headers=headers,
        json={
            "version": 1,
            "estructura": _estructura_ciclo(alimento.json()["id"], 4),
        },
    )
    assert extendido.status_code == 200, extendido.text
    assert extendido.json()["ciclo_dias"] == 4
    assert extendido.json()["version"] == 2

    nueva_fecha = await client.patch(
        f"/api/v1/menus/{menu_id}",
        headers=headers,
        json={"version": 2, "fecha_inicio": "2026-02-01"},
    )
    assert nueva_fecha.status_code == 200, nueva_fecha.text
    assert nueva_fecha.json()["fecha_inicio"] == "2026-02-01"
    assert nueva_fecha.json()["ciclo_dias"] == 4
    assert nueva_fecha.json()["version"] == 3


async def test_valida_fechas_y_patrones_de_ciclo(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    _, headers = await nutriologo_activo(
        client,
        pg_admin_headers,
        {**NUTRIOLOGO_BASE, "correo": "menus-ciclicos-invalidos@test.mx"},
    )
    alimento = await _crear_alimento(client, headers)
    alimento_id = alimento.json()["id"]
    ruta = "/api/v1/menus"

    sin_fecha = await client.post(
        ruta,
        headers=headers,
        json={
            "nombre": "Ciclo sin fecha",
            "tipo": "ciclico",
            "estructura": _estructura_ciclo(alimento_id, 2),
        },
    )
    assert sin_fecha.status_code == 422

    fecha_en_diario = await client.post(
        ruta,
        headers=headers,
        json={
            "nombre": "Diario con fecha",
            "tipo": "diario",
            "fecha_inicio": "2026-01-01",
            "estructura": _estructura_ciclo(alimento_id, 1),
        },
    )
    assert fecha_en_diario.status_code == 422

    con_hueco = _estructura_ciclo(alimento_id, 3)
    con_hueco["dias"].pop(1)
    hueco = await client.post(
        ruta,
        headers=headers,
        json={
            "nombre": "Ciclo con hueco",
            "tipo": "ciclico",
            "fecha_inicio": "2026-01-01",
            "estructura": con_hueco,
        },
    )
    assert hueco.status_code == 422

    semanal_largo = await client.post(
        ruta,
        headers=headers,
        json={
            "nombre": "Semanal de 8 días",
            "tipo": "semanal",
            "estructura": _estructura_ciclo(alimento_id, 8),
        },
    )
    assert semanal_largo.status_code == 422

    ciclo_excedido = await client.post(
        ruta,
        headers=headers,
        json={
            "nombre": "Ciclo de 29 días",
            "tipo": "ciclico",
            "fecha_inicio": "2026-01-01",
            "estructura": _estructura_ciclo(alimento_id, 29),
        },
    )
    assert ciclo_excedido.status_code == 422

    diario = await client.post(
        ruta,
        headers=headers,
        json={
            "nombre": "Diario editable",
            "tipo": "diario",
            "estructura": _estructura_ciclo(alimento_id, 1),
        },
    )
    assert diario.status_code == 201, diario.text
    fecha_en_edicion = await client.patch(
        f"{ruta}/{diario.json()['id']}",
        headers=headers,
        json={"version": 1, "fecha_inicio": "2026-01-01"},
    )
    assert fecha_en_edicion.status_code == 422

    ciclo = await client.post(
        ruta,
        headers=headers,
        json={
            "nombre": "Ciclo editable",
            "tipo": "ciclico",
            "fecha_inicio": "2026-01-01",
            "estructura": _estructura_ciclo(alimento_id, 2),
        },
    )
    assert ciclo.status_code == 201, ciclo.text
    fecha_nula = await client.patch(
        f"{ruta}/{ciclo.json()['id']}",
        headers=headers,
        json={"version": 1, "fecha_inicio": None},
    )
    assert fecha_nula.status_code == 422


async def test_asignacion_ciclica_expone_patron_y_dia_actual(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    paciente, headers, headers_paciente = await paciente_vinculado(
        client,
        pg_admin_headers,
        correo_nutriologo="menus-ciclicos-asignar@test.mx",
        correo_paciente="menus-ciclicos-paciente@test.mx",
    )
    alimento = await _crear_alimento(client, headers)
    creado = await client.post(
        "/api/v1/menus",
        headers=headers,
        json={
            "nombre": "Ciclo asignado",
            "tipo": "ciclico",
            "fecha_inicio": "2026-01-01",
            "estructura": _estructura_ciclo(alimento.json()["id"], 2),
        },
    )
    assert creado.status_code == 201, creado.text
    menu_id = creado.json()["id"]
    calculado = await client.post(
        f"/api/v1/menus/{menu_id}/calcular", headers=headers
    )
    assert calculado.status_code == 200, calculado.text

    asignado = await client.post(
        f"/api/v1/menus/{menu_id}/asignar",
        headers=headers,
        json={
            "paciente_id": paciente["id"],
            "fecha_inicio": date.today().isoformat(),
        },
    )
    assert asignado.status_code == 201, asignado.text
    snapshot = asignado.json()["snapshot"]
    assert snapshot["ciclo_dias"] == 2
    assert snapshot["fecha_inicio_referencia"] == "2026-01-01"

    vista_nutriologo = await client.get(
        f"/api/v1/pacientes/{paciente['id']}/menus", headers=headers
    )
    assert vista_nutriologo.status_code == 200
    assert vista_nutriologo.json()["items"][0]["snapshot"]["ciclo_dias"] == 2

    vista_paciente = await client.get(
        "/api/v1/pacientes/me/menus", headers=headers_paciente
    )
    assert vista_paciente.status_code == 200, vista_paciente.text
    item = vista_paciente.json()["items"][0]
    assert item["tipo"] == "ciclico"
    assert item["ciclo_dias"] == 2
    assert item["dia_ciclo_actual"] == 1
    assert item["snapshot"]["ciclo_dias"] == 2
    assert item["snapshot"]["fecha_inicio_referencia"] == "2026-01-01"
