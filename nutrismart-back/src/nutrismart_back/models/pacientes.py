"""Modelos de pacientes y vínculo con su nutriólogo (PostgreSQL)."""
from __future__ import annotations

import uuid
from datetime import date
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, Date, Enum, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nutrismart_back.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from nutrismart_back.models.nutriologos import Nutriologo
    from nutrismart_back.models.usuarios import Usuario


class EstadoVinculo(StrEnum):
    sin_vincular = "sin_vincular"
    pendiente = "pendiente"
    activo = "activo"
    revocado = "revocado"


def _valores(enum_clase: type[StrEnum]) -> list[str]:
    return [miembro.value for miembro in enum_clase]


class Paciente(Base, TimestampMixin):
    __tablename__ = "pacientes"
    __mapper_args__ = {"eager_defaults": True}
    __table_args__ = (
        CheckConstraint(
            "estado_vinculo NOT IN ('activo', 'pendiente') OR nutriologo_id IS NOT NULL",
            name="vinculo_requiere_nutriologo",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    nutriologo_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("nutriologos.id", ondelete="SET NULL"), index=True
    )
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    apellidos: Mapped[str] = mapped_column(String(120), nullable=False)
    fecha_nacimiento: Mapped[date | None] = mapped_column(Date)
    sexo: Mapped[str | None] = mapped_column(String(20))
    telefono: Mapped[str | None] = mapped_column(String(30))
    estado_vinculo: Mapped[EstadoVinculo] = mapped_column(
        Enum(EstadoVinculo, name="estado_vinculo", values_callable=_valores),
        default=EstadoVinculo.sin_vincular,
        nullable=False,
    )
    consentimiento_pendiente: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )

    usuario: Mapped[Usuario] = relationship(back_populates="paciente", lazy="selectin")
    nutriologo: Mapped[Nutriologo | None] = relationship(back_populates="pacientes", lazy="selectin")

    @property
    def correo(self) -> str:
        return self.usuario.correo
