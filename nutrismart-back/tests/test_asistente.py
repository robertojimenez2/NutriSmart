"""Asistente de IA: propuestas, decisiones, memoria y anonimización (RF28)."""
import json
from typing import Any

from sqlalchemy import select

from ayudantes import NUTRIOLOGO_BASE, nutriologo_activo, paciente_vinculado
from nutrismart_back.core.config import settings
from nutrismart_back.main import app
from nutrismart_back.models.bitacora import Bitacora
from nutrismart_back.scripts.configurar_asistente import configurar_colecciones_asistente
from nutrismart_back.services.asistente_llm import get_proveedor_llm

CONVERSACIONES = "conversaciones_asistente"
PROPUESTAS = "propuestas_asistente"
MEMORIA = "memoria_asistente"


class FakeProveedor:
    def __init__(self, respuesta: str) -> None:
        self.respuesta = respuesta
        self.llamadas: list[list[dict[str, str]]] = []

    async def completar(self, mensajes: list[dict[str, str]]) -> str:
        self.llamadas.append(mensajes)
        return self.respuesta


def _alimento(nombre: str = "Avena integral") -> dict[str, Any]:
    return {
        "nombre": nombre,
        "nombre_en": nombre,
        "grupo_smae": "Cereales",
        "categoria_usda": "Cereal Grains and Pasta",
        "fuente": {
            "tipo": "propio",
            "id_externo": None,
            "dataset": None,
            "version": None,
        },
        "porcion": {
            "cantidad_sugerida": 1,
            "unidad": "taza",
            "peso_bruto_g": 80,
            "peso_neto_g": 80,
        },
        "base_nutrimental": {"cantidad": 100, "unidad": "g"},
        "macronutrientes": {
            "energia_kcal": 380,
            "proteina_g": 13,
            "lipidos_g": 7,
            "hidratos_carbono_g": 68,
        },
        "lipidos": {
            "ag_saturados_g": 1,
            "ag_monoinsaturados_g": 2,
            "ag_poliinsaturados_g": 2,
            "colesterol_mg": 0,
        },
        "vitaminas": {
            "vitamina_a_mcg_rae": None,
            "vitamina_b1_mg": 0,
            "vitamina_b2_mg": 0,
            "vitamina_b3_mg": 0,
            "vitamina_b5_mg": 0,
            "vitamina_b6_mg": 0,
            "folato_b9_mcg": 0,
            "vitamina_b12_mcg": 0,
            "vitamina_c_mg": 0,
            "vitamina_d_mcg": 0,
            "vitamina_e_mg": 0,
            "vitamina_k_mcg": 0,
        },
        "minerales": {
            "calcio_mg": 0,
            "hierro_mg": 0,
            "potasio_mg": 350,
            "sodio_mg": 5,
            "fosforo_mg": 400,
            "selenio_mcg": 0,
            "zinc_mg": 0,
        },
        "otros": {
            "agua_g": 0,
            "azucar_g": 1,
            "fibra_g": 10,
            "alcohol_g": 0,
        },
        "indices": {"carga_glicemica": 0},
        "extra": {},
    }


def _propuesta_json(
    alimento_id: str, *, nombre: str = "Avena integral", texto: str = "Listo"
) -> str:
    return json.dumps(
        {
            "respuesta": texto,
            "propuesta": {
                "titulo": "Menú de prueba",
                "resumen": "Propuesta para revisar antes de aplicar.",
                "advertencias": [],
                "menu": {
                    "nombre": "Menú propuesto",
                    "descripcion": "Un día de prueba",
                    "tipo": "diario",
                    "fecha_inicio": None,
                    "estructura": {
                        "dias": [
                            {
                                "dia": 1,
                                "comidas": [
                                    {
                                        "nombre": "Desayuno",
                                        "platillos": [
                                            {
                                                "nombre": "Avena",
                                                "ingredientes": [
                                                    {
                                                        "alimento_id": alimento_id,
                                                        "nombre": nombre,
                                                        "peso_g": 100,
                                                    }
                                                ],
                                            }
                                        ],
                                    }
                                ],
                            }
                        ]
                    },
                },
            },
        },
        ensure_ascii=False,
    )


