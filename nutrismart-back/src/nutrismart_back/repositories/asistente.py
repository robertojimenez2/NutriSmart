"""Repositorio MongoDB del asistente. Todo acceso filtra por nutriólogo."""
from datetime import datetime, timedelta
from typing import Any

from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase


class AsistenteRepository:
    def __init__(self, database: AsyncDatabase) -> None:
        self.conversaciones = database["conversaciones_asistente"]
        self.propuestas = database["propuestas_asistente"]
        self.memoria = database["memoria_asistente"]

    async def crear_conversacion(self, documento: dict[str, Any]) -> dict[str, Any]:
        await self.conversaciones.insert_one(documento)
        return documento

    async def listar_conversaciones(
        self,
        nutriologo_id: str,
        *,
        page: int,
        size: int,
        paciente_ref: str | None,
    ) -> tuple[list[dict[str, Any]], int]:
        filtro: dict[str, Any] = {"nutriologo_id": nutriologo_id}
        if paciente_ref is not None:
            filtro["paciente_ref"] = paciente_ref
        total = await self.conversaciones.count_documents(filtro)
        documentos = await self.conversaciones.find(filtro).sort(
            [("actualizado_en", -1), ("_id", 1)]
        ).skip((page - 1) * size).limit(size).to_list(length=size)
        return documentos, total

    async def obtener_conversacion(
        self, conversacion_id: str, nutriologo_id: str
    ) -> dict[str, Any] | None:
        return await self.conversaciones.find_one(
            {"_id": conversacion_id, "nutriologo_id": nutriologo_id}
        )

    async def agregar_mensajes(
        self,
        conversacion_id: str,
        nutriologo_id: str,
        mensajes: list[dict[str, Any]],
        *,
        actualizado_en: datetime,
        expira_en: datetime,
        max_mensajes: int,
        nuevo_titulo: str | None,
    ) -> dict[str, Any] | None:
        cambios: dict[str, Any] = {
            "actualizado_en": actualizado_en,
            "expira_en": expira_en,
        }
        if nuevo_titulo is not None:
            cambios["titulo"] = nuevo_titulo
        return await self.conversaciones.find_one_and_update(
            {"_id": conversacion_id, "nutriologo_id": nutriologo_id},
            {
                "$push": {
                    "mensajes": {
                        "$each": mensajes,
                        "$slice": -max_mensajes,
                    }
                },
                "$set": cambios,
            },
            return_document=ReturnDocument.AFTER,
        )

    async def eliminar_conversacion(
        self, conversacion_id: str, nutriologo_id: str
    ) -> bool:
        resultado = await self.conversaciones.delete_one(
            {"_id": conversacion_id, "nutriologo_id": nutriologo_id}
        )
        return resultado.deleted_count == 1

    async def crear_propuesta(self, documento: dict[str, Any]) -> dict[str, Any]:
        await self.propuestas.insert_one(documento)
        return documento

    async def listar_propuestas(
        self,
        nutriologo_id: str,
        *,
        page: int,
        size: int,
        estado: str | None,
        paciente_ref: str | None,
    ) -> tuple[list[dict[str, Any]], int]:
        filtro: dict[str, Any] = {"nutriologo_id": nutriologo_id}
        if estado is not None:
            filtro["estado"] = estado
        if paciente_ref is not None:
            filtro["paciente_ref"] = paciente_ref
        total = await self.propuestas.count_documents(filtro)
        documentos = await self.propuestas.find(filtro).sort(
            [("creado_en", -1), ("_id", 1)]
        ).skip((page - 1) * size).limit(size).to_list(length=size)
        return documentos, total

    async def obtener_propuesta(
        self, propuesta_id: str, nutriologo_id: str
    ) -> dict[str, Any] | None:
        return await self.propuestas.find_one(
            {"_id": propuesta_id, "nutriologo_id": nutriologo_id}
        )

    async def reclamar_propuesta(
        self,
        propuesta_id: str,
        nutriologo_id: str,
        *,
        ahora: datetime,
        bloqueo_segundos: int = 300,
    ) -> dict[str, Any] | None:
        """Pasa una propuesta pendiente (o un bloqueo vencido) a `procesando`."""
        return await self.propuestas.find_one_and_update(
            {
                "_id": propuesta_id,
                "nutriologo_id": nutriologo_id,
                "$or": [
                    {"estado": "pendiente"},
                    {
                        "estado": "procesando",
                        "procesando_desde": {
                            "$lte": ahora - timedelta(seconds=bloqueo_segundos)
                        },
                    },
                ],
            },
            {
                "$set": {
                    "estado": "procesando",
                    "procesando_desde": ahora,
                    "actualizado_en": ahora,
                }
            },
            return_document=ReturnDocument.AFTER,
        )

    async def finalizar_propuesta(
        self,
        propuesta_id: str,
        nutriologo_id: str,
        *,
        estado: str,
        menu_id: str | None,
        motivo: str | None,
        ahora: datetime,
    ) -> dict[str, Any] | None:
        return await self.propuestas.find_one_and_update(
            {
                "_id": propuesta_id,
                "nutriologo_id": nutriologo_id,
                "estado": "procesando",
            },
            {
                "$set": {
                    "estado": estado,
                    "menu_id": menu_id,
                    "motivo_decision": motivo,
                    "decidido_en": ahora,
                    "actualizado_en": ahora,
                },
                "$unset": {"procesando_desde": ""},
            },
            return_document=ReturnDocument.AFTER,
        )

    async def revertir_propuesta(
        self, propuesta_id: str, nutriologo_id: str, *, ahora: datetime
    ) -> None:
        await self.propuestas.update_one(
            {
                "_id": propuesta_id,
                "nutriologo_id": nutriologo_id,
                "estado": "procesando",
            },
            {
                "$set": {"estado": "pendiente", "actualizado_en": ahora},
                "$unset": {"procesando_desde": ""},
            },
        )

    async def rechazar_propuesta(
        self,
        propuesta_id: str,
        nutriologo_id: str,
        *,
        motivo: str | None,
        ahora: datetime,
    ) -> dict[str, Any] | None:
        return await self.propuestas.find_one_and_update(
            {
                "_id": propuesta_id,
                "nutriologo_id": nutriologo_id,
                "estado": "pendiente",
            },
            {
                "$set": {
                    "estado": "rechazada",
                    "motivo_decision": motivo,
                    "decidido_en": ahora,
                    "actualizado_en": ahora,
                }
            },
            return_document=ReturnDocument.AFTER,
        )

    async def crear_memoria(self, documento: dict[str, Any]) -> dict[str, Any]:
        await self.memoria.insert_one(documento)
        return documento

    async def listar_memoria(
        self,
        nutriologo_id: str,
        *,
        page: int,
        size: int,
        paciente_ref: str | None,
    ) -> tuple[list[dict[str, Any]], int]:
        filtro: dict[str, Any] = {"nutriologo_id": nutriologo_id}
        if paciente_ref is not None:
            filtro["paciente_ref"] = paciente_ref
        total = await self.memoria.count_documents(filtro)
        documentos = await self.memoria.find(filtro).sort(
            [("actualizado_en", -1), ("_id", 1)]
        ).skip((page - 1) * size).limit(size).to_list(length=size)
        return documentos, total

    async def obtener_memoria(
        self, memoria_id: str, nutriologo_id: str
    ) -> dict[str, Any] | None:
        return await self.memoria.find_one(
            {"_id": memoria_id, "nutriologo_id": nutriologo_id}
        )

    async def actualizar_memoria(
        self,
        memoria_id: str,
        nutriologo_id: str,
        *,
        contenido: str,
        actualizado_en: datetime,
    ) -> dict[str, Any] | None:
        return await self.memoria.find_one_and_update(
            {"_id": memoria_id, "nutriologo_id": nutriologo_id},
            {"$set": {"contenido": contenido, "actualizado_en": actualizado_en}},
            return_document=ReturnDocument.AFTER,
        )

    async def eliminar_memoria(self, memoria_id: str, nutriologo_id: str) -> bool:
        resultado = await self.memoria.delete_one(
            {"_id": memoria_id, "nutriologo_id": nutriologo_id}
        )
        return resultado.deleted_count == 1

    async def memoria_para_contexto(
        self, nutriologo_id: str, *, paciente_ref: str | None, limite: int
    ) -> list[dict[str, Any]]:
        filtro: dict[str, Any] = {"nutriologo_id": nutriologo_id}
        if paciente_ref is None:
            filtro["paciente_ref"] = None
        else:
            filtro["paciente_ref"] = {"$in": [None, paciente_ref]}
        return await self.memoria.find(filtro).sort(
            [("actualizado_en", -1), ("_id", 1)]
        ).limit(limite).to_list(length=limite)
