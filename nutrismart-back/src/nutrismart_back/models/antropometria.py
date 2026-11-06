"""Modelos de antropometría del paciente (PostgreSQL). Ver AGENTS.md, sección 9.2.

No se guarda el IMC: se calcula con la función pura de domain/calculo/antropometria.py.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    desc,
    ForeignKey,
    Index,
    Numeric,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from nutrismart_back.models.base import Base, TimestampMixin


class Antropometria(Base, TimestampMixin):
    """Registro antropométrico de una fecha (RF14)."""

    __tablename__ = "antropometria"
    __mapper_args__ = {"eager_defaults": True}  # evita lecturas lazy tras el UPDATE
    __table_args__ = (
        CheckConstraint("peso_kg > 0", name="peso_positivo"),
        CheckConstraint("talla_cm > 0", name="talla_positiva"),
        CheckConstraint("cintura_cm IS NULL OR cintura_cm > 0", name="cintura_positiva"),
        CheckConstraint(
            "grasa_pct IS NULL OR (grasa_pct >= 0 AND grasa_pct <= 100)",
            name="grasa_en_rango",
        ),
        Index(
            "ix_antropometria_paciente_fecha",
            "paciente_id",
            desc("fecha"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    paciente_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("pacientes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    fecha: Mapped[date] = mapped_column(Date, nullable=False)
    peso_kg: Mapped[float] = mapped_column(Numeric(6, 2), nullable=False)
    talla_cm: Mapped[float] = mapped_column(Numeric(6, 2), nullable=False)
    cintura_cm: Mapped[float | None] = mapped_column(Numeric(6, 2))
    grasa_pct: Mapped[float | None] = mapped_column(Numeric(5, 2))
    extra: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), default=dict, nullable=False
    )
    registrado_por: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL")
    )
    eliminado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
