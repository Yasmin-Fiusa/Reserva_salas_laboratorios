# Documentação Técnica Completa para Desenvolvedores

Este documento detalha **todos os arquivos, classes e funções** do projeto **API de Gerenciamento e Reserva de Salas**, explicando como cada componente funciona internamente, quais regras de negócio aplica, quais decisões técnicas foram tomadas e como resolver problemas comuns durante o uso e a apresentação.

---

## 1. Arquitetura Geral do Projeto

A aplicação segue uma arquitetura em camadas com **FastAPI + SQLAlchemy + SQLite + Alembic + JWT**:

```text
Reserva_salas_laboratorios/
├── .env                         # Variáveis sensíveis locais (ignorado pelo Git)
├── .env.example                 # Modelo versionado de configuração
├── alembic/                     # Migrações de banco de dados
│   ├── env.py
│   └── versions/
│       └── 0001_criar_tabelas.py
├── app/
│   ├── main.py                  # Ponto de entrada FastAPI e handlers de erro
│   ├── database.py              # Conexão SQLAlchemy e sessão por requisição
│   ├── security.py              # Bcrypt, JWT e rotação randômica de 1h
│   ├── seed.py                  # População inicial idempotente (admin + salas)
│   ├── dependencies/
│   │   └── auth.py              # Autenticação Bearer JWT e autorização
│   ├── models/                  # Modelos ORM (tabelas do banco)
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── room.py
│   │   └── reservation.py
│   ├── schemas/                 # Validação de entrada e saída (Pydantic)
│   │   ├── user.py
│   │   ├── room.py
│   │   └── reservation.py
│   └── routers/                 # Endpoints REST da API
│       ├── users.py
│       ├── rooms.py
│       └── reservations.py
├── testes/
│   └── Reserva_Salas.postman_collection.json
└── tests/
    ├── conftest.py
    └── test_api.py
```

---

## 2. Configuração de Ambiente e Banco de Dados

### 2.1. `.env` e `.env.example`
Dados sensíveis e parâmetros configuráveis ficam fora do código-fonte no arquivo `.env` (listado no `.gitignore` para não ir ao Git). O arquivo `.env.example` fica versionado como guia para quem clonar o repositório.

| Variável | Uso no projeto |
| :--- | :--- |
| `DATABASE_URL` | String de conexão do banco (ex.: `sqlite:///./rooms.db`). |
| `JWT_SECRET_KEY` | Chave secreta base usada para compor a assinatura JWT. |
| `JWT_ALGORITHM` | Algoritmo de assinatura do token (padrão `HS256`). |
| `JWT_EXPIRE_MINUTES` | Tempo de vida do token JWT e ciclo de rotação do código de validação (`60` minutos). |
| `SEED_ADMIN_NAME` | Nome do administrador inicial criado pelo seed. |
| `SEED_ADMIN_EMAIL` | E-mail do administrador inicial criado pelo seed. |
| `SEED_ADMIN_PASSWORD` | Senha do administrador inicial criado pelo seed (armazenada em hash `bcrypt`). |

### 2.2. `app/database.py`
Carrega as variáveis de ambiente via `load_dotenv()` e configura a camada de persistência:
- **`SQLALCHEMY_DATABASE_URL`**: lê `DATABASE_URL` do `.env` (fallback `sqlite:///./rooms.db`).
- **`connect_args`**: aplica `{"check_same_thread": False}` apenas quando o banco é SQLite, permitindo que múltiplas requisições assíncronas do FastAPI compartilhem o pool de conexões com segurança.
- **`engine`**: instância do motor SQLAlchemy ligada ao banco.
- **`SessionLocal`**: fábrica de sessões (`autocommit=False`, `autoflush=False`).
- **`Base`**: classe base herdada pelos modelos ORM (`User`, `Room`, `Reservation`).
- **`get_db()`**: função geradora usada como dependência (`Depends(get_db)`) em todas as rotas. Abre uma sessão no início da requisição, entrega ao endpoint via `yield db` e garante o fechamento no bloco `finally`, evitando vazamento de conexões mesmo quando ocorrem exceções.

