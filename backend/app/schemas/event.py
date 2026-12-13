from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EventCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    event_code: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=1, max_length=150)
    venue: str = Field(min_length=1, max_length=150)
    category: str = Field(min_length=1, max_length=50)
    event_date: datetime
    ticket_price: int = Field(ge=0, le=100000)
    seats_available: int = Field(ge=0, le=10000)

    @field_validator("event_code", "name", "venue", "category")
    @classmethod
    def reject_whitespace(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Field cannot be whitespace")
        return value

    @field_validator("event_date")
    @classmethod
    def require_timezone_aware_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("event_date must include timezone information")
        return value.astimezone(timezone.utc)


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_code: str
    name: str
    venue: str
    category: str
    event_date: datetime
    ticket_price: int
    seats_available: int
    created_by: int
