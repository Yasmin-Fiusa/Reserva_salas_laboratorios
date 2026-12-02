from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# TODO (Antonio): se quiser deixar mais rígido (ex: validar formato do email ou senha mais forte), pode mexer aqui
class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=150)
    password: str = Field(..., min_length=6)
    role: Literal["user", "admin"] = Field("user")


# resposta de usuário - deixei o password_hash de fora de propósito pra nunca vazar a senha na API
class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: str

    model_config = ConfigDict(from_attributes=True)


# Essa parte foi adicionada ou alterada por Antonio - 2412039
class UserLogin(BaseModel):
    """Schema de entrada para autenticação via e-mail e senha."""

    email: str = Field(..., min_length=5, max_length=150)
    password: str = Field(..., min_length=1)


# Essa parte foi adicionada ou alterada por Antonio - 2412039
class TokenResponse(BaseModel):
    """Schema de saída contendo o token JWT de acesso."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
