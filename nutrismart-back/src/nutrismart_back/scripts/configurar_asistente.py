"""Crea las colecciones e índices del asistente en MongoDB (RF28)."""
import asyncio

from pymongo.asynchronous.database import AsyncDatabase

from nutrismart_back.db.mongo import db

CONVERSACIONES = "conversaciones_asistente"
PROPUESTAS = "propuestas_asistente"
MEMORIA = "memoria_asistente"


async def configurar_colecciones_asistente(database: AsyncDatabase) -> None:
    existentes = set(await database.list_collection_names())
    for nombre in (CONVERSACIONES, PROPUESTAS, MEMORIA):
        if nombre not in existentes:
            await database.create_collection(nombre)

    await database[CONVERSACIONES].create_index(
        [("nutriologo_id", 1), ("actualizado_en", -1)],
        name="ix_conversaciones_nutriologo_actualizado",
    )
    await database[CONVERSACIONES].create_index(
        [("nutriologo_id", 1), ("paciente_ref", 1)],
        name="ix_conversaciones_nutriologo_paciente",
    )
    await database[CONVERSACIONES].create_index(
        "expira_en",
        expireAfterSeconds=0,
        name="ttl_conversaciones",
    )

    await database[PROPUESTAS].create_index(
        [("nutriologo_id", 1), ("estado", 1), ("creado_en", -1)],
        name="ix_propuestas_nutriologo_estado",
    )
    await database[PROPUESTAS].create_index(
        [("nutriologo_id", 1), ("paciente_ref", 1), ("creado_en", -1)],
        name="ix_propuestas_nutriologo_paciente",
    )
    await database[PROPUESTAS].create_index(
        "conversacion_id",
        name="ix_propuestas_conversacion",
    )

    await database[MEMORIA].create_index(
        [("nutriologo_id", 1), ("paciente_ref", 1), ("actualizado_en", -1)],
        name="ix_memoria_nutriologo_paciente",
    )


async def main_async() -> None:
    await configurar_colecciones_asistente(db)
    print("Colecciones e índices del asistente listos.")


def main() -> None:
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
