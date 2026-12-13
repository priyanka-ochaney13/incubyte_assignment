from datetime import datetime
from pydantic import BaseModel, StrictInt, field_validator

TICKETS_PER_BOOKING_CAP = 100  

class BookingCreate(BaseModel):
    tickets: StrictInt

    @field_validator("tickets")
    @classmethod
    def validate_tickets(cls, v):
        if v < 1 or v > TICKETS_PER_BOOKING_CAP:
            raise ValueError("invalid ticket count")
        return v

class BookingOut(BaseModel):
    id: int
    user_id: int
    event_id: int
    tickets: int
    total_price: int
    booked_at: datetime
    status: str
    cancelled_at: datetime | None = None
    can_cancel: bool = False

    class Config:
        from_attributes = True