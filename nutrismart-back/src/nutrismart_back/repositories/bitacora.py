"""Repositorio de bitácora (solo inserción y consulta)."""
from nutrismart_back.models.bitacora import Bitacora
from nutrismart_back.repositories.base import RepositoryBase


class BitacoraRepository(RepositoryBase):
    async def crear(self, registro: Bitacora) -> Bitacora:
        self.session.add(registro)
        await self.session.flush()
        return registro
