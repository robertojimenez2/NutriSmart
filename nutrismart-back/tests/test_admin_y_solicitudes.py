"""Cobertura de administración de altas, cuentas y solicitudes de cambio.

Complementa los flujos principales de `test_crud_identidad.py` con las rutas
de error y las ramas de filtrado/actualización que no cubrían esas pruebas.
"""
from httpx import AsyncClient

from ayudantes import NUTRIOLOGO_BASE, login, obtener_nutriologo_pendiente

NUTRI_A = {
    **NUTRIOLOGO_BASE,
    "correo": "admin-nutri-a@test.mx",
    "nombre": "Ana",
    "apellidos": "Ramírez",
    "cedula_profesional": "CED-ADMIN-A",
}
NUTRI_B = {
    **NUTRIOLOGO_BASE,
    "correo": "admin-nutri-b@test.mx",
    "nombre": "Beto",
    "apellidos": "Sánchez",
    "cedula_profesional": "CED-ADMIN-B",
}
NUTRI_C = {
    **NUTRIOLOGO_BASE,
    "correo": "admin-nutri-c@test.mx",
    "nombre": "Carla",
    "apellidos": "Torres",
    "cedula_profesional": "CED-ADMIN-C",
}


async def _registrar(client: AsyncClient, datos: dict) -> dict:
    respuesta = await client.post("/api/v1/auth/registro/nutriologo", json=datos)
    assert respuesta.status_code == 202, respuesta.text
    return await obtener_nutriologo_pendiente(
        client, await _admin_headers(client), datos["correo"]
    )


async def _admin_headers(client: AsyncClient) -> dict[str, str]:
    return await login(client, "admin@test.mx", "Admin1234")


async def test_admin_lista_actualiza_y_resuelve_cuentas(
    pg_client: AsyncClient,
):
    admin = await _admin_headers(pg_client)
    perfil_a = await _registrar(pg_client, NUTRI_A)
    perfil_b = await _registrar(pg_client, NUTRI_B)

    lista = await pg_client.get(
        "/api/v1/admin/nutriologos",
        headers=admin,
        params={"estado": "pendiente", "busqueda": "Ramírez", "page": 1, "size": 5},
    )
    assert lista.status_code == 200
    assert lista.json()["total"] == 1
    assert lista.json()["items"][0]["id"] == perfil_a["id"]

    detalle = await pg_client.get(
        f"/api/v1/admin/nutriologos/{perfil_a['id']}", headers=admin
    )
    assert detalle.status_code == 200
    assert detalle.json()["correo"] == NUTRI_A["correo"]

    faltante = await pg_client.get(
        "/api/v1/admin/nutriologos/00000000-0000-0000-0000-000000000001",
        headers=admin,
    )
    assert faltante.status_code == 404

    vacio = await pg_client.patch(
        f"/api/v1/admin/nutriologos/{perfil_a['id']}",
        headers=admin,
        json={},
    )
    assert vacio.status_code == 422

    actualizado = await pg_client.patch(
        f"/api/v1/admin/nutriologos/{perfil_a['id']}",
        headers=admin,
        json={"nombre": "Ana María", "apellidos": "Ramírez Ruiz", "telefono": "5550001111"},
    )
    assert actualizado.status_code == 200, actualizado.text
    assert actualizado.json()["nombre"] == "Ana María"
    assert actualizado.json()["telefono"] == "5550001111"

    cedula_duplicada = await pg_client.patch(
        f"/api/v1/admin/nutriologos/{perfil_a['id']}",
        headers=admin,
        json={"cedula_profesional": NUTRI_B["cedula_profesional"]},
    )
    assert cedula_duplicada.status_code == 409

    patch_faltante = await pg_client.patch(
        "/api/v1/admin/nutriologos/00000000-0000-0000-0000-000000000001",
        headers=admin,
        json={"nombre": "Nadie"},
    )
    assert patch_faltante.status_code == 404

    aprobado = await pg_client.post(
        f"/api/v1/admin/nutriologos/{perfil_a['id']}/aprobar", headers=admin
    )
    assert aprobado.status_code == 200
    assert aprobado.json()["estado"] == "activo"
    aprobado_de_nuevo = await pg_client.post(
        f"/api/v1/admin/nutriologos/{perfil_a['id']}/aprobar", headers=admin
    )
    assert aprobado_de_nuevo.status_code == 409

    rechazado = await pg_client.post(
        f"/api/v1/admin/nutriologos/{perfil_b['id']}/rechazar",
        headers=admin,
        json={"motivo": "Cédula no verificable"},
    )
    assert rechazado.status_code == 200
    assert rechazado.json()["estado"] == "rechazado"
    assert rechazado.json()["motivo_rechazo"] == "Cédula no verificable"

    rechazo_faltante = await pg_client.post(
        "/api/v1/admin/nutriologos/00000000-0000-0000-0000-000000000001/rechazar",
        headers=admin,
        json={"motivo": "No existe"},
    )
    assert rechazo_faltante.status_code == 404

    suspendido = await pg_client.delete(
        f"/api/v1/admin/nutriologos/{perfil_a['id']}", headers=admin
    )
    assert suspendido.status_code == 204
    suspendido_consulta = await pg_client.get(
        f"/api/v1/admin/nutriologos/{perfil_a['id']}", headers=admin
    )
    assert suspendido_consulta.json()["estado"] == "suspendido"

    reactivado = await pg_client.post(
        f"/api/v1/admin/nutriologos/{perfil_a['id']}/reactivar", headers=admin
    )
    assert reactivado.status_code == 200
    assert reactivado.json()["estado"] == "activo"

    solicitudes_alta = await pg_client.get(
        "/api/v1/admin/solicitudes", headers=admin
    )
    assert solicitudes_alta.status_code == 200
    assert solicitudes_alta.json()["total"] == 0


