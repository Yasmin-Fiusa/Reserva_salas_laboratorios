<!-- Essa parte foi adicionada ou alterada por Antonio - 2412039 -->
# Documentação das Implementações de Autenticação JWT e Seed

**Responsável pelas adições e alterações documentadas neste arquivo:** `Antonio - 2412039`

---

## 1. Visão Geral

Este documento registra todas as funcionalidades adicionadas e ajustadas no backend da **API de Gerenciamento e Reserva de Salas**, seguindo padrões de Clean Code (responsabilidade única, reaproveitamento sem duplicação de lógica e alterações mínimas no código já existente):

1. **Rota `POST /api/login`** retornando token JWT (`Bearer`) com expiração de **1 hora (3600 segundos)**.
2. **Substituição do header temporário `X-User-Id`** na dependência `get_current_user` pela **validação real do JWT** via `Authorization: Bearer <token>`.
3. **Script idempotente de seed** (`app/seed.py`) para criação do usuário administrador inicial e de 5 salas/laboratórios de exemplo.
4. **Atualização mínima de dependências e documentação principal** (`requirements.txt` e `README.md`).

> **Preservação do código existente:** Rotas de salas (`app/routers/rooms.py`), reservas (`app/routers/reservations.py`), cadastro (`POST /api/register`), modelos SQLAlchemy (`app/models/*`), conexão com banco (`app/database.py`) e manipuladores globais de erro (`app/main.py`) foram mantidos intactos.

---

## 2. Resumo dos Arquivos Adicionados e Alterados

| Arquivo | Tipo | Finalidade |
| :--- | :--- | :--- |
| `app/security.py` | **Adicionado** | Hash/verificação `bcrypt`, geração e decodificação de tokens JWT (`HS256`, expiração de 60 minutos). |
| `app/schemas/user.py` | **Alterado** | Adição dos schemas `UserLogin` e `TokenResponse`. |
| `app/routers/users.py` | **Alterado** | Implementação da rota `POST /api/login`. |
| `app/dependencies/auth.py` | **Alterado** | Substituição do header `X-User-Id` por validação JWT Bearer em `get_current_user`. |
| `app/seed.py` | **Adicionado** | Script idempotente para criar administrador inicial e 5 salas de exemplo. |
| `requirements.txt` | **Alterado** | Inclusão da biblioteca `PyJWT`. |
| `README.md` | **Alterado** | Atualização das instruções de login, seed e autenticação via Bearer token. |
| `docs/DOCUMENTACAO_AUTENTICACAO_SEED.md` | **Adicionado** | Documentação completa das entregas realizadas. |

---

## 3. Detalhamento Técnico

### 3.1. Módulo de Segurança (`app/security.py`)

Criado para centralizar a configuração criptográfica e evitar duplicação entre o login, a validação de rotas protegidas e o script de seed:

- **Configuração JWT:**
  - `ALGORITHM = "HS256"`
  - `ACCESS_TOKEN_EXPIRE_MINUTES = 60`
  - `ACCESS_TOKEN_EXPIRE_SECONDS = 3600` (1 hora)
  - `SECRET_KEY`: lida da variável de ambiente `JWT_SECRET_KEY`, com fallback de desenvolvimento (`DEFAULT_DEV_SECRET_KEY` com mais de 32 bytes para atender à recomendação RFC 7518 do `PyJWT`).
- **Funções disponíveis:**
  - `hash_password(plain_password: str) -> str`: gera hash seguro com `bcrypt`.
  - `verify_password(plain_password: str, password_hash: str) -> bool`: valida a senha com `bcrypt.checkpw`, tratando strings vazias e `ValueError` (como senhas acima de 72 bytes no `bcrypt >= 5.0` ou hashes inválidos) retornando `False`.
  - `create_access_token(subject, extra_claims=None, expires_delta=None) -> str`: gera JWT com os claims `sub` (ID do usuário em string), `iat` (emissão UTC) e `exp` (expiração UTC padrão de 1 hora), garantindo que `extra_claims` não sobrescrevam os claims reservados.
  - `decode_access_token(token: str) -> dict`: valida assinatura com `HS256` e exige a presença obrigatória dos claims `exp` e `sub`.

---

### 3.2. Schemas de Login e Token (`app/schemas/user.py`)

Foram adicionados dois schemas Pydantic mantendo `UserCreate` e `UserResponse` inalterados:

- **`UserLogin`**:
  - `email`: `str` (`min_length=5`, `max_length=150`)
  - `password`: `str` (`min_length=1`)
- **`TokenResponse`**:
  - `access_token`: `str`
  - `token_type`: `str = "bearer"`
  - `expires_in`: `int` (`3600`)

---

### 3.3. Endpoint `POST /api/login` (`app/routers/users.py`)

Implementado no router `/api` (`login_user`):

- **Requisição (`application/json`):**
  ```json
  {
    "email": "admin@reservas.com",
    "password": "admin123"
  }
  ```
