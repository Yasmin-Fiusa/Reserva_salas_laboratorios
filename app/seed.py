import os

import bcrypt

from app.database import SessionLocal
from app.models.user import User

# dados do admin inicial (dá pra trocar pelas variáveis de ambiente)
ADMIN_NAME = os.getenv("ADMIN_NAME", "Administrador")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@admin.com")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")


def create_initial_admin():
    db = SessionLocal()
    try:
        # se já existe um admin com esse email não cria de novo
        existing = db.query(User).filter(User.email == ADMIN_EMAIL).first()
        if existing:
            print("Admin já existe, nada a fazer.")
            return

        hashed = bcrypt.hashpw(ADMIN_PASSWORD.encode("utf-8"), bcrypt.gensalt())
        admin = User(
            name=ADMIN_NAME,
            email=ADMIN_EMAIL,
            password_hash=hashed.decode("utf-8"),
            role="admin",
        )
        db.add(admin)
        db.commit()
        print(f"Admin criado! email: {ADMIN_EMAIL}")
    finally:
        db.close()


# roda com: python -m app.seed
if __name__ == "__main__":
    create_initial_admin()
