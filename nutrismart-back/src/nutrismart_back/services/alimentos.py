"""Servicio de catálogo de alimentos. No accede directamente a MongoDB."""
from datetime import datetime, timezone
from typing import Any

from fastapi import Depends
from pymongo.errors import DuplicateKeyError

from nutrismart_back.core.deps import get_alimento_repo
from nutrismart_back.core.exceptions import Validacion
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.repositories.alimentos import AlimentoRepository
from nutrismart_back.schemas.alimentos import (
    AlimentoActualizar,
    AlimentoCrear,
    AlimentoDocumento,
    AlimentoRespuesta,
    Auditoria,
)
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.services.bitacora import BitacoraService


class AlimentoService:
    def __init__(
        self,
        repo: AlimentoRepository = Depends(get_alimento_repo),
        bitacora: BitacoraService = Depends(),
    ) -> None:
        self.repo = repo
        self.bitacora = bitacora

    async def listar(
        self,
        usuario: Usuario,
        *,
        q: str | None,
        grupo: str | None,
        fuente: str | None,
        alcance: str | None,
        page: int,
        size: int,
    ) -> Page[AlimentoRespuesta]:
        documentos, total = await self.repo.listar(
            str(usuario.id),
            usuario.rol.value,
            q=q,
            grupo=grupo,
            fuente=fuente,
            alcance=alcance,
            page=page,
            size=size,
        )
        return Page(
            items=[_respuesta(documento) for documento in documentos],
            total=total,
            page=page,
            size=size,
        )

    async def grupos(self, usuario: Usuario) -> list[str]:
        return await self.repo.grupos(str(usuario.id), usuario.rol.value)

    async def obtener(self, usuario: Usuario, alimento_id: str) -> AlimentoRespuesta:
        documento = await self.repo.obtener(
            alimento_id, str(usuario.id), usuario.rol.value
        )
        return _respuesta(documento)

    async def crear(
        self, usuario: Usuario, data: AlimentoCrear, *, ip: str | None
    ) -> AlimentoRespuesta:
        ahora = datetime.now(timezone.utc)
        documento = AlimentoDocumento(
            **data.model_dump(),
            propietario_id=None if usuario.rol.value == "admin" else str(usuario.id),
            estado="activo",
            auditoria=Auditoria(
                creado_en=ahora,
                creado_por=str(usuario.id),
                actualizado_en=ahora,
                version=1,
            ),
        )
        try:
            creado = await self.repo.crear(documento)
        except DuplicateKeyError as exc:
            raise Validacion("La fuente y el identificador externo ya existen") from exc
        alimento_id = str(creado["_id"])
        await self._auditar_global(usuario, "crear", alimento_id, documento.propietario_id, ip)
        return _respuesta(creado)

    async def actualizar(
        self,
        usuario: Usuario,
        alimento_id: str,
        data: AlimentoActualizar,
        *,
        ip: str | None,
    ) -> AlimentoRespuesta:
        cambios = data.model_dump(mode="python", exclude_unset=True)
        actualizado = await self.repo.actualizar(
            alimento_id,
            str(usuario.id),
            usuario.rol.value,
            cambios,
            actualizado_en=datetime.now(timezone.utc),
        )
        await self._auditar_global(
            usuario,
            "actualizar",
            str(actualizado["_id"]),
            actualizado.get("propietario_id"),
            ip,
        )
        return _respuesta(actualizado)

    async def eliminar(
        self, usuario: Usuario, alimento_id: str, *, ip: str | None
    ) -> None:
        documento = await self.repo.obtener(
            alimento_id, str(usuario.id), usuario.rol.value
        )
        await self.repo.desactivar(
            alimento_id,
            str(usuario.id),
            usuario.rol.value,
            actualizado_en=datetime.now(timezone.utc),
        )
        await self._auditar_global(
            usuario,
            "eliminar",
            str(documento["_id"]),
            documento.get("propietario_id"),
            ip,
        )

    async def obtener_por_ids(
        self, alimento_ids: list[str], usuario: Usuario
    ) -> dict[str, dict[str, Any]]:
        return await self.repo.obtener_por_ids(
            alimento_ids, str(usuario.id), usuario.rol.value
        )

    async def obtener_por_nombres(
        self, nombres: list[str], usuario: Usuario
    ) -> list[dict[str, Any]]:
        return await self.repo.obtener_por_nombres(
            nombres, str(usuario.id), usuario.rol.value
        )

    async def _auditar_global(
        self,
        usuario: Usuario,
        accion: str,
        alimento_id: str,
        propietario_id: str | None,
        ip: str | None,
    ) -> None:
        if propietario_id is not None:
            return
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion=accion,
            recurso="alimentos",
            recurso_id=alimento_id,
            ip=ip,
        )
        await self.bitacora.repo.commit()


def _respuesta(documento: dict[str, Any]) -> AlimentoRespuesta:
    datos = {clave: valor for clave, valor in documento.items() if clave != "_id"}
    datos["id"] = str(documento["_id"])
    return AlimentoRespuesta.model_validate(datos)
