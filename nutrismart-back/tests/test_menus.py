"""Integración de menús, cálculo y asignaciones con PostgreSQL y MongoDB reales."""
import asyncio
from datetime import date, timedelta
from time import perf_counter
from uuid import UUID

from pymongo.asynchronous.collection import AsyncCollection
from sqlalchemy import func, select

from nutrismart_back.core.deps import get_alimento_repo
from nutrismart_back.main import app
from nutrismart_back.models.bitacora import Bitacora
from nutrismart_back.models.menus import Menu
from nutrismart_back.repositories.alimentos import AlimentoRepository
from ayudantes import NUTRIOLOGO_BASE, nutriologo_activo, paciente_vinculado


def _alimento(*, incompleto: bool = False, source_id: str | None = None) -> dict:
    return {
        "nombre": "Arroz integral",
        "nombre_en": "Brown rice",
        "grupo_smae": "Cereales",
        "categoria_usda": "Cereal Grains and Pasta",
        "fuente": {
            "tipo": "usda" if source_id else "propio",
            "id_externo": source_id,
            "dataset": "test" if source_id else None,
            "version": "1" if source_id else None,
        },
        "porcion": {
            "cantidad_sugerida": 1,
            "unidad": "taza",
            "peso_bruto_g": 100,
            "peso_neto_g": 100,
        },
        "base_nutrimental": {"cantidad": 100, "unidad": "g"},
        "macronutrientes": {
            "energia_kcal": 360,
            "proteina_g": None if incompleto else 7,
            "lipidos_g": 3,
            "hidratos_carbono_g": 76,
        },
        "lipidos": {
            "ag_saturados_g": 1,
            "ag_monoinsaturados_g": 1,
            "ag_poliinsaturados_g": 1,
            "colesterol_mg": 0,
        },
        "vitaminas": {
            "vitamina_a_mcg_rae": None,
            "vitamina_b1_mg": 0.4,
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
            "hierro_mg": 1,
            "potasio_mg": None if incompleto else 100,
            "sodio_mg": 5,
            "fosforo_mg": 80,
            "selenio_mcg": None,
            "zinc_mg": None,
        },
        "otros": {
            "agua_g": 10,
            "azucar_g": 0,
            "fibra_g": 3,
            "alcohol_g": None,
        },
        "indices": {"carga_glicemica": None},
        "extra": {},
    }


def _estructura(alimento_id: str, *, cantidad: int = 1) -> dict:
    return {
        "dias": [
            {
                "dia": 1,
                "comidas": [
                    {
                        "nombre": "Desayuno",
                        "platillos": [
                            {
                                "nombre": "Arroz",
                                "ingredientes": [
                                    {
                                        "alimento_id": alimento_id,
                                        "nombre": "Nombre no confiable enviado por cliente",
                                        "peso_g": 50,
                                    }
                                    for _ in range(cantidad)
                                ],
                            }
                        ],
                    }
                ],
            }
        ]
    }


def _estructura_rnf21(alimento_id: str) -> dict:
    return {
        "dias": [
            {
                "dia": dia,
                "comidas": [
                    {
                        "nombre": f"Comida {comida}",
                        "platillos": [
                            {
                                "nombre": "Platillo de prueba",
                                "ingredientes": [
                                    {
                                        "alimento_id": alimento_id,
                                        "nombre": "Ingrediente de prueba",
                                        "peso_g": 50,
                                    }
                                    for _ in range(5)
                                ],
                            }
                        ],
                    }
                    for comida in range(1, 7)
                ],
            }
            for dia in range(1, 8)
        ]
    }


async def _crear_alimento(client, headers, *, incompleto=False, source_id=None):
    return await client.post(
        "/api/v1/alimentos",
        headers=headers,
        json=_alimento(incompleto=incompleto, source_id=source_id),
    )


async def _crear_menu(client, headers, alimento_id, *, tipo="diario", cantidad=1):
    return await client.post(
        "/api/v1/menus",
        headers=headers,
        json={
            "nombre": "Plan diario",
            "descripcion": "Nota interna del nutriólogo",
            "tipo": tipo,
            "estructura": _estructura(alimento_id, cantidad=cantidad),
        },
    )


