"""Integración del catálogo y ETL contra MongoDB real."""
import json
from copy import deepcopy
from pathlib import Path

import pytest
from bson import ObjectId
from pymongo.errors import DuplicateKeyError, WriteError
from sqlalchemy import select

from nutrismart_back.core.deps import get_mongo_database
from nutrismart_back.main import app
from nutrismart_back.models.bitacora import Bitacora
from nutrismart_back.repositories.alimentos import AlimentoRepository
from nutrismart_back.scripts.importar_usda import analizar_archivo, importar
from nutrismart_back.scripts.crear_coleccion_alimentos import configurar_coleccion
import nutrismart_back.main as main_module
from ayudantes import paciente_vinculado


def _alimento(nombre: str = "Avena integral") -> dict:
    return {
        "nombre": nombre,
        "nombre_en": "Whole oats",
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
            "vitamina_b2_mg": None,
            "vitamina_b3_mg": None,
            "vitamina_b5_mg": None,
            "vitamina_b6_mg": None,
            "folato_b9_mcg": None,
            "vitamina_b12_mcg": None,
            "vitamina_c_mg": None,
            "vitamina_d_mcg": None,
            "vitamina_e_mg": None,
            "vitamina_k_mcg": None,
        },
        "minerales": {
            "calcio_mg": None,
            "hierro_mg": None,
            "potasio_mg": 350,
            "sodio_mg": 5,
            "fosforo_mg": 400,
            "selenio_mcg": None,
            "zinc_mg": None,
        },
        "otros": {
            "agua_g": None,
            "azucar_g": 1,
            "fibra_g": 10,
            "alcohol_g": None,
        },
        "indices": {"carga_glicemica": None},
        "extra": {},
    }


async def _crear_alimento(client, headers, **cambios):
    datos = _alimento()
    datos.update(cambios)
    return await client.post("/api/v1/alimentos", headers=headers, json=datos)


async def test_busqueda_funciona_con_mongo_vacio_al_iniciar(
    pg_client, pg_admin_headers, mongo_db, monkeypatch
):
    monkeypatch.setattr(main_module, "db", mongo_db)
    app.dependency_overrides[get_mongo_database] = lambda: mongo_db
    try:
        assert await mongo_db.list_collection_names() == []
        async with app.router.lifespan_context(app):
            respuesta = await pg_client.get(
                "/api/v1/alimentos?q=avena", headers=pg_admin_headers
            )
            busqueda_vacia = await pg_client.get(
                "/api/v1/alimentos?q=", headers=pg_admin_headers
            )
        assert respuesta.status_code == 200, respuesta.text
        assert respuesta.json()["items"] == []
        assert busqueda_vacia.status_code == 200, busqueda_vacia.text
    finally:
        app.dependency_overrides.pop(get_mongo_database, None)


async def test_crud_aislamiento_busqueda_y_borrado_logico(
    pg_mongo_client, pg_admin_headers
):
    cliente = pg_mongo_client
    _, nutri_headers = await _crear_nutriologo(cliente, pg_admin_headers)
    creado = await _crear_alimento(cliente, nutri_headers)
    assert creado.status_code == 201, creado.text
    alimento_id = creado.json()["id"]
    assert creado.json()["propietario_id"] is not None
    assert creado.json()["macronutrientes"]["energia_kcal"] == 380

    lista = await cliente.get("/api/v1/alimentos?q=avena", headers=nutri_headers)
    assert lista.status_code == 200
    assert lista.json()["total"] == 1
    assert lista.json()["items"][0]["id"] == alimento_id

    otro_perfil, otro_headers = await _crear_nutriologo(
        cliente, pg_admin_headers, correo="otra@test.mx"
    )
    assert otro_perfil["id"]
    detalle_ajeno = await cliente.get(
        f"/api/v1/alimentos/{alimento_id}", headers=otro_headers
    )
    assert detalle_ajeno.status_code == 404

    patch_ajeno = await cliente.patch(
        f"/api/v1/alimentos/{alimento_id}",
        headers=otro_headers,
        json={"nombre": "No autorizado"},
    )
    assert patch_ajeno.status_code == 404

    actualizado = await cliente.patch(
        f"/api/v1/alimentos/{alimento_id}",
        headers=nutri_headers,
        json={"nombre": "Avena editada"},
    )
    assert actualizado.status_code == 200, actualizado.text
    assert actualizado.json()["auditoria"]["version"] == 2

    eliminado = await cliente.delete(
        f"/api/v1/alimentos/{alimento_id}", headers=nutri_headers
    )
    assert eliminado.status_code == 204
    detalle = await cliente.get(
        f"/api/v1/alimentos/{alimento_id}", headers=nutri_headers
    )
    assert detalle.status_code == 404
    listado = await cliente.get("/api/v1/alimentos?alcance=propios", headers=nutri_headers)
    assert listado.json()["total"] == 0


