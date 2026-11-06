"""Modelos de laboratorios clínicos (PostgreSQL). Ver AGENTS.md, sección 9.2.

`laboratorios` (estudios) normalizados con catálogo `analitos` y tabla hija
`resultados_laboratorio` (decisión 1 de la tarea).
"""
from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    desc,
    ForeignKey,
    Index,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nutrismart_back.models.base import Base, TimestampMixin


class Analito(Base, TimestampMixin):
    """Catálogo de analitos clínicos: clave, unidad y rangos (RNF17).

    `ref_min`/`ref_max` quedan en null hasta validación del nutriólogo asesor;
    rangos por edad/sexo pueden detallarse en `rangos_referencia` (JSONB).
    """

    __tablename__ = "analitos"
    __mapper_args__ = {"eager_defaults": True}  # evita lecturas lazy tras el UPDATE

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    clave: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    unidad: Mapped[str] = mapped_column(String(20), nullable=False)
    plausible_min: Mapped[float | None] = mapped_column(Numeric(12, 4))
    plausible_max: Mapped[float | None] = mapped_column(Numeric(12, 4))
    ref_min: Mapped[float | None] = mapped_column(Numeric(12, 4))
    ref_max: Mapped[float | None] = mapped_column(Numeric(12, 4))
    rangos_referencia: Mapped[dict[str, Any] | None] = mapped_column(
        JSON().with_variant(JSONB, "postgresql")
    )
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Laboratorio(Base, TimestampMixin):
    """Estudio de laboratorio de una fecha, con N resultados (RF15)."""

    __tablename__ = "laboratorios"
    __mapper_args__ = {"eager_defaults": True}  # evita lecturas lazy tras el UPDATE
    __table_args__ = (
        Index(
            "ix_laboratorios_paciente_fecha",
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
    notas: Mapped[str | None] = mapped_column(Text)
    registrado_por: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL")
    )
    eliminado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    resultados: Mapped[list[ResultadoLaboratorio]] = relationship(
        back_populates="laboratorio", cascade="all, delete-orphan"
    )


class ResultadoLaboratorio(Base):
    """Un resultado de analito dentro de un estudio (RF15)."""

    __tablename__ = "resultados_laboratorio"
    __table_args__ = (
        UniqueConstraint("laboratorio_id", "analito_id", name="resultado_laboratorio_analito"),
        Index("ix_resultados_analito_laboratorio", "analito_id", "laboratorio_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    laboratorio_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("laboratorios.id", ondelete="RESTRICT"),
        nullable=False,
    )
    analito_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analitos.id", ondelete="RESTRICT"),
        nullable=False,
    )
    valor: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    unidad_snapshot: Mapped[str] = mapped_column(String(20), nullable=False)

    laboratorio: Mapped[Laboratorio] = relationship(back_populates="resultados")
    analito: Mapped[Analito] = relationship(lazy="selectin")
