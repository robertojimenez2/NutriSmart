"""Esquemas de menús, estructura, cálculo y asignación."""
from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from nutrismart_back.models.menus import EstadoMenu, TipoMenu

IdAlimento = str
Nombre = str


class EsquemaMenu(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Ingrediente(EsquemaMenu):
    alimento_id: IdAlimento = Field(pattern=r"^[0-9a-fA-F]{24}$")
    nombre: Nombre = Field(min_length=1, max_length=200)
    peso_g: float = Field(gt=0, le=5000, allow_inf_nan=False)
    nutrimentos_snapshot: dict[str, Any] | None = None


class Platillo(EsquemaMenu):
    id: UUID = Field(default_factory=uuid4)
    nombre: str = Field(min_length=1, max_length=120)
    ingredientes: list[Ingrediente] = Field(min_length=1)


class Comida(EsquemaMenu):
    id: UUID = Field(default_factory=uuid4)
    nombre: str = Field(min_length=1, max_length=120)
    platillos: list[Platillo] = Field(min_length=1)


class ComidaEntrada(EsquemaMenu):
    nombre: str = Field(min_length=1, max_length=120)
    platillos: list[Platillo] = Field(min_length=1)


class DiaMenu(EsquemaMenu):
    dia: int = Field(ge=1, le=7)
    comidas: list[Comida] = Field(min_length=1)


class EstructuraMenu(EsquemaMenu):
    dias: list[DiaMenu] = Field(min_length=1, max_length=7)

    @model_validator(mode="after")
    def validar_limites(self) -> "EstructuraMenu":
        if len({dia.dia for dia in self.dias}) != len(self.dias):
            raise ValueError("No puede repetirse el número de día")
        comidas = [comida for dia in self.dias for comida in dia.comidas]
        if len({comida.id for comida in comidas}) != len(comidas):
            raise ValueError("No puede repetirse el identificador de una comida")
        total = sum(
            len(platillo.ingredientes)
            for dia in self.dias
            for comida in dia.comidas
            for platillo in comida.platillos
        )
        if total > 500:
            raise ValueError("Un menú no puede contener más de 500 ingredientes")
        return self


class MenuCrear(EsquemaMenu):
    nombre: str = Field(min_length=1, max_length=160)
    descripcion: str | None = Field(default=None, max_length=4000)
    tipo: TipoMenu
    estructura: EstructuraMenu


class MenuActualizar(EsquemaMenu):
    version: int = Field(ge=1)
    nombre: str | None = Field(default=None, min_length=1, max_length=160)
    descripcion: str | None = Field(default=None, max_length=4000)
    estructura: EstructuraMenu | None = None

    @model_validator(mode="after")
    def validar_cambios(self) -> "MenuActualizar":
        if not ({"nombre", "descripcion", "estructura"} & self.model_fields_set):
            raise ValueError("Debes indicar al menos un campo para actualizar")
        if "estructura" in self.model_fields_set and self.estructura is None:
            raise ValueError("La estructura no puede ser null")
        if "nombre" in self.model_fields_set and self.nombre is None:
            raise ValueError("El nombre no puede ser null")
        return self


class ComidaCrear(EsquemaMenu):
    version: int = Field(ge=1)
    dia: int = Field(ge=1, le=7)
    comida: ComidaEntrada


class ComidaActualizar(EsquemaMenu):
    version: int = Field(ge=1)
    dia: int = Field(ge=1, le=7)
    comida: ComidaEntrada


class CalculoIngrediente(EsquemaMenu):
    alimento_id: IdAlimento = Field(pattern=r"^[0-9a-fA-F]{24}$")
    peso_g: float = Field(gt=0, le=5000, allow_inf_nan=False)


class CalculoPreviewCrear(EsquemaMenu):
    ingredientes: list[CalculoIngrediente] = Field(min_length=1, max_length=200)


class AjusteManualCrear(EsquemaMenu):
    version: int = Field(ge=1)
    nutrimento: Literal[
        "energia_kcal", "proteina_g", "lipidos_g", "hidratos_carbono_g",
        "ag_saturados_g", "ag_monoinsaturados_g", "ag_poliinsaturados_g",
        "colesterol_mg", "vitamina_a_mcg_rae", "vitamina_b1_mg", "vitamina_b2_mg",
        "vitamina_b3_mg", "vitamina_b5_mg", "vitamina_b6_mg", "folato_b9_mcg",
        "vitamina_b12_mcg", "vitamina_c_mg", "vitamina_d_mcg", "vitamina_e_mg",
        "vitamina_k_mcg", "calcio_mg", "hierro_mg", "potasio_mg", "sodio_mg",
        "fosforo_mg", "selenio_mcg", "zinc_mg", "agua_g", "azucar_g", "fibra_g",
        "alcohol_g", "carga_glicemica",
    ]
    valor_nuevo: float = Field(ge=0, allow_inf_nan=False)
    motivo: str = Field(min_length=1, max_length=1000)

    @model_validator(mode="after")
    def validar_motivo(self) -> "AjusteManualCrear":
        if not self.motivo.strip():
            raise ValueError("El motivo del ajuste es obligatorio")
        return self


class MenuAsignar(EsquemaMenu):
    paciente_id: UUID
    fecha_inicio: date
    fecha_fin: date | None = None

    @model_validator(mode="after")
    def validar_fechas(self) -> "MenuAsignar":
        if self.fecha_fin is not None and self.fecha_fin < self.fecha_inicio:
            raise ValueError("La fecha fin no puede ser anterior a la fecha inicio")
        return self


class MenuRespuesta(EsquemaMenu):
    id: UUID
    nutriologo_id: UUID
    nombre: str
    descripcion: str | None
    tipo: TipoMenu
    estado: EstadoMenu
    version: int
    estructura: EstructuraMenu
    schema_version: int
    totales: dict[str, Any] | None
    calculado_version: int | None
    ajustes_manuales: list[dict[str, Any]]
    totales_efectivos: dict[str, float | None] | None
    ajustado: bool
    ciclo_dias: int | None
    fecha_inicio: date | None
    creado_en: datetime
    actualizado_en: datetime


class AsignacionMenuRespuesta(EsquemaMenu):
    id: UUID
    menu_id: UUID
    paciente_id: UUID
    fecha_inicio: date
    fecha_fin: date | None
    snapshot: dict[str, Any]
    asignado_en: datetime


class MenuPacienteRespuesta(EsquemaMenu):
    id: UUID
    menu_id: UUID
    nombre: str
    tipo: TipoMenu
    fecha_inicio: date
    fecha_fin: date | None
    snapshot: dict[str, Any]
    asignado_en: datetime
