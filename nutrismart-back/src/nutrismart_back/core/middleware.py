"""Límites y cabeceras HTTP de seguridad."""
import json
from collections.abc import Awaitable, Callable
from typing import Any


ASGIApp = Callable[[dict[str, Any], Callable[..., Awaitable[Any]], Callable[..., Awaitable[Any]]], Awaitable[None]]


class SeguridadHTTPMiddleware:
    def __init__(
        self,
        app: ASGIApp,
        *,
        max_body_bytes: int,
        production: bool,
    ) -> None:
        self.app = app
        self.max_body_bytes = max_body_bytes
        self.production = production

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        mensajes: list[dict[str, Any]] = []
        total_bytes = 0
        while True:
            mensaje = await receive()
            if mensaje["type"] == "http.request":
                total_bytes += len(mensaje.get("body", b""))
                if total_bytes > self.max_body_bytes:
                    cuerpo = json.dumps(
                        {"detail": "El cuerpo de la solicitud supera el tamaño permitido"},
                        ensure_ascii=False,
                    ).encode("utf-8")
                    cabeceras = [
                        (b"content-type", b"application/json; charset=utf-8"),
                        (b"content-length", str(len(cuerpo)).encode("ascii")),
                        (b"x-content-type-options", b"nosniff"),
                        (b"x-frame-options", b"DENY"),
                        (b"referrer-policy", b"no-referrer"),
                        (
                            b"permissions-policy",
                            b"camera=(), microphone=(), geolocation=()",
                        ),
                    ]
                    if self.production:
                        cabeceras.append(
                            (
                                b"strict-transport-security",
                                b"max-age=31536000; includeSubDomains",
                            )
                        )
                    await send(
                        {
                            "type": "http.response.start",
                            "status": 413,
                            "headers": cabeceras,
                        }
                    )
                    await send({"type": "http.response.body", "body": cuerpo})
                    return
                mensajes.append(mensaje)
                if not mensaje.get("more_body", False):
                    break
            elif mensaje["type"] == "http.disconnect":
                return

        indice = 0

        async def recibir_buffer() -> dict[str, Any]:
            nonlocal indice
            if indice < len(mensajes):
                mensaje = mensajes[indice]
                indice += 1
                return mensaje
            return {"type": "http.disconnect"}

        async def enviar_con_cabeceras(mensaje: dict[str, Any]) -> None:
            if mensaje["type"] == "http.response.start":
                cabeceras = list(mensaje.get("headers", []))
                existentes = {nombre.lower() for nombre, _ in cabeceras}
                seguras = {
                    b"x-content-type-options": b"nosniff",
                    b"x-frame-options": b"DENY",
                    b"referrer-policy": b"no-referrer",
                    b"permissions-policy": b"camera=(), microphone=(), geolocation=()",
                }
                if self.production:
                    seguras[b"strict-transport-security"] = (
                        b"max-age=31536000; includeSubDomains"
                    )
                cabeceras.extend(
                    (nombre, valor)
                    for nombre, valor in seguras.items()
                    if nombre not in existentes
                )
                mensaje = {**mensaje, "headers": cabeceras}
            await send(mensaje)

        await self.app(scope, recibir_buffer, enviar_con_cabeceras)
