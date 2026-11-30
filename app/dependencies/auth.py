from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.reservation import Reservation
from app.models.user import User


# TODO (Antonio): por enquanto tô pegando o usuário pelo header X-User-Id só pra conseguir testar as rotas.
# Quando o login estiver pronto, troca isso pela leitura do JWT (Authorization: Bearer <token>).
def get_current_user(
    x_user_id: int | None = Header(default=None, alias="X-User-Id"),
    db: Session = Depends(get_db),
) -> User:
    if x_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Não autenticado. Informe um token válido (ou header X-User-Id temporariamente).",
        )

    user = db.query(User).filter(User.id == x_user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário autenticado não encontrado.",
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
