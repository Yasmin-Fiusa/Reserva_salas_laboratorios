from sqlalchemy import CheckConstraint, Column, Integer, String
from sqlalchemy.orm import relationship

from app.database import Base


class Room(Base):
    """Modelo SQLAlchemy que representa a tabela 'rooms' no banco de dados."""

    __tablename__ = "rooms"
    __table_args__ = (
        # Garante no nível do banco que a capacidade seja sempre maior que zero
        CheckConstraint("capacity > 0", name="check_room_capacity_positive"),
    )

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    capacity = Column(Integer, nullable=False)
    location = Column(String(150), nullable=False)

    # uma sala pode ter várias reservas
    # cascade: se apagar a sala, as reservas dela vão junto (senão ficavam reservas sem sala)
    reservations = relationship(
        "Reservation", back_populates="room", cascade="all, delete-orphan"
    )