### 2.3. Migrações Alembic (`alembic/env.py` e `alembic/versions/0001_criar_tabelas.py`)
- **`alembic/env.py`**:
  - Importa `app.models` para registrar todos os modelos no `Base.metadata` (`target_metadata`).
  - **`run_migrations_offline()`**: gera o SQL das migrações sem abrir conexão ativa, usando `str(engine.url)`.
  - **`run_migrations_online()`**: abre conexão real com o `engine` do `app/database.py` e executa as migrações com `render_as_batch=True` (necessário no SQLite para suportar alterações de tabela que o SQLite nativamente restringe).
- **`0001_criar_tabelas.py`**:
  - **`upgrade()`**: cria as tabelas `users`, `rooms` e `reservations`, seus índices (`ix_users_id`, `ix_users_email`, `ix_rooms_id`, `ix_rooms_name`, `ix_reservations_id`, `ix_reservations_room_id`, `ix_reservations_user_id`), chaves estrangeiras e a constraint `check_room_capacity_positive` (`capacity > 0`).
  - **`downgrade()`**: remove as tabelas na ordem inversa das dependências (`reservations` -> `rooms` -> `users`).

---

## 3. Modelos ORM (`app/models/`)

### 3.1. `app/models/user.py` — Classe `User`
Representa a tabela `users`:
- `id`: chave primária inteira indexada.
- `name`: texto até 100 caracteres (`nullable=False`).
- `email`: texto até 150 caracteres, único e indexado (`unique=True`).
- `password_hash`: hash `bcrypt` da senha (até 255 caracteres). Nunca é retornado pela API.
- `role`: perfil do usuário (`"user"` ou `"admin"`, padrão `"user"`).
- `reservations`: relacionamento 1-para-N com `Reservation` (`back_populates="user"`).

### 3.2. `app/models/room.py` — Classe `Room`
Representa a tabela `rooms`:
- `id`: chave primária inteira indexada.
- `name`: nome único da sala/laboratório até 100 caracteres.
- `capacity`: número inteiro com validação também no banco via `CheckConstraint("capacity > 0", name="check_room_capacity_positive")`.
- `location`: descrição da localização física (até 150 caracteres).
- `reservations`: relacionamento 1-para-N com `Reservation` configurado com `cascade="all, delete-orphan"`, garantindo que, ao excluir uma sala, todas as reservas vinculadas a ela sejam removidas automaticamente sem deixar registros órfãos.

### 3.3. `app/models/reservation.py` — Classe `Reservation`
Representa a tabela `reservations`:
- `id`: chave primária inteira indexada.
- `room_id`: chave estrangeira para `rooms.id` (indexada para acelerar consultas de agenda e conflito).
- `user_id`: chave estrangeira para `users.id` (indexada para acelerar `GET /api/reservations/me`).
- `start_time` e `end_time`: colunas `DateTime` obrigatórias que delimitam o intervalo da reserva.
- `reason`: motivo da reserva (até 255 caracteres).
- `room` e `user`: relacionamentos de volta (`back_populates="reservations"`).

---

## 4. Segurança, JWT e Código de Validação Randômico (`app/security.py`)

Centraliza toda a lógica criptográfica e de assinatura de tokens:

