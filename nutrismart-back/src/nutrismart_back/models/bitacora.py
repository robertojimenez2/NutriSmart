"""Modelo de bitácora de auditoría (PostgreSQL)."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from nutrismart_back.models.base import Base


class Bitacora(Base):
    __tablename__ = "bitacora"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True
    )
    usuario_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL"), index=True
    )
    accion: Mapped[str] = mapped_column(String(50), nullable=False)
    recurso: Mapped[str] = mapped_column(String(50), nullable=False)
    recurso_id: Mapped[str | None] = mapped_column(String(64))
    paciente_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), index=True)
    ip: Mapped[str | None] = mapped_column(String(45))
    fecha: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
