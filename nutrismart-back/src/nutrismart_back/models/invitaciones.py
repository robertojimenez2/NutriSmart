"""Modelo de invitaciones para el registro de pacientes (PostgreSQL)."""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nutrismart_back.models.base import Base

if TYPE_CHECKING:
    from nutrismart_back.models.nutriologos import Nutriologo


class EstadoInvitacion(StrEnum):
    pendiente = "pendiente"
    aceptada = "aceptada"
    cancelada = "cancelada"
    expirada = "expirada"


def _valores(enum_clase: type[StrEnum]) -> list[str]:
    return [miembro.value for miembro in enum_clase]


class Invitacion(Base):
    __tablename__ = "invitaciones"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nutriologo_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("nutriologos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    correo: Mapped[str] = mapped_column(String(320), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    estado: Mapped[EstadoInvitacion] = mapped_column(
        Enum(EstadoInvitacion, name="estado_invitacion", values_callable=_valores),
        default=EstadoInvitacion.pendiente,
        nullable=False,
    )
    expira_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    aceptada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    nutriologo: Mapped[Nutriologo] = relationship(lazy="selectin")
