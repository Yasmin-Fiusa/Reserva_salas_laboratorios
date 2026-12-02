import bcrypt
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.user import TokenResponse, UserCreate, UserLogin, UserResponse
# Essa parte foi adicionada ou alterada por Antonio - 2412039
from app.security import ACCESS_TOKEN_EXPIRE_SECONDS, create_access_token, verify_password

router = APIRouter(prefix="/api", tags=["Usuários e Autenticação"])


# cadastra um usuário novo já salvando a senha criptografada com bcrypt
@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(user_data: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um usuário cadastrado com este e-mail.",
        )

    # gera o hash da senha antes de salvar no banco
    hashed_bytes = bcrypt.hashpw(user_data.password.encode("utf-8"), bcrypt.gensalt())

    new_user = User(
        name=user_data.name,
        email=user_data.email,
        password_hash=hashed_bytes.decode("utf-8"),
        role="user",  # todo mundo que se cadastra aqui é usuário comum
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


# Essa parte foi adicionada ou alterada por Antonio - 2412039
@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
def login_user(login_data: UserLogin, db: Session = Depends(get_db)):
    """Autentica o usuário por e-mail e senha e retorna um JWT válido por 1 hora."""
    user = db.query(User).filter(User.email == login_data.email).first()
    if not user or not verify_password(login_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha inválidos.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        subject=user.id,
        extra_claims={"role": user.role},
    )
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_SECONDS,
    )
