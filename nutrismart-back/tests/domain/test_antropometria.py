"""Pruebas de la función pura de IMC (casos conocidos y exactos)."""
import pytest

from nutrismart_back.domain.calculo.antropometria import calcular_imc


@pytest.mark.parametrize(
    ("peso_kg", "talla_cm", "imc_esperado"),
    [
        (72.25, 170, 25.0),   # sobrepeso (OMS): 1.70 m² × 25
        (76.8, 160, 30.0),    # obesidad (OMS): 1.60 m² × 30
        (45.0, 150, 20.0),    # normopeso exacto: 1.50 m² × 20
        (90.0, 150, 40.0),    # obesidad clase III: 1.50 m² × 40
        (1.0, 100, 1.0),
    ],
    ids=["25-sobrepeso", "30-obesidad", "22.67-normopeso", "40-obesidad-3", "imc-1"],
)
def test_imc_casos_conocidos(peso_kg: float, talla_cm: float, imc_esperado: float):
    assert calcular_imc(peso_kg, talla_cm) == pytest.approx(imc_esperado, abs=0.001)


def test_imc_responde_valor_exacto_sin_redondeo():
    # 70 kg y 1.70 m → 70 / 2.89, valor exacto sin redondear
    assert calcular_imc(70, 170) == pytest.approx(70 / 2.89)


@pytest.mark.parametrize(
    ("peso", "talla"),
    [(0, 170), (-1, 170), (70, 0), (70, -5)],
    ids=["peso-cero", "peso-negativo", "talla-cero", "talla-negativa"],
)
def test_imc_rechaza_valores_dominio_invalido(peso: float, talla: float):
    with pytest.raises(ValueError):
        calcular_imc(peso, talla)
