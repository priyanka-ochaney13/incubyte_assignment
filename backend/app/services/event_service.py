from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.event import Event


class EventService:
    def __init__(self, db: Session):
        self.db = db

    def create_event(
        self,
        *,
        event_code: str,
        name: str,
        venue: str,
        category: str,
        event_date,
        ticket_price: int,
        seats_available: int,
        created_by: int,
    ) -> Event:
        event = Event(
            event_code=event_code.strip().upper(),
            name=name.strip(),
            venue=venue.strip(),
            category=category.strip().lower(),
            event_date=event_date,
            ticket_price=ticket_price,
            seats_available=seats_available,
            created_by=created_by,
        )

        self.db.add(event)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError("Event code already exists") from exc

        self.db.refresh(event)
        return event
