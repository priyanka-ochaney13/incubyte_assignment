from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import update, insert

from app.core.security import create_access_token
from app.core.database import Base
from app.models import Booking, Event
from tests.factories import create_booking, create_event, create_user

from sqlalchemy.exc import IntegrityError


def test_raw_insert_booking_for_missing_event_fails_fk_constraint(db_session):
    db = db_session()
    user = create_user(db)

    with pytest.raises(IntegrityError):
        db.execute(
            insert(Booking.__table__).values(
                user_id=user.id,
                event_id=999999,  # no such event
                tickets=1,
                total_price=100,
                booked_at=datetime.now(timezone.utc),
                status="confirmed",
            )
        )
        db.commit()
    db.rollback()


def bearer_for(user) -> dict[str, str]:
    token = create_access_token(user.id, datetime.now(timezone.utc))
    return {"Authorization": f"Bearer {token}"}


def test_booking_happy_path_updates_snapshot_and_seats(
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
        seats_available=20,
        event_date=frozen_clock.now() + timedelta(days=10),
    )

    response = client.post(
        "/api/bookings",
        json={"event_id": event.id, "tickets": 3},
        headers=bearer_for(attendee),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["user_id"] == attendee.id
    assert body["event_id"] == event.id
    assert body["tickets"] == 3
    assert body["total_price"] == 1500
    assert body["status"] == "confirmed"
    assert body["booked_at"] is not None

    db.refresh(event)
    assert event.seats_available == 17


@pytest.mark.parametrize(
    "payload",
    [
        {"tickets": 0},
        {"tickets": -1},
        {"tickets": 1.5},
        {"tickets": "2"},
        {"tickets": True},
        {"tickets": None},
        {},
        None,
        {"tickets": 101},
    ],
)
def test_invalid_tickets_return_422_without_changing_seats(
    client,
    db_session,
    frozen_clock,
    payload,
):
    db = db_session()
    attendee = create_user(db)
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        seats_available=50,
        event_date=frozen_clock.now() + timedelta(days=10),
    )

    request = {}
    if payload is not None:
        request["json"] = {"event_id": event.id, **payload}

    response = client.post(
        "/api/bookings",
        headers=bearer_for(attendee),
        **request,
    )

    assert response.status_code == 422
    db.refresh(event)
    assert event.seats_available == 50


def test_booking_more_than_available_returns_409(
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

    response = client.post(
        "/api/bookings",
        json={"event_id": event.id, "tickets": 6},
        headers=bearer_for(attendee),
    )

    assert response.status_code == 409
    assert "sold" not in response.text.lower()
    db.refresh(event)
    assert event.seats_available == 5


def test_sold_out_event_has_distinct_error(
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
        seats_available=0,
        event_date=frozen_clock.now() + timedelta(days=10),
    )

    response = client.post(
        "/api/bookings",
        json={"event_id": event.id, "tickets": 1},
        headers=bearer_for(attendee),
    )

    assert response.status_code == 409
    assert "sold" in response.text.lower()


def test_booking_exact_remaining_seats_leaves_zero(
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
        seats_available=4,
        event_date=frozen_clock.now() + timedelta(days=10),
    )

    response = client.post(
        "/api/bookings",
        json={"event_id": event.id, "tickets": 4},
        headers=bearer_for(attendee),
    )

    assert response.status_code == 201
    db.refresh(event)
    assert event.seats_available == 0


@pytest.mark.parametrize("deleted", [False, True])
def test_missing_or_deleted_event_returns_404(
    client,
    db_session,
    frozen_clock,
    deleted,
):
    db = db_session()
    attendee = create_user(db)
    event_id = 999999

    if deleted:
        admin = create_user(db, role="admin")
        event = create_event(
            db,
            created_by=admin.id,
            deleted_at=frozen_clock.now(),
            event_date=frozen_clock.now() + timedelta(days=10),
        )
        event_id = event.id

    response = client.post(
        "/api/bookings",
        json={"event_id": event_id, "tickets": 1},
        headers=bearer_for(attendee),
    )

    assert response.status_code == 404


@pytest.mark.parametrize("offset", [timedelta(0), timedelta(hours=-1)])
def test_started_or_past_event_is_rejected(
    client,
    db_session,
    frozen_clock,
    offset,
):
    db = db_session()
    attendee = create_user(db)
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        seats_available=10,
        event_date=frozen_clock.now() + offset,
    )

    response = client.post(
        "/api/bookings",
        json={"event_id": event.id, "tickets": 1},
        headers=bearer_for(attendee),
    )

    assert response.status_code == 422
    db.refresh(event)
    assert event.seats_available == 10


