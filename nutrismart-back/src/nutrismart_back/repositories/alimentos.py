"""Repositorio MongoDB del catálogo. Todos los accesos aplican propiedad y estado."""
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import ReturnDocument
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import DuplicateKeyError

from nutrismart_back.core.exceptions import NoEncontrado, Validacion
from nutrismart_back.schemas.alimentos import AlimentoDocumento


class AlimentoRepository:
    def __init__(self, collection: AsyncCollection[dict[str, Any]]) -> None:
        self.collection = collection

    @staticmethod
    def _filtro_acceso(usuario_id: str, rol: str) -> dict[str, Any]:
        if rol == "admin":
            return {"propietario_id": None}
        return {
            "$or": [{"propietario_id": None}, {"propietario_id": usuario_id}]
        }

    @staticmethod
    def _filtro_propietario_edicion(usuario_id: str, rol: str) -> dict[str, Any]:
        return {"propietario_id": None} if rol == "admin" else {"propietario_id": usuario_id}

    @staticmethod
    def _object_id(alimento_id: str) -> ObjectId:
        try:
            return ObjectId(alimento_id)
        except (InvalidId, TypeError) as exc:
            raise NoEncontrado("Alimento no encontrado") from exc

    async def listar(
        self,
        usuario_id: str,
        rol: str,
        *,
        q: str | None,
        grupo: str | None,
        fuente: str | None,
        alcance: str | None,
        page: int,
        size: int,
    ) -> tuple[list[dict[str, Any]], int]:
        filtro: dict[str, Any] = {
            "estado": "activo",
            **self._filtro_acceso(usuario_id, rol),
        }
        if alcance == "global" or rol == "admin":
            filtro["propietario_id"] = None
        elif alcance == "propios":
            filtro["propietario_id"] = usuario_id
        if grupo:
            filtro["grupo_smae"] = grupo
        if fuente:
            filtro["fuente.tipo"] = (
                {"$in": ["usda", "usda_fndds"]} if fuente == "usda" else fuente
            )
        if q:
            filtro["$text"] = {"$search": q}

        total = await self.collection.count_documents(filtro)
        cursor = self.collection.find(filtro)
        if q:
            cursor = cursor.sort(
                [("score", {"$meta": "textScore"}), ("nombre", 1)]
            )
        else:
            cursor = cursor.sort("nombre", 1)
        documentos = await cursor.skip((page - 1) * size).limit(size).to_list(length=size)
        return documentos, total

    async def grupos(self, usuario_id: str, rol: str) -> list[str]:
        filtro = {
            "estado": "activo",
            **self._filtro_acceso(usuario_id, rol),
            "grupo_smae": {"$type": "string"},
        }
        return sorted(await self.collection.distinct("grupo_smae", filtro))

    async def obtener(
        self, alimento_id: str, usuario_id: str, rol: str
    ) -> dict[str, Any]:
        documento = await self.collection.find_one(
            {
                "_id": self._object_id(alimento_id),
                "estado": "activo",
                **self._filtro_acceso(usuario_id, rol),
            }
        )
        if documento is None:
            raise NoEncontrado("Alimento no encontrado")
        return documento

    async def crear(self, documento: AlimentoDocumento) -> dict[str, Any]:
        datos = documento.model_dump(mode="python")
        resultado = await self.collection.insert_one(datos)
        datos["_id"] = resultado.inserted_id
        return datos

    async def insertar_si_nuevo(
        self, documento: AlimentoDocumento
    ) -> bool:
        datos = documento.model_dump(mode="python")
        resultado = await self.collection.update_one(
            {
                "fuente.tipo": documento.fuente.tipo,
                "fuente.id_externo": documento.fuente.id_externo,
            },
            {"$setOnInsert": datos},
            upsert=True,
        )
        return resultado.upserted_id is not None

    async def actualizar(
        self,
        alimento_id: str,
        usuario_id: str,
        rol: str,
        cambios: Mapping[str, Any],
        *,
        actualizado_en: datetime,
    ) -> dict[str, Any]:
        filtro = {
            "_id": self._object_id(alimento_id),
            "estado": "activo",
            **self._filtro_propietario_edicion(usuario_id, rol),
        }
        actualizacion = {
            "$set": {
                **dict(cambios),
                "auditoria.actualizado_en": actualizado_en,
            },
            "$inc": {"auditoria.version": 1},
        }
        try:
            documento = await self.collection.find_one_and_update(
                filtro, actualizacion, return_document=ReturnDocument.AFTER
            )
        except DuplicateKeyError as exc:
            raise Validacion("La fuente y el identificador externo ya existen") from exc
        if documento is None:
            raise NoEncontrado("Alimento no encontrado")
        return documento

    async def desactivar(
        self,
        alimento_id: str,
        usuario_id: str,
        rol: str,
        *,
        actualizado_en: datetime,
    ) -> None:
        resultado = await self.collection.update_one(
            {
                "_id": self._object_id(alimento_id),
                "estado": "activo",
                **self._filtro_propietario_edicion(usuario_id, rol),
            },
            {
                "$set": {
                    "estado": "inactivo",
                    "auditoria.actualizado_en": actualizado_en,
                },
                "$inc": {"auditoria.version": 1},
            },
        )
        if resultado.matched_count == 0:
            raise NoEncontrado("Alimento no encontrado")

    async def obtener_por_nombres(
        self, nombres: list[str], usuario_id: str, rol: str
    ) -> list[dict[str, Any]]:
        if not nombres:
            return []
        filtro = {
            "nombre": {"$in": list(dict.fromkeys(nombres))},
            "estado": "activo",
            **self._filtro_acceso(usuario_id, rol),
        }
        return await (
            self.collection.find(filtro)
            .collation({"locale": "es", "strength": 2})
            .to_list(length=len(nombres) * 10)
        )

    async def obtener_por_ids(
        self, alimento_ids: list[str], usuario_id: str, rol: str
    ) -> dict[str, dict[str, Any]]:
        ids = {self._object_id(alimento_id) for alimento_id in alimento_ids}
        if not ids:
            return {}
        filtro = {
            "_id": {"$in": list(ids)},
            "estado": "activo",
            **self._filtro_acceso(usuario_id, rol),
        }
        documentos = await self.collection.find(filtro).to_list(length=len(ids))
        return {str(documento["_id"]): documento for documento in documentos}
