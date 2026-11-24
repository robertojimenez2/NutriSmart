"""Reglas puras de laboratorio compartidas por los servicios."""


def fuera_de_referencia(
    valor: float,
    ref_min: float | None,
    ref_max: float | None,
) -> bool:
    """Indica si un valor queda fuera del rango de referencia disponible.

    Si el catálogo no tiene límites, el resultado no se marca (RF15).
    """
    if ref_min is None and ref_max is None:
        return False
    if ref_min is not None and valor < ref_min:
        return True
    if ref_max is not None and valor > ref_max:
        return True
    return False
