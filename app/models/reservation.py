from sqlalchemy import Column, DateTime, ForeignKey, Integer, String

from app.database import Base


# TODO (Yasmin): conferir as chaves estrangeiras, adicionar os relationships e rodar a migration no Alembic
class Reservation(Base):
    __tablename__ = "reservations"

    id = Column(Integer, primary_key=True, index=True)
    room_id = Column(Integer, ForeignKey("rooms.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    reason = Column(String(255), nullable=False)