### 4.1. Classe `_ValidationCodeManager`
Responsável por manter um **código de validação criptograficamente aleatório** que muda automaticamente a cada **1 hora** (`JWT_EXPIRE_MINUTES`):
- **`__init__(base_secret, expire_minutes)`**: armazena a chave base vinda do `.env` (`JWT_SECRET_KEY`), define o intervalo de rotação (`timedelta(minutes=expire_minutes)`), inicializa uma trava `Lock()` para segurança em concorrência, gera o código inicial via `secrets.token_urlsafe(32)`, define `_previous_code = None` e registra o horário `_rotated_at`.
- **`_rotate_if_needed(now)`**: verifica se `now - _rotated_at >= _rotation_interval`. Quando completa 1 hora, move o código atual para `_previous_code`, gera um novo código randômico (`secrets.token_urlsafe(32)`) e atualiza `_rotated_at`.
- **`get_signing_key(now=None)`**: executa a checagem de rotação dentro do `Lock` e retorna a chave combinada `"{base_secret}:{_current_code}"` para assinar novos tokens.
- **`get_validation_keys(now=None)`**: retorna uma lista com a chave atual e, se houver rotação recente, também a chave do ciclo anterior. Assim, quem fez login pouco antes da virada da hora continua podendo usar o token pelo restante da validade de 1 hora do próprio JWT.
- **`get_current_code(now=None)`**: retorna o código randômico ativo no ciclo atual.

### 4.2. Funções de `app/security.py`
- **`hash_password(plain_password)`**: codifica a senha em UTF-8, gera um salt aleatório com `bcrypt.gensalt()` e retorna o hash em string UTF-8.
- **`verify_password(plain_password, password_hash)`**: retorna `False` para entradas vazias e compara a senha com o hash usando `bcrypt.checkpw`. Captura `ValueError` (por exemplo, senha acima de 72 bytes no `bcrypt >= 5.0` ou hash inválido) para retornar `False` com segurança em vez de gerar erro 500.
- **`create_access_token(subject, extra_claims=None, expires_delta=None)`**: monta o payload com `extra_claims` (ex.: `role`), adiciona os claims reservados `sub` (ID do usuário em string), `jti` (identificador randômico único gerado com `secrets.token_hex(16)`), `iat` (emissão em UTC) e `exp` (`iat + 60 minutos`), e assina o JWT com a chave obtida de `_validation_manager.get_signing_key(now)`.
- **`decode_access_token(token)`**: tenta decodificar o JWT com as chaves retornadas por `_validation_manager.get_validation_keys()`, exigindo algoritmo `HS256` e presença obrigatória dos claims `exp` e `sub`. Se encontrar assinatura válida porém expirada, propaga `jwt.ExpiredSignatureError`; se a assinatura falhar em todas as chaves ativas, propaga `jwt.InvalidSignatureError` / `jwt.InvalidTokenError`.

---

## 5. Autenticação e Autorização (`app/dependencies/auth.py`)

- **`bearer_scheme`**: instância de `HTTPBearer(auto_error=False)` para ler o header `Authorization: Bearer <token>` e habilitar o botão **Authorize** no Swagger UI (`/docs`).
- **`_unauthorized_exception(detail)`**: função auxiliar que constrói uma `HTTPException` com status `401`, mensagem padronizada e header `WWW-Authenticate: Bearer`.
- **`get_current_user(credentials, db)`**:
  1. Verifica se o token Bearer foi enviado.
  2. Chama `decode_access_token(credentials.credentials)` e converte `payload["sub"]` para `int`.
  3. Trata separadamente token expirado (`"Token expirado. Faça login novamente."`) e token malformado/inválido (`"Token de autenticação inválido."`).
  4. Consulta o `User` no banco pelo ID extraído; se o usuário não existir, retorna `401`.
  5. Retorna o objeto ORM `User` autenticado para a rota.
- **`require_admin(current_user)`**: depende de `get_current_user` e verifica `current_user.role != "admin"`. Se não for administrador, lança `403 Forbidden`.
- **`check_reservation_cancel_permission(reservation, current_user)`**: centraliza a regra de permissão de cancelamento. Permite continuar apenas se `reservation.user_id == current_user.id` (dono da reserva) **ou** `current_user.role == "admin"`; caso contrário, lança `403 Forbidden`.

---

## 6. Schemas Pydantic (`app/schemas/`)

