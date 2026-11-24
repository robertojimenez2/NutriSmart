"""Importaciones de menús desde plantillas CSV/XLSX (RF29)."""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    JSON,
    LargeBinary,
    String,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from nutrismart_back.models.base import Base, TimestampMixin


class EstadoImportacion(StrEnum):
    pendiente = "pendiente"
    procesando = "procesando"
    completada = "completada"
    con_errores = "con_errores"
    fallida = "fallida"


def _valores(enum_clase: type[StrEnum]) -> list[str]:
    return [miembro.value for miembro in enum_clase]


class Importacion(Base, TimestampMixin):
    __tablename__ = "importaciones"
    __table_args__ = (
        CheckConstraint("tamano_bytes > 0", name="tamano_positivo"),
        CheckConstraint("formato IN ('csv', 'xlsx')", name="formato_valido"),
        Index(
            "ix_importaciones_nutriologo_creado",
            "nutriologo_id",
            "creado_en",
        ),
    )
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    nutriologo_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("nutriologos.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    estado: Mapped[EstadoImportacion] = mapped_column(
        Enum(EstadoImportacion, name="estado_importacion", values_callable=_valores),
        default=EstadoImportacion.pendiente,
        nullable=False,
        index=True,
    )
    formato: Mapped[str] = mapped_column(String(8), nullable=False)
    nombre_archivo: Mapped[str] = mapped_column(String(255), nullable=False)
    tamano_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    contenido: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, deferred=True)
    filas: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    resumen: Mapped[dict[str, Any] | None] = mapped_column(
        JSON().with_variant(JSONB, "postgresql")
    )
    errores: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False, default=list
    )
    menu_ids: Mapped[list[str]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False, default=list
    )
    iniciado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    terminado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_general: Mapped[str | None] = mapped_column(String(1000))
