from pydantic import BaseModel, ConfigDict, Field


# o cadastro não recebe mais o role: quem se cadastra sempre vira 'user'
# (o admin é criado pelo script app/seed.py)
class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=150)
    password: str = Field(..., min_length=6, max_length=72)  # bcrypt só aceita até 72 bytes


# dados que o usuário manda pra fazer login
class UserLogin(BaseModel):
    email: str
    password: str


# resposta do login com o token JWT
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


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
