"""Menús y snapshots de asignación (PostgreSQL)."""
from __future__ import annotations

import uuid
from datetime import date, datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nutrismart_back.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from nutrismart_back.models.nutriologos import Nutriologo
    from nutrismart_back.models.pacientes import Paciente
    from nutrismart_back.models.usuarios import Usuario


class TipoMenu(StrEnum):
    diario = "diario"
    semanal = "semanal"
    ciclico = "ciclico"


class EstadoMenu(StrEnum):
    borrador = "borrador"
    calculado = "calculado"
    archivado = "archivado"


def _valores(enum_clase: type[StrEnum]) -> list[str]:
    return [miembro.value for miembro in enum_clase]


class Menu(Base, TimestampMixin):
    __tablename__ = "menus"
    __table_args__ = (
        CheckConstraint(
            "ciclo_dias IS NULL OR (ciclo_dias >= 1 AND ciclo_dias <= 28)",
            name="ciclo_dias_en_rango",
        ),
    )
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nutriologo_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("nutriologos.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    nombre: Mapped[str] = mapped_column(String(160), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)
    tipo: Mapped[TipoMenu] = mapped_column(
        Enum(TipoMenu, name="tipo_menu", values_callable=_valores), nullable=False
    )
    estado: Mapped[EstadoMenu] = mapped_column(
        Enum(EstadoMenu, name="estado_menu", values_callable=_valores),
        default=EstadoMenu.borrador,
        nullable=False,
        index=True,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    estructura: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False
    )
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    totales: Mapped[dict[str, Any] | None] = mapped_column(
        JSON().with_variant(JSONB, "postgresql")
    )
    calculado_version: Mapped[int | None] = mapped_column(Integer)
    ajustes_manuales: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False, default=list
    )
    ciclo_dias: Mapped[int | None] = mapped_column(Integer)
    fecha_inicio: Mapped[date | None] = mapped_column(Date)
    eliminado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    nutriologo: Mapped[Nutriologo] = relationship(lazy="raise")
    asignaciones: Mapped[list[AsignacionMenu]] = relationship(
        back_populates="menu", lazy="raise"
    )


class ComidaGuardada(Base, TimestampMixin):
    __tablename__ = "comidas_guardadas"
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nutriologo_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("nutriologos.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    platillos: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False
    )
    eliminado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    nutriologo: Mapped[Nutriologo] = relationship(lazy="raise")


class AsignacionMenu(Base):
    __tablename__ = "asignaciones_menu"
    __table_args__ = (
        CheckConstraint(
            "fecha_fin IS NULL OR fecha_fin >= fecha_inicio",
            name="fecha_fin_no_antes_inicio",
        ),
        Index(
            "ix_asignaciones_paciente_fecha",
            "paciente_id",
            text("fecha_inicio DESC"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    menu_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("menus.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    paciente_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("pacientes.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    asignado_por: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
    )
    fecha_inicio: Mapped[date] = mapped_column(Date, nullable=False)
    fecha_fin: Mapped[date | None] = mapped_column(Date)
    snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False
    )
    asignado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    menu: Mapped[Menu] = relationship(back_populates="asignaciones", lazy="raise")
    paciente: Mapped[Paciente] = relationship(lazy="raise")
    usuario_asignador: Mapped[Usuario] = relationship(lazy="raise")
