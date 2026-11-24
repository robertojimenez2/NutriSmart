"""Importación de menús con PostgreSQL y MongoDB reales (RF29)."""
from uuid import UUID

from sqlalchemy import func, select

from ayudantes import NUTRIOLOGO_BASE, nutriologo_activo
from nutrismart_back.models.bitacora import Bitacora
from nutrismart_back.models.importaciones import EstadoImportacion
from nutrismart_back.models.menus import EstadoMenu, Menu
from nutrismart_back.repositories.alimentos import AlimentoRepository
from nutrismart_back.repositories.bitacora import BitacoraRepository
from nutrismart_back.repositories.importaciones import ImportacionRepository
from nutrismart_back.repositories.menus import MenuRepository
from nutrismart_back.repositories.nutriologos import NutriologoRepository
from nutrismart_back.repositories.usuarios import UsuarioRepository
from nutrismart_back.services.alimentos import AlimentoService
from nutrismart_back.services.bitacora import BitacoraService
from nutrismart_back.services.importaciones import ImportacionService
from nutrismart_back.services.plantillas_importacion import generar_plantilla

CABECERA = (
    "menu,tipo_menu,fecha_inicio,menu_descripcion,dia,comida,platillo,"
    "alimento_id,alimento,peso_g\n"
)


def _alimento(nombre: str) -> dict:
    return {
        "nombre": nombre,
        "nombre_en": nombre,
        "grupo_smae": "Cereales",
        "categoria_usda": "",
        "fuente": {
            "tipo": "propio",
            "id_externo": None,
            "dataset": None,
            "version": None,
        },
        "porcion": {
            "cantidad_sugerida": 1,
            "unidad": "porción",
            "peso_bruto_g": 100,
            "peso_neto_g": 100,
        },
        "base_nutrimental": {"cantidad": 100, "unidad": "g"},
        "macronutrientes": {
            "energia_kcal": 100,
            "proteina_g": 5,
            "lipidos_g": 2,
            "hidratos_carbono_g": 15,
        },
        "lipidos": {
            "ag_saturados_g": 0,
            "ag_monoinsaturados_g": 0,
            "ag_poliinsaturados_g": 0,
            "colesterol_mg": 0,
        },
        "vitaminas": {
            "vitamina_a_mcg_rae": 0,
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
            "potasio_mg": 0,
            "sodio_mg": 0,
            "fosforo_mg": 0,
            "selenio_mcg": 0,
            "zinc_mg": 0,
        },
        "otros": {
            "agua_g": 0,
            "azucar_g": 0,
            "fibra_g": 0,
            "alcohol_g": 0,
        },
        "indices": {"carga_glicemica": 0},
        "extra": {},
    }


async def _nutriologo(client, admin_headers, correo="importa@test.mx"):
    return await nutriologo_activo(
        client,
        admin_headers,
        {**NUTRIOLOGO_BASE, "correo": correo},
    )


async def _procesar(pg_sesion, mongo_db, importacion_id: UUID) -> None:
    async with pg_sesion() as session:
        bitacora = BitacoraService(BitacoraRepository(session))
        alimentos = AlimentoService(
            AlimentoRepository(mongo_db["alimentos"]), bitacora
        )
        service = ImportacionService(
            repo=ImportacionRepository(session),
            menus=MenuRepository(session),
            usuarios=UsuarioRepository(session),
            nutriologos=NutriologoRepository(session),
            alimentos=alimentos,
            bitacora=bitacora,
        )
        await service.procesar(importacion_id)


