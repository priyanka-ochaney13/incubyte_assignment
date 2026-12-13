from datetime import datetime
from pydantic import BaseModel, StrictInt

TICKETS_PER_BOOKING_CAP = 100  # matches the CheckConstraint on Booking.tickets


class BookingCreate(BaseModel):
    event_id: StrictInt
    tickets: StrictInt
    # Range/cap validation happens in the service layer, not here,
    # so a missing/invalid event still returns 404 before 422.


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
    event_name: str | None = None
    event_date: datetime | None = None

    class Config:
        from_attributes = True