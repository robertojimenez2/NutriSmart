"""Cálculos antropométricos: LÓGICA PURA, sin FastAPI, SQLAlchemy ni models/.

El IMC nunca se almacena; se calcula en el momento para que no quede
desincronizado si el peso o la talla se corrigen (RF14).
"""


def calcular_imc(peso_kg: float, talla_cm: float) -> float:
    """IMC = peso en kg / (talla en metros al cuadrado).

    Devuelve el valor exacto; el redondeo de presentación es tarea de la
    interfaz, no del motor (no alterar resultados clínicos).
    """
    if peso_kg <= 0:
        raise ValueError("El peso debe ser mayor que cero")
    if talla_cm <= 0:
        raise ValueError("La talla debe ser mayor que cero")
    return peso_kg / (talla_cm / 100) ** 2