### 6.1. `app/schemas/user.py`
- **`UserCreate`**: valida entrada do cadastro (`name` 2–100 chars, `email` 5–150 chars, `password` 6–72 chars devido ao limite do bcrypt). Não aceita `role` na entrada para impedir que alguém se cadastre como administrador pela API.
- **`UserLogin`**: valida entrada do login (`email` 5–150 chars, `password` mínimo 1 char).
- **`TokenResponse`**: padroniza a resposta do login (`access_token`, `token_type="bearer"`, `expires_in`).
- **`UserResponse`**: serializa o usuário na resposta (`id`, `name`, `email`, `role`) com `from_attributes=True`, omitindo `password_hash`.

### 6.2. `app/schemas/room.py`
- **`RoomBase`**: campos compartilhados (`name` 1–100 chars, `capacity > 0`, `location` 1–150 chars).
- **`RoomCreate` e `RoomUpdate`**: herdam de `RoomBase` para criação e atualização de salas.
- **`RoomResponse`**: inclui `id` com `from_attributes=True`.
- **`RoomPaginatedResponse`**: estrutura a listagem paginada (`items`, `total`, `page`, `size`).

### 6.3. `app/schemas/reservation.py`
- **`ReservationCreate`**: valida entrada de criação de reserva (`room_id > 0`, `start_time`, `end_time`, `reason` 1–255 chars):
  - **`validate_reason_not_blank(value)`** (`@field_validator("reason")`): remove espaços extras com `.strip()` e rejeita strings compostas apenas por espaços em branco (`422`).
  - **`validate_dates()`** (`@model_validator(mode="after")`):
    1. Garante que `start_time` e `end_time` tenham o mesmo padrão de fuso horário (ambos com fuso ou ambos sem), evitando `TypeError` (`500`).
    2. Se vierem com fuso horário (ex.: sufixo `Z` em UTC), converte ambos para horário local sem `tzinfo` (`astimezone().replace(tzinfo=None)`) para compatibilidade com o armazenamento `DateTime` do SQLite.
    3. Valida `end_time > start_time`.
    4. Valida `start_time >= datetime.now()` (bloqueia reservas no passado).
- **`ReservationResponse`**: retorna `id`, `room_id`, `user_id`, `start_time`, `end_time` e `reason` com `from_attributes=True`.

---

## 7. Rotas da API (`app/routers/`)

### 7.1. `app/routers/users.py` (`/api`)
- **`register_user` (`POST /api/register` -> `201`)**: verifica se já existe usuário com o mesmo e-mail (`409` se existir), gera o hash `bcrypt` da senha, força `role="user"` e persiste no banco.
- **`login_user` (`POST /api/login` -> `200`)**: busca o usuário por e-mail, verifica a senha com `verify_password`, retorna `401` (`"E-mail ou senha inválidos."`) se falhar ou gera JWT válido por 1 hora (`expires_in=3600`) com `create_access_token`.

### 7.2. `app/routers/rooms.py` (`/api/rooms`)
- **`list_rooms` (`GET /api/rooms` -> `200`)**: rota pública com paginação via query params (`page >= 1`, `1 <= size <= 100`), retornando `items`, `total`, `page` e `size`.
- **`list_room_reservations_by_date` (`GET /api/rooms/{id}/reservations?date=YYYY-MM-DD` -> `200`)**: protegida por `get_current_user`. Valida se a sala existe (`404`), calcula o intervalo `[00:00:00, 23:59:59.999999]` do dia informado e retorna todas as reservas que cruzam aquele dia (`start_time <= day_end` e `end_time >= day_start`) ordenadas por `start_time`.
- **`create_room` (`POST /api/rooms` -> `201`)**: restrita a `require_admin`. Valida unicidade do nome (`409`) e salva a nova sala.
- **`update_room` (`PUT /api/rooms/{id}` -> `200`)**: restrita a `require_admin`. Verifica se a sala existe (`404`), garante que o novo nome não colida com outra sala (`Room.id != id`, retornando `409`) e atualiza `name`, `capacity` e `location`.
- **`delete_room` (`DELETE /api/rooms/{id}` -> `204`)**: restrita a `require_admin`. Verifica se a sala existe (`404`) e remove do banco (acionando o cascade das reservas).

