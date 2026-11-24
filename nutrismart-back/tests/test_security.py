"""Pruebas de hash de contraseñas y tokens."""
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from nutrismart_back.core.config import settings
from nutrismart_back.core.security import (
    create_access_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)


def test_hash_y_verificacion_de_contrasena():
    hash_guardado = hash_password("Segura1234")
    assert hash_guardado != "Segura1234"
    assert verify_password("Segura1234", hash_guardado) is True
    assert verify_password("Incorrecta1234", hash_guardado) is False


def test_token_de_acceso_contiene_sujeto_rol_y_limite_de_sesion(monkeypatch):
    monkeypatch.setattr(settings, "jwt_session_hours", 4)
    token = create_access_token("usuario-1", "nutriologo")
    payload = decode_token(token)
    assert payload["sub"] == "usuario-1"
    assert payload["rol"] == "nutriologo"
    assert payload["tipo"] == "acceso"
    assert payload["sesion_exp"] - payload["iat"] == 4 * 60 * 60


def test_token_no_extiende_la_sesion_mas_alla_de_su_limite(monkeypatch):
    monkeypatch.setattr(settings, "jwt_access_minutes", 15)
    limite_sesion = datetime.now(timezone.utc) + timedelta(minutes=5)

    payload = decode_token(
        create_access_token(
            "usuario-1",
            "nutriologo",
            sesion_expira_en=limite_sesion,
        )
    )

    assert payload["exp"] == int(limite_sesion.timestamp())
    assert payload["sesion_exp"] == int(limite_sesion.timestamp())


def test_token_invalido_se_rechaza():
    with pytest.raises(jwt.InvalidTokenError):
        decode_token("no-es-un-token")


def test_hash_de_token_es_determinista_y_no_reversible():
    token = "token-de-invitacion"
    assert hash_token(token) == hash_token(token)
    assert hash_token(token) != token
    assert len(hash_token(token)) == 64
