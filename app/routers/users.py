import bcrypt
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse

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
        role=user_data.role,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


# TODO (Antonio): colocar aqui a rota POST /api/login devolvendo o token JWT (expiração de 1h)
