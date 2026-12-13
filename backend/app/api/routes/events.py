from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.clock import Clock, get_clock
from app.core.database import get_db
from app.models.user import User
from app.schemas.event import EventCreate, EventResponse
from app.services.event_service import EventService


router = APIRouter(prefix="/api/events", tags=["events"])


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_event(
    payload: EventCreate,
    db: Session = Depends(get_db),
    clock: Clock = Depends(get_clock),
    admin: User = Depends(require_admin),
) -> object:
    if payload.event_date <= clock.now():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Event date must be in the future",
        )

    try:
        return EventService(db).create_event(
            event_code=payload.event_code,
            name=payload.name,
            venue=payload.venue,
            category=payload.category,
            event_date=payload.event_date,
            ticket_price=payload.ticket_price,
            seats_available=payload.seats_available,
            created_by=admin.id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
