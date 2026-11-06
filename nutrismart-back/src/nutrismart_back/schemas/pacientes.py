"""Esquemas de pacientes."""
from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from nutrismart_back.models.pacientes import EstadoVinculo


class PacienteRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    usuario_id: UUID
    nutriologo_id: UUID | None
    correo: EmailStr
    nombre: str
    apellidos: str
    fecha_nacimiento: date | None
    sexo: str | None
    telefono: str | None
    estado_vinculo: EstadoVinculo
    creado_en: datetime


class PacienteActualizar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str | None = Field(default=None, min_length=1, max_length=120)
    apellidos: str | None = Field(default=None, min_length=1, max_length=120)
    fecha_nacimiento: date | None = None
    sexo: str | None = Field(default=None, max_length=20)
    telefono: str | None = Field(default=None, max_length=30)

    @model_validator(mode="after")
    def validar_cambio(self) -> "PacienteActualizar":
        if all(
            valor is None
            for valor in (self.nombre, self.apellidos, self.fecha_nacimiento, self.sexo, self.telefono)
        ):
            raise ValueError("Envía al menos un dato a actualizar")
        return self


class PacientePropioActualizar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str | None = Field(default=None, min_length=1, max_length=120)
    apellidos: str | None = Field(default=None, min_length=1, max_length=120)
    fecha_nacimiento: date | None = None
    sexo: str | None = Field(default=None, max_length=20)
    telefono: str | None = Field(default=None, max_length=30)

    @model_validator(mode="after")
    def validar_cambio(self) -> "PacientePropioActualizar":
        if all(
            valor is None
            for valor in (self.nombre, self.apellidos, self.fecha_nacimiento, self.sexo, self.telefono)
        ):
            raise ValueError("Envía al menos un dato a actualizar")
        return self


class VinculoRespuesta(BaseModel):
    estado_vinculo: EstadoVinculo
    nutriologo_id: UUID | None
    nutriologo_nombre: str | None = None
