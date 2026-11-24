"""Evaluación pura de límites nutrimentales configurables (RF27).

No define valores clínicos ni diagnósticos: solo compara totales calculados
contra los límites que el nutriólogo configure para un paciente. Un total
``None`` significa "sin dato" y nunca se interpreta como cero.
"""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Literal


class Nutrimento(StrEnum):
    energia_kcal = "energia_kcal"
    proteina_g = "proteina_g"
    lipidos_g = "lipidos_g"
    hidratos_carbono_g = "hidratos_carbono_g"
    fibra_g = "fibra_g"
    azucar_g = "azucar_g"
    sodio_mg = "sodio_mg"
    potasio_mg = "potasio_mg"
    fosforo_mg = "fosforo_mg"
    calcio_mg = "calcio_mg"
    hierro_mg = "hierro_mg"
    zinc_mg = "zinc_mg"
    selenio_mcg = "selenio_mcg"
    vitamina_a_mcg_rae = "vitamina_a_mcg_rae"
    vitamina_b1_mg = "vitamina_b1_mg"
    vitamina_b2_mg = "vitamina_b2_mg"
    vitamina_b3_mg = "vitamina_b3_mg"
    vitamina_b5_mg = "vitamina_b5_mg"
    vitamina_b6_mg = "vitamina_b6_mg"
    folato_b9_mcg = "folato_b9_mcg"
    vitamina_b12_mcg = "vitamina_b12_mcg"
    vitamina_c_mg = "vitamina_c_mg"
    vitamina_d_mcg = "vitamina_d_mcg"
    vitamina_e_mg = "vitamina_e_mg"
    vitamina_k_mcg = "vitamina_k_mcg"
    agua_g = "agua_g"
    colesterol_mg = "colesterol_mg"
    ag_saturados_g = "ag_saturados_g"
    ag_monoinsaturados_g = "ag_monoinsaturados_g"
    ag_poliinsaturados_g = "ag_poliinsaturados_g"
    carga_glicemica = "carga_glicemica"
    alcohol_g = "alcohol_g"


NUTRIMENTOS: tuple[Nutrimento, ...] = tuple(Nutrimento)

ETIQUETAS: dict[Nutrimento, str] = {
    Nutrimento.energia_kcal: "Energía",
    Nutrimento.proteina_g: "Proteína",
    Nutrimento.lipidos_g: "Lípidos",
    Nutrimento.hidratos_carbono_g: "Hidratos de carbono",
    Nutrimento.fibra_g: "Fibra",
    Nutrimento.azucar_g: "Azúcar",
    Nutrimento.sodio_mg: "Sodio",
    Nutrimento.potasio_mg: "Potasio",
    Nutrimento.fosforo_mg: "Fósforo",
    Nutrimento.calcio_mg: "Calcio",
    Nutrimento.hierro_mg: "Hierro",
    Nutrimento.zinc_mg: "Zinc",
    Nutrimento.selenio_mcg: "Selenio",
    Nutrimento.vitamina_a_mcg_rae: "Vitamina A",
    Nutrimento.vitamina_b1_mg: "Vitamina B1",
    Nutrimento.vitamina_b2_mg: "Vitamina B2",
    Nutrimento.vitamina_b3_mg: "Vitamina B3",
    Nutrimento.vitamina_b5_mg: "Vitamina B5",
    Nutrimento.vitamina_b6_mg: "Vitamina B6",
    Nutrimento.folato_b9_mcg: "Folato B9",
    Nutrimento.vitamina_b12_mcg: "Vitamina B12",
    Nutrimento.vitamina_c_mg: "Vitamina C",
    Nutrimento.vitamina_d_mcg: "Vitamina D",
    Nutrimento.vitamina_e_mg: "Vitamina E",
    Nutrimento.vitamina_k_mcg: "Vitamina K",
    Nutrimento.agua_g: "Agua",
    Nutrimento.colesterol_mg: "Colesterol",
    Nutrimento.ag_saturados_g: "Ácidos grasos saturados",
    Nutrimento.ag_monoinsaturados_g: "Ácidos grasos monoinsaturados",
    Nutrimento.ag_poliinsaturados_g: "Ácidos grasos poliinsaturados",
    Nutrimento.carga_glicemica: "Carga glucémica",
    Nutrimento.alcohol_g: "Alcohol",
}

