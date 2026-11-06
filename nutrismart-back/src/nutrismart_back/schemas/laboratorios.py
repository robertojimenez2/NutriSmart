"""Esquemas de laboratorios: Registrar, Actualizar y Respuesta (RF15).

Reglas de captura (RNF17):
- Valor fuera del rango plausible del analito → 422 (la valida el servicio).
- Valor fuera del rango de referencia → se guarda y se marca
  `fuera_de_referencia: true`; nunca se rechaza.
- Si `ref_min`/`ref_max` son null, no se marca nada.
- La unidad del cliente, si se envía, debe coincidir con la del analito.
"""
from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from nutrismart_back.schemas.antropometria import validar_fecha_no_futura


class ResultadoRegistrar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    analito_id: UUID
    valor: float = Field(ge=0, le=1_000_000)
    unidad: str | None = Field(default=None, max_length=20)


class ResultadoRespuesta(BaseModel):
    analito_id: UUID
    valor: float
    unidad: str
    analito_clave: str
    analito_nombre: str
    fuera_de_referencia: bool


class LaboratorioRegistrar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fecha: date
    notas: str | None = Field(default=None, max_length=2000)
    resultados: list[ResultadoRegistrar] = Field(min_length=1, max_length=100)

    @field_validator("fecha")
    @classmethod
    def fecha_no_futura(cls, valor: date) -> date:
        return validar_fecha_no_futura(valor)

    @model_validator(mode="after")
    def validar_resultados(self) -> "LaboratorioRegistrar":
        claves = [r.analito_id for r in self.resultados]
        if len(claves) != len(set(claves)):
            raise ValueError("Cada analito solo puede aparecer una vez por estudio")
        return self


class LaboratorioActualizar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fecha: date | None = None
    notas: str | None = Field(default=None, max_length=2000)
    resultados: list[ResultadoRegistrar] | None = Field(default=None, min_length=1, max_length=100)

    @field_validator("fecha")
    @classmethod
    def fecha_no_futura(cls, valor: date | None) -> date | None:
        return valor if valor is None else validar_fecha_no_futura(valor)

    @field_validator("notas")
    @classmethod
    def notas_no_vacia(cls, valor: str | None) -> str | None:
        if valor is not None and not valor.strip():
            raise ValueError("Las notas no pueden quedar vacías; envía null para borrarlas")
        return None if valor is None else valor.strip()

    @model_validator(mode="after")
    def validar_cambio(self) -> "LaboratorioActualizar":
        # `notas: null` explícito es un cambio válido (borra las notas).
        if not self.model_fields_set:
            raise ValueError("Envía al menos un dato a actualizar")
        return self


class LaboratorioResumenRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    paciente_id: UUID
    fecha: date
    notas: str | None
    creado_en: datetime


class LaboratorioRespuesta(BaseModel):
    id: UUID
    paciente_id: UUID
    fecha: date
    notas: str | None
    resultados: list[ResultadoRespuesta]
    creado_en: datetime
