from fastapi import APIRouter, Depends, Query
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.clock import Clock, get_clock
from app.api.deps import get_current_user, require_admin
from app.schemas.event import EventCreate, EventUpdate, EventOut, AddSeats
from app.services import event_service

router = APIRouter(prefix="/api/events", tags=["events"])

# IMPORTANT: /search must be registered before /{event_id}
@router.get("/search", response_model=list[EventOut])
def search_events(
    name: Optional[str] = None,
    venue: Optional[str] = None,
    category: Optional[str] = None,
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    price_min: Optional[int] = None,
    price_max: Optional[int] = None,
    db: Session = Depends(get_db),
    clock: Clock = Depends(get_clock),
    user=Depends(get_current_user),
):
    return event_service.search_events(
        db, clock.now(), name, venue, category, date_from, date_to, price_min, price_max
    )

@router.get("", response_model=list[EventOut])
def list_events(
    db: Session = Depends(get_db),
    clock: Clock = Depends(get_clock),
    user=Depends(get_current_user),
):
    return event_service.list_events(db, clock.now())

@router.post("", response_model=EventOut, status_code=201)
def create_event(
    data: EventCreate,
    db: Session = Depends(get_db),
    clock: Clock = Depends(get_clock),
    admin=Depends(require_admin),
):
    return event_service.create_event(db, data, created_by=admin.id, now=clock.now())

@router.put("/{event_id}", response_model=EventOut)
def update_event(
    event_id: int,
    data: EventUpdate,
    db: Session = Depends(get_db),
    clock: Clock = Depends(get_clock),
    admin=Depends(require_admin),
):
    return event_service.update_event(db, event_id, data, clock.now())

@router.delete("/{event_id}", status_code=204)
def delete_event(
    event_id: int,
    db: Session = Depends(get_db),
    clock: Clock = Depends(get_clock),
    admin=Depends(require_admin),
):
    event_service.soft_delete_event(db, event_id, clock.now())

@router.post("/{event_id}/add-seats", response_model=EventOut)
def add_seats(
    event_id: int,
    data: AddSeats,
    db: Session = Depends(get_db),
    admin=Depends(require_admin),
):
    return event_service.add_seats(db, event_id, data.seats)