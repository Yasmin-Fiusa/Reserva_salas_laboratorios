from datetime import datetime, timedelta

import bcrypt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.user import User

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture()
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def criar_usuario(client, nome="Andressa", email="andressa@teste.com", senha="senha123"):
    return client.post(
        "/api/register", json={"name": nome, "email": email, "password": senha}
    )


def fazer_login(client, email, senha):
    return client.post("/api/login", json={"email": email, "password": senha})


def token_de(client, email, senha):
    return fazer_login(client, email, senha).json()["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def horario(dias=1, hora=10, minuto=0):
    base = datetime.now() + timedelta(days=dias)
    return base.replace(hour=hora, minute=minuto, second=0, microsecond=0).isoformat()


@pytest.fixture()
def admin_token(client, db_session):
    hashed = bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode()
    db_session.add(
        User(name="Admin", email="admin@teste.com", password_hash=hashed, role="admin")
    )
    db_session.commit()
    return token_de(client, "admin@teste.com", "admin123")


@pytest.fixture()
def user_token(client):
    criar_usuario(client)
    return token_de(client, "andressa@teste.com", "senha123")


@pytest.fixture()
def sala(client, admin_token):
    resp = client.post(
        "/api/rooms",
        json={"name": "Lab 1", "capacity": 30, "location": "Bloco A"},
        headers=auth(admin_token),
    )
    return resp.json()
