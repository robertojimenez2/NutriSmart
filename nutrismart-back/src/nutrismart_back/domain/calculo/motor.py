"""Motor de cálculo nutrimental. LÓGICA PURA: no importa FastAPI, SQLAlchemy, Mongo ni models/.

Reglas:
- Los valores del alimento están por 100 g; el aporte de una porción es valor * peso_g / 100.
- None significa "sin dato" y NUNCA se trata como 0.
- Si un nutrimento crítico queda sin dato en algún ingrediente, el total de ese nutrimento
  se marca como incompleto y se emite una advertencia.
"""
from dataclasses import dataclass, field

Nutrimentos = dict[str, float | None]

CRITICOS = ("proteina_g", "potasio_mg", "fosforo_mg", "sodio_mg")


@dataclass
class Resultado:
    totales: dict[str, float | None] = field(default_factory=dict)
    incompletos: set[str] = field(default_factory=set)
    advertencias: list[str] = field(default_factory=list)


def aporte_porcion(por_100g: Nutrimentos, peso_g: float) -> Nutrimentos:
    """Aporte de una porción de peso_g gramos. Conserva None donde no hay dato."""
    if peso_g < 0:
        raise ValueError("El peso no puede ser negativo")
    return {k: (None if v is None else v * peso_g / 100) for k, v in por_100g.items()}


def sumar(aportes: list[Nutrimentos]) -> Resultado:
    """Suma aportes. Un None no se suma como 0: marca el nutrimento como incompleto."""
    res = Resultado()
    for aporte in aportes:
        for clave, valor in aporte.items():
            if valor is None:
                res.incompletos.add(clave)
                continue
            actual = res.totales.get(clave)
            res.totales[clave] = valor if actual is None else actual + valor
    for clave in res.incompletos:
        res.totales.setdefault(clave, None)
    for clave in sorted(res.incompletos):
        if clave in CRITICOS:
            res.advertencias.append(
                f"Total de {clave} incompleto: hay alimentos sin dato en este nutrimento."
            )
    return res
