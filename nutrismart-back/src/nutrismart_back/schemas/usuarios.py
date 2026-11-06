"""Esquemas de autenticación y cuenta."""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from nutrismart_back.models.usuarios import EstadoUsuario, RolUsuario


def validar_complejidad_contrasena(valor: str) -> str:
    if len(valor) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres")
    if not any(caracter.isalpha() for caracter in valor):
        raise ValueError("La contraseña debe incluir al menos una letra")
    if not any(caracter.isdigit() for caracter in valor):
        raise ValueError("La contraseña debe incluir al menos un número")
    normalizada = valor.casefold().replace("ñ", "n")
    triviales = {
        "password1",
        "password123",
        "contrasena1",
        "contrasena123",
        "qwerty123",
        "abc12345",
        "admin123",
    }
    if len(set(normalizada)) == 1 or normalizada in triviales:
        raise ValueError("La contraseña es demasiado común o predecible")
    return valor


class RegistroNutriologoRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    correo: EmailStr
    contrasena: str = Field(min_length=8, max_length=128)
    nombre: str = Field(min_length=1, max_length=120)
    apellidos: str = Field(min_length=1, max_length=120)
    cedula_profesional: str | None = Field(default=None, max_length=50)
    telefono: str | None = Field(default=None, max_length=30)

    @field_validator("contrasena")
    @classmethod
    def validar_contrasena(cls, valor: str) -> str:
        return validar_complejidad_contrasena(valor)


class LoginRequest(BaseModel):
    correo: EmailStr
    contrasena: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1)


class LogoutRequest(BaseModel):
    refresh_token: str = Field(min_length=1)


class TokenRespuesta(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expira_en: datetime


class UsuarioRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    correo: EmailStr
    rol: RolUsuario
    estado: EstadoUsuario
    creado_en: datetime


class CambioContrasenaRequest(BaseModel):
    contrasena_actual: str = Field(min_length=1, max_length=128)
    contrasena_nueva: str = Field(min_length=8, max_length=128)

    @field_validator("contrasena_nueva")
    @classmethod
    def validar_contrasena(cls, valor: str) -> str:
        return validar_complejidad_contrasena(valor)


class RecuperarContrasenaRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    correo: EmailStr


class RestablecerContrasenaRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=1, max_length=128)
    nueva_contrasena: str = Field(min_length=8, max_length=128)

    @field_validator("nueva_contrasena")
    @classmethod
    def validar_contrasena(cls, valor: str) -> str:
        return validar_complejidad_contrasena(valor)


class MensajeRecuperacionRespuesta(BaseModel):
    mensaje: str


class MensajeRegistroRespuesta(BaseModel):
    mensaje: str
