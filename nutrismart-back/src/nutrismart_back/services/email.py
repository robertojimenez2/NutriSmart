"""Adaptadores para enviar correos transaccionales sin registrar tokens."""
import asyncio
import smtplib
from email.message import EmailMessage
from typing import Protocol

from nutrismart_back.core.config import settings


class EmailSender(Protocol):
    async def enviar_recuperacion(self, destinatario: str, enlace: str) -> None: ...


class ConsolaEmailSender:
    async def enviar_recuperacion(self, destinatario: str, enlace: str) -> None:
        print(
            "Correo de recuperación de NutriSmart\n"
            f"Para: {destinatario}\n"
            "Si solicitaste restablecer tu contraseña, abre este enlace:\n"
            f"{enlace}\n"
            "Si no solicitaste el cambio, ignora este mensaje."
        )


class SmtpEmailSender:
    async def enviar_recuperacion(self, destinatario: str, enlace: str) -> None:
        host = settings.smtp_host
        remitente = settings.smtp_remitente
        if not host or not remitente:
            raise RuntimeError("SMTP_HOST y SMTP_REMITENTE son obligatorios")

        mensaje = EmailMessage()
        mensaje["Subject"] = "Restablece tu contraseña de NutriSmart"
        mensaje["From"] = remitente
        mensaje["To"] = destinatario
        mensaje.set_content(
            "Recibimos una solicitud para restablecer tu contraseña de NutriSmart.\n\n"
            f"Abre este enlace para continuar: {enlace}\n\n"
            "El enlace es de un solo uso y vence en "
            f"{settings.recuperacion_token_minutos} minutos. "
            "Si no solicitaste el cambio, ignora este mensaje."
        )

        try:
            await asyncio.to_thread(self._enviar, mensaje, host)
        except (OSError, smtplib.SMTPException):
            raise RuntimeError("No se pudo enviar el correo de recuperación") from None

    @staticmethod
    def _enviar(mensaje: EmailMessage, host: str) -> None:
        with smtplib.SMTP(
            host,
            settings.smtp_port,
            timeout=10,
        ) as servidor:
            if settings.smtp_tls:
                servidor.starttls()
            if settings.smtp_usuario and settings.smtp_contrasena:
                servidor.login(settings.smtp_usuario, settings.smtp_contrasena)
            servidor.send_message(mensaje)