async def test_global_admin_no_edita_alimento_propio_y_nutri_no_edita_global(
    pg_mongo_client, pg_admin_headers, pg_sesion
):
    cliente = pg_mongo_client
    _, nutri_headers = await _crear_nutriologo(cliente, pg_admin_headers)
    alimento_propio = await _crear_alimento(cliente, nutri_headers)
    alimento_global = await _crear_alimento(
        cliente, pg_admin_headers, nombre="Manzana roja",
        fuente={"tipo": "usda", "id_externo": "global-001", "dataset": "test", "version": "1"},
    )
    assert alimento_propio.status_code == alimento_global.status_code == 201

    assert (
        await cliente.patch(
            f"/api/v1/alimentos/{alimento_propio.json()['id']}",
            headers=pg_admin_headers,
            json={"nombre": "cambio admin"},
        )
    ).status_code == 404
    assert (
        await cliente.patch(
            f"/api/v1/alimentos/{alimento_global.json()['id']}",
            headers=nutri_headers,
            json={"nombre": "cambio nutri"},
        )
    ).status_code == 404
    assert (
        await cliente.get(
            f"/api/v1/alimentos/{alimento_propio.json()['id']}",
            headers=pg_admin_headers,
        )
    ).status_code == 404
    global_id = alimento_global.json()["id"]
    assert (
        await cliente.get(
            f"/api/v1/alimentos/{global_id}", headers=pg_admin_headers
        )
    ).status_code == 200
    actualizado = await cliente.patch(
        f"/api/v1/alimentos/{global_id}",
        headers=pg_admin_headers,
        json={"nombre": "Manzana modificada"},
    )
    assert actualizado.status_code == 200
    eliminado = await cliente.delete(
        f"/api/v1/alimentos/{global_id}", headers=pg_admin_headers
    )
    assert eliminado.status_code == 204
    async with pg_sesion() as session:
        rows = (
            await session.scalars(
                select(Bitacora.accion).where(
                    Bitacora.recurso == "alimentos",
                    Bitacora.recurso_id == global_id,
                )
            )
        ).all()
    assert set(rows) >= {"crear", "actualizar", "eliminar"}


async def test_paciente_no_consulta_catalogo(
    pg_mongo_client, pg_admin_headers
):
    _, _, paciente_headers = await paciente_vinculado(
        pg_mongo_client, pg_admin_headers
    )
    respuesta = await pg_mongo_client.get(
        "/api/v1/alimentos", headers=paciente_headers
    )
    assert respuesta.status_code == 403


async def test_consulta_no_sql_tratada_como_texto_y_claves_operador_rechazadas(
    pg_mongo_client, pg_admin_headers
):
    _, nutri_headers = await _crear_nutriologo(
        pg_mongo_client, pg_admin_headers
    )
    consulta = await pg_mongo_client.get(
        "/api/v1/alimentos",
        headers=nutri_headers,
        params={"q": '{"$ne":null}'},
    )
    assert consulta.status_code == 200
    assert consulta.json()["total"] == 0

    documento = await _crear_alimento(
        pg_mongo_client,
        nutri_headers,
        extra={"$ne": None},
    )
    assert documento.status_code == 422


async def test_validacion_mongo_null_cero_negativos_y_unicidad(
    pg_mongo_client, pg_admin_headers, mongo_db
):
    await configurar_coleccion(mongo_db)
    await configurar_coleccion(mongo_db)
    creado = await _crear_alimento(
        pg_mongo_client,
        pg_admin_headers,
        fuente={"tipo": "usda", "id_externo": "test-200", "dataset": "test", "version": "1"},
    )
    assert creado.status_code == 201, creado.text
    doc = await mongo_db["alimentos"].find_one({"_id": ObjectId(creado.json()["id"])})
    assert doc["macronutrientes"]["energia_kcal"] == 380
    assert doc["vitaminas"]["vitamina_a_mcg_rae"] is None
    assert doc["vitaminas"]["vitamina_b1_mg"] == 0
    assert doc["lipidos"]["colesterol_mg"] == 0
    assert doc["minerales"]["sodio_mg"] == 5

    duplicado = deepcopy(doc)
    duplicado.pop("_id")
    with pytest.raises(DuplicateKeyError):
        await mongo_db["alimentos"].insert_one(duplicado)

    invalido = deepcopy(doc)
    invalido.pop("_id")
    invalido["fuente"]["id_externo"] = None
    invalido["macronutrientes"]["proteina_g"] = -1
    with pytest.raises(WriteError):
        await mongo_db["alimentos"].insert_one(invalido)

    incompleto = deepcopy(doc)
    incompleto.pop("_id")
    incompleto["fuente"]["id_externo"] = None
    incompleto["minerales"].pop("potasio_mg")
    with pytest.raises(WriteError):
        await mongo_db["alimentos"].insert_one(incompleto)


