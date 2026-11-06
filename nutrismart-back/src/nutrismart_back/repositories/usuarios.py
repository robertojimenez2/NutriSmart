"""Repositorio de usuarios y refresh tokens."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import delete, func, select, update

from nutrismart_back.models.usuarios import RefreshToken, TokenRecuperacion, Usuario
from nutrismart_back.repositories.base import RepositoryBase


class UsuarioRepository(RepositoryBase):
    async def get_by_id(self, usuario_id: uuid.UUID) -> Usuario | None:
        return await self.session.get(Usuario, usuario_id)

    async def get_by_correo(self, correo: str) -> Usuario | None:
        resultado = await self.session.execute(
            select(Usuario).where(func.lower(Usuario.correo) == correo.lower())
        )
        return resultado.scalar_one_or_none()

    async def crear(self, usuario: Usuario) -> Usuario:
        self.session.add(usuario)
        await self.session.flush()
        return usuario

    async def eliminar(self, usuario: Usuario) -> None:
        await self.session.delete(usuario)
        await self.session.flush()


class RefreshTokenRepository(RepositoryBase):
    async def crear(self, token: RefreshToken) -> RefreshToken:
        self.session.add(token)
        await self.session.flush()
        return token

    async def get_por_hash(self, token_hash: str) -> RefreshToken | None:
        resultado = await self.session.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
        return resultado.scalar_one_or_none()

    async def revocar(self, token: RefreshToken) -> None:
        token.revocado = True
        await self.session.flush()

    async def revocar_todos_de_usuario(self, usuario_id: uuid.UUID) -> None:
        await self.session.execute(
            update(RefreshToken)
            .where(RefreshToken.usuario_id == usuario_id, RefreshToken.revocado.is_(False))
            .values(revocado=True)
        )

    async def eliminar_expirados_o_revocados(
        self, ahora: datetime, lote: int = 1000
    ) -> int:
        """Borra tokens expirados o revocados en un lote acotado."""
        ids = (
            select(RefreshToken.id)
            .where(
                (RefreshToken.expira_en <= ahora) | RefreshToken.revocado.is_(True)
            )
            .order_by(RefreshToken.expira_en)
            .limit(lote)
            .with_for_update(skip_locked=True)
        )
        resultado = await self.session.execute(
            delete(RefreshToken)
            .where(RefreshToken.id.in_(ids))
            .returning(RefreshToken.id)
        )
        return len(resultado.scalars().all())


class TokenRecuperacionRepository(RepositoryBase):
    async def invalidar_pendientes(self, usuario_id: uuid.UUID, ahora: datetime) -> None:
        await self.session.execute(
            update(TokenRecuperacion)
            .where(
                TokenRecuperacion.usuario_id == usuario_id,
                TokenRecuperacion.usado_en.is_(None),
                TokenRecuperacion.invalidado_en.is_(None),
            )
            .values(invalidado_en=ahora)
        )

    async def crear(self, token: TokenRecuperacion) -> None:
        self.session.add(token)
        await self.session.flush()

    async def get_vigente_por_hash(
        self, token_hash: str, *, bloquear: bool = False
    ) -> TokenRecuperacion | None:
        consulta = select(TokenRecuperacion).where(
            TokenRecuperacion.token_hash == token_hash
        )
        if bloquear:
            consulta = consulta.with_for_update()
        resultado = await self.session.execute(consulta)
        return resultado.scalar_one_or_none()
