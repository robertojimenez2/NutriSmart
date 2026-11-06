"""Contrato OpenAPI versionado y ausencia de campos internos en respuestas."""
import json
from pathlib import Path
from typing import Any

from nutrismart_back.main import app

ARCHIVO_OPENAPI = Path(__file__).resolve().parents[1] / "openapi.json"
CAMPOS_PROHIBIDOS = {
    "hash",
    "hash_password",
    "password_hash",
    "token_hash",
    "smtp_contrasena",
    "jwt_secret",
    "secret",
    "secreto",
}


def _campos_de_esquema(
    esquema: dict[str, Any],
    componentes: dict[str, Any],
    visitados: set[str] | None = None,
) -> set[str]:
    visitados = visitados or set()
    campos: set[str] = set()
    referencia = esquema.get("$ref")
    if referencia:
        nombre = referencia.rsplit("/", 1)[-1]
        if nombre not in visitados:
            visitados.add(nombre)
            campos |= _campos_de_esquema(
                componentes.get(nombre, {}),
                componentes,
                visitados,
            )
    campos.update(esquema.get("properties", {}).keys())
    for valor in esquema.values():
        if isinstance(valor, dict):
            campos |= _campos_de_esquema(valor, componentes, visitados)
        elif isinstance(valor, list):
            for elemento in valor:
                if isinstance(elemento, dict):
                    campos |= _campos_de_esquema(elemento, componentes, visitados)
    return campos


def test_openapi_versionado_corresponde_a_la_aplicacion() -> None:
    esperado = json.loads(ARCHIVO_OPENAPI.read_text(encoding="utf-8"))
    assert app.openapi() == esperado, (
        "app.openapi() difiere de openapi.json; regenera el archivo."
    )


def test_esquemas_de_respuesta_no_exponen_hashes_ni_secretos() -> None:
    openapi = app.openapi()
    componentes = openapi.get("components", {}).get("schemas", {})
    campos_respuesta: set[str] = set()
    for rutas in openapi.get("paths", {}).values():
        for metodo, operacion in rutas.items():
            if metodo.lower() not in {"get", "post", "put", "patch", "delete"}:
                continue
            for respuesta in operacion.get("responses", {}).values():
                contenido = respuesta.get("content", {})
                for medio in contenido.values():
                    esquema = medio.get("schema")
                    if isinstance(esquema, dict):
                        campos_respuesta |= _campos_de_esquema(
                            esquema, componentes
                        )

    expuestos = CAMPOS_PROHIBIDOS & campos_respuesta
    assert not expuestos, f"Campos internos expuestos en respuestas: {sorted(expuestos)}"
