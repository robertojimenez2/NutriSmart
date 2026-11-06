"""Buckets persistentes para limitar intentos de autenticación."""
from datetime import datetime

from sqlalchemy import DateTime, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from nutrismart_back.models.base import Base


class LimiteAutenticacion(Base):
    __tablename__ = "limites_autenticacion"
    __table_args__ = (
        Index("ix_limites_autenticacion_actualizado", "actualizado_en"),
    )

    bucket_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    alcance: Mapped[str] = mapped_column(String(32), nullable=False)
    intentos: Mapped[int] = mapped_column(Integer, nullable=False)
    ventana_iniciada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    bloqueado_hasta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
