"""Esquemas de evolución clínica del paciente (RF26)."""
from datetime import date

from pydantic import BaseModel

from nutrismart_back.schemas.antropometria import AntropometriaRespuesta


class PuntoLaboratorio(BaseModel):
    fecha: date
    valor: float
    fuera_de_referencia: bool


class SerieLaboratorio(BaseModel):
    analito_clave: str
    analito_nombre: str
    unidad: str
    ref_min: float | None
    ref_max: float | None
    puntos: list[PuntoLaboratorio]


class EvolucionRespuesta(BaseModel):
    antropometria: list[AntropometriaRespuesta]
    series_laboratorio: list[SerieLaboratorio]
