"""Evaluación pura de límites nutrimentales configurables."""
import pytest

from nutrismart_back.domain.calculo.restricciones import (
    LimiteNutrimental,
    Nutrimento,
    evaluar_limites,
)


def _limite(
    nutrimento: Nutrimento = Nutrimento.sodio_mg,
    *,
    minimo: float | None = None,
    maximo: float | None = None,
    estricta: bool = False,
) -> LimiteNutrimental:
    return LimiteNutrimental(
        nutrimento=nutrimento,
        minimo=minimo,
        maximo=maximo,
        estricta=estricta,
    )


def test_sin_restricciones_cumple():
    evaluacion = evaluar_limites({"sodio_mg": 10}, [])
    assert evaluacion.cumple is True
    assert evaluacion.bloqueada is False
    assert evaluacion.hallazgos == []


def test_limites_son_inclusivos():
    evaluacion = evaluar_limites(
        {"sodio_mg": 10},
        [_limite(minimo=10, maximo=10)],
    )
    assert evaluacion.cumple is True
    assert evaluacion.hallazgos[0].estado == "cumple"


def test_valor_bajo_el_minimo_y_alto_del_maximo():
    bajo = evaluar_limites(
        {"proteina_g": 2}, [_limite(Nutrimento.proteina_g, minimo=3)]
    )
    alto = evaluar_limites(
        {"sodio_mg": 20}, [_limite(maximo=10)]
    )
    assert bajo.hallazgos[0].estado == "bajo"
    assert bajo.incumplidas == 1
    assert alto.hallazgos[0].estado == "alto"
    assert "supera el máximo" in alto.hallazgos[0].mensaje


def test_restriccion_estricta_bloquea_pero_la_advertencia_no():
    estricta = evaluar_limites(
        {"sodio_mg": 20},
        [_limite(maximo=10, estricta=True)],
    )
    advertencia = evaluar_limites(
        {"sodio_mg": 20},
        [_limite(maximo=10, estricta=False)],
    )
    assert estricta.cumple is False
    assert estricta.bloqueada is True
    assert advertencia.cumple is False
    assert advertencia.bloqueada is False


def test_sin_dato_no_se_convierte_en_cero_y_estricta_bloquea():
    evaluacion = evaluar_limites(
        {"potasio_mg": None},
        [_limite(Nutrimento.potasio_mg, maximo=100, estricta=True)],
    )
    hallazgo = evaluacion.hallazgos[0]
    assert hallazgo.valor is None
    assert hallazgo.estado == "sin_dato"
    assert evaluacion.no_verificables == 1
    assert evaluacion.cumple is False
    assert evaluacion.bloqueada is True


def test_limite_sin_rango_o_invertido_es_error_de_programacion():
    with pytest.raises(ValueError):
        evaluar_limites({"sodio_mg": 10}, [_limite()])
    with pytest.raises(ValueError):
        evaluar_limites(
            {"sodio_mg": 10},
            [_limite(minimo=10, maximo=1)],
        )
