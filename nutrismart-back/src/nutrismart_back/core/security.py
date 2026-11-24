"""Hash de contraseñas, emisión y validación de tokens. RNF01, RNF02, RNF08."""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from nutrismart_back.core.config import settings

ALGORITMO = "HS256"
TIPO_ACCESO = "acceso"

_hasher = PasswordHasher()


def hash_password(contrasena: str) -> str:
    return _hasher.hash(contrasena)


def verify_password(contrasena: str, hash_guardado: str) -> bool:
    try:
        return _hasher.verify(hash_guardado, contrasena)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def create_access_token(
    subject: str,
    rol: str,
    *,
    sesion_expira_en: datetime | None = None,
) -> str:
    ahora = datetime.now(timezone.utc)
    fin_sesion = sesion_expira_en or (
        ahora + timedelta(hours=settings.jwt_session_hours)
    )
    expira = min(ahora + timedelta(minutes=settings.jwt_access_minutes), fin_sesion)
    payload = {
        "sub": subject,
        "rol": rol,
        "tipo": TIPO_ACCESO,
        "iat": int(ahora.timestamp()),
        "exp": int(expira.timestamp()),
        "sesion_exp": int(fin_sesion.timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITMO)


def decode_token(token: str) -> dict[str, Any]:
    payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITMO])
    if payload.get("tipo") != TIPO_ACCESO:
        raise jwt.InvalidTokenError("Tipo de token inválido")
    return payload


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def generate_invitation_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def expiracion_refresh() -> datetime:
    return datetime.now(timezone.utc) + timedelta(hours=settings.jwt_session_hours)