### 7.3. `app/routers/reservations.py` (`/api/reservations`)
- **`create_reservation` (`POST /api/reservations` -> `201`)**: protegida por `get_current_user`.
  1. Verifica se a sala existe (`404` se não existir).
  2. Executa a detecção de conflito de horário na mesma sala usando a regra de sobreposição de intervalos:
     `Reservation.start_time < reservation_data.end_time` **e** `Reservation.end_time > reservation_data.start_time`.
     Se houver interseção, retorna `409 Conflict`. Reservas encostadas (ex.: `10:00–11:00` e `11:00–12:00`) não satisfazem as duas desigualdades estritas simultaneamente e são permitidas.
  3. Cria a reserva associada a `current_user.id`.
- **`list_my_reservations` (`GET /api/reservations/me` -> `200`)**: protegida por `get_current_user`. Retorna todas as reservas onde `Reservation.user_id == current_user.id`, ordenadas por `start_time` crescente.
- **`cancel_reservation` (`DELETE /api/reservations/{id}` -> `204`)**: protegida por `get_current_user`. Busca a reserva (`404` se não existir), valida permissão com `check_reservation_cancel_permission(reservation, current_user)` (`403` se não for dono nem admin) e remove o registro do banco.

---

## 8. Aplicação FastAPI e Tratamento Global de Erros (`app/main.py`)

Configura a instância `app = FastAPI(...)`, registra os routers (`users`, `rooms`, `reservations`) e padroniza todas as respostas de erro da API:
- **`http_exception_handler(request, exc)`**: intercepta `StarletteHTTPException` (`401`, `403`, `404`, `409`, etc.) e devolve JSON no formato `{"status": ..., "message": ...}`.
- **`validation_exception_handler(request, exc)`**: intercepta `RequestValidationError` (`422`) do Pydantic/FastAPI, remove prefixos internos (`body`, `query`, `path`) do caminho de cada campo com erro e retorna `{"status": 422, "message": "Erro de validação nos dados enviados.", "errors": [{"field": ..., "message": ...}]}`.
- **`generic_exception_handler(request, exc)`**: captura exceções inesperadas não tratadas (`500`) sem vazar stack trace na resposta HTTP.

---

## 9. Script de Seed (`app/seed.py`)

Responsável por popular dados iniciais de forma **idempotente** (seguro para executar várias vezes sem erro nem duplicação):
- **`SAMPLE_ROOMS`**: tupla com 5 salas/laboratórios iniciais (`Laboratório de Informática 01`, `Laboratório de Redes e Hardware`, `Sala de Reuniões 101`, `Auditório Principal`, `Laboratório de Química Aplicada`).
- **`get_seed_admin_config()`**: carrega `.env` e lê `SEED_ADMIN_NAME`, `SEED_ADMIN_EMAIL` e `SEED_ADMIN_PASSWORD`. Lança `RuntimeError` orientativo caso e-mail ou senha não estejam definidos no `.env`.
- **`seed_admin(db)`**: verifica se já existe usuário com `SEED_ADMIN_EMAIL`; caso contrário, cria o registro com `role="admin"` e senha criptografada via `hash_password`.
- **`seed_rooms(db)`**: consulta os nomes das salas já existentes no banco em uma única query e insere apenas as salas de `SAMPLE_ROOMS` que ainda faltarem.
- **`run_seed(db=None)`**: quando executada sem sessão injetada (`db is None`), cria as tabelas via `Base.metadata.create_all(bind=engine)` e abre uma sessão via `SessionLocal()`. Executa `seed_admin` e `seed_rooms`, faz `commit()` ou `rollback()` em erro e retorna um dicionário resumo (`admin_created`, `admin_email`, `rooms_created`).
- **`main()`**: ponto de entrada CLI (`python -m app.seed` ou `python app/seed.py`) que imprime o resultado do seed.

