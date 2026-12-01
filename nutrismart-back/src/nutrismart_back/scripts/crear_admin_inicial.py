"""Crea de forma controlada el primer administrador de la instalación."""
import asyncio
import os
from uuid import UUID

from pydantic import EmailStr, TypeAdapter
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from nutrismart_back.core.config import settings
from nutrismart_back.core.security import hash_password
from nutrismart_back.models.usuarios import EstadoUsuario, RolUsuario, Usuario
from nutrismart_back.schemas.usuarios import validar_complejidad_contrasena

_VALIDAR_CORREO = TypeAdapter(EmailStr)


async def crear_administrador_inicial(
    session: AsyncSession, correo: str, contrasena: str
) -> UUID:
    """Crea un administrador únicamente si aún no existe ninguno."""
    email = str(_VALIDAR_CORREO.validate_python(correo)).lower()
    if len(contrasena) > 128:
        raise ValueError("La contraseña no puede exceder 128 caracteres")
    validar_complejidad_contrasena(contrasena)

    async with session.begin():
        await session.execute(
            text("SELECT pg_advisory_xact_lock(132987654, 1)")
        )
        administradores = await session.scalar(
            select(func.count())
            .select_from(Usuario)
            .where(Usuario.rol == RolUsuario.admin)
        )
        if administradores:
            raise RuntimeError("Ya existe un administrador; no se creó otra cuenta")

        existente = await session.scalar(
            select(Usuario.id).where(func.lower(Usuario.correo) == email)
        )
        if existente is not None:
            raise RuntimeError(
                "El correo ya está registrado; no se creó el administrador"
            )

        usuario = Usuario(
            correo=email,
            hash_password=hash_password(contrasena),
            rol=RolUsuario.admin,
            estado=EstadoUsuario.activo,
        )
        session.add(usuario)
        await session.flush()
        return usuario.id


async def main() -> None:
    settings.validar_inicio()
    correo = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "").strip()
    contrasena = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
    if not correo or not contrasena:
        raise ValueError(
            "Configura BOOTSTRAP_ADMIN_EMAIL y BOOTSTRAP_ADMIN_PASSWORD "
            "solo para ejecutar el bootstrap"
        )

    engine = create_async_engine(settings.postgres_url, pool_pre_ping=True)
    try:
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as session:
            administrador_id = await crear_administrador_inicial(
                session, correo, contrasena
            )
        print(f"Administrador inicial creado. ID: {administrador_id}")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except RuntimeError as exc:
        if "Ya existe un administrador" in str(exc):
            print("Ya existe un administrador; no se creó otra cuenta.")
        else:
            raise SystemExit(str(exc)) from exc
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
