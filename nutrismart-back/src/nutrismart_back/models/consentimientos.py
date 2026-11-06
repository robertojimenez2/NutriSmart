"""Evidencia versionada del consentimiento de privacidad y datos sensibles."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nutrismart_back.models.base import Base
from nutrismart_back.models.pacientes import Paciente
from nutrismart_back.models.usuarios import Usuario


class Consentimiento(Base):
    __tablename__ = "consentimientos"
    __table_args__ = (
        CheckConstraint(
            "acepto_aviso_privacidad AND consintio_datos_sensibles",
            name="aceptacion_explicita",
        ),
        Index("ix_consentimientos_paciente_aceptado", "paciente_id", "aceptado_en"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    paciente_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("pacientes.id", ondelete="RESTRICT"),
        nullable=False,
    )
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
    )
    aviso_version: Mapped[str] = mapped_column(String(80), nullable=False)
    aviso_texto: Mapped[str] = mapped_column(Text, nullable=False)
    aviso_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    acepto_aviso_privacidad: Mapped[bool] = mapped_column(nullable=False)
    consintio_datos_sensibles: Mapped[bool] = mapped_column(nullable=False)
    ip_aceptacion: Mapped[str | None] = mapped_column(String(45))
    aceptado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    revocado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    paciente: Mapped[Paciente] = relationship(lazy="raise")
    usuario: Mapped[Usuario] = relationship(lazy="raise")