async def test_crear_calcular_null_preview_edicion_y_ajustes(
    pg_mongo_client, pg_admin_headers, mongo_db, pg_sesion
):
    client = pg_mongo_client
    _, nutri_headers = await _crear_nutriologo(client, pg_admin_headers)
    completo = await _crear_alimento(client, nutri_headers)
    incompleto = await _crear_alimento(
        client, nutri_headers, incompleto=True
    )
    assert completo.status_code == incompleto.status_code == 201

    menu = await _crear_menu(client, nutri_headers, completo.json()["id"])
    assert menu.status_code == 201, menu.text
    menu_id = menu.json()["id"]
    assert menu.json()["estado"] == "borrador"
    assert menu.json()["version"] == 1

    before_count = await mongo_db["alimentos"].count_documents({})
    async with pg_sesion() as session:
        menus_before_preview = await session.scalar(select(func.count(Menu.id)))
    preview = await client.post(
        "/api/v1/calculos/preview",
        headers=nutri_headers,
        json={"ingredientes": [{"alimento_id": completo.json()["id"], "peso_g": 50}]},
    )
    assert preview.status_code == 200, preview.text
    assert preview.json()["totales"]["energia_kcal"] == 180
    assert await mongo_db["alimentos"].count_documents({}) == before_count
    async with pg_sesion() as session:
        assert await session.scalar(select(func.count(Menu.id))) == menus_before_preview

    resultado = await client.post(
        f"/api/v1/menus/{menu_id}/calcular", headers=nutri_headers
    )
    assert resultado.status_code == 200, resultado.text
    assert resultado.json()["estado"] == "calculado"
    assert resultado.json()["calculado_version"] == resultado.json()["version"] == 1
    assert resultado.json()["totales"]["nutrimentos"]["energia_kcal"] == 180
    ingredient = resultado.json()["estructura"]["dias"][0]["comidas"][0]["platillos"][0]["ingredientes"][0]
    assert ingredient["nombre"] == "Arroz integral"
    assert ingredient["nutrimentos_snapshot"]["aporte_porcion"]["energia_kcal"] == 180

    menu_null = await _crear_menu(
        client, nutri_headers, incompleto.json()["id"]
    )
    resultado_null = await client.post(
        f"/api/v1/menus/{menu_null.json()['id']}/calcular", headers=nutri_headers
    )
    assert resultado_null.status_code == 200
    calculo = resultado_null.json()["totales"]
    assert calculo["nutrimentos"]["proteina_g"] is None
    assert "proteina_g" in calculo["incompletos"]
    assert any("proteina_g" in aviso for aviso in calculo["advertencias"])

    sin_motivo = await client.patch(
        f"/api/v1/menus/{menu_id}/ajustes",
        headers=nutri_headers,
        json={"version": 1, "nutrimento": "proteina_g", "valor_nuevo": 99, "motivo": "  "},
    )
    assert sin_motivo.status_code == 422
    ajuste = await client.patch(
        f"/api/v1/menus/{menu_id}/ajustes",
        headers=nutri_headers,
        json={"version": 1, "nutrimento": "proteina_g", "valor_nuevo": 99, "motivo": "Corrección manual"},
    )
    assert ajuste.status_code == 200, ajuste.text
    assert ajuste.json()["totales"]["nutrimentos"]["proteina_g"] == 3.5
    assert ajuste.json()["totales_efectivos"]["proteina_g"] == 99
    assert ajuste.json()["ajustado"] is True

    edicion = await client.patch(
        f"/api/v1/menus/{menu_id}",
        headers=nutri_headers,
        json={"version": 1, "estructura": _estructura(completo.json()["id"], cantidad=2)},
    )
    assert edicion.status_code == 200, edicion.text
    assert edicion.json()["estado"] == "borrador"
    assert edicion.json()["version"] == 2
    assert edicion.json()["totales"] is None
    assert edicion.json()["ajustes_manuales"][0]["vigente"] is False
    stale = await client.patch(
        f"/api/v1/menus/{menu_id}",
        headers=nutri_headers,
        json={"version": 1, "nombre": "Escritura obsoleta"},
    )
    assert stale.status_code == 409
    no_asignar = await client.post(
        f"/api/v1/menus/{menu_id}/asignar",
        headers=nutri_headers,
        json={"paciente_id": "00000000-0000-0000-0000-000000000001", "fecha_inicio": str(date.today())},
    )
    assert no_asignar.status_code == 409


