from pydantic import BaseModel, ConfigDict, Field


class RoomBase(BaseModel):
    """Campos comuns compartilhados entre entrada e saída de salas."""

    name: str = Field(..., min_length=1, max_length=100, description="Nome único da sala")
    capacity: int = Field(..., gt=0, description="Capacidade máxima de pessoas (maior que 0)")
    location: str = Field(..., min_length=1, max_length=150, description="Localização física da sala")


class RoomCreate(RoomBase):
    """Schema de entrada para criação de uma nova sala."""

    pass


class RoomUpdate(RoomBase):
    """Schema de entrada para atualização dos dados de uma sala."""

    pass


class RoomResponse(RoomBase):
    """Schema de saída padronizado para representar uma sala."""

    id: int

    # Permite converter diretamente instâncias ORM do SQLAlchemy para este schema
    model_config = ConfigDict(from_attributes=True)


class RoomPaginatedResponse(BaseModel):
    """Schema de saída para listagem paginada de salas."""

    items: list[RoomResponse]
    total: int
    page: int
    size: int