def test_free_event_books_for_zero_total_price(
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
        ticket_price=0,
        seats_available=10,
        event_date=frozen_clock.now() + timedelta(days=10),
    )

    response = client.post(
        "/api/bookings",
        json={"event_id": event.id, "tickets": 2},
        headers=bearer_for(attendee),
    )

    assert response.status_code == 201
    assert response.json()["total_price"] == 0


def test_error_precedence_without_token_then_not_found(
    client,
):
    response = client.post(
        "/api/bookings",
        json={"event_id": 999999, "tickets": 0},
    )
    assert response.status_code == 401


def test_error_precedence_not_found_before_started_and_validation(
    client,
    db_session,
):
    attendee = create_user(db_session())

    response = client.post(
        "/api/bookings",
        json={"event_id": 999999, "tickets": 0},
        headers=bearer_for(attendee),
    )

    assert response.status_code == 404


def test_error_precedence_started_before_validation(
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
        event_date=frozen_clock.now(),
        seats_available=10,
    )

    response = client.post(
        "/api/bookings",
        json={"event_id": event.id, "tickets": 0},
        headers=bearer_for(attendee),
    )

    assert response.status_code == 422


def test_error_precedence_validation_before_availability(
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
        event_date=frozen_clock.now() + timedelta(days=10),
        seats_available=0,
    )

    response = client.post(
        "/api/bookings",
        json={"event_id": event.id, "tickets": 101},
        headers=bearer_for(attendee),
    )

    assert response.status_code == 422


def test_admin_can_book(client, db_session, frozen_clock):
    db = db_session()
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        seats_available=10,
        event_date=frozen_clock.now() + timedelta(days=10),
    )

    response = client.post(
        "/api/bookings",
        json={"event_id": event.id, "tickets": 1},
        headers=bearer_for(admin),
    )

    assert response.status_code == 201


def test_same_user_can_book_same_event_twice(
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
        seats_available=10,
        event_date=frozen_clock.now() + timedelta(days=10),
    )
    headers = bearer_for(attendee)

    first = client.post(
        "/api/bookings",
        json={"event_id": event.id, "tickets": 1},
        headers=headers,
    )
    second = client.post(
        "/api/bookings",
        json={"event_id": event.id, "tickets": 1},
        headers=headers,
    )

    assert first.status_code == 201
    assert second.status_code == 201

    bookings = db.query(Booking).filter(
        Booking.user_id == attendee.id,
        Booking.event_id == event.id,
    ).all()
    assert len(bookings) == 2


def test_insert_failure_after_seat_decrement_rolls_back(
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
        seats_available=10,
        event_date=frozen_clock.now() + timedelta(days=10),
    )
    original_seats = event.seats_available

    original_add = db.__class__.add

    def failing_add(session, instance):
        if isinstance(instance, Booking):
            event.seats_available -= instance.tickets
            session.flush()
            raise RuntimeError("forced booking insert failure")
        return original_add(session, instance)

    monkeypatch.setattr(db.__class__, "add", failing_add)

    response = client.post(
        "/api/bookings",
        json={"event_id": event.id, "tickets": 2},
        headers=bearer_for(attendee),
    )

    assert response.status_code >= 500
    db.expire_all()
    assert db.get(Event, event.id).seats_available == original_seats