async def test_admin_resuelve_solicitudes_de_cambio(
    pg_client: AsyncClient,
):
    admin = await _admin_headers(pg_client)
    perfil_a = await _registrar(pg_client, NUTRI_A)
    perfil_c = await _registrar(pg_client, NUTRI_C)
    await pg_client.post(
        f"/api/v1/admin/nutriologos/{perfil_a['id']}/aprobar", headers=admin
    )
    headers_a = await login(
        pg_client, NUTRI_A["correo"], NUTRI_A["contrasena"]
    )

    primera = await pg_client.post(
        "/api/v1/nutriologo/solicitudes-cambio",
        headers=headers_a,
        json={"nombre": "Ana María"},
    )
    assert primera.status_code == 201, primera.text
    solicitud_id = primera.json()["id"]

    duplicada = await pg_client.post(
        "/api/v1/nutriologo/solicitudes-cambio",
        headers=headers_a,
        json={"apellidos": "Nuevo"},
    )
    assert duplicada.status_code == 409

    listado = await pg_client.get(
        "/api/v1/nutriologo/solicitudes-cambio", headers=headers_a
    )
    assert listado.status_code == 200
    assert listado.json()["total"] == 1

    detalle = await pg_client.get(
        f"/api/v1/nutriologo/solicitudes-cambio/{solicitud_id}", headers=headers_a
    )
    assert detalle.status_code == 200

    lista_admin = await pg_client.get(
        "/api/v1/admin/solicitudes-cambio",
        headers=admin,
        params={"estado": "pendiente"},
    )
    assert lista_admin.status_code == 200
    assert lista_admin.json()["total"] == 1

    detalle_admin = await pg_client.get(
        f"/api/v1/admin/solicitudes-cambio/{solicitud_id}", headers=admin
    )
    assert detalle_admin.status_code == 200
    faltante = await pg_client.get(
        "/api/v1/admin/solicitudes-cambio/00000000-0000-0000-0000-000000000001",
        headers=admin,
    )
    assert faltante.status_code == 404

    rechazada = await pg_client.post(
        f"/api/v1/admin/solicitudes-cambio/{solicitud_id}/rechazar",
        headers=admin,
        json={"motivo": "Datos incompletos"},
    )
    assert rechazada.status_code == 200
    assert rechazada.json()["estado"] == "rechazada"
    resolver_de_nuevo = await pg_client.post(
        f"/api/v1/admin/solicitudes-cambio/{solicitud_id}/aprobar", headers=admin
    )
    assert resolver_de_nuevo.status_code == 409

    segunda = await pg_client.post(
        "/api/v1/nutriologo/solicitudes-cambio",
        headers=headers_a,
        json={"cedula_profesional": NUTRI_C["cedula_profesional"]},
    )
    assert segunda.status_code == 201, segunda.text
    conflicto = await pg_client.post(
        f"/api/v1/admin/solicitudes-cambio/{segunda.json()['id']}/aprobar",
        headers=admin,
    )
    assert conflicto.status_code == 409

    cancelada = await pg_client.delete(
        f"/api/v1/nutriologo/solicitudes-cambio/{segunda.json()['id']}",
        headers=headers_a,
    )
    assert cancelada.status_code == 204
    cancelar_de_nuevo = await pg_client.delete(
        f"/api/v1/nutriologo/solicitudes-cambio/{segunda.json()['id']}",
        headers=headers_a,
    )
    assert cancelar_de_nuevo.status_code == 404

    aprobar_faltante = await pg_client.post(
        "/api/v1/admin/solicitudes-cambio/00000000-0000-0000-0000-000000000001/aprobar",
        headers=admin,
    )
    assert aprobar_faltante.status_code == 404
    rechazar_faltante = await pg_client.post(
        "/api/v1/admin/solicitudes-cambio/00000000-0000-0000-0000-000000000001/rechazar",
        headers=admin,
        json={"motivo": "No existe"},
    )
    assert rechazar_faltante.status_code == 404
    assert perfil_c["id"]
