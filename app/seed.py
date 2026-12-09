# Essa parte foi adicionada ou alterada por Antonio - 2412039
"""Script de seed para popular o administrador inicial e salas de exemplo."""

import os
from pathlib import Path
import sys

if __name__ == "__main__" and __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv
from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine
from app.models import reservation as reservation_model  # noqa: F401
from app.models.room import Room
from app.models.user import User
from app.security import hash_password

load_dotenv()

SAMPLE_ROOMS: tuple[dict[str, str | int], ...] = (
    {
        "name": "Laboratório de Informática 01",
        "capacity": 30,
        "location": "Bloco A - 1º Andar",
    },
    {
        "name": "Laboratório de Redes e Hardware",
        "capacity": 20,
        "location": "Bloco A - 2º Andar",
    },
    {
        "name": "Sala de Reuniões 101",
        "capacity": 12,
        "location": "Bloco B - Térreo",
    },
    {
        "name": "Auditório Principal",
        "capacity": 100,
        "location": "Bloco C - Térreo",
    },
    {
        "name": "Laboratório de Química Aplicada",
        "capacity": 24,
        "location": "Bloco D - 1º Andar",
    },
)


def get_seed_admin_config() -> tuple[str, str, str]:
    """Lê os dados do administrador inicial a partir das variáveis de ambiente."""
    load_dotenv()
    name = os.getenv("SEED_ADMIN_NAME") or "Administrador"
    email = os.getenv("SEED_ADMIN_EMAIL")
    password = os.getenv("SEED_ADMIN_PASSWORD")
    if not email or not password:
        raise RuntimeError(
            "Defina SEED_ADMIN_EMAIL e SEED_ADMIN_PASSWORD no arquivo .env antes de executar o seed."
        )
    return name, email, password


def seed_admin(db: Session) -> tuple[bool, str]:
    """Cria o administrador inicial caso ainda não exista no banco."""
    name, email, password = get_seed_admin_config()
    existing_admin = db.query(User).filter(User.email == email).first()
    if existing_admin:
        return False, email

    admin_user = User(
        name=name,
        email=email,
        password_hash=hash_password(password),
        role="admin",
    )
    db.add(admin_user)
    return True, email


def seed_rooms(db: Session) -> int:
    """Cria as salas de exemplo que ainda não estiverem cadastradas."""
    existing_names = {name for (name,) in db.query(Room.name).all()}
    created_count = 0

    for room_data in SAMPLE_ROOMS:
        if room_data["name"] in existing_names:
            continue
        db.add(Room(**room_data))
        created_count += 1

    return created_count


def run_seed(db: Session | None = None) -> dict[str, int | bool | str]:
    """Executa o seed de administrador inicial e salas de exemplo de forma idempotente."""
    owns_session = db is None
    if owns_session:
        Base.metadata.create_all(bind=engine)

    session = db or SessionLocal()
    try:
        admin_created, admin_email = seed_admin(session)
        rooms_created = seed_rooms(session)
        session.commit()
        return {
            "admin_created": admin_created,
            "admin_email": admin_email,
            "rooms_created": rooms_created,
        }
    except Exception:
        session.rollback()
        raise
    finally:
        if owns_session:
            session.close()


def main() -> None:
    """Ponto de entrada CLI para execução do seed."""
    result = run_seed()
    status_admin = (
        f"criado ({result['admin_email']})"
        if result["admin_created"]
        else f"já existente ({result['admin_email']})"
    )
    print(f"Seed concluído -> Admin: {status_admin} | Salas criadas: {result['rooms_created']}")


if __name__ == "__main__":
    main()
