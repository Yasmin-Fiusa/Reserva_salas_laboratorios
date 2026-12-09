from datetime import datetime, timedelta, timezone

from app.models.room import Room
from app.models.user import User
from app.security import (
    ACCESS_TOKEN_EXPIRE_SECONDS,
    _ValidationCodeManager,
    create_access_token,
    decode_access_token,
)
from app.seed import SAMPLE_ROOMS, run_seed
from tests.conftest import auth, criar_usuario, fazer_login, horario


def test_cadastro(client):
    r = criar_usuario(client)
    assert r.status_code == 201

    body = r.json()
    assert body["email"] == "andressa@teste.com"
    assert body["role"] == "user"
    assert "password" not in body
    assert "password_hash" not in body


def test_cadastro_email_duplicado(client):
    criar_usuario(client)
    r = criar_usuario(client, nome="Carlos")
    assert r.status_code in (400, 409)


def test_login(client):
    criar_usuario(client)
    r = fazer_login(client, "andressa@teste.com", "senha123")

    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"
    assert r.json()["access_token"]


def test_login_senha_errada(client):
    criar_usuario(client)
    r = fazer_login(client, "andressa@teste.com", "errada")

    assert r.status_code == 401
    assert r.json()["status"] == 401


def test_login_email_inexistente(client):
    r = fazer_login(client, "carlos@teste.com", "senha123")
    assert r.status_code == 401


def test_somente_admin_cria_sala(client, admin_token, user_token):
    dados = {"name": "Sala 101", "capacity": 20, "location": "Bloco B"}

    r = client.post("/api/rooms", json=dados, headers=auth(user_token))
    assert r.status_code == 403

    r = client.post("/api/rooms", json=dados, headers=auth(admin_token))
    assert r.status_code == 201


def test_criar_reserva_e_conflito(client, user_token, sala):
    dados = {
        "room_id": sala["id"],
        "start_time": horario(hora=10),
        "end_time": horario(hora=12),
        "reason": "Aula de redes",
    }
    r = client.post("/api/reservations", json=dados, headers=auth(user_token))
    assert r.status_code == 201

    conflito = {**dados, "start_time": horario(hora=11), "end_time": horario(hora=13)}
    r = client.post("/api/reservations", json=conflito, headers=auth(user_token))
    assert r.status_code == 409


def test_cancelar_reserva_de_outro_usuario(client, user_token, sala):
    reserva = client.post(
        "/api/reservations",
        json={
            "room_id": sala["id"],
            "start_time": horario(hora=14),
            "end_time": horario(hora=15),
            "reason": "Estudo em grupo",
        },
        headers=auth(user_token),
    ).json()

    criar_usuario(client, nome="Carlos", email="carlos@teste.com", senha="senha456")
    token_carlos = fazer_login(client, "carlos@teste.com", "senha456").json()["access_token"]

    r = client.delete(f"/api/reservations/{reserva['id']}", headers=auth(token_carlos))
    assert r.status_code == 403

    r = client.delete(f"/api/reservations/{reserva['id']}", headers=auth(user_token))
    assert r.status_code == 204


def test_login_expiracao_1_hora(client):
    criar_usuario(client)
    r = fazer_login(client, "andressa@teste.com", "senha123")
    assert r.status_code == 200

    body = r.json()
    assert body["expires_in"] == ACCESS_TOKEN_EXPIRE_SECONDS == 3600
    payload = decode_access_token(body["access_token"])
    assert payload["exp"] - payload["iat"] == 3600
    assert payload["jti"]


