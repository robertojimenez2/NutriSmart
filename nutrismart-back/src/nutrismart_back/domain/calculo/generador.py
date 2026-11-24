"""Generación automática de un menú diario a partir de alimentos elegidos.

Lógica pura: no conoce FastAPI, SQLAlchemy, MongoDB ni restricciones clínicas
codificadas. El nutriólogo define el objetivo energético, los macros y los
alimentos candidatos; este módulo solo propone porciones para acercarse a ese
objetivo. ``None`` sigue significando "sin dato" y nunca se convierte en cero
para el cálculo oficial.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
import random

CLAVES_OBJETIVO = (
    "energia_kcal",
    "proteina_g",
    "lipidos_g",
    "hidratos_carbono_g",
)


@dataclass(frozen=True)
class AlimentoGenerable:
    alimento_id: str
    nombre: str
    por_100g: Mapping[str, float | None]


@dataclass(frozen=True)
class ComidaObjetivo:
    nombre: str
    porcentaje_energia: float


@dataclass(frozen=True)
class ObjetivoDiario:
    energia_kcal: float
    proteina_g: float | None = None
    lipidos_g: float | None = None
    hidratos_carbono_g: float | None = None


@dataclass(frozen=True)
class IngredienteGenerado:
    alimento_id: str
    nombre: str
    peso_g: float
    por_100g: Mapping[str, float | None]


@dataclass(frozen=True)
class PlatilloGenerado:
    nombre: str
    ingredientes: list[IngredienteGenerado]


@dataclass(frozen=True)
class ComidaGenerada:
    nombre: str
    platillos: list[PlatilloGenerado]


@dataclass(frozen=True)
class MenuGenerado:
    comidas: list[ComidaGenerada]
    error_objetivo: float


def generar_intento(
    alimentos: Sequence[AlimentoGenerable],
    comidas: Sequence[ComidaObjetivo],
    objetivo: ObjetivoDiario,
    *,
    rng: random.Random,
    alimentos_por_comida: int,
    peso_min_g: float,
    peso_max_g: float,
    nutrimentos_requeridos: Iterable[str] = (),
) -> MenuGenerado:
    """Propone un menú diario. El servicio decide qué intento conservar."""
    activo = _objetivo_activo(objetivo)
    requeridos = set(activo) | set(nutrimentos_requeridos)
    disponibles = [
        alimento
        for alimento in alimentos
        if all(alimento.por_100g.get(clave) is not None for clave in requeridos)
    ]
    if len(disponibles) < 2:
        raise ValueError(
            "Se necesitan al menos dos alimentos con datos completos para el "
            "objetivo y las restricciones estrictas."
        )
    if not comidas:
        raise ValueError("Debes indicar al menos una comida.")
    if abs(sum(comida.porcentaje_energia for comida in comidas) - 100) > 0.1:
        raise ValueError("Los porcentajes de energía deben sumar 100.")
    if peso_min_g <= 0 or peso_max_g < peso_min_g:
        raise ValueError("El rango de peso de los ingredientes no es válido.")

    deck = list(disponibles)
    rng.shuffle(deck)
    posicion = 0
    tamano = min(max(1, alimentos_por_comida), len(deck))
    generadas: list[ComidaGenerada] = []
    error_total = 0.0

    for comida in comidas:
        elegidos: list[AlimentoGenerable] = []
        while len(elegidos) < tamano:
            if posicion >= len(deck):
                rng.shuffle(deck)
                posicion = 0
            elegidos.append(deck[posicion])
            posicion += 1

        objetivo_comida = {
            clave: valor * comida.porcentaje_energia / 100
            for clave, valor in activo.items()
        }
        pesos = _resolver_pesos(
            elegidos,
            objetivo_comida,
            peso_min_g=peso_min_g,
            peso_max_g=peso_max_g,
        )
        error_total += _error_objetivo(elegidos, pesos, objetivo_comida)
        generadas.append(
            ComidaGenerada(
                nombre=comida.nombre,
                platillos=[
                    PlatilloGenerado(
                        nombre="Platillo principal",
                        ingredientes=[
                            IngredienteGenerado(
                                alimento_id=alimento.alimento_id,
                                nombre=alimento.nombre,
                                peso_g=peso,
                                por_100g=alimento.por_100g,
                            )
                            for alimento, peso in zip(elegidos, pesos, strict=True)
                        ],
                    )
                ],
            )
        )

    return MenuGenerado(comidas=generadas, error_objetivo=error_total)


def _objetivo_activo(objetivo: ObjetivoDiario) -> dict[str, float]:
    activo = {"energia_kcal": objetivo.energia_kcal}
    if objetivo.proteina_g is not None:
        activo["proteina_g"] = objetivo.proteina_g
    if objetivo.lipidos_g is not None:
        activo["lipidos_g"] = objetivo.lipidos_g
    if objetivo.hidratos_carbono_g is not None:
        activo["hidratos_carbono_g"] = objetivo.hidratos_carbono_g
    return activo


def _resolver_pesos(
    alimentos: Sequence[AlimentoGenerable],
    objetivo: Mapping[str, float],
    *,
    peso_min_g: float,
    peso_max_g: float,
) -> list[float]:
    claves = tuple(objetivo)
    escalas = {clave: max(abs(objetivo[clave]), 1.0) for clave in claves}
    coeficientes = [
        {
            clave: float(alimento.por_100g[clave] or 0.0) / 100
            for clave in claves
        }
        for alimento in alimentos
    ]
    densidad_energetica = sum(
        coeficiente["energia_kcal"] for coeficiente in coeficientes
    )
    inicial = (
        objetivo["energia_kcal"] / densidad_energetica
        if densidad_energetica > 0
        else peso_min_g
    )
    pesos = [
        min(max(inicial, peso_min_g), peso_max_g) for _ in coeficientes
    ]

    for _ in range(120):
        mayor_cambio = 0.0
        for indice, coeficiente in enumerate(coeficientes):
            numerador = 0.0
            denominador = 0.0
            for clave in claves:
                residual = objetivo[clave] - sum(
                    pesos[otro] * coeficientes[otro][clave]
                    for otro in range(len(pesos))
                    if otro != indice
                )
                escala = escalas[clave]
                valor = coeficiente[clave]
                numerador += valor * residual / (escala * escala)
                denominador += valor * valor / (escala * escala)
            nuevo = (
                min(max(numerador / denominador, peso_min_g), peso_max_g)
                if denominador > 1e-12
                else peso_min_g
            )
            mayor_cambio = max(mayor_cambio, abs(nuevo - pesos[indice]))
            pesos[indice] = nuevo
        if mayor_cambio < 0.01:
            break

    return [round(min(max(peso, peso_min_g), peso_max_g), 1) for peso in pesos]


def _error_objetivo(
    alimentos: Sequence[AlimentoGenerable],
    pesos: Sequence[float],
    objetivo: Mapping[str, float],
) -> float:
    error = 0.0
    for clave, esperado in objetivo.items():
        actual = sum(
            peso * float(alimento.por_100g[clave] or 0.0) / 100
            for alimento, peso in zip(alimentos, pesos, strict=True)
        )
        escala = max(abs(esperado), 1.0)
        error += ((actual - esperado) / escala) ** 2
    return error
