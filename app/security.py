import os
from datetime import datetime, timedelta, timezone

import jwt

# a chave secreta deveria ficar no .env, aqui deixei uma padrão só pra rodar em desenvolvimento
SECRET_KEY = os.getenv("SECRET_KEY", "chave-secreta-de-desenvolvimento-troque-depois")
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 60  # token vale 1 hora


# cria o token JWT guardando o id do usuário (sub) e a data de expiração (exp)
def create_access_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    payload = {"sub": str(user_id), "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


# lê o token e devolve o id do usuário; se o token for inválido ou expirou devolve None
def decode_access_token(token: str) -> int | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None
