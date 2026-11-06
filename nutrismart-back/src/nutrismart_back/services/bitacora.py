"""Bitácora de auditoría (RF25). No confirma la transacción; lo hace el servicio llamador."""
from uuid import UUID

from fastapi import Depends

from nutrismart_back.core.deps import get_bitacora_repo
from nutrismart_back.models.bitacora import Bitacora
from nutrismart_back.repositories.bitacora import BitacoraRepository


class BitacoraService:
    def __init__(self, repo: BitacoraRepository = Depends(get_bitacora_repo)) -> None:
        self.repo = repo

    async def registrar(
        self,
        *,
        usuario_id: UUID | None,
        accion: str,
        recurso: str,
        recurso_id: str | None = None,
        paciente_id: UUID | None = None,
        ip: str | None = None,
    ) -> None:
        await self.repo.crear(
            Bitacora(
                usuario_id=usuario_id,
                accion=accion,
                recurso=recurso,
                recurso_id=recurso_id,
                paciente_id=paciente_id,
                ip=ip,
            )
        )