async def _crear_alimento(client, headers) -> str:
    respuesta = await client.post(
        "/api/v1/alimentos", headers=headers, json=_alimento()
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()["id"]


async def _total_menus(client, headers) -> int:
    respuesta = await client.get("/api/v1/menus", headers=headers)
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()["total"]


async def test_propuesta_no_se_aplica_hasta_aceptarla(
    pg_mongo_client, pg_admin_headers, mongo_db, pg_sesion
):
    client = pg_mongo_client
    paciente, headers, _ = await paciente_vinculado(
        client, pg_admin_headers, correo_paciente="asistente@test.mx"
    )
    respuesta = await client.patch(
        f"/api/v1/pacientes/{paciente['id']}",
        headers=headers,
        json={"telefono": "5555555555"},
    )
    assert respuesta.status_code == 200, respuesta.text
    alimento_id = await _crear_alimento(client, headers)

    fake = FakeProveedor(
        _propuesta_json(
            alimento_id,
            texto="Preparé una opción para Pepito Pérez; confirma antes de usarla.",
        )
    )
    app.dependency_overrides[get_proveedor_llm] = lambda: fake
    try:
        conversacion = await client.post(
            "/api/v1/asistente/conversaciones",
            headers=headers,
            json={"paciente_id": paciente["id"]},
        )
        assert conversacion.status_code == 201, conversacion.text
        conversacion_id = conversacion.json()["id"]

        assert await _total_menus(client, headers) == 0
        envio = await client.post(
            f"/api/v1/asistente/conversaciones/{conversacion_id}/mensajes",
            headers=headers,
            json={
                "contenido": (
                    "Prepara un menú para Pepito Pérez, "
                    "correo paciente@test.mx, teléfono 5555555555"
                )
            },
        )
        assert envio.status_code == 201, envio.text
        datos = envio.json()
        assert datos["propuesta"]["estado"] == "pendiente"
        assert datos["propuesta"]["menu_id"] is None
        assert datos["propuesta"]["totales"]["energia_kcal"] == 380
        assert "Pepito" not in datos["conversacion"]["titulo"]
        assert "Pepito" not in datos["conversacion"]["mensajes"][0]["contenido"]
        assert "paciente@test.mx" not in datos["conversacion"]["mensajes"][0]["contenido"]
        assert "[paciente]" in datos["conversacion"]["mensajes"][0]["contenido"]
        assert "[correo]" in datos["conversacion"]["mensajes"][0]["contenido"]
        assert "[teléfono]" in datos["conversacion"]["mensajes"][0]["contenido"]
        assert "Pepito" not in datos["conversacion"]["mensajes"][1]["contenido"]

        prompt = "\n".join(
            mensaje["content"] for mensaje in fake.llamadas[-1]
        )
        for identificador in (
            "Pepito",
            "Pérez",
            "paciente@test.mx",
            "5555555555",
        ):
            assert identificador not in prompt
        assert alimento_id in prompt

        guardada = await mongo_db[CONVERSACIONES].find_one(
            {"_id": conversacion_id}
        )
        assert guardada is not None
        assert "Pepito" not in json.dumps(guardada, default=str, ensure_ascii=False)
        assert "paciente@test.mx" not in json.dumps(
            guardada, default=str, ensure_ascii=False
        )
        propuesta_id = datos["propuesta"]["id"]
        assert await _total_menus(client, headers) == 0

        aceptada = await client.post(
            f"/api/v1/asistente/propuestas/{propuesta_id}/aceptar",
            headers=headers,
            json={"motivo": "Revisada"},
        )
        assert aceptada.status_code == 200, aceptada.text
        assert aceptada.json()["estado"] == "aceptada"
        menu_id = aceptada.json()["menu_id"]
        assert menu_id is not None
        assert await _total_menus(client, headers) == 1

        menu = await client.get(f"/api/v1/menus/{menu_id}", headers=headers)
        assert menu.status_code == 200, menu.text
        assert menu.json()["estado"] == "borrador"
        assert menu.json()["nombre"] == "Menú propuesto"

        repetida = await client.post(
            f"/api/v1/asistente/propuestas/{propuesta_id}/aceptar",
            headers=headers,
            json={},
        )
        assert repetida.status_code == 200, repetida.text
        assert repetida.json()["menu_id"] == menu_id
        assert await _total_menus(client, headers) == 1

        rechazardespues = await client.post(
            f"/api/v1/asistente/propuestas/{propuesta_id}/rechazar",
            headers=headers,
            json={},
        )
        assert rechazardespues.status_code == 409

        async with pg_sesion() as sesion:
            acciones = set(
                (
                    await sesion.execute(
                        select(Bitacora.accion).where(
                            Bitacora.recurso == "asistente"
                        )
                    )
                ).scalars()
            )
        assert "consultar_asistente" in acciones
        assert "aceptar_propuesta_asistente" in acciones
    finally:
        app.dependency_overrides.pop(get_proveedor_llm, None)


async def test_rechazo_no_crea_menu(
    pg_mongo_client, pg_admin_headers, mongo_db
):
    client = pg_mongo_client
    paciente, headers, _ = await paciente_vinculado(
        client, pg_admin_headers, correo_paciente="rechaza@test.mx"
    )
    alimento_id = await _crear_alimento(client, headers)
    fake = FakeProveedor(_propuesta_json(alimento_id))
    app.dependency_overrides[get_proveedor_llm] = lambda: fake
    try:
        conversacion = await client.post(
            "/api/v1/asistente/conversaciones",
            headers=headers,
            json={"paciente_id": paciente["id"]},
        )
        envio = await client.post(
            f"/api/v1/asistente/conversaciones/{conversacion.json()['id']}/mensajes",
            headers=headers,
            json={"contenido": "Propón un menú"},
        )
        assert envio.status_code == 201, envio.text
        propuesta_id = envio.json()["propuesta"]["id"]

        rechazo = await client.post(
            f"/api/v1/asistente/propuestas/{propuesta_id}/rechazar",
            headers=headers,
            json={"motivo": "No cumple el objetivo"},
        )
        assert rechazo.status_code == 200, rechazo.text
        assert rechazo.json()["estado"] == "rechazada"
        assert rechazo.json()["menu_id"] is None
        assert await _total_menus(client, headers) == 0
        assert (
            await mongo_db[PROPUESTAS].count_documents(
                {"estado": "rechazada"}
            )
            == 1
        )

        repetido = await client.post(
            f"/api/v1/asistente/propuestas/{propuesta_id}/rechazar",
            headers=headers,
            json={},
        )
        assert repetido.status_code == 200, repetido.text

        aceptar = await client.post(
            f"/api/v1/asistente/propuestas/{propuesta_id}/aceptar",
            headers=headers,
            json={},
        )
        assert aceptar.status_code == 409
        assert await _total_menus(client, headers) == 0
    finally:
        app.dependency_overrides.pop(get_proveedor_llm, None)


async def test_memoria_es_revisable_y_anonimizada(
    pg_mongo_client, pg_admin_headers, mongo_db
):
    client = pg_mongo_client
    paciente, headers, _ = await paciente_vinculado(
        client, pg_admin_headers, correo_paciente="memoria@test.mx"
    )
    respuesta = await client.post(
        "/api/v1/asistente/memoria",
        headers=headers,
        json={
            "paciente_id": paciente["id"],
            "contenido": (
                "Pepito Pérez prefiere desayunos salados; "
                "su correo es paciente@test.mx"
            ),
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    memoria = respuesta.json()
    assert "[paciente]" in memoria["contenido"]
    assert "[correo]" in memoria["contenido"]
    assert "Pepito" not in memoria["contenido"]

    listado = await client.get("/api/v1/asistente/memoria", headers=headers)
    assert listado.status_code == 200, listado.text
    assert listado.json()["total"] == 1

    actualizada = await client.put(
        f"/api/v1/asistente/memoria/{memoria['id']}",
        headers=headers,
        json={"contenido": "Prefiere desayunos salados"},
    )
    assert actualizada.status_code == 200, actualizada.text
    assert actualizada.json()["contenido"] == "Prefiere desayunos salados"

    borrada = await client.delete(
        f"/api/v1/asistente/memoria/{memoria['id']}", headers=headers
    )
    assert borrada.status_code == 204, borrada.text
    assert (
        await mongo_db[MEMORIA].count_documents({})
        == 0
    )


async def test_propuesta_con_alimento_invalido_no_persiste(
    pg_mongo_client, pg_admin_headers, mongo_db
):
    client = pg_mongo_client
    paciente, headers, _ = await paciente_vinculado(
        client, pg_admin_headers, correo_paciente="invalida@test.mx"
    )
    fake = FakeProveedor(_propuesta_json("0" * 24))
    app.dependency_overrides[get_proveedor_llm] = lambda: fake
    try:
        conversacion = await client.post(
            "/api/v1/asistente/conversaciones",
            headers=headers,
            json={"paciente_id": paciente["id"]},
        )
        envio = await client.post(
            f"/api/v1/asistente/conversaciones/{conversacion.json()['id']}/mensajes",
            headers=headers,
            json={"contenido": "Propón un menú"},
        )
        assert envio.status_code == 201, envio.text
        assert envio.json()["propuesta"] is None
        assert "No pude validar" in envio.json()["conversacion"]["mensajes"][1][
            "contenido"
        ]
        assert await mongo_db[PROPUESTAS].count_documents({}) == 0
        assert await _total_menus(client, headers) == 0
    finally:
        app.dependency_overrides.pop(get_proveedor_llm, None)


async def test_asistente_sin_proveedor_responde_503(
    pg_mongo_client, pg_admin_headers, monkeypatch, mongo_db
):
    client = pg_mongo_client
    _, headers, _ = await paciente_vinculado(
        client, pg_admin_headers, correo_paciente="sindisponible@test.mx"
    )
    monkeypatch.setattr(settings, "asistente_llm_proveedor", "deshabilitado")
    conversacion = await client.post(
        "/api/v1/asistente/conversaciones", headers=headers, json={}
    )
    assert conversacion.status_code == 201, conversacion.text
    envio = await client.post(
        f"/api/v1/asistente/conversaciones/{conversacion.json()['id']}/mensajes",
        headers=headers,
        json={"contenido": "Hola"},
    )
    assert envio.status_code == 503, envio.text
    guardada = await mongo_db[CONVERSACIONES].find_one(
        {"_id": conversacion.json()["id"]}
    )
    assert guardada is not None
    assert guardada["mensajes"] == []


async def test_recursos_del_asistente_estan_aislados_por_nutriologo(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    paciente, headers, _ = await paciente_vinculado(
        client, pg_admin_headers, correo_paciente="aislado@test.mx"
    )
    alimento_id = await _crear_alimento(client, headers)
    fake = FakeProveedor(_propuesta_json(alimento_id))
    app.dependency_overrides[get_proveedor_llm] = lambda: fake
    try:
        conversacion = await client.post(
            "/api/v1/asistente/conversaciones",
            headers=headers,
            json={"paciente_id": paciente["id"]},
        )
        envio = await client.post(
            f"/api/v1/asistente/conversaciones/{conversacion.json()['id']}/mensajes",
            headers=headers,
            json={"contenido": "Propón un menú"},
        )
        propuesta_id = envio.json()["propuesta"]["id"]
        memoria = await client.post(
            "/api/v1/asistente/memoria",
            headers=headers,
            json={"paciente_id": paciente["id"], "contenido": "Nota privada"},
        )
        assert memoria.status_code == 201

        _, otros_headers = await nutriologo_activo(
            client,
            pg_admin_headers,
            {**NUTRIOLOGO_BASE, "correo": "otro-nutri@test.mx"},
        )
        assert (
            await client.get(
                f"/api/v1/asistente/conversaciones/{conversacion.json()['id']}",
                headers=otros_headers,
            )
        ).status_code == 404
        assert (
            await client.get(
                f"/api/v1/asistente/propuestas/{propuesta_id}",
                headers=otros_headers,
            )
        ).status_code == 404
        assert (
            await client.post(
                f"/api/v1/asistente/propuestas/{propuesta_id}/aceptar",
                headers=otros_headers,
                json={},
            )
        ).status_code == 404
        assert (
            await client.delete(
                f"/api/v1/asistente/memoria/{memoria.json()['id']}",
                headers=otros_headers,
            )
        ).status_code == 404
    finally:
        app.dependency_overrides.pop(get_proveedor_llm, None)


async def test_colecciones_del_asistente_son_idempotentes(mongo_db):
    await configurar_colecciones_asistente(mongo_db)
    await configurar_colecciones_asistente(mongo_db)
    nombres = set(await mongo_db.list_collection_names())
    assert {CONVERSACIONES, PROPUESTAS, MEMORIA} <= nombres
    assert "ttl_conversaciones" in (
        await mongo_db[CONVERSACIONES].index_information()
    )
    assert "ix_propuestas_nutriologo_estado" in (
        await mongo_db[PROPUESTAS].index_information()
    )
