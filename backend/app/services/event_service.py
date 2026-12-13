from datetime import datetime, time, timezone
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.event import Event
from app.repositories import event_repo
from app.domain.errors import DomainValidationError

def normalise_code(code: str) -> str:
    return code.strip().upper()

def normalise_category(category: str) -> str:
    return category.strip().lower()

def create_event(db: Session, data, created_by: int, now):
    if data.event_date <= now:
        raise HTTPException(422, "event_date must be in the future")

    event = Event(
        event_code=normalise_code(data.event_code),
        name=data.name.strip(),
        venue=data.venue.strip(),
        category=normalise_category(data.category),
        event_date=data.event_date,
        ticket_price=data.ticket_price,
        seats_available=data.seats_available,
        created_by=created_by,
        created_at=now,
    )
    db.add(event)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "event_code already in use")
    db.refresh(event)
    return event

def list_events(db: Session, now):
    return event_repo.active_upcoming_query(db, now).order_by(Event.event_date.asc()).all()

def search_events(db: Session, now, name, venue, category, date_from, date_to, price_min, price_max):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(422, "from date after to date")
    if price_min is not None and price_max is not None and price_min > price_max:
        raise HTTPException(422, "min price above max price")
    if price_min is not None and price_min < 0:
        raise HTTPException(422, "price_min cannot be negative")

    # bare "to" date covers the whole day UTC
    if date_to and date_to.time() == time.min:
        date_to = datetime.combine(date_to.date(), time.max, tzinfo=timezone.utc)

    return event_repo.search(db, now, name, venue, category, date_from, date_to, price_min, price_max)

def update_event(db: Session, event_id: int, data, now):
    event = event_repo.get_active_event(db, event_id)
    if not event:
        raise HTTPException(404, "event not found")

    updates = data.model_dump(exclude_unset=True)

    if "event_code" in updates:
        new_code = normalise_code(updates["event_code"])
        existing = event_repo.get_by_code(db, new_code, exclude_id=event.id)
        if existing:
            raise HTTPException(409, "event_code already in use")
        event.event_code = new_code

    if "event_date" in updates:
        if updates["event_date"] <= now:
            raise HTTPException(422, "event_date must be in the future")
        event.event_date = updates["event_date"]

    if "ticket_price" in updates:
        if updates["ticket_price"] < 0:
            raise HTTPException(422, "price cannot be negative")
        event.ticket_price = updates["ticket_price"]

    if "name" in updates:
        event.name = updates["name"].strip()
    if "venue" in updates:
        event.venue = updates["venue"].strip()
    if "category" in updates:
        event.category = normalise_category(updates["category"])

    event.updated_at = now
    db.commit()
    db.refresh(event)
    return event

def soft_delete_event(db: Session, event_id: int, now):
    event = event_repo.get_active_event(db, event_id)
    if not event:
        raise HTTPException(404, "event not found")
    event.deleted_at = now
    db.commit()

def add_seats(db: Session, event_id: int, seats: int):
    from app.schemas.event import SEATS_CAP
    result = db.execute(
        Event.__table__.update()
        .where(Event.id == event_id, Event.deleted_at.is_(None))
        .where((Event.seats_available + seats) <= SEATS_CAP)
        .values(seats_available=Event.seats_available + seats)
    )
    if result.rowcount == 0:
        event = event_repo.get_active_event(db, event_id)
        if not event:
            db.rollback()
            raise HTTPException(404, "event not found")
        db.rollback()
        raise HTTPException(422, "seat cap exceeded")
    db.commit()
    return event_repo.get_active_event(db, event_id)