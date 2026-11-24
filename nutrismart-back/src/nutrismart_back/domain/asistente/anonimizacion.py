"""Anonimización de texto libre antes de enviarlo a un proveedor LLM (RNF13).

No sustituye identificadores estructurados del contexto clínico: esos se
construyen por lista blanca. Esta función cubre el texto que escribe la
nutrióloga y la respuesta del modelo.
"""
import re

_RE_CORREO = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_RE_TELEFONO = re.compile(
    r"(?<!\d)(?:\+?52[\s.-]?)?(?:\d[\s.-]?){9}\d(?!\d)"
)


def identificadores_de_paciente(
    *,
    nombre: str,
    apellidos: str,
    correo: str,
    telefono: str | None,
) -> tuple[str, ...]:
    valores = [
        f"{nombre} {apellidos}",
        f"{apellidos} {nombre}",
        nombre,
        apellidos,
        correo,
        telefono or "",
    ]
    unicos: dict[str, str] = {}
    for valor in valores:
        limpio = valor.strip()
        if len(limpio) >= 2:
            unicos.setdefault(limpio.casefold(), limpio)
    return tuple(sorted(unicos.values(), key=len, reverse=True))


def anonimizar(texto: str, identificadores: tuple[str, ...] | list[str]) -> str:
    """Reemplaza nombres, correo y teléfono por marcadores estables."""
    resultado = _RE_CORREO.sub("[correo]", texto)
    resultado = _RE_TELEFONO.sub("[teléfono]", resultado)
    for valor in sorted(set(identificadores), key=len, reverse=True):
        limpio = valor.strip()
        if len(limpio) < 2:
            continue
        patron = re.compile(
            rf"(?<!\w){re.escape(limpio)}(?!\w)", flags=re.IGNORECASE
        )
        resultado = patron.sub("[paciente]", resultado)
    return resultado
