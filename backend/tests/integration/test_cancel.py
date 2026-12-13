from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.security import create_access_token
from tests.factories import create_booking, create_event, create_user


def bearer_for(user) -> dict[str, str]:
    token = create_access_token(user.id, datetime.now(timezone.utc))
    return {"Authorization": f"Bearer {token}"}


def test_cancel_without_token_returns_401(client, db_session):
    response = client.delete("/api/bookings/999999")

    assert response.status_code == 401


def test_cancel_missing_booking_returns_404(client, db_session):
    db = db_session()
    user = create_user(db)

    response = client.delete(
        "/api/bookings/999999",
        headers=bearer_for(user),
    )

    assert response.status_code == 404


def test_cannot_cancel_someone_elses_booking(client, db_session):
    db = db_session()
    owner = create_user(db)
    other = create_user(db)
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        event_date=datetime.now(timezone.utc) + timedelta(days=10),
    )
    booking = create_booking(
        db,
        user_id=owner.id,
        event_id=event.id,
    )

    response = client.delete(
        f"/api/bookings/{booking.id}",
        headers=bearer_for(other),
    )

    assert response.status_code == 404


def test_cancel_success_restores_exact_seats_and_preserves_total(
    client,
    db_session,
    frozen_clock,
):
    db = db_session()
    attendee = create_user(db)
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        ticket_price=500,
        seats_available=7,
        event_date=frozen_clock.now() + timedelta(days=10),
    )
    booking = create_booking(
        db,
        user_id=attendee.id,
        event_id=event.id,
        tickets=3,
        total_price=1500,
    )
    event.seats_available = 4
    db.commit()

    response = client.delete(
        f"/api/bookings/{booking.id}",
        headers=bearer_for(attendee),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "cancelled"
    assert body["cancelled_at"] is not None
    assert body["total_price"] == 1500

    db.refresh(booking)
    db.refresh(event)
    assert booking.status == "cancelled"
    assert booking.cancelled_at is not None
    assert event.seats_available == 7


def test_second_cancel_conflicts_without_returning_seats_twice(
    client,
    db_session,
    frozen_clock,
):
    db = db_session()
    attendee = create_user(db)
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        seats_available=5,
        event_date=frozen_clock.now() + timedelta(days=10),
    )
    booking = create_booking(
        db,
        user_id=attendee.id,
        event_id=event.id,
        tickets=2,
    )
    event.seats_available = 3
    db.commit()
    headers = bearer_for(attendee)

    first = client.delete(
        f"/api/bookings/{booking.id}",
        headers=headers,
    )
    assert first.status_code == 200

    second = client.delete(
        f"/api/bookings/{booking.id}",
        headers=headers,
    )

    assert second.status_code == 409
    db.refresh(event)
    assert event.seats_available == 5


def test_cancelling_exactly_at_event_start_is_rejected(
    client,
    db_session,
    frozen_clock,
):
    db = db_session()
    attendee = create_user(db)
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        seats_available=5,
        event_date=frozen_clock.now(),
    )
    booking = create_booking(
        db,
        user_id=attendee.id,
        event_id=event.id,
        tickets=2,
    )

    response = client.delete(
        f"/api/bookings/{booking.id}",
        headers=bearer_for(attendee),
    )

    assert response.status_code == 422
    db.refresh(booking)
    assert booking.status == "confirmed"


def test_cancel_soft_deleted_not_started_event_is_allowed(
    client,
    db_session,
    frozen_clock,
):
    db = db_session()
    attendee = create_user(db)
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        seats_available=5,
        event_date=frozen_clock.now() + timedelta(days=10),
        deleted_at=frozen_clock.now(),
    )
    booking = create_booking(
        db,
        user_id=attendee.id,
        event_id=event.id,
        tickets=2,
    )

    response = client.delete(
        f"/api/bookings/{booking.id}",
        headers=bearer_for(attendee),
    )

    assert response.status_code == 200


def test_cancelled_booking_never_becomes_confirmed_again(
    client,
    db_session,
    frozen_clock,
):
    db = db_session()
    attendee = create_user(db)
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        seats_available=5,
        event_date=frozen_clock.now() + timedelta(days=10),
    )
    booking = create_booking(
        db,
        user_id=attendee.id,
        event_id=event.id,
        tickets=1,
    )
    headers = bearer_for(attendee)

    first = client.delete(
        f"/api/bookings/{booking.id}",
        headers=headers,
    )
    assert first.status_code == 200

    db.refresh(booking)
    assert booking.status == "cancelled"
    assert booking.cancelled_at is not None


def test_freed_seats_are_bookable_by_someone_else(
    client,
    db_session,
    frozen_clock,
):
    db = db_session()
    owner = create_user(db)
    other = create_user(db)
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        seats_available=2,
        event_date=frozen_clock.now() + timedelta(days=10),
    )
    booking = create_booking(
        db,
        user_id=owner.id,
        event_id=event.id,
        tickets=2,
    )
    event.seats_available = 0
    db.commit()

    cancel = client.delete(
        f"/api/bookings/{booking.id}",
        headers=bearer_for(owner),
    )
    assert cancel.status_code == 200

    book = client.post(
        "/api/bookings",
        json={"event_id": event.id, "tickets": 2},
        headers=bearer_for(other),
    )
    assert book.status_code == 201


def test_cancel_atomic_failure_keeps_status_and_seats(
    client,
    db_session,
    frozen_clock,
    monkeypatch,
):
    db = db_session()
    attendee = create_user(db)
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        seats_available=5,
        event_date=frozen_clock.now() + timedelta(days=10),
    )
    booking = create_booking(
        db,
        user_id=attendee.id,
        event_id=event.id,
        tickets=2,
    )
    event.seats_available = 3
    db.commit()

    original_commit = Session.commit

    def failing_commit(session):
        raise RuntimeError("forced cancellation failure")

    monkeypatch.setattr(Session, "commit", failing_commit)

    response = client.delete(
        f"/api/bookings/{booking.id}",
        headers=bearer_for(attendee),
    )

    monkeypatch.setattr(Session, "commit", original_commit)

    assert response.status_code >= 500
    db.expire_all()
    db.refresh(booking)
    db.refresh(event)
    assert booking.status == "confirmed"
    assert booking.cancelled_at is None
    assert event.seats_available == 3
