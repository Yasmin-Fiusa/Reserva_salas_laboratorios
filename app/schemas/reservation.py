from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, model_validator


# TODO (Antonio): dá uma conferida nessa validação de datas e fuso horário depois
class ReservationCreate(BaseModel):
    room_id: int = Field(..., gt=0)
    start_time: datetime
    end_time: datetime
    reason: str = Field(..., min_length=1, max_length=255)

    @model_validator(mode="after")
    def validate_dates(self):
        # não faz sentido a reserva terminar antes (ou junto) de começar
        if self.end_time <= self.start_time:
            raise ValueError("A data/hora de término deve ser posterior à data/hora de início.")

        # pega o horário atual no mesmo formato (com ou sem timezone) pra não dar erro na comparação
        now = datetime.now(timezone.utc) if self.start_time.tzinfo else datetime.now()
        if self.start_time < now:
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
