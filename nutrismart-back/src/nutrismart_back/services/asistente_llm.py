"""Proveedor LLM compatible con la API de OpenAI, configurable por entorno."""
import logging
from typing import Protocol

from openai import AsyncOpenAI, OpenAIError

from nutrismart_back.core.config import settings
from nutrismart_back.core.exceptions import ServicioNoDisponible

logger = logging.getLogger(__name__)


class ProveedorLLM(Protocol):
    async def completar(self, mensajes: list[dict[str, str]]) -> str: ...


class OpenAICompatibleProvider:
    def __init__(
        self,
        *,
        api_key: str | None,
        base_url: str,
        modelo: str,
        timeout_segundos: int,
        temperatura: float,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url
        self.modelo = modelo
        self.timeout_segundos = timeout_segundos
        self.temperatura = temperatura

    async def completar(self, mensajes: list[dict[str, str]]) -> str:
        try:
            async with AsyncOpenAI(
                api_key=self.api_key or "sin-clave",
                base_url=self.base_url,
                timeout=self.timeout_segundos,
                max_retries=0,
            ) as cliente:
                respuesta = await cliente.chat.completions.create(
                    model=self.modelo,
                    messages=mensajes,  # type: ignore[arg-type]
                    temperature=self.temperatura,
                )
        except (OpenAIError, TimeoutError) as exc:
            logger.warning(
                "Fallo del proveedor LLM (%s): %s",
                type(exc).__name__,
                str(exc)[:200],
            )
            raise ServicioNoDisponible(
                "El asistente no está disponible en este momento"
            ) from exc
        contenido = respuesta.choices[0].message.content if respuesta.choices else None
        if not contenido or not contenido.strip():
            raise ServicioNoDisponible("El asistente no devolvió una respuesta")
        return contenido


def get_proveedor_llm() -> ProveedorLLM:
    if settings.asistente_llm_proveedor == "deshabilitado":
        raise ServicioNoDisponible("El asistente de IA no está configurado")
    return OpenAICompatibleProvider(
        api_key=settings.asistente_llm_api_key,
        base_url=settings.asistente_llm_base_url,
        modelo=settings.asistente_llm_modelo,
        timeout_segundos=settings.asistente_llm_timeout_segundos,
        temperatura=settings.asistente_llm_temperatura,
    )
