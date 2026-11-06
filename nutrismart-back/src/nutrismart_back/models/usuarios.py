"""Modelos de identidad: usuarios y refresh tokens (PostgreSQL)."""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nutrismart_back.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from nutrismart_back.models.nutriologos import Nutriologo
    from nutrismart_back.models.pacientes import Paciente


class RolUsuario(StrEnum):
    nutriologo = "nutriologo"
    paciente = "paciente"
    admin = "admin"


class EstadoUsuario(StrEnum):
    activo = "activo"
    suspendido = "suspendido"
    pendiente = "pendiente"
    rechazado = "rechazado"


def _valores(enum_clase: type[StrEnum]) -> list[str]:
    return [miembro.value for miembro in enum_clase]


class Usuario(Base, TimestampMixin):
    __tablename__ = "usuarios"
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    correo: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    hash_password: Mapped[str] = mapped_column(String(255), nullable=False)
    rol: Mapped[RolUsuario] = mapped_column(
        Enum(RolUsuario, name="rol_usuario", values_callable=_valores), nullable=False
    )
    estado: Mapped[EstadoUsuario] = mapped_column(
        Enum(EstadoUsuario, name="estado_usuario", values_callable=_valores),
        default=EstadoUsuario.pendiente,
        nullable=False,
    )

    nutriologo: Mapped[Nutriologo | None] = relationship(
        back_populates="usuario", uselist=False, lazy="selectin", cascade="all, delete-orphan"
    )
    paciente: Mapped[Paciente | None] = relationship(
        back_populates="usuario", uselist=False, lazy="selectin", cascade="all, delete-orphan"
    )
    refresh_tokens: Mapped[list[RefreshToken]] = relationship(
        back_populates="usuario", cascade="all, delete-orphan"
    )


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    expira_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revocado: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    usuario: Mapped[Usuario] = relationship(back_populates="refresh_tokens")


class TokenRecuperacion(Base):
    __tablename__ = "tokens_recuperacion"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )
    expira_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    usado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    invalidado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
