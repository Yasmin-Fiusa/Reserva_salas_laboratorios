# Essa parte foi adicionada ou alterada por Antonio - 2412039
"""Utilitários de segurança para hash de senhas (bcrypt) e tokens JWT."""

from datetime import datetime, timedelta, timezone
import os
from typing import Any

import bcrypt
import jwt

DEFAULT_DEV_SECRET_KEY = "reserva-salas-dev-jwt-secret-key-2026-32bytes"
SECRET_KEY = os.getenv("JWT_SECRET_KEY") or DEFAULT_DEV_SECRET_KEY
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60
ACCESS_TOKEN_EXPIRE_SECONDS = ACCESS_TOKEN_EXPIRE_MINUTES * 60


def hash_password(plain_password: str) -> str:
    """Gera o hash bcrypt para uma senha em texto puro."""
    hashed_bytes = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt())
    return hashed_bytes.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Valida se a senha em texto puro corresponde ao hash bcrypt salvo."""
    if not plain_password or not password_hash:
        return False

    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except ValueError:
        return False


def create_access_token(
    subject: str | int,
    extra_claims: dict[str, Any] | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    """Gera um token JWT assinado com expiração padrão de 1 hora."""
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))

    payload: dict[str, Any] = dict(extra_claims) if extra_claims else {}
    payload.update(
        {
            "sub": str(subject),
            "iat": now,
            "exp": expire,
        }
    )
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decodifica e valida assinatura, expiração e claim 'sub' do token JWT."""
    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        options={"require": ["exp", "sub"]},
    )
