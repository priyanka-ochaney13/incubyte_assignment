from datetime import datetime
from typing import Optional
from pydantic import BaseModel, StrictInt, field_validator

PRICE_CAP = 100_000
SEATS_CAP = 10_000
ADD_SEATS_CAP = 10_000

class EventOut(BaseModel):
    id: int
    event_code: str
    name: str
    venue: str
    category: str
    event_date: datetime
    ticket_price: int
    seats_available: int
    created_by: int          # add this

    class Config:
        from_attributes = True

class EventCreate(BaseModel):
    event_code: str
    name: str
    venue: str
    category: str
    event_date: datetime
    ticket_price: StrictInt
    seats_available: StrictInt

    @field_validator("event_code", "name", "venue", "category")
    @classmethod
    def not_blank(cls, v):
        if not v or not v.strip():
            raise ValueError("field cannot be blank")
        return v

    @field_validator("seats_available")
    @classmethod
    def validate_seats(cls, v):
        if v < 0 or v > SEATS_CAP:
            raise ValueError("seats out of range")
        return v

    @field_validator("ticket_price")
    @classmethod
    def validate_ticket_price(cls, v):
        if v < 0 or v > PRICE_CAP:
            raise ValueError("ticket price out of range")
        return v

class EventUpdate(BaseModel):
    name: Optional[str] = None
    venue: Optional[str] = None
    category: Optional[str] = None
    event_date: Optional[datetime] = None
    ticket_price: Optional[StrictInt] = None
    event_code: Optional[str] = None
    # seats_available intentionally excluded — cannot be set via PUT

class AddSeats(BaseModel):
    seats: StrictInt

    @field_validator("seats")
    @classmethod
    def validate_seats(cls, v):
        if v <= 0 or v > ADD_SEATS_CAP:
            raise ValueError("seats out of range")
        return v
