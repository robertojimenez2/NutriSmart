"""Configuración por variables de entorno. Nunca poner secretos en el código."""
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"

    postgres_url: str = "postgresql+asyncpg://nutrismart:nutrismart@localhost:5432/nutrismart"
    mongo_url: str = "mongodb://localhost:27017"
    mongo_db: str = "nutrismart"
    jwt_secret: str = "cambia-esto-en-produccion-minimo-32-bytes"
    jwt_access_minutes: int = Field(default=15, gt=0)
    jwt_refresh_days: int = Field(default=7, gt=0)
    invitacion_dias: int = Field(default=7, gt=0)
    recuperacion_token_minutos: int = Field(default=30, gt=0)
    recuperacion_email_max_intentos: int = Field(default=3, gt=0)
    recuperacion_ip_max_intentos: int = Field(default=10, gt=0)
    recuperacion_canjes_ip_max_intentos: int = Field(default=10, gt=0)
    recuperacion_ventana_segundos: int = Field(default=3600, gt=0)
    frontend_url: str | None = None
    email_sender: Literal["consola", "smtp"] = "consola"
    smtp_host: str | None = None
    smtp_port: int = Field(default=587, gt=0, le=65535)
    smtp_usuario: str | None = None
    smtp_contrasena: str | None = None
    smtp_remitente: str | None = None
    smtp_tls: bool = True
    request_body_max_bytes: int = Field(default=1_048_576, gt=0)
    aviso_privacidad_version: str | None = None
    aviso_privacidad_texto: str | None = None
    aviso_privacidad_demo: bool = False
    auth_login_ip_max_attempts: int = Field(default=30, gt=0)
    auth_login_failure_max_attempts: int = Field(default=5, gt=0)
    auth_login_window_seconds: int = Field(default=900, gt=0)
    auth_login_lock_seconds: int = Field(default=900, gt=0)
    cors_origins: list[str] = ["http://localhost:3000"]

    def validar_inicio(self) -> None:
        """Falla al arrancar si la configuración operativa es inconsistente."""
        postgres = urlsplit(self.postgres_url)
        if postgres.scheme != "postgresql+asyncpg":
            raise ValueError(
                "POSTGRES_URL debe usar el esquema asíncrono postgresql+asyncpg"
            )
        if not postgres.hostname or not postgres.path.strip("/"):
            raise ValueError("POSTGRES_URL debe incluir host y nombre de base")

        mongo = urlsplit(self.mongo_url)
        if mongo.scheme not in {"mongodb", "mongodb+srv"} or not mongo.hostname:
            raise ValueError("MONGO_URL debe ser una URI válida de MongoDB")
        if not self.mongo_db.strip():
            raise ValueError("MONGO_DB no puede estar vacío")
        if len(self.jwt_secret.encode("utf-8")) < 32:
            raise ValueError("JWT_SECRET debe tener al menos 32 bytes")
        # Este valor de ejemplo se rechaza al arrancar en producción.
        if self.app_env == "production" and (
            self.jwt_secret == "cambia-esto-en-produccion-minimo-32-bytes"  # nosec B105
        ):
            raise ValueError("JWT_SECRET debe cambiarse antes de producción")
        if self.app_env == "production" and (
            not self.aviso_privacidad_version or not self.aviso_privacidad_texto
        ):
            raise ValueError(
                "El aviso de privacidad aprobado es obligatorio en producción"
            )
        if self.app_env == "production" and (
            self.aviso_privacidad_demo
            or "sin valor legal" in (self.aviso_privacidad_texto or "").casefold()
        ):
            raise ValueError(
                "Un aviso de demostración no puede usarse en producción"
            )
        if bool(self.aviso_privacidad_version) != bool(self.aviso_privacidad_texto):
            raise ValueError(
                "AVISO_PRIVACIDAD_VERSION y AVISO_PRIVACIDAD_TEXTO deben "
                "configurarse juntos"
            )
        if self.app_env == "production" and "*" in self.cors_origins:
            raise ValueError("CORS_ORIGINS no puede contener * en producción")
        if self.app_env == "production":
            if self.email_sender != "smtp":
                raise ValueError("EMAIL_SENDER debe ser smtp en producción")
            if not all(
                (
                    self.smtp_host,
                    self.smtp_remitente,
                    self.frontend_url,
                )
            ):
                raise ValueError(
                    "SMTP_HOST, SMTP_REMITENTE y FRONTEND_URL son obligatorios "
                    "en producción"
                )
            if bool(self.smtp_usuario) != bool(self.smtp_contrasena):
                raise ValueError(
                    "SMTP_USUARIO y SMTP_CONTRASENA deben configurarse juntos"
                )


settings = Settings()
