"""Esquemas de invitaciones y registro de pacientes."""
from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from nutrismart_back.models.invitaciones import EstadoInvitacion
from nutrismart_back.schemas.usuarios import validar_complejidad_contrasena


class InvitacionCrear(BaseModel):
    correo: EmailStr


class InvitacionRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    correo: EmailStr
    estado: EstadoInvitacion
    expira_en: datetime
    creado_en: datetime
    aceptada_en: datetime | None
    token: str | None = None


class InvitacionValidada(BaseModel):
    correo: EmailStr
    nutriologo_nombre: str
    expira_en: datetime


class RegistroPacienteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=1)
    contrasena: str = Field(min_length=8, max_length=128)
    nombre: str = Field(min_length=1, max_length=120)
    apellidos: str = Field(min_length=1, max_length=120)
    fecha_nacimiento: date | None = None
    sexo: str | None = Field(default=None, max_length=20)
    telefono: str | None = Field(default=None, max_length=30)

    @field_validator("contrasena")
    @classmethod
    def validar_contrasena(cls, valor: str) -> str:
        return validar_complejidad_contrasena(valor)
