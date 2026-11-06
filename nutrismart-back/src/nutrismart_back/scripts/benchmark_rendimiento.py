"""Siembra datos sintéticos, ejecuta EXPLAIN y mide latencias de B8.

Uso:
    uv run python -m nutrismart_back.scripts.benchmark_rendimiento

Crea una base PostgreSQL y una base MongoDB efímeras (nombres con prefijo
``nutrismart_bench_``), aplica las migraciones, siembra 1,000 pacientes,
10,000 alimentos y 50,000 resultados de laboratorio, levanta Uvicorn contra
esas bases y reporta p50/p95. Al terminar elimina las bases salvo ``--keep``.

Las bases fuente se toman de TEST_POSTGRES_URL/TEST_MONGO_URL o, en su
defecto, POSTGRES_URL/MONGO_URL. No usa las bases normales de desarrollo.
"""
import argparse
import asyncio
import json
import math
import os
import socket
import subprocess  # nosec B404
import sys
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import asyncpg  # type: ignore[import-untyped]
import httpx
from pymongo import AsyncMongoClient
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from nutrismart_back.core.security import hash_password
from nutrismart_back.models.laboratorios import Analito, Laboratorio, ResultadoLaboratorio
from nutrismart_back.models.nutriologos import Nutriologo
from nutrismart_back.models.pacientes import EstadoVinculo, Paciente
from nutrismart_back.models.usuarios import EstadoUsuario, RolUsuario, Usuario
from nutrismart_back.scripts.crear_coleccion_alimentos import configurar_coleccion

RAIZ = Path(__file__).resolve().parents[3]
PACIENTES = 1_000
ALIMENTOS = 10_000
RESULTADOS = 50_000
ESTUDIOS = RESULTADOS // 4
ANALITOS = (
    ("creatinina_serica", "Creatinina sérica", "mg/dL", 0.1, 30.0),
    ("potasio_serico", "Potasio sérico", "mEq/L", 1.0, 9.0),
    ("fosforo_serico", "Fósforo sérico", "mg/dL", 0.3, 25.0),
    ("sodio_serico", "Sodio sérico", "mEq/L", 100.0, 180.0),
)
NUTRIOLOGO_CORREO = "bench-nutriologo@test.mx"
NUTRIOLOGO_CONTRASENA = "Bench1234"


def _postgres_servidor(url: str) -> str:
    return url.replace("+asyncpg", "").rsplit("/", 1)[0] + "/postgres"


def _url_con_base(url: str, base: str) -> str:
    return url.rsplit("/", 1)[0] + f"/{base}"


def _alembic(url: str) -> None:
    resultado = subprocess.run(  # nosec B603
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=RAIZ,
        env={**os.environ, "POSTGRES_URL": url},
        capture_output=True,
        text=True,
    )
    if resultado.returncode != 0:
        raise RuntimeError(
            f"alembic falló:\n{resultado.stdout}\n{resultado.stderr}"
        )


def _alimento(indice: int) -> dict[str, Any]:
    grupos = ["Cereales", "Verduras", "Frutas", "Leguminosas", "Carnes", "Lácteos"]
    palabras = ["Arroz", "Avena", "Manzana", "Frijol", "Pollo", "Leche", "Tortilla"]
    nombre = f"{palabras[indice % len(palabras)]} sintético {indice:05d}"
    return {
        "nombre": nombre,
        "nombre_en": f"Synthetic food {indice:05d}",
        "grupo_smae": grupos[indice % len(grupos)],
        "categoria_usda": "Synthetic benchmark",
        "fuente": {
            "tipo": "benchmark",
            "id_externo": f"bench-{indice:05d}",
            "dataset": "benchmark",
            "version": "1",
        },
        "propietario_id": None,
        "estado": "activo",
        "porcion": {
            "cantidad_sugerida": 1,
            "unidad": "porción",
            "peso_bruto_g": 100,
            "peso_neto_g": 100,
        },
        "base_nutrimental": {"cantidad": 100, "unidad": "g"},
        "macronutrientes": {
            "energia_kcal": 100 + indice % 250,
            "proteina_g": 1 + indice % 20,
            "lipidos_g": 1 + indice % 15,
            "hidratos_carbono_g": 5 + indice % 60,
        },
        "lipidos": {
            "ag_saturados_g": 0.5,
            "ag_monoinsaturados_g": 0.5,
            "ag_poliinsaturados_g": 0.5,
            "colesterol_mg": 0,
        },
        "vitaminas": {
            "vitamina_a_mcg_rae": None,
            "vitamina_b1_mg": None,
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
            "potasio_mg": 100 + indice % 500,
            "sodio_mg": indice % 300,
            "fosforo_mg": 50 + indice % 300,
            "selenio_mcg": None,
            "zinc_mg": None,
        },
        "otros": {
            "agua_g": None,
            "azucar_g": 0,
            "fibra_g": indice % 10,
            "alcohol_g": None,
        },
        "indices": {"carga_glicemica": None},
        "extra": {},
        "auditoria": {
            "creado_en": datetime.now(timezone.utc),
            "creado_por": None,
            "actualizado_en": datetime.now(timezone.utc),
            "version": 1,
        },
    }


