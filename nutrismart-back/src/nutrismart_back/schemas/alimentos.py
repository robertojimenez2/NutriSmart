"""Esquemas del catálogo documental de alimentos."""
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ValorNutriente = Annotated[float | None, Field(ge=0, allow_inf_nan=False)]


class EsquemaAlimento(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Porcion(EsquemaAlimento):
    cantidad_sugerida: ValorNutriente
    unidad: str = Field(min_length=1, max_length=30)
    peso_bruto_g: ValorNutriente
    peso_neto_g: ValorNutriente


class BaseNutrimental(EsquemaAlimento):
    cantidad: Literal[100] = 100
    unidad: Literal["g"] = "g"


class Macronutrientes(EsquemaAlimento):
    energia_kcal: ValorNutriente = None
    proteina_g: ValorNutriente = None
    lipidos_g: ValorNutriente = None
    hidratos_carbono_g: ValorNutriente = None


class Lipidos(EsquemaAlimento):
    ag_saturados_g: ValorNutriente = None
    ag_monoinsaturados_g: ValorNutriente = None
    ag_poliinsaturados_g: ValorNutriente = None
    colesterol_mg: ValorNutriente = None


class Vitaminas(EsquemaAlimento):
    vitamina_a_mcg_rae: ValorNutriente = None
    vitamina_b1_mg: ValorNutriente = None
    vitamina_b2_mg: ValorNutriente = None
    vitamina_b3_mg: ValorNutriente = None
    vitamina_b5_mg: ValorNutriente = None
    vitamina_b6_mg: ValorNutriente = None
    folato_b9_mcg: ValorNutriente = None
    vitamina_b12_mcg: ValorNutriente = None
    vitamina_c_mg: ValorNutriente = None
    vitamina_d_mcg: ValorNutriente = None
    vitamina_e_mg: ValorNutriente = None
    vitamina_k_mcg: ValorNutriente = None


class Minerales(EsquemaAlimento):
    calcio_mg: ValorNutriente = None
    hierro_mg: ValorNutriente = None
    potasio_mg: ValorNutriente
    sodio_mg: ValorNutriente
    fosforo_mg: ValorNutriente
    selenio_mcg: ValorNutriente = None
    zinc_mg: ValorNutriente = None


class Otros(EsquemaAlimento):
    agua_g: ValorNutriente = None
    azucar_g: ValorNutriente = None
    fibra_g: ValorNutriente = None
    alcohol_g: ValorNutriente = None


class Indices(EsquemaAlimento):
    carga_glicemica: ValorNutriente = None


class Fuente(EsquemaAlimento):
    tipo: str = Field(min_length=1, max_length=40)
    id_externo: str | None = Field(default=None, max_length=120)
    dataset: str | None = Field(default=None, max_length=120)
    version: str | None = Field(default=None, max_length=80)


class Auditoria(EsquemaAlimento):
    creado_en: datetime
    creado_por: str | None
    actualizado_en: datetime
    version: int = Field(ge=1)


class Nutrimentos(EsquemaAlimento):
    macronutrientes: Macronutrientes
    lipidos: Lipidos
    vitaminas: Vitaminas
    minerales: Minerales
    otros: Otros
    indices: Indices


def _validar_claves_extra(valor: object) -> object:
    if isinstance(valor, dict):
        for clave, contenido in valor.items():
            if not isinstance(clave, str) or clave.startswith("$") or "." in clave:
                raise ValueError("Las claves de extra no pueden usar $ ni puntos")
            _validar_claves_extra(contenido)
    elif isinstance(valor, list):
        for contenido in valor:
            _validar_claves_extra(contenido)
    return valor


class CamposAlimento(EsquemaAlimento):
    nombre: str = Field(min_length=1, max_length=200)
    nombre_en: str = Field(min_length=1, max_length=200)
    grupo_smae: str | None = Field(default=None, max_length=80)
    categoria_usda: str | None = Field(default=None, max_length=120)
    fuente: Fuente
    porcion: Porcion
    base_nutrimental: BaseNutrimental = Field(default_factory=BaseNutrimental)
    macronutrientes: Macronutrientes
    lipidos: Lipidos = Field(default_factory=Lipidos)
    vitaminas: Vitaminas = Field(default_factory=Vitaminas)
    minerales: Minerales
    otros: Otros = Field(default_factory=Otros)
    indices: Indices = Field(default_factory=Indices)
    extra: dict[str, object] = Field(default_factory=dict)

    @field_validator("extra")
    @classmethod
    def validar_extra(cls, valor: dict[str, object]) -> dict[str, object]:
        _validar_claves_extra(valor)
        return valor


class AlimentoCrear(CamposAlimento):
    """Entrada del cliente. El propietario, estado y auditoría salen del token."""


class AlimentoActualizar(EsquemaAlimento):
    nombre: str | None = Field(default=None, min_length=1, max_length=200)
    nombre_en: str | None = Field(default=None, min_length=1, max_length=200)
    grupo_smae: str | None = Field(default=None, max_length=80)
    categoria_usda: str | None = Field(default=None, max_length=120)
    porcion: Porcion | None = None
    base_nutrimental: BaseNutrimental | None = None
    macronutrientes: Macronutrientes | None = None
    lipidos: Lipidos | None = None
    vitaminas: Vitaminas | None = None
    minerales: Minerales | None = None
    otros: Otros | None = None
    indices: Indices | None = None
    extra: dict[str, object] | None = None

    @field_validator("extra")
    @classmethod
    def validar_extra(cls, valor: dict[str, object] | None) -> dict[str, object] | None:
        if valor is not None:
            _validar_claves_extra(valor)
        return valor

    @model_validator(mode="after")
    def validar_cambios(self) -> "AlimentoActualizar":
        if not self.model_fields_set:
            raise ValueError("Debes indicar al menos un campo para actualizar")
        if any(
            campo in self.model_fields_set and getattr(self, campo) is None
            for campo in {"nombre", "nombre_en"}
        ):
            raise ValueError("El nombre no puede ser null")
        objetos = {
            "porcion", "base_nutrimental", "macronutrientes", "lipidos",
            "vitaminas", "minerales", "otros", "indices", "extra",
        }
        if any(campo in self.model_fields_set and getattr(self, campo) is None for campo in objetos):
            raise ValueError("Los objetos nutrimentales no pueden ser null")
        return self


class AlimentoDocumento(CamposAlimento):
    propietario_id: str | None
    estado: Literal["activo", "inactivo"] = "activo"
    auditoria: Auditoria


class AlimentoRespuesta(AlimentoDocumento):
    id: str
