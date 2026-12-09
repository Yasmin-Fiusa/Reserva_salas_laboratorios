# Essa parte foi adicionada ou alterada por Antonio - 2412039
"""Utilitários de segurança para hash de senhas (bcrypt) e tokens JWT."""

from datetime import datetime, timedelta, timezone
import os
import secrets
from threading import Lock
from typing import Any

import bcrypt
from dotenv import load_dotenv
import jwt

load_dotenv()

ALGORITHM = os.getenv("JWT_ALGORITHM") or "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES") or 60)
ACCESS_TOKEN_EXPIRE_SECONDS = ACCESS_TOKEN_EXPIRE_MINUTES * 60


class _ValidationCodeManager:
    def __init__(self, base_secret: str, expire_minutes: int) -> None:
        self._base_secret = base_secret
        self._rotation_interval = timedelta(minutes=expire_minutes)
        self._lock = Lock()
        self._current_code = secrets.token_urlsafe(32)
        self._previous_code: str | None = None
        self._rotated_at = datetime.now(timezone.utc)

    def _rotate_if_needed(self, now: datetime) -> None:
        if now - self._rotated_at >= self._rotation_interval:
            self._previous_code = self._current_code
            self._current_code = secrets.token_urlsafe(32)
            self._rotated_at = now

    def get_signing_key(self, now: datetime | None = None) -> str:
        current_time = now or datetime.now(timezone.utc)
        with self._lock:
            self._rotate_if_needed(current_time)
            return f"{self._base_secret}:{self._current_code}"

    def get_validation_keys(self, now: datetime | None = None) -> list[str]:
        current_time = now or datetime.now(timezone.utc)
        with self._lock:
            self._rotate_if_needed(current_time)
            keys = [f"{self._base_secret}:{self._current_code}"]
            if self._previous_code is not None:
                keys.append(f"{self._base_secret}:{self._previous_code}")
            return keys

    def get_current_code(self, now: datetime | None = None) -> str:
        current_time = now or datetime.now(timezone.utc)
        with self._lock:
            self._rotate_if_needed(current_time)
            return self._current_code


_base_secret_key = os.getenv("JWT_SECRET_KEY") or secrets.token_urlsafe(32)
_validation_manager = _ValidationCodeManager(_base_secret_key, ACCESS_TOKEN_EXPIRE_MINUTES)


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
            "jti": secrets.token_hex(16),
            "iat": now,
            "exp": expire,
        }
    )
    signing_key = _validation_manager.get_signing_key(now)
    return jwt.encode(payload, signing_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decodifica e valida assinatura, expiração e claim 'sub' do token JWT."""
    validation_keys = _validation_manager.get_validation_keys()
    last_signature_error: jwt.InvalidSignatureError | None = None

    for key in validation_keys:
        try:
            return jwt.decode(
                token,
                key,
                algorithms=[ALGORITHM],
                options={"require": ["exp", "sub"]},
            )
        except jwt.ExpiredSignatureError:
            raise
        except jwt.InvalidSignatureError as exc:
            last_signature_error = exc
            continue

    if last_signature_error is not None:
        raise last_signature_error
    raise jwt.InvalidTokenError("Token de autenticação inválido.")
