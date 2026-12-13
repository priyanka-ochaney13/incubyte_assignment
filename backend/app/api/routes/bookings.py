from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.clock import Clock, get_clock
from app.api.deps import get_current_user
from app.schemas.booking import BookingCreate, BookingOut
from app.services import booking_service

router = APIRouter(tags=["bookings"])


@router.post("/api/bookings", response_model=BookingOut, status_code=201)
def book_event(
    data: BookingCreate,
    db: Session = Depends(get_db),
    clock: Clock = Depends(get_clock),
    user=Depends(get_current_user),
):
    return booking_service.book_event(db, data.event_id, user.id, data.tickets, clock.now())


@router.get("/api/bookings/me", response_model=list[BookingOut])
def my_bookings(
    db: Session = Depends(get_db),
    clock: Clock = Depends(get_clock),
    user=Depends(get_current_user),
):
    return booking_service.list_my_bookings(db, user.id, clock.now())


@router.delete("/api/bookings/{booking_id}", response_model=BookingOut)
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    clock: Clock = Depends(get_clock),
    user=Depends(get_current_user),
):
    return booking_service.cancel_booking(db, booking_id, user.id, clock.now())