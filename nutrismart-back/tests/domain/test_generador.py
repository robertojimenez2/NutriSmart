"""Generación automática pura de menús diarios (RF27)."""
from random import Random

import pytest

from nutrismart_back.domain.calculo.generador import (
    AlimentoGenerable,
    ComidaObjetivo,
    ObjetivoDiario,
    generar_intento,
)


def _alimento(
    alimento_id: str,
    *,
    energia: float = 360,
    proteina: float | None = 7,
    lipidos: float | None = 3,
    hidratos: float | None = 76,
) -> AlimentoGenerable:
    return AlimentoGenerable(
        alimento_id=alimento_id,
        nombre=f"Alimento {alimento_id}",
        por_100g={
            "energia_kcal": energia,
            "proteina_g": proteina,
            "lipidos_g": lipidos,
            "hidratos_carbono_g": hidratos,
        },
    )


def test_genera_ingredientes_por_comida_dentro_del_rango():
    resultado = generar_intento(
        [_alimento("a"), _alimento("b")],
        [ComidaObjetivo("Desayuno", 50), ComidaObjetivo("Comida", 50)],
        ObjetivoDiario(energia_kcal=360),
        rng=Random(7),
        alimentos_por_comida=1,
        peso_min_g=20,
        peso_max_g=300,
    )

    assert [comida.nombre for comida in resultado.comidas] == [
        "Desayuno",
        "Comida",
    ]
    pesos = [
        ingrediente.peso_g
        for comida in resultado.comidas
        for platillo in comida.platillos
        for ingrediente in platillo.ingredientes
    ]
    assert len(pesos) == 2
    assert all(20 <= peso <= 300 for peso in pesos)
    assert resultado.error_objetivo >= 0


def test_aproxima_energia_con_porciones_ajustadas():
    resultado = generar_intento(
        [_alimento("a", energia=200), _alimento("b", energia=100)],
        [ComidaObjetivo("Comida", 100)],
        ObjetivoDiario(energia_kcal=300),
        rng=Random(11),
        alimentos_por_comida=2,
        peso_min_g=10,
        peso_max_g=500,
    )
    ingredientes = resultado.comidas[0].platillos[0].ingredientes
    energia = sum(
        ingrediente.peso_g * ingrediente.por_100g["energia_kcal"] / 100
        for ingrediente in ingredientes
    )

    assert set(item.alimento_id for item in ingredientes) == {"a", "b"}
    assert energia == pytest.approx(300, abs=15)
    assert resultado.error_objetivo < 0.02


def test_exige_dos_alimentos_con_datos_para_objetivo_y_restricciones():
    incompleto = _alimento("incompleto", proteina=None)
    with pytest.raises(ValueError, match="al menos dos alimentos"):
        generar_intento(
            [incompleto],
            [ComidaObjetivo("Comida", 100)],
            ObjetivoDiario(energia_kcal=300, proteina_g=20),
            rng=Random(1),
            alimentos_por_comida=1,
            peso_min_g=10,
            peso_max_g=500,
        )


def test_filtra_alimentos_sin_datos_de_restricciones_estrictas():
    primero = _alimento("primero")
    segundo = _alimento("segundo")
    sin_sodio = _alimento("sin-sodio")
    primero.por_100g["sodio_mg"] = 5
    segundo.por_100g["sodio_mg"] = 8
    sin_sodio.por_100g["sodio_mg"] = None
    resultado = generar_intento(
        [primero, segundo, sin_sodio],
        [ComidaObjetivo("Comida", 100)],
        ObjetivoDiario(energia_kcal=300),
        rng=Random(3),
        alimentos_por_comida=3,
        peso_min_g=10,
        peso_max_g=500,
        nutrimentos_requeridos={"sodio_mg"},
    )

    ingredientes = resultado.comidas[0].platillos[0].ingredientes
    assert {ingrediente.alimento_id for ingrediente in ingredientes} == {
        "primero",
        "segundo",
    }


def test_rechaza_porcentajes_de_energia_que_no_suman_cien():
    with pytest.raises(ValueError, match="porcentajes"):
        generar_intento(
            [_alimento("a"), _alimento("b")],
            [ComidaObjetivo("Desayuno", 60), ComidaObjetivo("Comida", 30)],
            ObjetivoDiario(energia_kcal=300),
            rng=Random(1),
            alimentos_por_comida=1,
            peso_min_g=10,
            peso_max_g=500,
        )
