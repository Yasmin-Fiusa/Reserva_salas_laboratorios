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