async def test_dos_patch_con_la_misma_version_solo_permiten_uno(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    _, nutri_headers = await _crear_nutriologo(client, pg_admin_headers)
    alimento = await _crear_alimento(client, nutri_headers)
    menu = await _crear_menu(client, nutri_headers, alimento.json()["id"])
    menu_id = menu.json()["id"]

    async def actualizar(nombre: str):
        return await client.patch(
            f"/api/v1/menus/{menu_id}",
            headers=nutri_headers,
            json={"version": 1, "nombre": nombre},
        )

    primero, segundo = await asyncio.gather(
        actualizar("Plan A"),
        actualizar("Plan B"),
    )
    assert sorted((primero.status_code, segundo.status_code)) == [200, 409]


async def test_snapshot_reasignacion_revocacion_y_bitacora(
    pg_mongo_client, pg_admin_headers, pg_sesion
):
    client = pg_mongo_client
    paciente, nutri_headers, paciente_headers = await paciente_vinculado(
        client, pg_admin_headers
    )
    alimento = await _crear_alimento(client, nutri_headers)
    menu = await _crear_menu(client, nutri_headers, alimento.json()["id"])
    menu_id = menu.json()["id"]
    calculado = await client.post(
        f"/api/v1/menus/{menu_id}/calcular", headers=nutri_headers
    )
    assert calculado.status_code == 200, calculado.text
    ajuste = await client.patch(
        f"/api/v1/menus/{menu_id}/ajustes",
        headers=nutri_headers,
        json={
            "version": 1,
            "nutrimento": "proteina_g",
            "valor_nuevo": 8,
            "motivo": "Ajuste clínico revisado",
        },
    )
    assert ajuste.status_code == 200, ajuste.text

    body = {
        "paciente_id": paciente["id"],
        "fecha_inicio": str(date.today()),
        "fecha_fin": str(date.today() + timedelta(days=6)),
    }
    primera = await client.post(
        f"/api/v1/menus/{menu_id}/asignar", headers=nutri_headers, json=body
    )
    segunda = await client.post(
        f"/api/v1/menus/{menu_id}/asignar", headers=nutri_headers, json=body
    )
    assert primera.status_code == segunda.status_code == 201
    assert primera.json()["id"] != segunda.json()["id"]
    snapshot = primera.json()["snapshot"]
    assert snapshot["version"] == 1
    assert snapshot["estructura"] == calculado.json()["estructura"]
    assert "ajustes_manuales" in snapshot
    assert snapshot["ajustes_manuales"][0]["vigente"] is True
    assert snapshot["totales_efectivos"]["proteina_g"] == 8

    await client.delete(
        f"/api/v1/alimentos/{alimento.json()['id']}", headers=nutri_headers
    )
    update = await client.patch(
        f"/api/v1/menus/{menu_id}",
        headers=nutri_headers,
        json={"version": 1, "estructura": _estructura(alimento.json()["id"], cantidad=2)},
    )
    assert update.status_code == 200

    patient_list = await client.get(
        "/api/v1/pacientes/me/menus", headers=paciente_headers
    )
    assert patient_list.status_code == 200
    assert patient_list.json()["total"] == 2
    view = patient_list.json()["items"][0]
    assert view["nombre"] == "Plan diario"
    assert "Nota interna" not in view
    assert "ajustes_manuales" not in view["snapshot"]
    assert view["snapshot"]["version"] == snapshot["version"]
    assert view["snapshot"]["estructura"] == snapshot["estructura"]
    assert view["snapshot"]["totales"] == snapshot["totales"]
    assert view["snapshot"]["totales_efectivos"] == snapshot["totales_efectivos"]
    assert view["snapshot"]["estructura"] == calculado.json()["estructura"]
    nurse_list = await client.get(
        f"/api/v1/pacientes/{paciente['id']}/menus", headers=nutri_headers
    )
    assert nurse_list.status_code == 200
    assert nurse_list.json()["total"] == 2
    detail = await client.get(
        f"/api/v1/pacientes/me/menus/{view['id']}", headers=paciente_headers
    )
    assert detail.status_code == 200
    assert detail.json()["snapshot"] == view["snapshot"]

    revoked = await client.post(
        "/api/v1/pacientes/me/vinculo/revocar", headers=paciente_headers
    )
    assert revoked.status_code == 200
    after_revoke = await client.get(
        "/api/v1/pacientes/me/menus", headers=paciente_headers
    )
    assert after_revoke.status_code == 200
    assert after_revoke.json()["total"] == 2
    lost_access = await client.get(
        f"/api/v1/pacientes/{paciente['id']}/menus", headers=nutri_headers
    )
    assert lost_access.status_code == 404

    async with pg_sesion() as session:
        count = await session.scalar(
            select(func.count(Bitacora.id)).where(
                Bitacora.paciente_id == UUID(paciente["id"]),
                Bitacora.recurso == "menus",
            )
        )
        assert count >= 5


async def test_aislamiento_y_asignar_sin_vinculo_activo(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    paciente, nutri_headers, _ = await paciente_vinculado(client, pg_admin_headers)
    paciente_ajeno, other_headers, _ = await paciente_vinculado(
        client,
        pg_admin_headers,
        correo_nutriologo="otro-nutri@test.mx",
        correo_paciente="otro-paciente@test.mx",
    )
    own_food = await _crear_alimento(client, nutri_headers)
    own_menu = await _crear_menu(client, nutri_headers, own_food.json()["id"])
    assert own_menu.status_code == 201

    assert (
        await client.get(
            f"/api/v1/menus/{own_menu.json()['id']}", headers=other_headers
        )
    ).status_code == 404

    other_food = await _crear_alimento(client, other_headers)
    invalid_menu = await _crear_menu(
        client, other_headers, own_food.json()["id"]
    )
    assert invalid_menu.status_code == 201
    denied_calc = await client.post(
        f"/api/v1/menus/{invalid_menu.json()['id']}/calcular",
        headers=other_headers,
    )
    assert denied_calc.status_code == 422

    calculated = await client.post(
        f"/api/v1/menus/{own_menu.json()['id']}/calcular", headers=nutri_headers
    )
    assert calculated.status_code == 200
    no_vinculo = await client.post(
        f"/api/v1/menus/{own_menu.json()['id']}/asignar",
        headers=nutri_headers,
        json={"paciente_id": paciente_ajeno["id"], "fecha_inicio": str(date.today())},
    )
    assert no_vinculo.status_code == 404
    another_menu = await client.post(
        f"/api/v1/menus/{own_menu.json()['id']}/asignar",
        headers=nutri_headers,
        json={"paciente_id": paciente["id"], "fecha_inicio": str(date.today())},
    )
    assert another_menu.status_code == 201
    cross_menu = await client.get(
        f"/api/v1/menus/{own_menu.json()['id']}", headers=other_headers
    )
    assert cross_menu.status_code == 404
    assert other_food.status_code == 201


async def test_archivo_menu_con_asignacion_y_baja_logica_sin_asignacion(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    paciente, headers, _ = await paciente_vinculado(client, pg_admin_headers)
    food = await _crear_alimento(client, headers)
    menu = await _crear_menu(client, headers, food.json()["id"])
    menu_id = menu.json()["id"]
    await client.post(f"/api/v1/menus/{menu_id}/calcular", headers=headers)
    await client.post(
        f"/api/v1/menus/{menu_id}/asignar",
        headers=headers,
        json={"paciente_id": paciente["id"], "fecha_inicio": str(date.today())},
    )
    respuesta = await client.delete(f"/api/v1/menus/{menu_id}", headers=headers)
    assert respuesta.status_code == 204
    detalle = await client.get(f"/api/v1/menus/{menu_id}", headers=headers)
    assert detalle.status_code == 200
    assert detalle.json()["estado"] == "archivado"

    sin_asignar = await _crear_menu(client, headers, food.json()["id"])
    await client.delete(
        f"/api/v1/menus/{sin_asignar.json()['id']}", headers=headers
    )
    assert (
        await client.get(
            f"/api/v1/menus/{sin_asignar.json()['id']}", headers=headers
        )
    ).status_code == 404


async def test_limites_y_rendimiento_de_calculo_diario(
    pg_mongo_client, pg_admin_headers, mongo_db, monkeypatch, record_property
):
    client = pg_mongo_client
    _, headers = await _crear_nutriologo(client, pg_admin_headers)
    food = await _crear_alimento(client, headers)
    food_id = food.json()["id"]

    fuera_limite = await _crear_menu(client, headers, food_id, cantidad=501)
    assert fuera_limite.status_code == 422
    demasiado_peso = await client.post(
        "/api/v1/calculos/preview",
        headers=headers,
        json={"ingredientes": [{"alimento_id": food_id, "peso_g": 5001}]},
    )
    assert demasiado_peso.status_code == 422

    menu = await client.post(
        "/api/v1/menus",
        headers=headers,
        json={
            "nombre": "RNF21 7x6x5",
            "tipo": "semanal",
            "estructura": _estructura_rnf21(food_id),
        },
    )
    assert menu.status_code == 201, menu.text

    consultas_lote = []
    buscar_original = AsyncCollection.find

    def capturar_busqueda(coleccion, filtro=None, *args, **kwargs):
        if coleccion.name == "alimentos":
            consultas_lote.append(filtro)
        return buscar_original(coleccion, filtro, *args, **kwargs)

    monkeypatch.setattr(AsyncCollection, "find", capturar_busqueda)
    monkeypatch.setitem(
        app.dependency_overrides,
        get_alimento_repo,
        lambda: AlimentoRepository(mongo_db["alimentos"]),
    )
    inicio = perf_counter()
    calculado = await client.post(
        f"/api/v1/menus/{menu.json()['id']}/calcular", headers=headers
    )
    duracion = perf_counter() - inicio
    assert calculado.status_code == 200, calculado.text
    assert len(consultas_lote) == 1
    assert "$in" in consultas_lote[0]["_id"]
    record_property("rnf21_7x6x5_duration_seconds", f"{duracion:.6f}")
    print(f"RNF21: menú 7x6x5 calculado en {duracion:.6f} s")
    assert duracion < 1.0, f"El cálculo diario tardó {duracion:.3f}s"


async def _crear_nutriologo(client, admin_headers, *, correo="nutri@test.mx"):
    return await nutriologo_activo(
        client,
        admin_headers,
        {**NUTRIOLOGO_BASE, "correo": correo},
    )
