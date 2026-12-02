from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.reservation import Reservation
from app.models.user import User
from app.security import decode_access_token

# Essa parte foi adicionada ou alterada por Antonio - 2412039
bearer_scheme = HTTPBearer(auto_error=False)


# Essa parte foi adicionada ou alterada por Antonio - 2412039
def _unauthorized_exception(detail: str) -> HTTPException:
    """Cria exceção HTTP 401 padronizada para falhas de autenticação via Bearer JWT."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


# Essa parte foi adicionada ou alterada por Antonio - 2412039
def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Valida o token JWT enviado no header Authorization: Bearer e retorna o usuário."""
    if not credentials or not credentials.credentials:
        raise _unauthorized_exception(
            "Não autenticado. Informe um token Bearer válido."
        )

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except jwt.ExpiredSignatureError:
        raise _unauthorized_exception("Token expirado. Faça login novamente.")
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise _unauthorized_exception("Token de autenticação inválido.")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise _unauthorized_exception("Usuário autenticado não encontrado.")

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
