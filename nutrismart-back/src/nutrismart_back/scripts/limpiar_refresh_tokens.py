"""Elimina refresh tokens expirados o revocados de forma periódica."""
import argparse
import asyncio
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from nutrismart_back.core.config import settings
from nutrismart_back.repositories.usuarios import RefreshTokenRepository


async def limpiar_tokens(batch_size: int = 1000) -> int:
    if batch_size < 1:
        raise ValueError("El tamaño del lote debe ser positivo")

    engine = create_async_engine(settings.postgres_url, pool_pre_ping=True)
    eliminados = 0
    try:
        factory = async_sessionmaker(engine, expire_on_commit=False)
        while True:
            async with factory() as session:
                async with session.begin():
                    cantidad = (
                        await RefreshTokenRepository(
                            session
                        ).eliminar_expirados_o_revocados(
                            datetime.now(timezone.utc), lote=batch_size
                        )
                    )
                eliminados += cantidad
            if cantidad < batch_size:
                return eliminados
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Elimina refresh tokens expirados o revocados."
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=1000,
        help="Máximo de filas por transacción (por defecto: 1000)",
    )
    argumentos = parser.parse_args()
    try:
        eliminados = asyncio.run(limpiar_tokens(argumentos.batch_size))
    except ValueError as exc:
        parser.error(str(exc))
    print(f"Refresh tokens eliminados: {eliminados}")


if __name__ == "__main__":
    main()
