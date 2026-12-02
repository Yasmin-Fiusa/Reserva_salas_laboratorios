from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.reservation import Reservation
from app.models.user import User
from app.security import decode_access_token

# lê o header "Authorization: Bearer <token>"
# auto_error=False pra eu mesmo devolver o erro 401 no formato padrão da API
bearer_scheme = HTTPBearer(auto_error=False)


# pega o usuário logado a partir do token JWT
def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Não autenticado. Envie o token no header Authorization: Bearer <token>.",
        )

    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado.",
        )

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário do token não encontrado.",
        )

    return user


# barra quem não for admin (ex: criar, editar ou apagar sala)
def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso negado. Apenas administradores podem realizar esta ação.",
        )
    return current_user


# checagem centralizada pra cancelar reserva: só passa se for o dono ou admin
def check_reservation_cancel_permission(reservation: Reservation, current_user: User) -> None:
    is_owner = reservation.user_id == current_user.id
    is_admin = current_user.role == "admin"

    if not is_owner and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso negado. Apenas o dono da reserva ou um administrador pode cancelá-la.",
        )
