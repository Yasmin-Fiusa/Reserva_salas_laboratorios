from datetime import date, datetime, time

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import get_current_user, require_admin
from app.models.reservation import Reservation
from app.models.room import Room
from app.models.user import User
from app.schemas.reservation import ReservationResponse
from app.schemas.room import (
    RoomCreate,
    RoomPaginatedResponse,
    RoomResponse,
    RoomUpdate,
)

router = APIRouter(prefix="/api/rooms", tags=["Salas"])


# lista as salas com paginação (essa rota é aberta, não precisa estar logado)
@router.get("", response_model=RoomPaginatedResponse)
def list_rooms(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    offset = (page - 1) * size
    total = db.query(Room).count()
    items = db.query(Room).offset(offset).limit(size).all()

    return {
        "items": items,
        "total": total,
        "page": page,
        "size": size,
    }


# mostra as reservas de uma sala específica em um dia (ex: ?date=2026-11-20)
@router.get("/{id}/reservations", response_model=list[ReservationResponse])
def list_room_reservations_by_date(
    id: int,
    date_filter: date = Query(..., alias="date"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    room = db.query(Room).filter(Room.id == id).first()
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sala não encontrada.",
        )

    day_start = datetime.combine(date_filter, time.min)
    day_end = datetime.combine(date_filter, time.max)

    return (
        db.query(Reservation)
        .filter(
            Reservation.room_id == id,
            Reservation.start_time <= day_end,
            Reservation.end_time >= day_start,
        )
        .order_by(Reservation.start_time.asc())
        .all()
    )


# cria uma sala nova (só admin)
@router.post("", response_model=RoomResponse, status_code=status.HTTP_201_CREATED)
def create_room(
    room_data: RoomCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    existing_room = db.query(Room).filter(Room.name == room_data.name).first()
    if existing_room:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe uma sala cadastrada com este nome.",
        )

    new_room = Room(**room_data.model_dump())
    db.add(new_room)
    db.commit()
    db.refresh(new_room)
    return new_room


# atualiza os dados da sala pelo ID (só admin)
@router.put("/{id}", response_model=RoomResponse)
def update_room(
    id: int,
    room_data: RoomUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    room = db.query(Room).filter(Room.id == id).first()
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sala não encontrada.",
        )

    # garante que o nome novo não tá sendo usado por outra sala
    duplicate_name = (
        db.query(Room)
        .filter(Room.name == room_data.name, Room.id != id)
        .first()
    )
    if duplicate_name:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe outra sala cadastrada com este nome.",
        )

    room.name = room_data.name
    room.capacity = room_data.capacity
    room.location = room_data.location

    db.commit()
    db.refresh(room)
    return room


# remove a sala pelo ID (só admin)
@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_room(
    id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    room = db.query(Room).filter(Room.id == id).first()
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sala não encontrada.",
        )

    db.delete(room)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