def test_rotacao_codigo_validacao_1_hora():
    manager = _ValidationCodeManager("chave-base-teste", 60)
    t0 = datetime(2026, 12, 10, 10, 0, 0, tzinfo=timezone.utc)
    codigo_inicial = manager.get_current_code(t0)
    chave_t0 = manager.get_signing_key(t0)
    assert manager.get_current_code(t0 + timedelta(minutes=30)) == codigo_inicial

    t1 = t0 + timedelta(hours=1)
    codigo_rotacionado = manager.get_current_code(t1)
    assert codigo_rotacionado != codigo_inicial
    assert len(manager.get_validation_keys(t1)) == 2
    assert chave_t0 in manager.get_validation_keys(t1)

    t2 = t1 + timedelta(hours=1)
    codigo_terceiro = manager.get_current_code(t2)
    assert codigo_terceiro not in (codigo_inicial, codigo_rotacionado)
    assert chave_t0 not in manager.get_validation_keys(t2)


def test_rejeita_sem_token_x_user_id_ou_token_expirado(client):
    assert client.get("/api/reservations/me").status_code == 401
    assert client.get("/api/reservations/me", headers={"X-User-Id": "1"}).status_code == 401
    assert client.get("/api/reservations/me", headers=auth("token.invalido")).status_code == 401

    token_expirado = create_access_token(subject=1, expires_delta=timedelta(seconds=-5))
    r = client.get("/api/reservations/me", headers=auth(token_expirado))
    assert r.status_code == 401


def test_minhas_reservas_filtra_por_usuario(client, user_token, sala):
    r1 = client.post(
        "/api/reservations",
        json={
            "room_id": sala["id"],
            "start_time": horario(hora=14),
            "end_time": horario(hora=15),
            "reason": "Segunda reserva no dia",
        },
        headers=auth(user_token),
    )
    assert r1.status_code == 201

    r2 = client.post(
        "/api/reservations",
        json={
            "room_id": sala["id"],
            "start_time": horario(hora=9),
            "end_time": horario(hora=10),
            "reason": "Primeira reserva no dia",
        },
        headers=auth(user_token),
    )
    assert r2.status_code == 201

    criar_usuario(client, nome="Carlos", email="carlos@teste.com", senha="senha456")
    token_carlos = fazer_login(client, "carlos@teste.com", "senha456").json()["access_token"]
    client.post(
        "/api/reservations",
        json={
            "room_id": sala["id"],
            "start_time": horario(hora=16),
            "end_time": horario(hora=17),
            "reason": "Reserva de outro usuário",
        },
        headers=auth(token_carlos),
    )

    me = client.get("/api/reservations/me", headers=auth(user_token))
    assert me.status_code == 200
    items = me.json()
    assert len(items) == 2
    assert items[0]["id"] == r2.json()["id"]
    assert items[1]["id"] == r1.json()["id"]


def test_listar_reservas_sala_por_data(client, user_token, sala):
    client.post(
        "/api/reservations",
        json={
            "room_id": sala["id"],
            "start_time": horario(dias=2, hora=10),
            "end_time": horario(dias=2, hora=11),
            "reason": "Aula prática",
        },
        headers=auth(user_token),
    )

    data_alvo = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d")
    data_vazia = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d")

    r = client.get(f"/api/rooms/{sala['id']}/reservations?date={data_alvo}", headers=auth(user_token))
    assert r.status_code == 200
    assert len(r.json()) == 1

    r_vazia = client.get(f"/api/rooms/{sala['id']}/reservations?date={data_vazia}", headers=auth(user_token))
    assert r_vazia.status_code == 200
    assert r_vazia.json() == []

    r_404 = client.get(f"/api/rooms/99999/reservations?date={data_alvo}", headers=auth(user_token))
    assert r_404.status_code == 404


def test_reserva_adjacente_permitida(client, user_token, sala):
    r1 = client.post(
        "/api/reservations",
        json={
            "room_id": sala["id"],
            "start_time": horario(hora=10),
            "end_time": horario(hora=11),
            "reason": "Bloco 1",
        },
        headers=auth(user_token),
    )
    assert r1.status_code == 201

    r2 = client.post(
        "/api/reservations",
        json={
            "room_id": sala["id"],
            "start_time": horario(hora=11),
            "end_time": horario(hora=12),
            "reason": "Bloco 2",
        },
        headers=auth(user_token),
    )
    assert r2.status_code == 201


