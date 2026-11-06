"""Pruebas unitarias de los adaptadores de correo, sin red ni SMTP real."""
import smtplib

import pytest

from nutrismart_back.core.config import settings
from nutrismart_back.services.email import ConsolaEmailSender, SmtpEmailSender


class _SmtpFalso:
    def __init__(self, *args, **kwargs) -> None:
        self.args = args
        self.kwargs = kwargs
        self.iniciado_tls = False
        self.credenciales: tuple[str, str] | None = None
        self.enviados: list[object] = []

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def starttls(self) -> None:
        self.iniciado_tls = True

    def login(self, usuario: str, contrasena: str) -> None:
        self.credenciales = (usuario, contrasena)

    def send_message(self, mensaje) -> None:
        self.enviados.append(mensaje)


async def test_consola_imprime_enlace_sin_fallar(capsys):
    await ConsolaEmailSender().enviar_recuperacion(
        "persona@test.mx", "http://front/restablecer?token=abc"
    )
    salida = capsys.readouterr().out
    assert "persona@test.mx" in salida
    assert "token=abc" in salida


async def test_smtp_exige_host_y_remitente(monkeypatch):
    monkeypatch.setattr(settings, "smtp_host", None)
    monkeypatch.setattr(settings, "smtp_remitente", None)
    with pytest.raises(RuntimeError):
        await SmtpEmailSender().enviar_recuperacion(
            "persona@test.mx", "http://front/restablecer?token=abc"
        )


async def test_smtp_envia_con_tls_y_credenciales(monkeypatch):
    enviados: list[_SmtpFalso] = []

    def fabrica(*args, **kwargs):
        instancia = _SmtpFalso(*args, **kwargs)
        enviados.append(instancia)
        return instancia

    monkeypatch.setattr(smtplib, "SMTP", fabrica)
    monkeypatch.setattr(settings, "smtp_host", "smtp.test.mx")
    monkeypatch.setattr(settings, "smtp_port", 587)
    monkeypatch.setattr(settings, "smtp_usuario", "usuario")
    monkeypatch.setattr(settings, "smtp_contrasena", "secreto")
    monkeypatch.setattr(settings, "smtp_remitente", "no-reply@test.mx")
    monkeypatch.setattr(settings, "smtp_tls", True)

    await SmtpEmailSender().enviar_recuperacion(
        "persona@test.mx", "http://front/restablecer?token=abc"
    )

    assert len(enviados) == 1
    assert enviados[0].args == ("smtp.test.mx", 587)
    assert enviados[0].iniciado_tls is True
    assert enviados[0].credenciales == ("usuario", "secreto")
    assert len(enviados[0].enviados) == 1
    mensaje = enviados[0].enviados[0]
    assert mensaje["To"] == "persona@test.mx"
    assert "token=abc" in mensaje.get_content()


async def test_smtp_traduce_error_de_red_sin_exponer_secretos(monkeypatch):
    def fabrica(*args, **kwargs):
        raise OSError("fallo de red")

    monkeypatch.setattr(smtplib, "SMTP", fabrica)
    monkeypatch.setattr(settings, "smtp_host", "smtp.test.mx")
    monkeypatch.setattr(settings, "smtp_remitente", "no-reply@test.mx")

    with pytest.raises(RuntimeError, match="No se pudo enviar"):
        await SmtpEmailSender().enviar_recuperacion(
            "persona@test.mx", "http://front/restablecer?token=abc"
        )
