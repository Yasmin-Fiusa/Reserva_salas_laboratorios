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

### 3. Iniciar o servidor
```bash
uvicorn app.main:app --reload
```

Acesse a documentação interativa (Swagger UI) em:
- http://127.0.0.1:8000/docs

---

## Rotas Disponíveis

### Usuários e Autenticação
- `POST /api/register` — Cadastra usuário com senha em hash (`bcrypt`).
- `POST /api/login` — *(TODO: Antonio — autenticação com JWT)*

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

## Teste Rápido (antes do JWT ficar pronto)
1. Crie um usuário `admin` em `POST /api/register` e anote o `id` retornado (ex.: `1`).
2. Nas rotas protegidas, envie o header **`X-User-Id`** com o `id` do usuário.