UNIDADES: dict[Nutrimento, str] = {
    Nutrimento.energia_kcal: "kcal",
    Nutrimento.proteina_g: "g",
    Nutrimento.lipidos_g: "g",
    Nutrimento.hidratos_carbono_g: "g",
    Nutrimento.fibra_g: "g",
    Nutrimento.azucar_g: "g",
    Nutrimento.sodio_mg: "mg",
    Nutrimento.potasio_mg: "mg",
    Nutrimento.fosforo_mg: "mg",
    Nutrimento.calcio_mg: "mg",
    Nutrimento.hierro_mg: "mg",
    Nutrimento.zinc_mg: "mg",
    Nutrimento.selenio_mcg: "mcg",
    Nutrimento.vitamina_a_mcg_rae: "mcg RAE",
    Nutrimento.vitamina_b1_mg: "mg",
    Nutrimento.vitamina_b2_mg: "mg",
    Nutrimento.vitamina_b3_mg: "mg",
    Nutrimento.vitamina_b5_mg: "mg",
    Nutrimento.vitamina_b6_mg: "mg",
    Nutrimento.folato_b9_mcg: "mcg",
    Nutrimento.vitamina_b12_mcg: "mcg",
    Nutrimento.vitamina_c_mg: "mg",
    Nutrimento.vitamina_d_mcg: "mcg",
    Nutrimento.vitamina_e_mg: "mg",
    Nutrimento.vitamina_k_mcg: "mcg",
    Nutrimento.agua_g: "g",
    Nutrimento.colesterol_mg: "mg",
    Nutrimento.ag_saturados_g: "g",
    Nutrimento.ag_monoinsaturados_g: "g",
    Nutrimento.ag_poliinsaturados_g: "g",
    Nutrimento.carga_glicemica: "",
    Nutrimento.alcohol_g: "g",
}

EstadoLimite = Literal["cumple", "bajo", "alto", "sin_dato"]


@dataclass(frozen=True)
class LimiteNutrimental:
    nutrimento: Nutrimento
    minimo: float | None
    maximo: float | None
    estricta: bool = False


@dataclass(frozen=True)
class HallazgoLimite:
    nutrimento: Nutrimento
    valor: float | None
    minimo: float | None
    maximo: float | None
    estricta: bool
    estado: EstadoLimite
    mensaje: str


@dataclass(frozen=True)
class EvaluacionLimites:
    hallazgos: list[HallazgoLimite]

    @property
    def cumple(self) -> bool:
        return all(hallazgo.estado == "cumple" for hallazgo in self.hallazgos)

    @property
    def bloqueada(self) -> bool:
        return any(
            hallazgo.estricta and hallazgo.estado != "cumple"
            for hallazgo in self.hallazgos
        )

    @property
    def incumplidas(self) -> int:
        return sum(
            hallazgo.estado in {"bajo", "alto"} for hallazgo in self.hallazgos
        )

    @property
    def no_verificables(self) -> int:
        return sum(hallazgo.estado == "sin_dato" for hallazgo in self.hallazgos)


def _numero(valor: float) -> str:
    return f"{valor:.2f}".rstrip("0").rstrip(".")


def _con_unidad(nutrimento: Nutrimento, valor: float) -> str:
    unidad = UNIDADES[nutrimento]
    return f"{_numero(valor)} {unidad}".strip()


def evaluar_limites(
    totales: Mapping[str, float | None],
    limites: Iterable[LimiteNutrimental],
) -> EvaluacionLimites:
    """Compara los totales contra los límites, sin redondear ni inventar datos."""
    hallazgos: list[HallazgoLimite] = []
    for limite in limites:
        if limite.minimo is None and limite.maximo is None:
            raise ValueError("Cada límite requiere un mínimo o un máximo")
        if (
            limite.minimo is not None
            and limite.maximo is not None
            and limite.minimo > limite.maximo
        ):
            raise ValueError("El mínimo no puede ser mayor que el máximo")

        etiqueta = ETIQUETAS[limite.nutrimento]
        valor = totales.get(limite.nutrimento.value)
        estado: EstadoLimite
        if valor is None:
            estado = "sin_dato"
            mensaje = (
                f"{etiqueta}: no hay dato suficiente para verificar el límite."
            )
        elif limite.minimo is not None and valor < limite.minimo:
            estado = "bajo"
            mensaje = (
                f"{etiqueta}: {_con_unidad(limite.nutrimento, valor)} está por "
                f"debajo del mínimo de "
                f"{_con_unidad(limite.nutrimento, limite.minimo)}."
            )
        elif limite.maximo is not None and valor > limite.maximo:
            estado = "alto"
            mensaje = (
                f"{etiqueta}: {_con_unidad(limite.nutrimento, valor)} supera el "
                f"máximo de {_con_unidad(limite.nutrimento, limite.maximo)}."
            )
        else:
            estado = "cumple"
            mensaje = f"{etiqueta}: dentro del rango configurado."

        hallazgos.append(
            HallazgoLimite(
                nutrimento=limite.nutrimento,
                valor=valor,
                minimo=limite.minimo,
                maximo=limite.maximo,
                estricta=limite.estricta,
                estado=estado,
                mensaje=mensaje,
            )
        )
    return EvaluacionLimites(hallazgos=hallazgos)