def test_validacoes_datas_fuso_e_motivo_reserva(client, user_token, sala):
    r_invertida = client.post(
        "/api/reservations",
        json={
            "room_id": sala["id"],
            "start_time": horario(hora=12),
            "end_time": horario(hora=10),
            "reason": "Invertida",
        },
        headers=auth(user_token),
    )
    assert r_invertida.status_code == 422

    r_passado = client.post(
        "/api/reservations",
        json={
            "room_id": sala["id"],
            "start_time": horario(dias=-1, hora=10),
            "end_time": horario(dias=-1, hora=11),
            "reason": "Passado",
        },
        headers=auth(user_token),
    )
    assert r_passado.status_code == 422

    r_fuso_misto = client.post(
        "/api/reservations",
        json={
            "room_id": sala["id"],
            "start_time": f"{horario(dias=3, hora=10)}Z",
            "end_time": horario(dias=3, hora=11),
            "reason": "Fuso misto",
        },
        headers=auth(user_token),
    )
    assert r_fuso_misto.status_code == 422

    r_motivo_branco = client.post(
        "/api/reservations",
        json={
            "room_id": sala["id"],
            "start_time": horario(dias=3, hora=10),
            "end_time": horario(dias=3, hora=11),
            "reason": "   ",
        },
        headers=auth(user_token),
    )
    assert r_motivo_branco.status_code == 422

    r_sala_inexistente = client.post(
        "/api/reservations",
        json={
            "room_id": 99999,
            "start_time": horario(dias=3, hora=10),
            "end_time": horario(dias=3, hora=11),
            "reason": "Sala inexistente",
        },
        headers=auth(user_token),
    )
    assert r_sala_inexistente.status_code == 404

    inicio_utc = (datetime.now(timezone.utc) + timedelta(days=4)).replace(
        hour=14, minute=0, second=0, microsecond=0
    )
    fim_utc = inicio_utc + timedelta(hours=1)
    r_utc = client.post(
        "/api/reservations",
        json={
            "room_id": sala["id"],
            "start_time": inicio_utc.isoformat().replace("+00:00", "Z"),
            "end_time": fim_utc.isoformat().replace("+00:00", "Z"),
            "reason": "Reserva UTC",
        },
        headers=auth(user_token),
    )
    assert r_utc.status_code == 201


def test_admin_cancela_reserva_e_libera_horario(client, admin_token, user_token, sala):
    dados = {
        "room_id": sala["id"],
        "start_time": horario(hora=14),
        "end_time": horario(hora=15),
        "reason": "Seminário",
    }
    reserva = client.post("/api/reservations", json=dados, headers=auth(user_token)).json()

    r_admin = client.delete(f"/api/reservations/{reserva['id']}", headers=auth(admin_token))
    assert r_admin.status_code == 204

    r_404 = client.delete(f"/api/reservations/{reserva['id']}", headers=auth(admin_token))
    assert r_404.status_code == 404

    r_recriar = client.post("/api/reservations", json=dados, headers=auth(user_token))
    assert r_recriar.status_code == 201


def test_seed_cria_admin_e_salas_idempotente(db_session, monkeypatch):
    monkeypatch.setenv("SEED_ADMIN_NAME", "Admin Seed")
    monkeypatch.setenv("SEED_ADMIN_EMAIL", "seed_admin@teste.com")
    monkeypatch.setenv("SEED_ADMIN_PASSWORD", "seed123")

    primeiro = run_seed(db_session)
    assert primeiro["admin_created"] is True
    assert primeiro["rooms_created"] == len(SAMPLE_ROOMS)

    segundo = run_seed(db_session)
    assert segundo["admin_created"] is False
    assert segundo["rooms_created"] == 0
    assert db_session.query(User).filter(User.email == "seed_admin@teste.com").count() == 1
    assert db_session.query(Room).count() == len(SAMPLE_ROOMS)