async def test_plantillas_se_descargargan_en_csv_y_xlsx(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    _, headers = await _nutriologo(client, pg_admin_headers)

    csv = await client.get(
        "/api/v1/importaciones/plantilla", headers=headers, params={"formato": "csv"}
    )
    assert csv.status_code == 200, csv.text
    assert csv.content.startswith(b"\xef\xbb\xbf")
    assert b"alimento_id" in csv.content
    assert "plantilla-importacion-menus.csv" in csv.headers["content-disposition"]

    xlsx = await client.get(
        "/api/v1/importaciones/plantilla", headers=headers, params={"formato": "xlsx"}
    )
    assert xlsx.status_code == 200, xlsx.text
    assert xlsx.content.startswith(b"PK")
    assert "plantilla-importacion-menus.xlsx" in xlsx.headers["content-disposition"]

    invalida = await client.get(
        "/api/v1/importaciones/plantilla", headers=headers, params={"formato": "pdf"}
    )
    assert invalida.status_code == 422


async def test_importa_csv_crea_menu_calculado_y_audita(
    pg_mongo_client, pg_admin_headers, pg_sesion, mongo_db, monkeypatch
):
    client = pg_mongo_client
    perfil, headers = await _nutriologo(client, pg_admin_headers)
    for nombre in ("Avena", "Pollo"):
        creado = await client.post(
            "/api/v1/alimentos", headers=headers, json=_alimento(nombre)
        )
        assert creado.status_code == 201, creado.text

    async def encolar(_: UUID) -> None:
        return None

    monkeypatch.setattr(
        "nutrismart_back.services.importaciones.encolar_importacion", encolar
    )
    contenido = (
        CABECERA
        + "Plan importado,diario,,Desde archivo,1,Desayuno,Avena con leche,,Avena,50\n"
        + "Plan importado,diario,,Desde archivo,1,Comida,Sopa de pollo,,Pollo,120\n"
    ).encode()

    respuesta = await client.post(
        "/api/v1/importaciones",
        headers=headers,
        files={"archivo": ("menus.csv", contenido, "text/csv")},
    )
    assert respuesta.status_code == 202, respuesta.text
    importacion_id = respuesta.json()["id"]
    assert respuesta.json()["estado"] == "pendiente"

    await _procesar(pg_sesion, mongo_db, UUID(importacion_id))

    estado = await client.get(
        f"/api/v1/importaciones/{importacion_id}", headers=headers
    )
    assert estado.status_code == 200, estado.text
    cuerpo = estado.json()
    assert cuerpo["estado"] == "completada"
    assert cuerpo["filas"] == 2
    assert len(cuerpo["menu_ids"]) == 1
    assert cuerpo["resumen"]["menus"][0]["dias"] == 1
    assert cuerpo["resumen"]["menus"][0]["ingredientes"] == 2

    async with pg_sesion() as session:
        menu = await session.get(Menu, UUID(cuerpo["menu_ids"][0]))
        assert menu is not None
        assert menu.nutriologo_id == UUID(perfil["id"])
        assert menu.estado == EstadoMenu.calculado
        assert menu.calculado_version == 1
        assert menu.totales is not None
        assert menu.totales["nutrimentos"]["energia_kcal"] == 170
        ingredientes = [
            ingrediente
            for dia in menu.estructura["dias"]
            for comida in dia["comidas"]
            for platillo in comida["platillos"]
            for ingrediente in platillo["ingredientes"]
        ]
        assert len(ingredientes) == 2
        assert ingredientes[0]["nombre"] == "Avena"
        assert ingredientes[0]["nutrimentos_snapshot"]["aporte_porcion"][
            "energia_kcal"
        ] == 50
        auditoria = await session.scalar(
            select(func.count(Bitacora.id)).where(
                Bitacora.recurso == "menus",
                Bitacora.accion == "importar",
            )
        )
        assert auditoria == 1

    listado = await client.get("/api/v1/importaciones", headers=headers)
    assert listado.status_code == 200
    assert listado.json()["total"] == 1


async def test_errores_por_fila_no_crean_menus(
    pg_mongo_client, pg_admin_headers, pg_sesion, mongo_db, monkeypatch
):
    client = pg_mongo_client
    _, headers = await _nutriologo(client, pg_admin_headers, "errores@test.mx")

    async def encolar(_: UUID) -> None:
        return None

    monkeypatch.setattr(
        "nutrismart_back.services.importaciones.encolar_importacion", encolar
    )
    contenido = (
        CABECERA
        + "Plan,diario,,Nota,1,Desayuno,Avena,,No existe,50\n"
    ).encode()
    respuesta = await client.post(
        "/api/v1/importaciones",
        headers=headers,
        files={"archivo": ("menus.csv", contenido, "text/csv")},
    )
    assert respuesta.status_code == 202
    await _procesar(pg_sesion, mongo_db, UUID(respuesta.json()["id"]))

    estado = await client.get(
        f"/api/v1/importaciones/{respuesta.json()['id']}", headers=headers
    )
    assert estado.status_code == 200
    cuerpo = estado.json()
    assert cuerpo["estado"] == "con_errores"
    assert cuerpo["menu_ids"] == []
    assert cuerpo["errores"][0]["fila"] == 2
    assert cuerpo["errores"][0]["columna"] == "alimento"

    async with pg_sesion() as session:
        assert await session.scalar(select(func.count(Menu.id))) == 0


async def test_rechaza_xls_y_redis_no_disponible(
    pg_mongo_client, pg_admin_headers, pg_sesion, monkeypatch
):
    client = pg_mongo_client
    _, headers = await _nutriologo(client, pg_admin_headers, "falla@test.mx")

    xls = await client.post(
        "/api/v1/importaciones",
        headers=headers,
        files={"archivo": ("menus.xls", b"contenido", "application/vnd.ms-excel")},
    )
    assert xls.status_code == 422
    assert ".xls" in xls.json()["detail"]

    async def fallar(_: UUID) -> None:
        from nutrismart_back.core.exceptions import ServicioNoDisponible

        raise ServicioNoDisponible("Redis no disponible")

    monkeypatch.setattr(
        "nutrismart_back.services.importaciones.encolar_importacion", fallar
    )
    plantilla = generar_plantilla("csv").contenido
    respuesta = await client.post(
        "/api/v1/importaciones",
        headers=headers,
        files={"archivo": ("menus.csv", plantilla, "text/csv")},
    )
    assert respuesta.status_code == 503

    async with pg_sesion() as session:
        from nutrismart_back.models.importaciones import Importacion

        importacion = await session.scalar(select(Importacion))
        assert importacion is not None
        assert importacion.estado == EstadoImportacion.fallida
        assert importacion.error_general
