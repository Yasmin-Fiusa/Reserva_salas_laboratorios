# API de Gerenciamento e Reserva de Salas

Backend em **Python + FastAPI + SQLAlchemy (SQLite)** para o sistema de gerenciamento e reserva de salas.

## Como rodar o projeto localmente

### 1. Criar e ativar o ambiente virtual (`venv`)

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

> Se o PowerShell bloquear scripts, execute antes:
> `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

**Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Instalar as dependências
```bash
pip install -r requirements.txt
```

### 3. Configurar variáveis de ambiente (`.env`)
Copie o arquivo modelo e ajuste as variáveis sensíveis se necessário:
```powershell
Copy-Item .env.example .env
```
*(No Linux/macOS: `cp .env.example .env`)*

### 4. Criar as tabelas (Alembic)
```bash
alembic upgrade head
```

### 5. Criar o administrador inicial e salas de exemplo
```bash
python -m app.seed
```
Por padrão cria o admin configurado no `.env` (`admin@reservas.com` / `admin123` no modelo inicial) com as variáveis `SEED_ADMIN_EMAIL`, `SEED_ADMIN_PASSWORD` e `SEED_ADMIN_NAME`.

### 6. Iniciar o servidor
```bash
uvicorn app.main:app --reload
```

Acesse a documentação interativa (Swagger UI) em:
- http://127.0.0.1:8000/docs

---

## Rotas Disponíveis

### Usuários e Autenticação
- `POST /api/register` — Cadastra usuário com senha em hash (`bcrypt`).
<!-- Essa parte foi adicionada ou alterada por Antonio - 2412039 -->
- `POST /api/login` — Autentica com e-mail e senha e retorna token JWT (`Bearer`, expiração de 1 hora).

### Salas
- `GET /api/rooms?page=1&size=10` — Lista salas paginadas (rota pública).
- `POST /api/rooms` — Cria sala (`admin`).
- `PUT /api/rooms/{id}` — Atualiza sala (`admin`).
- `DELETE /api/rooms/{id}` — Remove sala (`admin`).
- `GET /api/rooms/{id}/reservations?date=YYYY-MM-DD` — Lista reservas da sala na data informada.

### Reservas
- `POST /api/reservations` — Cria reserva (valida datas e bloqueia conflito de horário -> `409`).
- `GET /api/reservations/me` — Lista reservas do usuário autenticado.
- `DELETE /api/reservations/{id}` — Cancela reserva (apenas dono ou `admin` -> `403`).

---

<!-- Essa parte foi adicionada ou alterada por Antonio - 2412039 -->
## Popular Banco de Dados Inicial (Seed)
Para criar o administrador inicial (`admin@reservas.com` / `admin123`) e as salas de exemplo:
```bash
python -m app.seed
```

## Teste Rápido com JWT
1. Execute o seed (`python -m app.seed`) ou cadastre um usuário em `POST /api/register`.
2. Faça login em `POST /api/login` informando `email` e `password` para obter o `access_token`.
3. Nas rotas protegidas (ou pelo botão **Authorize** no `/docs`), envie o header **`Authorization: Bearer <access_token>`**.

## Testes Automatizados e Coleção Postman / Insomnia
- **Testes automatizados (`pytest`):**
  ```bash
  pip install -r requirements-dev.txt
  pytest -v
  ```
- **Postman ou Insomnia:** importe o arquivo [testes/Reserva_Salas.postman_collection.json](testes/Reserva_Salas.postman_collection.json) (compatível com ambos) e execute as pastas na ordem `1 → 4` com o servidor rodando.

> Consulte o detalhamento das adições iniciais em [docs/DOCUMENTACAO_AUTENTICACAO_SEED.md](docs/DOCUMENTACAO_AUTENTICACAO_SEED.md) e o guia completo de todas as funções do projeto em [docs/DOCUMENTACAO_COMPLETA_FUNCOES.md](docs/DOCUMENTACAO_COMPLETA_FUNCOES.md).
