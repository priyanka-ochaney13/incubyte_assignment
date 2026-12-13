from sqlalchemy import and_, or_
from sqlalchemy.orm import Session
from app.models.event import Event

def active_upcoming_query(db: Session, now):
    return db.query(Event).filter(
        Event.deleted_at.is_(None),
        Event.event_date > now,
    )

def get_active_event(db: Session, event_id: int):
    return db.query(Event).filter(
        Event.id == event_id,
        Event.deleted_at.is_(None),
    ).first()

def get_by_code(db: Session, code: str, exclude_id: int = None):
    q = db.query(Event).filter(Event.event_code == code)
    if exclude_id:
        q = q.filter(Event.id != exclude_id)
    return q.first()

def escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

def search(db: Session, now, name=None, venue=None, category=None,
           date_from=None, date_to=None, price_min=None, price_max=None):
    q = active_upcoming_query(db, now)
    if name:
        q = q.filter(Event.name.ilike(f"%{escape_like(name)}%", escape="\\"))
    if venue:
        q = q.filter(Event.venue.ilike(f"%{escape_like(venue)}%", escape="\\"))
    if category:
        q = q.filter(Event.category.ilike(f"%{escape_like(category)}%", escape="\\"))
    if date_from:
        q = q.filter(Event.event_date >= date_from)
    if date_to:
        q = q.filter(Event.event_date <= date_to)
    if price_min is not None:
        q = q.filter(Event.ticket_price >= price_min)
    if price_max is not None:
        q = q.filter(Event.ticket_price <= price_max)
    return q.order_by(Event.event_date.asc()).all()