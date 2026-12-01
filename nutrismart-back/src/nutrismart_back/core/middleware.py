"""Límites, cabeceras de seguridad y confianza del proxy BFF."""
import ipaddress
import json
import secrets
from collections.abc import Awaitable, Callable
from typing import Any

from nutrismart_back.core.config import settings


ASGIApp = Callable[[dict[str, Any], Callable[..., Awaitable[Any]], Callable[..., Awaitable[Any]]], Awaitable[None]]

CABECERA_SECRETO_BFF = b"x-bff-secret"
CABECERA_XFF = b"x-forwarded-for"
CABECERA_IP_REAL = b"x-real-ip"


def _normalizar_ip(valor: str | None) -> str | None:
    if not valor:
        return None
    limpia = valor.strip()
    if limpia.startswith("[") and "]" in limpia:
        limpia = limpia[1 : limpia.index("]")]
    elif limpia.count(":") == 1 and "." in limpia:
        limpia = limpia.rsplit(":", 1)[0]
    try:
        return str(ipaddress.ip_address(limpia))
    except ValueError:
        return None


def _ip_reenviada(valor: str | None) -> str | None:
    if not valor:
        return None
    for parte in reversed(valor.split(",")):
        ip = _normalizar_ip(parte)
        if ip is not None:
            return ip
    return None


def _secreto_bff_valido(recibido: str | None) -> bool:
    if not recibido:
        return False
    candidatos = (
        settings.bff_shared_secret,
        settings.bff_shared_secret_anterior,
    )
    return any(
        candidato
        and secrets.compare_digest(recibido.encode("utf-8"), candidato.encode("utf-8"))
        for candidato in candidatos
    )


class IPConfiableMiddleware:
    """Reemplaza la IP de conexión solo si el BFF presenta el secreto compartido."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        cabeceras = {
            nombre.lower(): valor for nombre, valor in scope.get("headers", [])
        }
        recibido = cabeceras.get(CABECERA_SECRETO_BFF)
        if not _secreto_bff_valido(
            recibido.decode("latin-1") if recibido is not None else None
        ):
            await self.app(scope, receive, send)
            return

        ip = _ip_reenviada(
            cabeceras.get(CABECERA_XFF, b"").decode("latin-1")
        ) or _normalizar_ip(cabeceras.get(CABECERA_IP_REAL, b"").decode("latin-1"))
        if ip is None:
            await self.app(scope, receive, send)
            return

        cliente = scope.get("client", ("", 0))
        scope = {**scope, "client": (ip, cliente[1])}
        await self.app(scope, receive, send)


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
