"""Modelos del nutriólogo y de solicitudes de cambio de datos (PostgreSQL)."""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Enum, ForeignKey, JSON, String, Text, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nutrismart_back.models.base import Base, TimestampMixin
from nutrismart_back.models.usuarios import EstadoUsuario

if TYPE_CHECKING:
    from nutrismart_back.models.pacientes import Paciente
    from nutrismart_back.models.usuarios import Usuario


class EstadoSolicitud(StrEnum):
    pendiente = "pendiente"
    aprobada = "aprobada"
    rechazada = "rechazada"


def _valores(enum_clase: type[StrEnum]) -> list[str]:
    return [miembro.value for miembro in enum_clase]


class Nutriologo(Base, TimestampMixin):
    __tablename__ = "nutriologos"
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    apellidos: Mapped[str] = mapped_column(String(120), nullable=False)
    cedula_profesional: Mapped[str | None] = mapped_column(String(50), unique=True)
    telefono: Mapped[str | None] = mapped_column(String(30))
    aprobado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    motivo_rechazo: Mapped[str | None] = mapped_column(Text)

    usuario: Mapped[Usuario] = relationship(back_populates="nutriologo", lazy="selectin")
    solicitudes_cambio: Mapped[list[SolicitudCambio]] = relationship(
        back_populates="nutriologo", cascade="all, delete-orphan"
    )
    pacientes: Mapped[list[Paciente]] = relationship(back_populates="nutriologo")

    @property
    def correo(self) -> str:
        return self.usuario.correo

    @property
    def estado(self) -> EstadoUsuario:
        return self.usuario.estado


class SolicitudCambio(Base):
    __tablename__ = "solicitudes_cambio"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nutriologo_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("nutriologos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    datos_solicitados: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False
    )
    estado: Mapped[EstadoSolicitud] = mapped_column(
        Enum(EstadoSolicitud, name="estado_solicitud", values_callable=_valores),
        default=EstadoSolicitud.pendiente,
        nullable=False,
    )
    motivo_rechazo: Mapped[str | None] = mapped_column(Text)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    resuelto_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resuelto_por: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL")
    )

    nutriologo: Mapped[Nutriologo] = relationship(back_populates="solicitudes_cambio", lazy="selectin")
