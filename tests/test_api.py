from tests.conftest import criar_usuario, fazer_login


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