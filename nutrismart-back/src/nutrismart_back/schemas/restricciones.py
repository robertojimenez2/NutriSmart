"""Contrato de restricciones nutrimentales y su evaluación (RF27)."""
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from nutrismart_back.domain.calculo.restricciones import Nutrimento

EstadoLimite = Literal["cumple", "bajo", "alto", "sin_dato"]


class RestriccionCrear(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nutrimento: Nutrimento
    minimo: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    maximo: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    estricta: bool = False
    nota: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def validar_limites(self) -> "RestriccionCrear":
        if self.minimo is None and self.maximo is None:
            raise ValueError("Indica un mínimo, un máximo o ambos")
        if (
            self.minimo is not None
            and self.maximo is not None
            and self.minimo > self.maximo
        ):
            raise ValueError("El mínimo no puede ser mayor que el máximo")
        return self


class RestriccionActualizar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    minimo: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    maximo: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    estricta: bool | None = None
    nota: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def validar_cambios(self) -> "RestriccionActualizar":
        if not (
            {"minimo", "maximo", "estricta", "nota"} & self.model_fields_set
        ):
            raise ValueError("Debes indicar al menos un campo para actualizar")
        if (
            self.minimo is not None
            and self.maximo is not None
            and self.minimo > self.maximo
        ):
            raise ValueError("El mínimo no puede ser mayor que el máximo")
        return self


class RestriccionRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    paciente_id: UUID
    nutrimento: Nutrimento
    minimo: float | None
    maximo: float | None
    estricta: bool
    nota: str | None
    creado_en: datetime
    actualizado_en: datetime


class EvaluacionSolicitud(BaseModel):
    model_config = ConfigDict(extra="forbid")

    paciente_id: UUID


class RestriccionEvaluada(BaseModel):
    restriccion_id: UUID
    nutrimento: Nutrimento
    minimo: float | None
    maximo: float | None
    estricta: bool
    valor: float | None
    estado: EstadoLimite
    mensaje: str


class EvaluacionRestricciones(BaseModel):
    menu_id: UUID
    paciente_id: UUID
    version: int
    evaluada_en: datetime
    cumple: bool
    bloqueada: bool
    incumplidas: int
    no_verificables: int
    restricciones: list[RestriccionEvaluada]
