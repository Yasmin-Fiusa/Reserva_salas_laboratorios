from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ReservationCreate(BaseModel):
    room_id: int = Field(..., gt=0)
    start_time: datetime
    end_time: datetime
    reason: str = Field(..., min_length=1, max_length=255)

    @field_validator("reason")
    @classmethod
    def validate_reason_not_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("O motivo da reserva não pode estar vazio.")
        return stripped

    @model_validator(mode="after")
    def validate_dates(self):
        if (self.start_time.tzinfo is None) != (self.end_time.tzinfo is None):
            raise ValueError(
                "As datas de início e término devem seguir o mesmo padrão de fuso horário."
            )

        if self.start_time.tzinfo is not None:
            self.start_time = self.start_time.astimezone().replace(tzinfo=None)
            self.end_time = self.end_time.astimezone().replace(tzinfo=None)

        # não faz sentido a reserva terminar antes (ou junto) de começar
        if self.end_time <= self.start_time:
            raise ValueError("A data/hora de término deve ser posterior à data/hora de início.")

        if self.start_time < datetime.now():
            raise ValueError("Não é possível criar uma reserva em uma data/hora no passado.")

        return self


class ReservationResponse(BaseModel):
    id: int
    room_id: int
    user_id: int
    start_time: datetime
    end_time: datetime
    reason: str

    model_config = ConfigDict(from_attributes=True)
