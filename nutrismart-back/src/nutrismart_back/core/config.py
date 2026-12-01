"""Configuración por variables de entorno. Nunca poner secretos en el código."""
import json
from typing import Annotated, Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["development", "test", "staging", "production"] = "development"

    postgres_url: str = "postgresql+asyncpg://nutrismart:nutrismart@localhost:5432/nutrismart"
    mongo_url: str = "mongodb://localhost:27017"
    mongo_db: str = "nutrismart"
    redis_url: str = "redis://localhost:6379/0"
    jwt_secret: str = "cambia-esto-en-produccion-minimo-32-bytes"
    bff_shared_secret: str | None = None
    bff_shared_secret_anterior: str | None = None
    allow_log_email: bool = False
    jwt_access_minutes: int = Field(default=15, gt=0)
    jwt_session_hours: int = Field(default=4, gt=0)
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
    importacion_max_bytes: int = Field(default=900_000, gt=0)
    importacion_max_filas: int = Field(default=2000, gt=0, le=10_000)
    importacion_max_menus: int = Field(default=10, gt=0, le=100)
    importacion_max_ingredientes: int = Field(default=500, gt=0, le=5000)
    aviso_privacidad_version: str | None = None
    aviso_privacidad_texto: str | None = None
    aviso_privacidad_demo: bool = False
    asistente_llm_proveedor: Literal["deshabilitado", "openai_compatible"] = "deshabilitado"
    asistente_llm_base_url: str = "https://api.openai.com/v1"
    asistente_llm_modelo: str = "gpt-4o-mini"
    asistente_llm_api_key: str | None = None
    asistente_llm_timeout_segundos: int = Field(default=60, ge=1, le=180)
    asistente_llm_temperatura: float = Field(default=0.2, ge=0, le=2)
    asistente_max_alimentos_contexto: int = Field(default=80, ge=1, le=200)
    asistente_max_mensajes: int = Field(default=20, ge=2, le=100)
    asistente_retencion_dias: int = Field(default=30, ge=1, le=3650)
    auth_login_ip_max_attempts: int = Field(default=30, gt=0)
    auth_login_failure_max_attempts: int = Field(default=5, gt=0)
    auth_login_window_seconds: int = Field(default=900, gt=0)
    auth_login_lock_seconds: int = Field(default=900, gt=0)
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]

    @field_validator("postgres_url", mode="before")
    @classmethod
    def normalizar_postgres_url(cls, valor: str) -> str:
        """Acepta la URL de Render y traduce sslmode al parámetro de asyncpg."""
        if not isinstance(valor, str):
            return valor
        partes = urlsplit(valor)
        esquema = partes.scheme
        if esquema in {"postgres", "postgresql"}:
            esquema = "postgresql+asyncpg"
        elif esquema != "postgresql+asyncpg":
            return valor

        consulta: list[tuple[str, str]] = []
        for clave, contenido in parse_qsl(partes.query, keep_blank_values=True):
            if clave == "sslmode":
                clave = "ssl"
            if clave == "channel_binding":
                continue
            consulta.append((clave, contenido))
        return urlunsplit(
            (
                esquema,
                partes.netloc,
                partes.path,
                urlencode(consulta),
                partes.fragment,
            )
        )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def normalizar_cors_origins(cls, valor: object) -> object:
        """Acepta JSON, una URL suelta o una lista separada por comas."""
        if not isinstance(valor, str):
            return valor
        texto = valor.strip()
        if not texto:
            return []
        if texto.startswith("["):
            return json.loads(texto)
        return [parte.strip() for parte in texto.split(",") if parte.strip()]

    def _validar_secreto_bff(self) -> None:
        for nombre, secreto in (
            ("BFF_SHARED_SECRET", self.bff_shared_secret),
            ("BFF_SHARED_SECRET_ANTERIOR", self.bff_shared_secret_anterior),
        ):
            if secreto is not None and len(secreto.encode("utf-8")) < 32:
                raise ValueError(f"{nombre} debe tener al menos 32 bytes")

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

        redis = urlsplit(self.redis_url)
        if redis.scheme not in {"redis", "rediss"} or not redis.hostname:
            raise ValueError("REDIS_URL debe ser una URI válida de Redis")
        if self.importacion_max_bytes > self.request_body_max_bytes:
            raise ValueError(
                "IMPORTACION_MAX_BYTES no puede superar REQUEST_BODY_MAX_BYTES"
            )
        if len(self.jwt_secret.encode("utf-8")) < 32:
            raise ValueError("JWT_SECRET debe tener al menos 32 bytes")
        self._validar_secreto_bff()

        entorno_estricto = self.app_env in {"staging", "production"}
        if entorno_estricto:
            if not self.bff_shared_secret:
                raise ValueError("BFF_SHARED_SECRET es obligatorio en staging y producción")
            # Este valor de ejemplo se rechaza fuera de desarrollo y pruebas.
            if (
                self.jwt_secret == "cambia-esto-en-produccion-minimo-32-bytes"  # nosec B105
            ):
                raise ValueError(
                    "JWT_SECRET debe cambiarse antes de staging y producción"
                )
            if (
                not self.aviso_privacidad_version
                or not self.aviso_privacidad_texto
            ):
                raise ValueError(
                    "El aviso de privacidad es obligatorio en staging y producción"
                )
            if not self.frontend_url:
                raise ValueError("FRONTEND_URL es obligatorio en staging y producción")
            if "*" in self.cors_origins:
                raise ValueError(
                    "CORS_ORIGINS no puede contener * en staging ni producción"
                )
            if self.email_sender != "smtp" and not (
                self.app_env == "staging" and self.allow_log_email
            ):
                raise ValueError(
                    "EMAIL_SENDER debe ser smtp en staging y producción; "
                    "solo staging puede usar ALLOW_LOG_EMAIL=true"
                )
            if self.email_sender == "smtp" and not all(
                (self.smtp_host, self.smtp_remitente)
            ):
                raise ValueError(
                    "SMTP_HOST y SMTP_REMITENTE son obligatorios con EMAIL_SENDER=smtp"
                )
            if bool(self.smtp_usuario) != bool(self.smtp_contrasena):
                raise ValueError(
                    "SMTP_USUARIO y SMTP_CONTRASENA deben configurarse juntos"
                )

        if self.app_env == "production" and (
            self.aviso_privacidad_demo
            or "sin valor legal" in (self.aviso_privacidad_texto or "").casefold()
        ):
            raise ValueError(
                "Un aviso de demostración no puede usarse en producción"
            )
        if self.app_env == "production" and self.allow_log_email:
            raise ValueError("ALLOW_LOG_EMAIL no puede usarse en producción")
        if self.asistente_llm_proveedor != "deshabilitado":
            llm = urlsplit(self.asistente_llm_base_url)
            if llm.scheme not in {"http", "https"} or not llm.hostname:
                raise ValueError(
                    "ASISTENTE_LLM_BASE_URL debe ser una URL HTTP(S) válida"
                )
            if not self.asistente_llm_modelo.strip():
                raise ValueError("ASISTENTE_LLM_MODELO no puede estar vacío")
        if bool(self.aviso_privacidad_version) != bool(self.aviso_privacidad_texto):
            raise ValueError(
                "AVISO_PRIVACIDAD_VERSION y AVISO_PRIVACIDAD_TEXTO deben "
                "configurarse juntos"
            )


settings = Settings()
