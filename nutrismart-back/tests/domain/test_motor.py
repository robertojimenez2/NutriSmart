"""Casos puros de cálculo nutrimental."""
from nutrismart_back.domain.calculo.motor import aporte_porcion, sumar


def test_aporte_porcion_escala_desde_cien_gramos():
    assert aporte_porcion({"proteina_g": 10, "potasio_mg": None}, 50) == {
        "proteina_g": 5,
        "potasio_mg": None,
    }


def test_null_no_se_suma_como_cero_y_genera_advertencia_critica():
    resultado = sumar([{"proteina_g": None, "potasio_mg": 0}])
    assert resultado.totales == {"proteina_g": None, "potasio_mg": 0.0}
    assert resultado.incompletos == {"proteina_g"}
    assert len(resultado.advertencias) == 1


def test_total_con_dato_y_faltante_conserva_parcial_y_lo_marca_incompleto():
    resultado = sumar(
        [{"proteina_g": 2.5}, {"proteina_g": None}, {"proteina_g": 1.5}]
    )
    assert resultado.totales["proteina_g"] == 4
    assert "proteina_g" in resultado.incompletos
