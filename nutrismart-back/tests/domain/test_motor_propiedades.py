"""Propiedades deterministas del motor; no son validación clínica."""
from itertools import permutations

from nutrismart_back.domain.calculo.motor import aporte_porcion, sumar


def test_suma_no_depende_del_orden_de_aportes():
    aportes = [
        {"proteina_g": 1.5, "potasio_mg": 10.0},
        {"proteina_g": 2.5, "potasio_mg": 20.0},
        {"proteina_g": 4.0, "potasio_mg": 30.0},
    ]
    resultados = [
        sumar(list(orden)).totales for orden in permutations(aportes)
    ]
    assert all(resultado == resultados[0] for resultado in resultados)


def test_duplicar_peso_duplica_aportes_conocidos():
    por_100g = {"proteina_g": 7.0, "potasio_mg": 100.0, "fosforo_mg": None}
    aporte = aporte_porcion(por_100g, 75)
    duplicado = aporte_porcion(por_100g, 150)
    for nutrimento in ("proteina_g", "potasio_mg"):
        assert duplicado[nutrimento] == 2 * aporte[nutrimento]
    assert duplicado["fosforo_mg"] is None


def test_null_no_se_convierte_en_cero_aunque_haya_un_cero_real():
    resultado = sumar(
        [{"potasio_mg": None}, {"potasio_mg": 0.0}]
    )
    assert resultado.totales["potasio_mg"] == 0.0
    assert "potasio_mg" in resultado.incompletos


def test_calculo_es_determinista():
    aportes = [
        aporte_porcion({"proteina_g": 3.0, "sodio_mg": None}, 25),
        aporte_porcion({"proteina_g": 2.0, "sodio_mg": 4.0}, 80),
    ]
    primero = sumar(aportes)
    segundo = sumar(aportes)
    assert primero.totales == segundo.totales
    assert primero.incompletos == segundo.incompletos
    assert primero.advertencias == segundo.advertencias
