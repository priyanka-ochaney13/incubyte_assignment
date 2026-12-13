from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from app.models.booking import Booking
from app.models.event import Event
from app.models.user import User


def create_user(db: Session, **overrides) -> User:
    unique = uuid4().hex
    values = {
        "name": "Test User",
        "email": f"user-{unique}@example.com",
        "password_hash": "already-hashed-password",
        "role": "user",
        "created_at": datetime.now(timezone.utc),
    }
    values.update(overrides)

    user = User(**values)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def create_event(db: Session, **overrides) -> Event:
    unique = uuid4().hex[:12].upper()
    creator_id = overrides.pop(
        "created_by",
        None,
    )
    if creator_id is None:
        creator_id = create_user(db).id

    now = datetime.now(timezone.utc)
    values = {
        "event_code": f"EVT-{unique}",
        "name": "Test Event",
        "venue": "Test Venue",
        "category": "conference",
        "event_date": now + timedelta(days=30),
        "ticket_price": 500,
        "seats_available": 100,
        "created_by": creator_id,
        "created_at": now,
        "updated_at": None,
        "deleted_at": None,
    }
    values.update(overrides)

    event = Event(**values)
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def create_booking(db: Session, **overrides) -> Booking:
    user_id = overrides.pop("user_id", None)
    if user_id is None:
        user_id = create_user(db).id

    event_id = overrides.pop("event_id", None)
    event = overrides.pop("event", None)
    if event_id is None:
        if event is None:
            event = create_event(db)
        event_id = event.id
        ticket_price = event.ticket_price
    else:
        ticket_price = db.get(Event, event_id).ticket_price

    status = overrides.pop("status", "confirmed")
    cancelled_at = overrides.pop("cancelled_at", None)
    if status == "cancelled" and cancelled_at is None:
        cancelled_at = datetime.now(timezone.utc)

    tickets = overrides.pop("tickets", 1)
    values = {
        "user_id": user_id,
        "event_id": event_id,
        "tickets": tickets,
        "total_price": overrides.pop("total_price", ticket_price * tickets),
        "booked_at": datetime.now(timezone.utc),
        "status": status,
        "cancelled_at": cancelled_at,
    }
    values.update(overrides)

    booking = Booking(**values)
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking
