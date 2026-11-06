"""Pruebas PostgreSQL reales de la bitácora inmutable y limpieza de tokens."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import delete, select, text, update
from sqlalchemy.exc import DBAPIError

from nutrismart_back.core.config import settings
from nutrismart_back.models.bitacora import Bitacora
from nutrismart_back.models.nutriologos import Nutriologo
from nutrismart_back.models.pacientes import EstadoVinculo, Paciente
from nutrismart_back.models.usuarios import (
    EstadoUsuario,
    RefreshToken,
    RolUsuario,
    Usuario,
)
from nutrismart_back.scripts.limpiar_refresh_tokens import limpiar_tokens


async def test_bitacora_rechaza_update_delete_y_truncate(pg_dbs):
    async with pg_dbs["sesion"]() as session:
        fila = Bitacora(
            accion="lectura",
            recurso="pacientes",
            recurso_id="recurso-de-prueba",
        )
        session.add(fila)
        await session.commit()
        fila_id = fila.id

        with pytest.raises(DBAPIError, match="bitácora es inalterable"):
            await session.execute(
                update(Bitacora)
                .where(Bitacora.id == fila_id)
                .values(accion="alterada")
            )
        await session.rollback()

        with pytest.raises(DBAPIError, match="bitácora es inalterable"):
            await session.execute(delete(Bitacora).where(Bitacora.id == fila_id))
        await session.rollback()

        with pytest.raises(DBAPIError, match="bitácora es inalterable"):
            await session.execute(text("TRUNCATE TABLE bitacora"))
        await session.rollback()

        existente = await session.get(Bitacora, fila_id)
        assert existente is not None
        assert existente.accion == "lectura"


async def test_limpieza_elimina_solo_tokens_expirados_o_revocados(
    pg_dbs, monkeypatch
):
    ahora = datetime.now(timezone.utc)
    async with pg_dbs["sesion"]() as session:
        usuario_id = await session.scalar(select(Usuario.id).limit(1))
        assert usuario_id is not None
        session.add_all(
            [
                RefreshToken(
                    usuario_id=usuario_id,
                    token_hash=("a" * 63) + "1",
                    expira_en=ahora - timedelta(seconds=1),
                    revocado=False,
                ),
                RefreshToken(
                    usuario_id=usuario_id,
                    token_hash=("b" * 63) + "2",
                    expira_en=ahora + timedelta(days=1),
                    revocado=True,
                ),
                RefreshToken(
                    usuario_id=usuario_id,
                    token_hash=("c" * 63) + "3",
                    expira_en=ahora + timedelta(days=1),
                    revocado=False,
                ),
            ]
        )
        await session.commit()

    monkeypatch.setattr(settings, "postgres_url", pg_dbs["url"])
    eliminados = await limpiar_tokens(batch_size=1)
    assert eliminados == 2
    assert await limpiar_tokens(batch_size=1) == 0

    async with pg_dbs["sesion"]() as session:
        vigentes = (
            await session.scalars(
                select(RefreshToken).where(
                    RefreshToken.token_hash == ("c" * 63) + "3"
                )
            )
        ).all()
        assert len(vigentes) == 1
        assert vigentes[0].revocado is False


async def test_entidades_identidad_actualizan_timestamps_sin_lectura_lazy(pg_dbs):
    async with pg_dbs["sesion"]() as session:
        usuario_nutri = Usuario(
            correo="eager.nutri@test.mx",
            hash_password="hash-no-usado",
            rol=RolUsuario.nutriologo,
            estado=EstadoUsuario.activo,
        )
        usuario_paciente = Usuario(
            correo="eager.paciente@test.mx",
            hash_password="hash-no-usado",
            rol=RolUsuario.paciente,
            estado=EstadoUsuario.activo,
        )
        nutriologo = Nutriologo(
            usuario=usuario_nutri,
            nombre="Eager",
            apellidos="Nutri",
        )
        paciente = Paciente(
            usuario=usuario_paciente,
            nombre="Eager",
            apellidos="Paciente",
            estado_vinculo=EstadoVinculo.sin_vincular,
        )
        session.add_all([usuario_nutri, nutriologo, paciente])
        await session.commit()

        usuario_nutri.estado = EstadoUsuario.suspendido
        nutriologo.telefono = "5550000001"
        paciente.telefono = "5550000002"
        await session.commit()

        for entidad, id_, campo, esperado in (
            (Usuario, usuario_nutri.id, "estado", EstadoUsuario.suspendido),
            (Nutriologo, nutriologo.id, "telefono", "5550000001"),
            (Paciente, paciente.id, "telefono", "5550000002"),
        ):
            actualizada = await session.get(entidad, id_)
            assert actualizada is not None
            assert getattr(actualizada, campo) == esperado
            assert actualizada.actualizado_en is not None
