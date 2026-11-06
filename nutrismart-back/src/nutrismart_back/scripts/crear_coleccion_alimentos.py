"""Crea o actualiza la validación e índices de la colección de alimentos."""
import asyncio
from typing import Any

from pymongo.asynchronous.database import AsyncDatabase

from nutrismart_back.db.mongo import db
from nutrismart_back.schemas.alimentos import (
    Indices,
    Lipidos,
    Macronutrientes,
    Minerales,
    Otros,
    Vitaminas,
)


def _objeto_numerico(campos: list[str], obligatorios: list[str] | None = None) -> dict[str, Any]:
    return {
        "bsonType": "object",
        "required": obligatorios if obligatorios is not None else campos,
        "properties": {
            campo: {
                "bsonType": ["double", "int", "long", "decimal", "null"],
                "minimum": 0,
            }
            for campo in campos
        },
        "additionalProperties": False,
    }


def esquema_mongo() -> dict[str, Any]:
    nutrientes = {
        "macronutrientes": list(Macronutrientes.model_fields),
        "lipidos": list(Lipidos.model_fields),
        "vitaminas": list(Vitaminas.model_fields),
        "minerales": list(Minerales.model_fields),
        "otros": list(Otros.model_fields),
        "indices": list(Indices.model_fields),
    }
    return {
        "$jsonSchema": {
            "bsonType": "object",
            "required": [
                "nombre", "nombre_en", "grupo_smae", "categoria_usda", "fuente",
                "propietario_id", "estado", "porcion", "base_nutrimental",
                *nutrientes.keys(), "extra", "auditoria",
            ],
            "properties": {
                "_id": {"bsonType": "objectId"},
                "nombre": {"bsonType": "string", "minLength": 1, "maxLength": 200},
                "nombre_en": {"bsonType": "string", "minLength": 1, "maxLength": 200},
                "grupo_smae": {"bsonType": ["string", "null"], "maxLength": 80},
                "categoria_usda": {"bsonType": ["string", "null"], "maxLength": 120},
                "fuente": {
                    "bsonType": "object",
                    "required": ["tipo", "id_externo", "dataset", "version"],
                    "properties": {
                        "tipo": {"bsonType": "string", "minLength": 1, "maxLength": 40},
                        "id_externo": {"bsonType": ["string", "null"], "maxLength": 120},
                        "dataset": {"bsonType": ["string", "null"], "maxLength": 120},
                        "version": {"bsonType": ["string", "null"], "maxLength": 80},
                    },
                    "additionalProperties": False,
                },
                "propietario_id": {"bsonType": ["string", "null"]},
                "estado": {"enum": ["activo", "inactivo"]},
                "porcion": {
                    "bsonType": "object",
                    "required": [
                        "cantidad_sugerida", "unidad", "peso_bruto_g", "peso_neto_g"
                    ],
                    "properties": {
                        "cantidad_sugerida": {
                            "bsonType": ["double", "int", "long", "decimal", "null"],
                            "minimum": 0,
                        },
                        "unidad": {"bsonType": "string", "minLength": 1, "maxLength": 30},
                        "peso_bruto_g": {
                            "bsonType": ["double", "int", "long", "decimal", "null"],
                            "minimum": 0,
                        },
                        "peso_neto_g": {
                            "bsonType": ["double", "int", "long", "decimal", "null"],
                            "minimum": 0,
                        },
                    },
                    "additionalProperties": False,
                },
                "base_nutrimental": {
                    "bsonType": "object",
                    "required": ["cantidad", "unidad"],
                    "properties": {
                        "cantidad": {"enum": [100]},
                        "unidad": {"enum": ["g"]},
                    },
                    "additionalProperties": False,
                },
                **{
                    clave: _objeto_numerico(
                        campos,
                        obligatorios=(
                            ["potasio_mg", "sodio_mg", "fosforo_mg"]
                            if clave == "minerales"
                            else campos
                        ),
                    )
                    for clave, campos in nutrientes.items()
                },
                "extra": {"bsonType": "object"},
                "auditoria": {
                    "bsonType": "object",
                    "required": [
                        "creado_en", "creado_por", "actualizado_en", "version"
                    ],
                    "properties": {
                        "creado_en": {"bsonType": "date"},
                        "creado_por": {"bsonType": ["string", "null"]},
                        "actualizado_en": {"bsonType": "date"},
                        "version": {"bsonType": ["int", "long"], "minimum": 1},
                    },
                    "additionalProperties": False,
                },
            },
            "additionalProperties": False,
        }
    }


async def configurar_coleccion(database: AsyncDatabase) -> None:
    if "alimentos" not in await database.list_collection_names():
        await database.create_collection(
            "alimentos",
            validator=esquema_mongo(),
            validationLevel="strict",
            validationAction="error",
        )
    else:
        await database.command(
            "collMod",
            "alimentos",
            validator=esquema_mongo(),
            validationLevel="strict",
            validationAction="error",
        )

    alimentos = database["alimentos"]
    await alimentos.create_index([("nombre", "text"), ("nombre_en", "text")], name="ix_alimentos_texto")
    await alimentos.create_index(
        [("propietario_id", 1), ("estado", 1), ("grupo_smae", 1)],
        name="ix_alimentos_propietario_estado_grupo",
    )
    await alimentos.create_index(
        [("fuente.tipo", 1), ("fuente.id_externo", 1)],
        unique=True,
        partialFilterExpression={"fuente.id_externo": {"$type": "string"}},
        name="uq_alimentos_fuente_externa",
    )


async def main_async() -> None:
    await configurar_coleccion(db)
    print("Colección alimentos e índices listos.")


def main() -> None:
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
