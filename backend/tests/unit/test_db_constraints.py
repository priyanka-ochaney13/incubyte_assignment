from datetime import datetime, timezone
import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy import insert

from app.models.event import Event
from tests.factories import create_user


def test_raw_insert_violating_seats_check_constraint_fails(db_session):
    db = db_session()
    user = create_user(db)

    with pytest.raises(IntegrityError):
        db.execute(
            insert(Event.__table__).values(
                event_code="EVT-BADCHECK",
                name="Bad Event",
                venue="Nowhere",
                category="test",
                event_date=datetime.now(timezone.utc),
                ticket_price=100,
                seats_available=-5,  # violates ck_events_seats_available
                created_by=user.id,
                created_at=datetime.now(timezone.utc),
            )
        )
        db.commit()
    db.rollback()


def test_raw_insert_violating_booking_status_check_constraint_fails(db_session):
    from app.models.booking import Booking
    from tests.factories import create_event

    db = db_session()
    user = create_user(db)
    event = create_event(db, created_by=user.id)

    with pytest.raises(IntegrityError):
        db.execute(
            insert(Booking.__table__).values(
                user_id=user.id,
                event_id=event.id,
                tickets=1,
                total_price=100,
                booked_at=datetime.now(timezone.utc),
                status="confirmed",
                cancelled_at=datetime.now(timezone.utc),  # violates the paired CHECK
            )
        )
        db.commit()
    db.rollback()