async def _sembrar_postgres(url: str) -> tuple[uuid.UUID, uuid.UUID, dict[str, uuid.UUID]]:
    engine = create_async_engine(url)
    fabrica = async_sessionmaker(engine, expire_on_commit=False)
    hash_bench = hash_password(NUTRIOLOGO_CONTRASENA)
    nutri_usuario_id = uuid.uuid4()
    nutriologo_id = uuid.uuid4()
    paciente_ids: list[uuid.UUID] = []
    analito_ids: dict[str, uuid.UUID] = {}

    async with fabrica() as sesion:
        await sesion.execute(
            insert(Usuario),
            [
                {
                    "id": nutri_usuario_id,
                    "correo": NUTRIOLOGO_CORREO,
                    "hash_password": hash_bench,
                    "rol": RolUsuario.nutriologo,
                    "estado": EstadoUsuario.activo,
                }
            ],
        )
        await sesion.execute(
            insert(Nutriologo),
            [
                {
                    "id": nutriologo_id,
                    "usuario_id": nutri_usuario_id,
                    "nombre": "Bench",
                    "apellidos": "Nutriólogo",
                    "cedula_profesional": "BENCH-001",
                    "aprobado_en": datetime.now(timezone.utc),
                }
            ],
        )

        usuarios = []
        pacientes = []
        for indice in range(PACIENTES):
            paciente_id = uuid.uuid4()
            usuario_id = uuid.uuid4()
            paciente_ids.append(paciente_id)
            usuarios.append(
                {
                    "id": usuario_id,
                    "correo": f"bench-paciente-{indice:04d}@test.mx",
                    "hash_password": hash_bench,
                    "rol": RolUsuario.paciente,
                    "estado": EstadoUsuario.activo,
                }
            )
            pacientes.append(
                {
                    "id": paciente_id,
                    "usuario_id": usuario_id,
                    "nutriologo_id": nutriologo_id,
                    "nombre": f"Paciente{indice:04d}",
                    "apellidos": f"Apellido{indice:04d}",
                    "fecha_nacimiento": date(1980 + indice % 25, 1 + indice % 12, 1),
                    "sexo": "femenino" if indice % 2 else "masculino",
                    "estado_vinculo": EstadoVinculo.activo,
                    "consentimiento_pendiente": False,
                }
            )
        await sesion.execute(insert(Usuario), usuarios)
        await sesion.execute(insert(Paciente), pacientes)

        for clave, nombre, unidad, plausible_min, plausible_max in ANALITOS:
            analito_id = uuid.uuid4()
            analito_ids[clave] = analito_id
            await sesion.execute(
                insert(Analito),
                [
                    {
                        "id": analito_id,
                        "clave": clave,
                        "nombre": nombre,
                        "unidad": unidad,
                        "plausible_min": plausible_min,
                        "plausible_max": plausible_max,
                        "activo": True,
                    }
                ],
            )

        laboratorios = []
        resultados = []
        base = date.today()
        for indice in range(ESTUDIOS):
            laboratorio_id = uuid.uuid4()
            paciente_id = paciente_ids[indice % PACIENTES]
            fecha = base - timedelta(days=indice // PACIENTES)
            laboratorios.append(
                {
                    "id": laboratorio_id,
                    "paciente_id": paciente_id,
                    "fecha": fecha,
                    "registrado_por": nutri_usuario_id,
                }
            )
            for clave, _, unidad, _, _ in ANALITOS:
                resultados.append(
                    {
                        "id": uuid.uuid4(),
                        "laboratorio_id": laboratorio_id,
                        "analito_id": analito_ids[clave],
                        "valor": 5 if clave != "sodio_serico" else 140,
                        "unidad_snapshot": unidad,
                    }
                )
        await sesion.execute(insert(Laboratorio), laboratorios)
        await sesion.execute(insert(ResultadoLaboratorio), resultados)
        await sesion.commit()

    await engine.dispose()
    return nutri_usuario_id, nutriologo_id, analito_ids


async def _sembrar_mongo(uri: str, base: str) -> tuple[AsyncMongoClient, list[str]]:
    cliente: AsyncMongoClient = AsyncMongoClient(
        uri, uuidRepresentation="standard"
    )
    db = cliente[base]
    await configurar_coleccion(db)
    alimentos = db["alimentos"]
    for lote_inicio in range(0, ALIMENTOS, 1000):
        lote = [_alimento(i) for i in range(lote_inicio, lote_inicio + 1000)]
        await alimentos.insert_many(lote, ordered=False)
    ids = [
        str(documento["_id"])
        async for documento in alimentos.find(
            {"estado": "activo"}, {"_id": 1}
        ).limit(5)
    ]
    return cliente, ids


def _indices_en_plan(nodo: Any) -> list[str]:
    encontrados: list[str] = []
    if isinstance(nodo, dict):
        indice = nodo.get("Index Name") or nodo.get("indexName")
        if isinstance(indice, str):
            encontrados.append(indice)
        for valor in nodo.values():
            encontrados.extend(_indices_en_plan(valor))
    elif isinstance(nodo, list):
        for valor in nodo:
            encontrados.extend(_indices_en_plan(valor))
    return encontrados


async def _explain_postgres(
    url: str,
    *,
    nutri_usuario_id: uuid.UUID,
    paciente_id: uuid.UUID,
    analito_clave: str,
) -> dict[str, Any]:
    conexion = await asyncpg.connect(url.replace("+asyncpg", ""))
    consultas = {
        "lista_pacientes": (
            """
            SELECT p.id, p.nombre, p.apellidos
            FROM pacientes p
            JOIN nutriologos n ON p.nutriologo_id = n.id
            WHERE n.usuario_id = $1 AND p.estado_vinculo = 'activo'
            ORDER BY p.apellidos, p.nombre
            OFFSET 0 LIMIT 20
            """,
            (str(nutri_usuario_id),),
        ),
        "laboratorios_por_paciente": (
            """
            SELECT id, fecha
            FROM laboratorios
            WHERE paciente_id = $1 AND eliminado_en IS NULL
            ORDER BY fecha DESC, creado_en DESC
            OFFSET 0 LIMIT 20
            """,
            (str(paciente_id),),
        ),
        "laboratorios_por_analito": (
            """
            SELECT l.id, l.fecha
            FROM laboratorios l
            WHERE l.paciente_id = $1 AND l.eliminado_en IS NULL
              AND EXISTS (
                SELECT 1
                FROM resultados_laboratorio r
                JOIN analitos a ON r.analito_id = a.id
                WHERE r.laboratorio_id = l.id AND a.clave = $2
              )
            ORDER BY l.fecha DESC, l.creado_en DESC
            OFFSET 0 LIMIT 20
            """,
            (str(paciente_id), analito_clave),
        ),
    }
    salida: dict[str, Any] = {}
    try:
        for nombre, (sql, parametros) in consultas.items():
            fila = await conexion.fetchval(
                f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}",  # nosec B608
                *parametros,
            )
            plan = json.loads(fila)
            salida[nombre] = {
                "indices": sorted(set(_indices_en_plan(plan))),
                "plan": plan[0]["Plan"],
                "execution_ms": plan[0]["Execution Time"],
            }
    finally:
        await conexion.close()
    return salida


