"""Políticas de limitación de intentos para autenticación."""
import hashlib
import hmac
from datetime import datetime, timedelta, timezone

from fastapi import Depends

from nutrismart_back.core.config import settings
from nutrismart_back.core.deps import get_limite_autenticacion_repo
from nutrismart_back.core.exceptions import DemasiadosIntentos
from nutrismart_back.repositories.limites_autenticacion import (
    LimiteAutenticacionRepository,
)


class LimiteAutenticacionService:
    def __init__(
        self,
        repo: LimiteAutenticacionRepository = Depends(get_limite_autenticacion_repo),
    ) -> None:
        self.repo = repo

    @staticmethod
    def _hash_bucket(alcance: str, valor: str) -> str:
        mensaje = f"{alcance}:{valor}".encode("utf-8")
        secreto = settings.jwt_secret.encode("utf-8")
        return hmac.new(secreto, mensaje, hashlib.sha256).hexdigest()

    @staticmethod
    def _ahora() -> datetime:
        return datetime.now(timezone.utc)

    @staticmethod
    def _normalizar_ip(ip: str | None) -> str:
        return ip.strip() if ip and ip.strip() else "desconocida"

    async def verificar_ip_y_registrar(self, ip: str | None) -> None:
        ahora = self._ahora()
        bucket = self._hash_bucket("login_ip", self._normalizar_ip(ip))
        await self.repo.limpiar_viejos(
            antes_de=ahora
            - timedelta(
                seconds=max(
                    86400,
                    settings.auth_login_window_seconds
                    + settings.auth_login_lock_seconds,
                )
            )
        )
        _, bloqueado_hasta = await self.repo.registrar_intento(
            bucket_hash=bucket,
            alcance="login_ip",
            max_intentos=settings.auth_login_ip_max_attempts + 1,
            ventana=timedelta(seconds=settings.auth_login_window_seconds),
            bloqueo=timedelta(seconds=settings.auth_login_lock_seconds),
            ahora=ahora,
        )
        await self.repo.commit()
        self._rechazar_si_bloqueado(bloqueado_hasta, ahora)

    async def verificar_identidad(
        self, correo: str, ip: str | None
    ) -> str:
        bucket = self._hash_bucket(
            "login_identidad",
            f"{correo.strip().lower()}:{self._normalizar_ip(ip)}",
        )
        ahora = self._ahora()
        bloqueado_hasta = await self.repo.bloqueado_hasta(bucket, ahora=ahora)
        if bloqueado_hasta is not None:
            await self.repo.commit()
            self._rechazar_si_bloqueado(bloqueado_hasta, ahora)
        return bucket

    async def registrar_fallo(self, bucket: str) -> None:
        ahora = self._ahora()
        _, bloqueado_hasta = await self.repo.registrar_intento(
            bucket_hash=bucket,
            alcance="login_identidad",
            max_intentos=settings.auth_login_failure_max_attempts,
            ventana=timedelta(seconds=settings.auth_login_window_seconds),
            bloqueo=timedelta(seconds=settings.auth_login_lock_seconds),
            ahora=ahora,
        )
        await self.repo.commit()
        self._rechazar_si_bloqueado(bloqueado_hasta, ahora)

    async def limpiar_fallos(self, bucket: str) -> None:
        await self.repo.limpiar_bucket(bucket)
        await self.repo.commit()

    async def verificar_limite(
        self,
        *,
        alcance: str,
        valor: str,
        max_intentos: int,
        ventana_segundos: int,
    ) -> None:
        ahora = self._ahora()
        bucket = self._hash_bucket(alcance, valor)
        await self.repo.limpiar_viejos(
            antes_de=ahora - timedelta(seconds=max(86400, ventana_segundos))
        )
        _, bloqueado_hasta = await self.repo.registrar_intento(
            bucket_hash=bucket,
            alcance=alcance,
            max_intentos=max_intentos + 1,
            ventana=timedelta(seconds=ventana_segundos),
            bloqueo=timedelta(seconds=ventana_segundos),
            ahora=ahora,
        )
        await self.repo.commit()
        self._rechazar_si_bloqueado(bloqueado_hasta, ahora)

    @staticmethod
    def _rechazar_si_bloqueado(
        bloqueado_hasta: datetime | None, ahora: datetime
    ) -> None:
        if bloqueado_hasta is None:
            return
        if bloqueado_hasta.tzinfo is None:
            bloqueado_hasta = bloqueado_hasta.replace(tzinfo=timezone.utc)
        retry_after = max(1, int((bloqueado_hasta - ahora).total_seconds()))
        raise DemasiadosIntentos(
            "Demasiados intentos. Espera antes de volver a intentarlo",
            retry_after=retry_after,
        )
