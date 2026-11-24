"""Contrato del asistente de IA, sus propuestas y memoria (RF28)."""
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from nutrismart_back.schemas.menus import MenuCrear
from nutrismart_back.schemas.restricciones import EvaluacionRestricciones

RolMensaje = Literal["usuario", "asistente"]
EstadoPropuesta = Literal["pendiente", "procesando", "aceptada", "rechazada"]


class ConversacionCrear(BaseModel):
    model_config = ConfigDict(extra="forbid")

    paciente_id: UUID | None = None
    titulo: str | None = Field(default=None, min_length=1, max_length=160)


class MensajeCrear(BaseModel):
    model_config = ConfigDict(extra="forbid")

    contenido: str = Field(min_length=1, max_length=8000)


class MensajeRespuesta(BaseModel):
    id: UUID
    rol: RolMensaje
    contenido: str
    propuesta_id: UUID | None
    creado_en: datetime


class ConversacionRespuesta(BaseModel):
    id: UUID
    titulo: str
    paciente_id: UUID | None
    mensajes: list[MensajeRespuesta]
    creado_en: datetime
    actualizado_en: datetime


class ConversacionResumen(BaseModel):
    id: UUID
    titulo: str
    paciente_id: UUID | None
    mensajes_count: int
    ultimo_mensaje: str | None
    creado_en: datetime
    actualizado_en: datetime


class PropuestaResumen(BaseModel):
    id: UUID
    conversacion_id: UUID
    paciente_id: UUID | None
    titulo: str
    resumen: str
    estado: EstadoPropuesta
    menu_id: UUID | None
    totales: dict[str, Any] | None
    creado_en: datetime
    actualizado_en: datetime
    decidido_en: datetime | None


class PropuestaRespuesta(PropuestaResumen):
    menu: MenuCrear
    evaluacion_restricciones: EvaluacionRestricciones | None
    advertencias: list[str]


class DecisionPropuesta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    motivo: str | None = Field(default=None, max_length=1000)


class EnvioMensajeRespuesta(BaseModel):
    conversacion: ConversacionRespuesta
    propuesta: PropuestaRespuesta | None


class MemoriaCrear(BaseModel):
    model_config = ConfigDict(extra="forbid")

    paciente_id: UUID | None = None
    contenido: str = Field(min_length=1, max_length=4000)


class MemoriaActualizar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    contenido: str = Field(min_length=1, max_length=4000)


class MemoriaRespuesta(BaseModel):
    id: UUID
    paciente_id: UUID | None
    contenido: str
    creado_en: datetime
    actualizado_en: datetime


class ContenidoPropuesta(BaseModel):
    model_config = ConfigDict(extra="ignore")

    titulo: str = Field(min_length=1, max_length=160)
    resumen: str = Field(min_length=1, max_length=4000)
    menu: MenuCrear
    advertencias: list[str] = Field(default_factory=list, max_length=20)


class PropuestaGenerada(BaseModel):
    """Salida estructurada que debe devolver el modelo."""

    model_config = ConfigDict(extra="ignore")

    respuesta: str = Field(min_length=1, max_length=12000)
    propuesta: ContenidoPropuesta | None = None