async def _explain_mongo(db, ids: list[str]) -> dict[str, Any]:
    explicacion = await db.command(
        "explain",
        {
            "find": "alimentos",
            "filter": {
                "estado": "activo",
                "propietario_id": None,
                "$text": {"$search": "arroz"},
            },
            "sort": {"score": {"$meta": "textScore"}, "nombre": 1},
            "limit": 20,
        },
    )
    return {
        "consulta": "texto arroz + estado activo + propietario global",
        "indices": sorted(
            set(
                _indices_en_plan(
                    explicacion.get("queryPlanner", {}).get("winningPlan", {})
                )
            )
        ),
        "plan": explicacion.get("queryPlanner", {}).get("winningPlan", {}),
        "ids_muestra": ids,
    }


def _puerto_libre() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _percentil(valores: list[float], p: float) -> float:
    ordenados = sorted(valores)
    indice = max(0, math.ceil(p / 100 * len(ordenados)) - 1)
    return ordenados[indice]


async def _cargar(
    base_url: str,
    headers: dict[str, str],
    *,
    food_ids: list[str],
    solicitudes: int,
    concurrencia: int,
) -> dict[str, dict[str, float]]:
    async with httpx.AsyncClient(base_url=base_url, timeout=30) as cliente:
        login = await cliente.post(
            "/api/v1/auth/login",
            json={"correo": NUTRIOLOGO_CORREO, "contrasena": NUTRIOLOGO_CONTRASENA},
        )
        login.raise_for_status()
        headers.update(
            {"Authorization": f"Bearer {login.json()['access_token']}"}
        )
        endpoints: list[tuple[str, str, str, dict[str, Any]]] = [
            (
                "login",
                "POST",
                "/api/v1/auth/login",
                {
                    "json": {
                        "correo": NUTRIOLOGO_CORREO,
                        "contrasena": NUTRIOLOGO_CONTRASENA,
                    }
                },
            ),
            (
                "lista_pacientes",
                "GET",
                "/api/v1/pacientes?page=1&size=20",
                {},
            ),
            (
                "busqueda_alimentos",
                "GET",
                "/api/v1/alimentos?q=arroz&page=1&size=20",
                {},
            ),
            (
                "calculo_preview",
                "POST",
                "/api/v1/calculos/preview",
                {
                    "json": {
                        "ingredientes": [
                            {"alimento_id": food_id, "peso_g": 50}
                            for food_id in food_ids
                        ]
                    }
                },
            ),
        ]

        resultados: dict[str, dict[str, float]] = {}
        semaforo = asyncio.Semaphore(concurrencia)

        async def una_vez(metodo: str, ruta: str, opciones: dict[str, Any]) -> float:
            async with semaforo:
                inicio = time.perf_counter()
                respuesta = await cliente.request(
                    metodo, ruta, headers=headers, **opciones
                )
                duracion = time.perf_counter() - inicio
                if respuesta.status_code >= 400:
                    raise RuntimeError(
                        f"{metodo} {ruta} devolvió {respuesta.status_code}: "
                        f"{respuesta.text[:300]}"
                    )
                return duracion

        for nombre, metodo, ruta, opciones in endpoints:
            for _ in range(5):
                await una_vez(metodo, ruta, opciones)
            latencias = await asyncio.gather(
                *[una_vez(metodo, ruta, opciones) for _ in range(solicitudes)]
            )
            resultados[nombre] = {
                "n": float(len(latencias)),
                "p50_ms": _percentil(latencias, 50) * 1000,
                "p95_ms": _percentil(latencias, 95) * 1000,
                "max_ms": max(latencias) * 1000,
            }
        return resultados


