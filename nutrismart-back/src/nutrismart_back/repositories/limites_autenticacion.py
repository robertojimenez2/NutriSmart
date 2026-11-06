"""Persistencia atómica de límites compartidos entre instancias."""
from datetime import datetime, timedelta

from sqlalchemy import case, delete, select
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from nutrismart_back.models.limites_autenticacion import LimiteAutenticacion
from nutrismart_back.repositories.base import RepositoryBase


class LimiteAutenticacionRepository(RepositoryBase):
    async def bloqueado_hasta(
        self, bucket_hash: str, *, ahora: datetime
    ) -> datetime | None:
        resultado = await self.session.execute(
            select(LimiteAutenticacion.bloqueado_hasta).where(
                LimiteAutenticacion.bucket_hash == bucket_hash,
                LimiteAutenticacion.bloqueado_hasta > ahora,
            )
        )
        return resultado.scalar_one_or_none()

    async def registrar_intento(
        self,
        *,
        bucket_hash: str,
        alcance: str,
        max_intentos: int,
        ventana: timedelta,
        bloqueo: timedelta,
        ahora: datetime,
    ) -> tuple[int, datetime | None]:
        tabla = LimiteAutenticacion.__table__
        dentro_ventana = tabla.c.ventana_iniciada_en > ahora - ventana
        bloqueo_activo = tabla.c.bloqueado_hasta.is_not(None) & (
            tabla.c.bloqueado_hasta > ahora
        )
        intentos_actualizados = case(
            (bloqueo_activo, tabla.c.intentos),
            (dentro_ventana, tabla.c.intentos + 1),
            else_=1,
        )
        ventana_actualizada = case(
            (bloqueo_activo, tabla.c.ventana_iniciada_en),
            (dentro_ventana, tabla.c.ventana_iniciada_en),
            else_=ahora,
        )
        bloqueo_actualizado = case(
            (bloqueo_activo, tabla.c.bloqueado_hasta),
            (~dentro_ventana, None),
            (intentos_actualizados >= max_intentos, ahora + bloqueo),
            else_=tabla.c.bloqueado_hasta,
        )
        insertar = (
            sqlite_insert
            if self.session.get_bind().dialect.name == "sqlite"
            else postgresql_insert
        )
        insercion = insertar(LimiteAutenticacion).values(
            bucket_hash=bucket_hash,
            alcance=alcance,
            intentos=1,
            ventana_iniciada_en=ahora,
            bloqueado_hasta=ahora + bloqueo if max_intentos <= 1 else None,
            actualizado_en=ahora,
        )
        upsert = insercion.on_conflict_do_update(
            index_elements=[LimiteAutenticacion.bucket_hash],
            set_={
                "intentos": intentos_actualizados,
                "ventana_iniciada_en": ventana_actualizada,
                "bloqueado_hasta": bloqueo_actualizado,
                "actualizado_en": ahora,
            },
        ).returning(
            LimiteAutenticacion.intentos,
            LimiteAutenticacion.bloqueado_hasta,
        )
        resultado = await self.session.execute(upsert)
        intentos, bloqueado_hasta = resultado.one()
        return intentos, bloqueado_hasta

    async def limpiar_viejos(self, *, antes_de: datetime) -> None:
        await self.session.execute(
            delete(LimiteAutenticacion).where(
                LimiteAutenticacion.actualizado_en < antes_de
            )
        )

    async def limpiar_bucket(self, bucket_hash: str) -> None:
        await self.session.execute(
            delete(LimiteAutenticacion).where(
                LimiteAutenticacion.bucket_hash == bucket_hash
            )
        )
