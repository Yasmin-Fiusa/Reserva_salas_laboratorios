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

### 3. Criar as tabelas (Alembic)
```bash
alembic upgrade head
```

### 4. Criar o administrador inicial
```bash
python -m app.seed
```
Por padrão cria o admin `admin@admin.com` com senha `admin123`
(dá pra trocar com as variáveis `ADMIN_EMAIL`, `ADMIN_PASSWORD` e `ADMIN_NAME`).

### 5. Iniciar o servidor
```bash
uvicorn app.main:app --reload
```

Acesse a documentação interativa (Swagger UI) em:
- http://127.0.0.1:8000/docs

---

## Rotas Disponíveis

### Usuários e Autenticação
- `POST /api/register` — Cadastra usuário com senha em hash (`bcrypt`). Sempre cria com perfil `user`.
- `POST /api/login` — Recebe `email` e `password` e devolve o token JWT (vale 1 hora).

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

## Como usar o token
1. Faça login em `POST /api/login` e copie o `access_token`.
2. Nas rotas protegidas envie o header `Authorization: Bearer <token>`.
   No Swagger (`/docs`) é só clicar em **Authorize** e colar o token.
