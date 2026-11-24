"""Restricciones nutrimentales configurables por paciente (RF27)."""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nutrismart_back.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from nutrismart_back.models.pacientes import Paciente


class RestriccionPaciente(Base, TimestampMixin):
    __tablename__ = "restricciones_paciente"
    __mapper_args__ = {"eager_defaults": True}
    __table_args__ = (
        UniqueConstraint(
            "paciente_id",
            "nutrimento",
            name="restriccion_paciente_nutrimento_unico",
        ),
        CheckConstraint(
            "minimo IS NOT NULL OR maximo IS NOT NULL",
            name="al_menos_un_limite",
        ),
        CheckConstraint(
            "minimo IS NULL OR minimo >= 0",
            name="minimo_no_negativo",
        ),
        CheckConstraint(
            "maximo IS NULL OR maximo >= 0",
            name="maximo_no_negativo",
        ),
        CheckConstraint(
            "minimo IS NULL OR maximo IS NULL OR minimo <= maximo",
            name="rango_valido",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    paciente_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("pacientes.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    nutrimento: Mapped[str] = mapped_column(String(40), nullable=False)
    minimo: Mapped[float | None] = mapped_column(Float)
    maximo: Mapped[float | None] = mapped_column(Float)
    estricta: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )
    nota: Mapped[str | None] = mapped_column(Text)

    paciente: Mapped[Paciente] = relationship(lazy="raise")
