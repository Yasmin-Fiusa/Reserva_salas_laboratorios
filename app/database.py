from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# URL de conexão com o banco de dados SQLite local
SQLALCHEMY_DATABASE_URL = "sqlite:///./rooms.db"

# Cria o motor de conexão; check_same_thread=False é necessário para o SQLite no FastAPI
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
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
