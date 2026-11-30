from sqlalchemy import Column, Integer, String

from app.database import Base


# TODO (Yasmin): depois dá uma olhada nos relacionamentos e gera a migration no Alembic
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="user")  # pode ser 'user' ou 'admin'
