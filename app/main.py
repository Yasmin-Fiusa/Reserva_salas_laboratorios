from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.database import Base, engine
from app.models import reservation as reservation_model  # noqa: F401
from app.models import room as room_model  # noqa: F401
from app.models import user as user_model  # noqa: F401
from app.routers import reservations, rooms, users

# Cria as tabelas no banco SQLite automaticamente ao iniciar a aplicação
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Sistema de Gerenciamento e Reserva de Salas",
    description="API backend para gerenciamento de salas, usuários e reservas.",
    version="1.0.0",
)


# Manipulador global para erros HTTP (ex: 401, 403, 404, 409)
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status": exc.status_code,
            "message": str(exc.detail),
        },
    )


# Manipulador global para erros de validação do Pydantic (422)
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    formatted_errors = []
    for error in exc.errors():
        # Ignora o prefixo de localização ('body', 'query', 'path') para exibir apenas o nome do campo
        loc = [str(part) for part in error["loc"] if part not in ("body", "query", "path")]
        field_name = ".".join(loc) if loc else "request"
        formatted_errors.append(
            {
                "field": field_name,
                "message": error["msg"],
            }
        )

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "status": status.HTTP_422_UNPROCESSABLE_ENTITY,
            "message": "Erro de validação nos dados enviados.",
            "errors": formatted_errors,
        },
    )


# Manipulador global para erros inesperados do servidor (500)
@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "status": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message": "Erro interno inesperado no servidor.",
        },
    )


# Registra as rotas da aplicação
app.include_router(users.router)
app.include_router(rooms.router)
app.include_router(reservations.router)