- **Fluxo de execução:**
  1. Busca o usuário pelo `email` informado.
  2. Verifica a senha com `verify_password(login_data.password, user.password_hash)`.
  3. Caso usuário não exista ou a senha não confira, retorna **`401 Unauthorized`** com a mensagem genérica `"E-mail ou senha inválidos."` (evitando enumeração de contas).
  4. Em caso de sucesso, gera o token JWT contendo `sub` = `str(user.id)` e `role` = `user.role`, com validade de **1 hora**.
- **Resposta `200 OK`:**
  ```json
  {
    "access_token": "<token_jwt>",
    "token_type": "bearer",
    "expires_in": 3600
  }
  ```

---

### 3.4. Validação Real do JWT em `get_current_user` (`app/dependencies/auth.py`)

O header temporário `X-User-Id` foi removido e substituído pelo esquema padrão `HTTPBearer(auto_error=False)` do FastAPI:

- **Esquema:** `Authorization: Bearer <token>` (habilita automaticamente o botão **Authorize** no Swagger UI `/docs` para colar o token).
- **Validações executadas em `get_current_user`:**
  1. Verifica se o header `Authorization: Bearer <token>` foi enviado; caso contrário, retorna **`401 Unauthorized`** (`"Não autenticado. Informe um token Bearer válido."`).
  2. Decodifica o token via `decode_access_token`.
  3. Se o token estiver expirado (`jwt.ExpiredSignatureError`), retorna **`401 Unauthorized`** (`"Token expirado. Faça login novamente."`).
  4. Se a assinatura, estrutura ou claim `sub` forem inválidos, retorna **`401 Unauthorized`** (`"Token de autenticação inválido."`).
  5. Busca o usuário correspondente no banco de dados por `User.id == user_id`; se não existir mais, retorna **`401 Unauthorized`** (`"Usuário autenticado não encontrado."`).
- **Integração:** `require_admin` e `check_reservation_cancel_permission` permanecem inalterados e passam a depender automaticamente do usuário autenticado via JWT.

---

### 3.5. Script de Seed (`app/seed.py`)

O script `app/seed.py` garante que as tabelas existam (`Base.metadata.create_all`) quando executado via CLI e popula o banco de forma **idempotente** (pode ser executado múltiplas vezes sem duplicar registros nem gerar erros de unicidade).

#### Administrador Inicial
- **Nome:** `Administrador` (configurável via `SEED_ADMIN_NAME`)
- **E-mail:** `admin@reservas.com` (configurável via `SEED_ADMIN_EMAIL`)
- **Senha padrão:** `admin123` (configurável via `SEED_ADMIN_PASSWORD`, armazenada com hash `bcrypt`)
- **Perfil (`role`):** `admin`

#### Salas de Exemplo (`SAMPLE_ROOMS`)
1. **Laboratório de Informática 01** — Capacidade: `30` — Localização: `Bloco A - 1º Andar`
2. **Laboratório de Redes e Hardware** — Capacidade: `20` — Localização: `Bloco A - 2º Andar`
3. **Sala de Reuniões 101** — Capacidade: `12` — Localização: `Bloco B - Térreo`
4. **Auditório Principal** — Capacidade: `100` — Localização: `Bloco C - Térreo`
5. **Laboratório de Química Aplicada** — Capacidade: `24` — Localização: `Bloco D - 1º Andar`

#### Como executar o seed
A partir da raiz do projeto:
```bash
python -m app.seed
```
Também funciona executando diretamente:
```bash
python app/seed.py
```

---

## 4. Variáveis de Ambiente Opcionais

| Variável | Descrição | Valor Padrão |
| :--- | :--- | :--- |
| `JWT_SECRET_KEY` | Chave secreta usada para assinar e validar tokens JWT (recomendado >= 32 bytes em produção). | Chave padrão de desenvolvimento |
| `SEED_ADMIN_NAME` | Nome do administrador inicial criado pelo seed. | `Administrador` |
| `SEED_ADMIN_EMAIL` | E-mail do administrador inicial criado pelo seed. | `admin@reservas.com` |
| `SEED_ADMIN_PASSWORD` | Senha do administrador inicial criado pelo seed. | `admin123` |

---

## 5. Exemplo de Uso Rápido (Fluxo Completo)

1. Instalar dependências:
   ```bash
   pip install -r requirements.txt
   ```
2. Popular o banco com o admin inicial e salas de exemplo:
   ```bash
   python -m app.seed
   ```
3. Iniciar o servidor:
   ```bash
   uvicorn app.main:app --reload
   ```
4. Autenticar no endpoint `POST /api/login`:
   ```bash
   curl -X POST "http://127.0.0.1:8000/api/login" \
     -H "Content-Type: application/json" \
     -d "{\"email\": \"admin@reservas.com\", \"password\": \"admin123\"}"
   ```
5. Utilizar o `access_token` retornado nas rotas protegidas:
   ```bash
   curl -X POST "http://127.0.0.1:8000/api/rooms" \
     -H "Authorization: Bearer SEU_TOKEN_AQUI" \
     -H "Content-Type: application/json" \
     -d "{\"name\": \"Sala 202\", \"capacity\": 25, \"location\": \"Bloco B - 2º Andar\"}"
   ```
