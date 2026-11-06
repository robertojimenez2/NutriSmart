"""Esquemas del nutriólogo y solicitudes de cambio."""
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from nutrismart_back.models.nutriologos import EstadoSolicitud
from nutrismart_back.models.usuarios import EstadoUsuario


class NutriologoRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    usuario_id: UUID
    correo: EmailStr
    nombre: str
    apellidos: str
    cedula_profesional: str | None
    telefono: str | None
    estado: EstadoUsuario
    aprobado_en: datetime | None
    motivo_rechazo: str | None
    creado_en: datetime


class NutriologoContactoActualizar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    correo: EmailStr | None = None
    telefono: str | None = Field(default=None, max_length=30)

    @model_validator(mode="after")
    def validar_cambio(self) -> "NutriologoContactoActualizar":
        if self.correo is None and self.telefono is None:
            raise ValueError("Envía al menos un dato de contacto")
        return self


class NutriologoAdminActualizar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str | None = Field(default=None, min_length=1, max_length=120)
    apellidos: str | None = Field(default=None, min_length=1, max_length=120)
    cedula_profesional: str | None = Field(default=None, max_length=50)
    telefono: str | None = Field(default=None, max_length=30)

    @model_validator(mode="after")
    def validar_cambio(self) -> "NutriologoAdminActualizar":
        if all(
            valor is None
            for valor in (self.nombre, self.apellidos, self.cedula_profesional, self.telefono)
        ):
            raise ValueError("Envía al menos un dato a actualizar")
        return self


class SolicitudCambioCrear(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str | None = Field(default=None, min_length=1, max_length=120)
    apellidos: str | None = Field(default=None, min_length=1, max_length=120)
    cedula_profesional: str | None = Field(default=None, max_length=50)

    @model_validator(mode="after")
    def validar_cambio(self) -> "SolicitudCambioCrear":
        if all(valor is None for valor in (self.nombre, self.apellidos, self.cedula_profesional)):
            raise ValueError("Envía al menos un dato de identidad o profesional")
        return self

    def como_datos(self) -> dict[str, Any]:
        return self.model_dump(exclude_none=True)


class SolicitudCambioRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    nutriologo_id: UUID
    datos_solicitados: dict[str, Any]
    estado: EstadoSolicitud
    motivo_rechazo: str | None
    creado_en: datetime
    resuelto_en: datetime | None
    resuelto_por: UUID | None


class RechazoRequest(BaseModel):
    motivo: str = Field(min_length=1, max_length=500)
