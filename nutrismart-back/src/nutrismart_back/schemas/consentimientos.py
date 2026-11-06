"""Esquemas de aviso de privacidad y consentimiento expreso."""
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AvisoPrivacidadRespuesta(BaseModel):
    version: str
    texto: str
    sha256: str


class ConsentimientoAceptar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    aviso_version: str = Field(min_length=1, max_length=80)
    acepto_aviso_privacidad: Literal[True]
    consiento_datos_sensibles: Literal[True]


class ConsentimientoRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    aviso_version: str
    aviso_texto: str
    aviso_sha256: str
    acepto_aviso_privacidad: bool
    consintio_datos_sensibles: bool
    ip_aceptacion: str | None
    aceptado_en: datetime
    revocado_en: datetime | None