async def test_obtener_por_ids_solo_activos_y_accesibles(
    pg_mongo_client, pg_admin_headers, mongo_db
):
    _, headers = await _crear_nutriologo(pg_mongo_client, pg_admin_headers)
    propio = await _crear_alimento(pg_mongo_client, headers)
    global_ = await _crear_alimento(
        pg_mongo_client,
        pg_admin_headers,
        nombre="Arroz",
        fuente={"tipo": "usda", "id_externo": "rice-001", "dataset": "test", "version": "1"},
    )
    await pg_mongo_client.delete(
        f"/api/v1/alimentos/{propio.json()['id']}", headers=headers
    )

    repo = AlimentoRepository(mongo_db["alimentos"])
    encontrados = await repo.obtener_por_ids(
        [propio.json()["id"], global_.json()["id"], "000000000000000000000000"],
        usuario_id="test-owner",
        rol="nutriologo",
    )
    assert list(encontrados) == [global_.json()["id"]]


async def test_filtro_por_fuente_agrupa_usda_y_fndds(
    pg_mongo_client, pg_admin_headers
):
    fuentes = [
        ("Avena USDA FNDDS", "usda_fndds", "test-usda-fndds"),
        ("Avena USDA", "usda", "test-usda"),
        ("Avena BAM", "bam", "test-bam"),
        ("Avena SMAE", "smae", "test-smae"),
    ]
    for nombre, tipo, id_externo in fuentes:
        creado = await _crear_alimento(
            pg_mongo_client,
            pg_admin_headers,
            nombre=nombre,
            fuente={
                "tipo": tipo,
                "id_externo": id_externo,
                "dataset": tipo,
                "version": "1",
            },
        )
        assert creado.status_code == 201, creado.text

    usda = await pg_mongo_client.get(
        "/api/v1/alimentos?fuente=usda", headers=pg_admin_headers
    )
    assert usda.status_code == 200, usda.text
    assert usda.json()["total"] == 2
    assert {item["fuente"]["tipo"] for item in usda.json()["items"]} == {
        "usda",
        "usda_fndds",
    }

    bam = await pg_mongo_client.get(
        "/api/v1/alimentos?fuente=bam", headers=pg_admin_headers
    )
    assert bam.status_code == 200, bam.text
    assert bam.json()["total"] == 1
    assert bam.json()["items"][0]["nombre"] == "Avena BAM"

    smae = await pg_mongo_client.get(
        "/api/v1/alimentos?fuente=smae", headers=pg_admin_headers
    )
    assert smae.status_code == 200, smae.text
    assert smae.json()["total"] == 1
    assert smae.json()["items"][0]["nombre"] == "Avena SMAE"

    invalida = await pg_mongo_client.get(
        "/api/v1/alimentos?fuente=otra", headers=pg_admin_headers
    )
    assert invalida.status_code == 422


async def test_etl_dry_run_importacion_e_idempotencia(mongo_db, tmp_path: Path):
    archivo = tmp_path / "usda.json"
    archivo.write_text(
        json.dumps(
            [
                {
                    "fdcId": 12345,
                    "description": "Sample oats",
                    "dataType": "Foundation",
                    "foodCategory": {"description": "Cereal grains"},
                    "foodNutrients": [
                        {
                            "nutrient": {
                                "number": "203", "name": "Protein", "unitName": "G"
                            },
                            "amount": 13.2,
                        },
                        {
                            "nutrient": {"number": "99999", "unitName": "MG"},
                            "amount": 2,
                        },
                    ],
                }
            ]
        ),
        encoding="utf-8",
    )
    informe = analizar_archivo(archivo)
    assert len(informe.documentos) == 1
    assert informe.documentos[0].macronutrientes.proteina_g == 13.2
    assert informe.documentos[0].minerales.potasio_mg is None
    assert informe.documentos[0].estado == "inactivo"
    assert informe.pendientes
    assert any("99999" in alerta for alerta in informe.advertencias)

    assert await importar(informe, dry_run=True, database=mongo_db) == 0
    assert await mongo_db["alimentos"].count_documents({}) == 0
    assert await importar(informe, dry_run=False, database=mongo_db) == 1
    assert await importar(informe, dry_run=False, database=mongo_db) == 0
    assert await mongo_db["alimentos"].count_documents({}) == 1


async def _crear_nutriologo(client, admin_headers, *, correo="nutri@test.mx"):
    from ayudantes import NUTRIOLOGO_BASE, nutriologo_activo

    return await nutriologo_activo(
        client,
        admin_headers,
        {**NUTRIOLOGO_BASE, "correo": correo},
    )
