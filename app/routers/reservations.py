from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import check_reservation_cancel_permission, get_current_user
from app.models.reservation import Reservation
from app.models.room import Room
from app.models.user import User
from app.schemas.reservation import ReservationCreate, ReservationResponse

router = APIRouter(prefix="/api/reservations", tags=["Reservas"])


# cria uma nova reserva pra sala escolhida
@router.post("", response_model=ReservationResponse, status_code=status.HTTP_201_CREATED)
def create_reservation(
    reservation_data: ReservationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    room = db.query(Room).filter(Room.id == reservation_data.room_id).first()
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sala não encontrada.",
        )

    # checa se já tem alguma reserva batendo com esse horário na mesma sala
    # regra de conflito: novo_inicio < fim_existente AND novo_fim > inicio_existente
    conflict = (
        db.query(Reservation)
        .filter(
            Reservation.room_id == reservation_data.room_id,
            Reservation.start_time < reservation_data.end_time,
            Reservation.end_time > reservation_data.start_time,
        )
        .first()
    )
    if conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A sala já está reservada nesse horário.",
        )

    new_reservation = Reservation(
        room_id=reservation_data.room_id,
        user_id=current_user.id,
        start_time=reservation_data.start_time,
        end_time=reservation_data.end_time,
        reason=reservation_data.reason,
    )
    db.add(new_reservation)
    db.commit()
    db.refresh(new_reservation)
    return new_reservation


# lista só as reservas feitas pelo usuário que tá logado
@router.get("/me", response_model=list[ReservationResponse])
def list_my_reservations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Reservation)
        .filter(Reservation.user_id == current_user.id)
        .order_by(Reservation.start_time.asc())
        .all()
    )


# cancela uma reserva (só o dono ou admin consegue)
@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def cancel_reservation(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    reservation = db.query(Reservation).filter(Reservation.id == id).first()
    if not reservation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reserva não encontrada.",
        )

    # valida se quem tá tentando cancelar tem permissão
    check_reservation_cancel_permission(reservation, current_user)

    db.delete(reservation)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
