"""Esquemas de antropometría: Registrar, Actualizar y Respuesta (RF14).

El IMC no proviene del cliente ni de la BD: lo calcula el servicio con la
función pura de domain/calculo/antropometria.py.
"""
from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

_MAX_FECHA = date.today


def validar_fecha_no_futura(valor: date) -> date:
    if valor > _MAX_FECHA():
        raise ValueError("La fecha no puede ser futura")
    return valor


class AntropometriaRegistrar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fecha: date
    peso_kg: float = Field(gt=0, le=9999)
    talla_cm: float = Field(gt=0, le=300)
    cintura_cm: float | None = Field(default=None, gt=0, le=999)
    grasa_pct: float | None = Field(default=None, ge=0, le=100)
    extra: dict = Field(default_factory=dict)

    @field_validator("fecha")
    @classmethod
    def fecha_no_futura(cls, valor: date) -> date:
        return validar_fecha_no_futura(valor)


class AntropometriaActualizar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fecha: date | None = None
    peso_kg: float | None = Field(default=None, gt=0, le=9999)
    talla_cm: float | None = Field(default=None, gt=0, le=300)
    cintura_cm: float | None = Field(default=None, gt=0, le=999)
    grasa_pct: float | None = Field(default=None, ge=0, le=100)

    @field_validator("fecha")
    @classmethod
    def fecha_no_futura(cls, valor: date | None) -> date | None:
        return valor if valor is None else validar_fecha_no_futura(valor)

    @model_validator(mode="after")
    def validar_cambio(self) -> "AntropometriaActualizar":
        if all(
            valor is None
            for valor in (self.fecha, self.peso_kg, self.talla_cm, self.cintura_cm, self.grasa_pct)
        ):
            raise ValueError("Envía al menos un dato a actualizar")
        return self


class AntropometriaRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    paciente_id: UUID
    fecha: date
    peso_kg: float
    talla_cm: float
    cintura_cm: float | None
    grasa_pct: float | None
    imc: float
    creado_en: datetime
    actualizado_en: datetime
