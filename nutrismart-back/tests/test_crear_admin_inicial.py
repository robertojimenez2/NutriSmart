"""Pruebas de bootstrap de la primera cuenta administradora."""
import asyncio

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select

from nutrismart_back.core.config import settings
from nutrismart_back.models.usuarios import EstadoUsuario, RolUsuario, Usuario
from nutrismart_back.scripts.crear_admin_inicial import (
    crear_administrador_inicial,
    main,
)


async def test_bootstrap_crea_solo_el_primer_admin(
    pg_client: AsyncClient, pg_dbs
):
    async with pg_dbs["sesion"]() as session:
        existente = await session.scalar(
            select(Usuario).where(Usuario.correo == "admin@test.mx")
        )
        await session.delete(existente)
        await session.commit()

        admin_id = await crear_administrador_inicial(
            session, "Primera.Admin@test.mx", "Primera1234"
        )
        administrador = await session.get(Usuario, admin_id)
        assert administrador is not None
        assert administrador.correo == "primera.admin@test.mx"
        assert administrador.rol == RolUsuario.admin
        assert administrador.estado == EstadoUsuario.activo
        assert administrador.hash_password != "Primera1234"
        await session.commit()

        with pytest.raises(RuntimeError, match="Ya existe un administrador"):
            await crear_administrador_inicial(
                session, "otra.admin@test.mx", "Otra123456"
            )

    login = await pg_client.post(
        "/api/v1/auth/login",
        json={
            "correo": "primera.admin@test.mx",
            "contrasena": "Primera1234",
        },
    )
    assert login.status_code == 200, login.text


async def test_bootstrap_rechaza_contrasena_debil(pg_dbs):
    async with pg_dbs["sesion"]() as session:
        existente = await session.scalar(
            select(Usuario).where(Usuario.correo == "admin@test.mx")
        )
        await session.delete(existente)
        await session.commit()

        with pytest.raises(ValueError, match="al menos 8 caracteres"):
            await crear_administrador_inicial(
                session, "admin.invalido@test.mx", "debil"
            )


async def test_bootstraps_concurrentes_crean_un_solo_administrador(pg_dbs):
    async with pg_dbs["sesion"]() as session:
        existente = await session.scalar(
            select(Usuario).where(Usuario.correo == "admin@test.mx")
        )
        await session.delete(existente)
        await session.commit()

    async def inicializar():
        async with pg_dbs["sesion"]() as session:
            try:
                return await crear_administrador_inicial(
                    session, "unico.admin@test.mx", "Bootstrap1234"
                )
            except RuntimeError as error:
                return error

    resultados = await asyncio.gather(inicializar(), inicializar())
    assert sum(not isinstance(resultado, RuntimeError) for resultado in resultados) == 1
    async with pg_dbs["sesion"]() as session:
        cantidad = await session.scalar(
            select(func.count()).select_from(Usuario).where(
                Usuario.rol == RolUsuario.admin
            )
        )
    assert cantidad == 1


async def test_bootstrap_exige_credenciales_por_entorno(monkeypatch):
    monkeypatch.delenv("BOOTSTRAP_ADMIN_EMAIL", raising=False)
    monkeypatch.delenv("BOOTSTRAP_ADMIN_PASSWORD", raising=False)

    with pytest.raises(ValueError, match="BOOTSTRAP_ADMIN_EMAIL"):
        await main()


async def test_bootstrap_no_imprime_credenciales(pg_dbs, monkeypatch, capsys):
    correo = "admin-secreto@test.mx"
    contrasena = "BootstrapSecreto123"
    async with pg_dbs["sesion"]() as session:
        existente = await session.scalar(
            select(Usuario).where(Usuario.correo == "admin@test.mx")
        )
        await session.delete(existente)
        await session.commit()

    monkeypatch.setattr(settings, "postgres_url", pg_dbs["url"])
    monkeypatch.setenv("BOOTSTRAP_ADMIN_EMAIL", correo)
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", contrasena)
    await main()

    salida = capsys.readouterr()
    assert correo not in salida.out + salida.err
    assert contrasena not in salida.out + salida.err
