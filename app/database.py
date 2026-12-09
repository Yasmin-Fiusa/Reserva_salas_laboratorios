import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

# URL de conexão com o banco de dados SQLite local
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL") or "sqlite:///./rooms.db"

connect_args = (
    {"check_same_thread": False}
    if SQLALCHEMY_DATABASE_URL.startswith("sqlite")
    else {}
)

# Cria o motor de conexão; check_same_thread=False é necessário para o SQLite no FastAPI
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args=connect_args,
)

# Fábrica de sessões para interagir com o banco de dados
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Classe base para os modelos ORM do SQLAlchemy
Base = declarative_base()


def get_db():
    """
    Dependência do FastAPI que fornece uma sessão do banco de dados
    para cada requisição e garante seu fechamento ao final.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