async def _esperar_salud(base_url: str) -> None:
    async with httpx.AsyncClient(base_url=base_url, timeout=10) as cliente:
        for _ in range(60):
            try:
                respuesta = await cliente.get("/api/v1/health")
                if respuesta.status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            await asyncio.sleep(0.5)
    raise RuntimeError("La API no respondió saludable a tiempo")


async def _limpiar(postgres_url: str, mongo_uri: str, mongo_base: str, base: str) -> None:
    conexion = await asyncpg.connect(_postgres_servidor(postgres_url))
    try:
        await conexion.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            "WHERE datname = $1 AND pid <> pg_backend_pid()",
            base,
        )
        await conexion.execute(f'DROP DATABASE IF EXISTS "{base}"')
    finally:
        await conexion.close()
    cliente: AsyncMongoClient = AsyncMongoClient(mongo_uri)
    try:
        await cliente.drop_database(mongo_base)
    finally:
        await cliente.close()


async def main(conservar: bool) -> None:
    postgres_origen = os.getenv(
        "TEST_POSTGRES_URL",
        os.getenv(
            "POSTGRES_URL",
            "postgresql+asyncpg://nutrismart:nutrismart@localhost:5432/nutrismart",
        ),
    )
    mongo_origen = os.getenv(
        "TEST_MONGO_URL", os.getenv("MONGO_URL", "mongodb://localhost:27018")
    )
    sufijo = uuid.uuid4().hex[:10]
    base = f"nutrismart_bench_{sufijo}"
    mongo_base = base
    postgres_url = _url_con_base(postgres_origen, base)

    conexion = await asyncpg.connect(_postgres_servidor(postgres_origen))
    try:
        await conexion.execute(f'CREATE DATABASE "{base}"')
    finally:
        await conexion.close()

    proceso: subprocess.Popen | None = None
    cliente_mongo = None
    try:
        _alembic(postgres_url)
        nutri_usuario_id, _, analito_ids = await _sembrar_postgres(postgres_url)
        cliente_mongo, food_ids = await _sembrar_mongo(mongo_origen, mongo_base)
        conexion_pg = await asyncpg.connect(postgres_url.replace("+asyncpg", ""))
        try:
            paciente_id = uuid.UUID(
                str(await conexion_pg.fetchval(
                    "SELECT id FROM pacientes ORDER BY nombre LIMIT 1"
                ))
            )
        finally:
            await conexion_pg.close()

        planes_pg = await _explain_postgres(
            postgres_url,
            nutri_usuario_id=nutri_usuario_id,
            paciente_id=paciente_id,
            analito_clave="potasio_serico",
        )
        planes_mongo = await _explain_mongo(cliente_mongo[mongo_base], food_ids)

        puerto = _puerto_libre()
        base_url = f"http://127.0.0.1:{puerto}"
        # Secreto efímero para el proceso local de benchmark; no es de producción.
        secreto_benchmark = "benchmark-secret-at-least-32-bytes-long"
        entorno = {
            **os.environ,
            "APP_ENV": "test",
            "POSTGRES_URL": postgres_url,
            "MONGO_URL": mongo_origen,
            "MONGO_DB": mongo_base,
            "JWT_SECRET": secreto_benchmark,
            "AVISO_PRIVACIDAD_VERSION": "bench",
            "AVISO_PRIVACIDAD_TEXTO": "Texto de prueba, no legal",
            "EMAIL_SENDER": "consola",
            "FRONTEND_URL": "http://localhost:3000",
            "AUTH_LOGIN_IP_MAX_ATTEMPTS": "100000",
            "AUTH_LOGIN_FAILURE_MAX_ATTEMPTS": "100000",
        }
        proceso = subprocess.Popen(  # nosec B603
            [
                sys.executable,
                "-m",
                "uvicorn",
                "nutrismart_back.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(puerto),
                "--log-level",
                "warning",
            ],
            cwd=RAIZ,
            env=entorno,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        await _esperar_salud(base_url)
        latencias = await _cargar(
            base_url,
            {},
            food_ids=food_ids,
            solicitudes=100,
            concurrencia=10,
        )

        print("== Datos sembrados ==")
        print(f"pacientes={PACIENTES} alimentos={ALIMENTOS} resultados={RESULTADOS}")
        print("\n== EXPLAIN PostgreSQL ==")
        for nombre, datos in planes_pg.items():
            print(
                f"{nombre}: índices={datos['indices']} "
                f"execution_ms={datos['execution_ms']:.3f}"
            )
        print("\n== EXPLAIN MongoDB ==")
        print(
            f"{planes_mongo['consulta']}: índices={planes_mongo['indices']} "
            f"ids_muestra={planes_mongo['ids_muestra']}"
        )
        print("\n== Carga (100 solicitudes, concurrencia 10) ==")
        for nombre, datos in latencias.items():
            print(
                f"{nombre}: p50={datos['p50_ms']:.1f} ms "
                f"p95={datos['p95_ms']:.1f} ms max={datos['max_ms']:.1f} ms"
            )
        print(
            "\nUmbrales B8: p95 listados/búsqueda/login < 2000 ms; "
            "cálculo < 1000 ms"
        )
        print(json.dumps({"planes_pg": planes_pg, "planes_mongo": planes_mongo,
                          "latencias": latencias}, default=str, indent=2))
    finally:
        if proceso is not None:
            proceso.terminate()
            try:
                proceso.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proceso.kill()
        if cliente_mongo is not None:
            await cliente_mongo.close()
        if conservar:
            print(f"Bases conservadas: PostgreSQL={base} MongoDB={mongo_base}")
        else:
            await _limpiar(postgres_origen, mongo_origen, mongo_base, base)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--keep",
        action="store_true",
        help="No eliminar las bases efímeras al terminar",
    )
    argumentos = parser.parse_args()
    asyncio.run(main(argumentos.keep))
