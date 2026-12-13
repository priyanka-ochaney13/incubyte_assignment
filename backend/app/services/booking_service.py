from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.event import Event
from app.models.booking import Booking
from app.domain.rules import has_started, calculate_total_price


def book_event(db: Session, event_id: int, user_id: int, tickets: int, now):
    event = (
        db.query(Event)
        .filter(Event.id == event_id, Event.deleted_at.is_(None))
        .first()
    )
    if not event:
        raise HTTPException(404, "event not found")

    if has_started(event.event_date, now):
        raise HTTPException(409, "event has already started")

    result = db.execute(
        Event.__table__.update()
        .where(
            Event.id == event_id,
            Event.seats_available >= tickets,
            Event.event_date > now,
            Event.deleted_at.is_(None),
        )
        .values(seats_available=Event.seats_available - tickets)
    )
    if result.rowcount == 0:
        db.rollback()
        raise HTTPException(409, "not enough seats available")

    booking = Booking(
        user_id=user_id,
        event_id=event_id,
        tickets=tickets,
        total_price=calculate_total_price(event.ticket_price, tickets),
        booked_at=now,
        status="confirmed",
    )
    db.add(booking)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(booking)
    return booking

def list_my_bookings(db: Session, user_id: int, now):
    bookings = (
        db.query(Booking)
        .filter(Booking.user_id == user_id)
        .order_by(Booking.booked_at.desc())
        .all()
    )
    for b in bookings:
        b.can_cancel = b.status == "confirmed" and not has_started(b.event.event_date, now)
    return bookings


def cancel_booking(db: Session, booking_id: int, user_id: int, now):
    booking = (
        db.query(Booking)
        .filter(Booking.id == booking_id, Booking.user_id == user_id)
        .first()
    )
    if not booking:
        raise HTTPException(404, "booking not found")

    if has_started(booking.event.event_date, now):
        raise HTTPException(409, "cannot cancel after event has started")

    result = db.execute(
        Booking.__table__.update()
        .where(Booking.id == booking_id, Booking.status == "confirmed")
        .values(status="cancelled", cancelled_at=now)
    )
    if result.rowcount == 0:
        db.rollback()
        raise HTTPException(409, "booking already cancelled")

    db.execute(
        Event.__table__.update()
        .where(Event.id == booking.event_id)
        .values(seats_available=Event.seats_available + booking.tickets)
    )
    db.commit()
    db.refresh(booking)
    return booking