def test_concurrent_decrement_after_stale_read_affects_zero_rows(
    db_session,
):
    db = db_session()
    admin = create_user(db, role="admin")
    attendee = create_user(db)
    event = create_event(
        db,
        created_by=admin.id,
        seats_available=2,
    )

    stale_session = db_session()
    stale_event = stale_session.get(Event, event.id)
    assert stale_event.seats_available == 2

    winner_session = db_session()
    winner_result = winner_session.execute(
        update(Event)
        .where(
            Event.id == event.id,
            Event.seats_available >= 2,
        )
        .values(seats_available=Event.seats_available - 2)
    )
    assert winner_result.rowcount == 1
    winner_session.commit()

    stale_result = stale_session.execute(
        update(Event)
        .where(
            Event.id == event.id,
            Event.seats_available >= 2,
        )
        .values(seats_available=Event.seats_available - 2)
    )

    assert stale_result.rowcount == 0
    stale_session.rollback()
    stale_session.close()

    db.expire_all()
    assert db.get(Event, event.id).seats_available == 0


def test_my_bookings_empty_returns_empty_list(client, db_session):
    attendee = create_user(db_session())

    response = client.get(
        "/api/bookings/me",
        headers=bearer_for(attendee),
    )

    assert response.status_code == 200
    assert response.json() == []


def test_my_bookings_returns_only_logged_in_users_bookings(
    client,
    db_session,
    frozen_clock,
):
    db = db_session()
    attendee = create_user(db)
    other = create_user(db)
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        event_date=frozen_clock.now() + timedelta(days=10),
    )
    create_booking(db, user_id=attendee.id, event_id=event.id)
    create_booking(db, user_id=other.id, event_id=event.id)

    response = client.get(
        "/api/bookings/me",
        headers=bearer_for(attendee),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["user_id"] == attendee.id


def test_my_bookings_includes_both_statuses_and_is_newest_first(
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
        event_date=frozen_clock.now() + timedelta(days=20),
    )
    older = create_booking(
        db,
        user_id=attendee.id,
        event_id=event.id,
        booked_at=frozen_clock.now() - timedelta(days=2),
    )
    newer = create_booking(
        db,
        user_id=attendee.id,
        event_id=event.id,
        status="cancelled",
        cancelled_at=frozen_clock.now(),
        booked_at=frozen_clock.now() - timedelta(days=1),
    )

    response = client.get(
        "/api/bookings/me",
        headers=bearer_for(attendee),
    )

    assert response.status_code == 200
    body = response.json()
    assert [item["id"] for item in body] == [newer.id, older.id]
    assert {item["status"] for item in body} == {"confirmed", "cancelled"}
    assert all("event_name" in item for item in body)
    assert all("event_date" in item for item in body)


@pytest.mark.parametrize("cancelled", [False, True])
def test_my_bookings_can_cancel_flag(
    client,
    db_session,
    frozen_clock,
    cancelled,
):
    db = db_session()
    attendee = create_user(db)
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        event_date=frozen_clock.now() + timedelta(days=10),
    )
    booking = create_booking(
        db,
        user_id=attendee.id,
        event_id=event.id,
        status="cancelled" if cancelled else "confirmed",
        cancelled_at=frozen_clock.now() if cancelled else None,
    )

    response = client.get(
        "/api/bookings/me",
        headers=bearer_for(attendee),
    )

    assert response.status_code == 200
    item = next(item for item in response.json() if item["id"] == booking.id)
    assert item["can_cancel"] is (not cancelled)


def test_my_bookings_can_cancel_false_after_event_start(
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
        event_date=frozen_clock.now(),
    )
    booking = create_booking(
        db,
        user_id=attendee.id,
        event_id=event.id,
    )

    response = client.get(
        "/api/bookings/me",
        headers=bearer_for(attendee),
    )

    assert response.status_code == 200
    item = next(item for item in response.json() if item["id"] == booking.id)
    assert item["can_cancel"] is False


def test_my_bookings_lists_booking_for_soft_deleted_event(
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
        event_date=frozen_clock.now() + timedelta(days=10),
        deleted_at=frozen_clock.now(),
    )
    booking = create_booking(
        db,
        user_id=attendee.id,
        event_id=event.id,
    )

    response = client.get(
        "/api/bookings/me",
        headers=bearer_for(attendee),
    )

    assert response.status_code == 200
    assert booking.id in [item["id"] for item in response.json()]
