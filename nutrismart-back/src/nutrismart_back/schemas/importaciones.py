"""Esquemas de importación de menús (RF29)."""
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from nutrismart_back.models.importaciones import EstadoImportacion


class ErrorImportacionRespuesta(BaseModel):
    fila: int | None
    columna: str | None
    mensaje: str


class ImportacionRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    estado: EstadoImportacion
    formato: str
    nombre_archivo: str
    tamano_bytes: int
    filas: int
    resumen: dict[str, Any] | None
    errores: list[ErrorImportacionRespuesta]
    menu_ids: list[UUID]
    iniciado_en: datetime | None
    terminado_en: datetime | None
    error_general: str | None
    creado_en: datetime
    actualizado_en: datetime


class ImportacionCrearRespuesta(ImportacionRespuesta):
    pass


class PlantillaImportacionFormato(BaseModel):
    formato: str = Field(pattern=r"^(csv|xlsx)$")
