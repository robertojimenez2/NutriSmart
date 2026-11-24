"""Comidas guardadas reutilizables por el nutriólogo."""
from ayudantes import NUTRIOLOGO_BASE, nutriologo_activo

ALIMENTO_ID = "0" * 24


def _platillo(nombre: str = "Platillo", peso: float = 100) -> dict:
    return {
        "nombre": nombre,
        "ingredientes": [
            {
                "alimento_id": ALIMENTO_ID,
                "nombre": "Arroz integral",
                "peso_g": peso,
                "nutrimentos_snapshot": {"por_100g": {"energia_kcal": 360}},
            }
        ],
    }


async def test_crud_de_comidas_guardadas_y_aislamiento_por_nutriologo(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    _, nutri_headers = await nutriologo_activo(
        client, pg_admin_headers, NUTRIOLOGO_BASE
    )
    _, otro_headers = await nutriologo_activo(
        client,
        pg_admin_headers,
        {**NUTRIOLOGO_BASE, "correo": "otro-nutri@test.mx"},
    )

    creada = await client.post(
        "/api/v1/comidas",
        headers=nutri_headers,
        json={"nombre": "Desayuno estándar", "platillos": [_platillo()]},
    )
    assert creada.status_code == 201, creada.text
    comida = creada.json()
    assert comida["nombre"] == "Desayuno estándar"
    assert comida["platillos"][0]["ingredientes"][0]["nutrimentos_snapshot"] is None
    comida_id = comida["id"]

    listado = await client.get("/api/v1/comidas", headers=nutri_headers)
    assert listado.status_code == 200, listado.text
    assert listado.json()["total"] == 1

    detalle = await client.get(
        f"/api/v1/comidas/{comida_id}", headers=nutri_headers
    )
    assert detalle.status_code == 200
    assert detalle.json()["id"] == comida_id

    actualizada = await client.patch(
        f"/api/v1/comidas/{comida_id}",
        headers=nutri_headers,
        json={"nombre": "Desayuno actualizado", "platillos": [_platillo("Fruta", 150)]},
    )
    assert actualizada.status_code == 200, actualizada.text
    assert actualizada.json()["nombre"] == "Desayuno actualizado"
    assert actualizada.json()["platillos"][0]["nombre"] == "Fruta"

    assert (
        await client.get(f"/api/v1/comidas/{comida_id}", headers=otro_headers)
    ).status_code == 404
    assert (
        await client.patch(
            f"/api/v1/comidas/{comida_id}",
            headers=otro_headers,
            json={"nombre": "Ajena"},
        )
    ).status_code == 404
    assert (
        await client.delete(
            f"/api/v1/comidas/{comida_id}", headers=otro_headers
        )
    ).status_code == 404

    borrada = await client.delete(
        f"/api/v1/comidas/{comida_id}", headers=nutri_headers
    )
    assert borrada.status_code == 204
    vacio = await client.get("/api/v1/comidas", headers=nutri_headers)
    assert vacio.json()["total"] == 0
