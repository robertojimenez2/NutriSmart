"""Excepciones de dominio. Los servicios no conocen detalles HTTP."""
from typing import ClassVar


class NutriSmartError(Exception):
    status_code: ClassVar[int] = 400

    def __init__(self, mensaje: str, *, retry_after: int | None = None) -> None:
        self.mensaje = mensaje
        self.retry_after = retry_after
        super().__init__(mensaje)


class NoAutorizado(NutriSmartError):
    status_code = 401


class Prohibido(NutriSmartError):
    status_code = 403


class NoEncontrado(NutriSmartError):
    status_code = 404


class Conflicto(NutriSmartError):
    status_code = 409


class ServicioNoDisponible(NutriSmartError):
    status_code = 503


class DemasiadosIntentos(NutriSmartError):
    status_code = 429


class Validacion(NutriSmartError):
    status_code = 422
