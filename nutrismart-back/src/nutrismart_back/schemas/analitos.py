"""Esquemas del catálogo de analitos (RF15)."""
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AnalitoRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    clave: str
    nombre: str
    unidad: str
    plausible_min: float | None
    plausible_max: float | None
    ref_min: float | None
    ref_max: float | None
    rangos_referencia: dict[str, Any] | None
    activo: bool
    creado_en: datetime