---

## 10. Testes Automatizados e Coleção Postman/Insomnia

- **`tests/conftest.py`**:
  - Cria um banco SQLite em memória (`sqlite://`) com `StaticPool` isolado por teste.
  - Fixtures `db_session` e `client` (sobreescreve `get_db` no FastAPI via `dependency_overrides`).
  - Helpers `criar_usuario`, `fazer_login`, `token_de`, `auth`, `horario`.
  - Fixtures `admin_token`, `user_token` e `sala`.
- **`tests/test_api.py`**: valida cadastro, proteção contra promoção indevida a `admin`, duplicidade de e-mail, login, expiração JWT de 1 hora, rotação randômica de 1 hora do código de validação, rejeição de header antigo `X-User-Id` e tokens inválidos/expirados, CRUD de salas por admin, reservas, conflito e reservas adjacentes, validações de datas/fuso/motivo em branco, `GET /api/reservations/me`, `GET /api/rooms/{id}/reservations`, cancelamento por dono/outro usuário/admin, liberação do horário após cancelamento e idempotência do `seed.py`.
- **`testes/Reserva_Salas.postman_collection.json`**: coleção completa (pastas 1 a 4) com scripts de pré-requisição para datas dinâmicas e testes automatizados cobrindo status `200`, `201`, `204`, `401`, `403`, `404`, `409` e `422`. Pode ser importada diretamente tanto no **Postman** quanto no **Insomnia**.

---

## 11. Resumo de Decisões, Dificuldades e Soluções (Apoio para Apresentação)

1. **Segurança da senha com `bcrypt` e limite de 72 bytes:** o `bcrypt >= 5.0` lança `ValueError` quando recebe mais de 72 bytes. A solução combinou `max_length=72` no `UserCreate` e tratamento seguro de `ValueError` dentro de `verify_password`, evitando erro `500` no login.
2. **Substituição do `X-User-Id` por JWT Bearer (`HTTPBearer`):** durante o desenvolvimento inicial usou-se um header temporário para destravar as rotas de salas e reservas. Na integração final, `get_current_user` passou a validar `Authorization: Bearer <token>`, mantendo `require_admin` e `check_reservation_cancel_permission` desacoplados da origem do usuário.
3. **Código de validação randômico com rotação de 1 hora e proteção no `.env`:** dados sensíveis (`DATABASE_URL`, `JWT_SECRET_KEY`, credenciais do seed) foram movidos para `.env`. Além disso, `_ValidationCodeManager` renova um segredo aleatório (`secrets.token_urlsafe(32)`) a cada 60 minutos mantendo a chave do ciclo anterior somente durante a janela de validade dos tokens já emitidos, evitando queda abrupta de sessão perto da virada de hora.
4. **Fuso horário misto em reservas:** clientes diferentes podem enviar datas com `Z`/offset ou sem fuso horário. `ReservationCreate.validate_dates` bloqueia mistura de formatos na mesma requisição (`422`) e normaliza datas com fuso para horário local sem `tzinfo` antes de comparar e salvar no SQLite.
5. **Prevenção de conflitos permitindo horários encostados:** a condição estrita `novo_inicio < fim_existente AND novo_fim > inicio_existente` bloqueia qualquer sobreposição (parcial, total ou idêntica) sem impedir que uma nova reserva comece exatamente no minuto em que a anterior termina.
6. **Integração pós-merge entre branches:** na revisão final identificamos e removemos classes duplicadas em `app/schemas/user.py` e alinhamos 3 asserções da coleção Postman às mensagens reais da API (`"E-mail ou senha inválidos."` e `"Token de autenticação inválido."`).
