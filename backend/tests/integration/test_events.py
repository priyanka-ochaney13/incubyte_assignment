from datetime import datetime, timedelta, timezone

import pytest

from app.core.security import create_access_token
from tests.factories import create_booking, create_event, create_user


def future_iso() -> str:
    return (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()


def valid_event_payload(**overrides) -> dict:
    payload = {
        "event_code": "EVT-001",
        "name": "Tech Conference",
        "venue": "Main Hall",
        "category": "conference",
        "event_date": future_iso(),
        "ticket_price": 500,
        "seats_available": 100,
    }
    payload.update(overrides)
    return payload


def bearer_for(user) -> dict[str, str]:
    token = create_access_token(user.id, datetime.now(timezone.utc))
    return {"Authorization": f"Bearer {token}"}


def test_create_event_without_token_returns_401(client):
    response = client.post("/api/events", json=valid_event_payload())

    assert response.status_code == 401


def test_create_event_as_non_admin_returns_403(client, db_session):
    user = create_user(db_session(), role="user")

    response = client.post(
        "/api/events",
        json=valid_event_payload(),
        headers=bearer_for(user),
    )

    assert response.status_code == 403


def test_create_event_uses_authenticated_admin_as_created_by(client, db_session):
    db = db_session()
    admin = create_user(db, role="admin")

    response = client.post(
        "/api/events",
        json=valid_event_payload(created_by=999999),
        headers=bearer_for(admin),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["created_by"] == admin.id
    assert body["event_code"] == "EVT-001"
    assert body["category"] == "conference"


def test_duplicate_event_code_and_normalized_variants_return_409(
    client,
    db_session,
):
    db = db_session()
    admin = create_user(db, role="admin")
    headers = bearer_for(admin)

    first = client.post(
        "/api/events",
        json=valid_event_payload(event_code=" evt-001 "),
        headers=headers,
    )
    assert first.status_code == 201

    for duplicate_code in ("EVT-001", " evt-001 ", "evt-001"):
        duplicate = client.post(
            "/api/events",
            json=valid_event_payload(event_code=duplicate_code),
            headers=headers,
        )
        assert duplicate.status_code == 409


@pytest.mark.parametrize(
    "overrides",
    [
        {"event_code": None},
        {"name": None},
        {"venue": None},
        {"category": None},
        {"event_date": None},
        {"ticket_price": None},
        {"seats_available": None},
        {"event_code": ""},
        {"event_code": "   "},
        {"name": ""},
        {"name": "   "},
        {"venue": ""},
        {"category": "   "},
        {"ticket_price": -1},
        {"ticket_price": 100001},
        {"seats_available": -1},
        {"seats_available": 10001},
        {"event_date": "not-a-date"},
        {"event_date": "2020-01-01T10:00:00Z"},
    ],
)
def test_create_event_rejects_invalid_fields(
    client,
    db_session,
    overrides,
):
    db = db_session()
    admin = create_user(db, role="admin")
    payload = valid_event_payload(**overrides)

    response = client.post(
        "/api/events",
        json=payload,
        headers=bearer_for(admin),
    )

    assert response.status_code == 422


def test_list_events_without_token_returns_401(client):
    response = client.get("/api/events")

    assert response.status_code == 401


def test_list_events_empty_returns_empty_list(client, db_session):
    user = create_user(db_session())

    response = client.get(
        "/api/events",
        headers=bearer_for(user),
    )

    assert response.status_code == 200
    assert response.json() == []


def test_list_events_excludes_event_started_at_now(
    client,
    db_session,
    frozen_clock,
):
    db = db_session()
    user = create_user(db)
    now = frozen_clock.now()
    create_event(
        db,
        created_by=user.id,
        event_code="EVT-NOW",
        event_date=now,
    )

    response = client.get(
        "/api/events",
        headers=bearer_for(user),
    )

    assert response.status_code == 200
    assert response.json() == []


def test_list_events_excludes_soft_deleted_events(
    client,
    db_session,
    frozen_clock,
):
    db = db_session()
    user = create_user(db)
    now = frozen_clock.now()
    create_event(
        db,
        created_by=user.id,
        event_code="EVT-DELETED",
        event_date=now + timedelta(days=10),
        deleted_at=now,
    )

    response = client.get(
        "/api/events",
        headers=bearer_for(user),
    )

    assert response.status_code == 200
    assert response.json() == []


def test_list_events_includes_sold_out_events(
    client,
    db_session,
    frozen_clock,
):
    db = db_session()
    user = create_user(db)
    now = frozen_clock.now()
    create_event(
        db,
        created_by=user.id,
        event_code="EVT-SOLD-OUT",
        event_date=now + timedelta(days=10),
        seats_available=0,
    )

    response = client.get(
        "/api/events",
        headers=bearer_for(user),
    )

    assert response.status_code == 200
    body = response.json()
    assert [event["event_code"] for event in body] == ["EVT-SOLD-OUT"]


def test_list_events_is_ordered_by_event_date_ascending(
    client,
    db_session,
    frozen_clock,
):
    db = db_session()
    user = create_user(db)
    now = frozen_clock.now()
    create_event(
        db,
        created_by=user.id,
        event_code="EVT-LATER",
        event_date=now + timedelta(days=20),
    )
    create_event(
        db,
        created_by=user.id,
        event_code="EVT-EARLY",
        event_date=now + timedelta(days=5),
    )
    create_event(
        db,
        created_by=user.id,
        event_code="EVT-MIDDLE",
        event_date=now + timedelta(days=10),
    )

    response = client.get(
        "/api/events",
        headers=bearer_for(user),
    )

    assert response.status_code == 200
    body = response.json()
    assert [event["event_code"] for event in body] == [
        "EVT-EARLY",
        "EVT-MIDDLE",
        "EVT-LATER",
    ]


@pytest.mark.parametrize("deleted", [False, True])
def test_update_missing_or_soft_deleted_event_returns_404(
    client,
    db_session,
    frozen_clock,
    deleted,
):
    db = db_session()
    admin = create_user(db, role="admin")
    event_id = 999999

    if deleted:
        event = create_event(
            db,
            created_by=admin.id,
            deleted_at=frozen_clock.now(),
        )
        event_id = event.id

    response = client.put(
        f"/api/events/{event_id}",
        json={"name": "Updated Name"},
        headers=bearer_for(admin),
    )

    assert response.status_code == 404


def test_update_event_as_non_admin_returns_403(client, db_session):
    db = db_session()
    admin = create_user(db, role="admin")
    user = create_user(db, role="user")
    event = create_event(db, created_by=admin.id)

    response = client.put(
        f"/api/events/{event.id}",
        json={"name": "Updated Name"},
        headers=bearer_for(user),
    )

    assert response.status_code == 403


def test_partial_update_and_updated_at(client, db_session, frozen_clock):
    db = db_session()
    admin = create_user(db, role="admin")
    event = create_event(db, created_by=admin.id)
    frozen_clock.set(frozen_clock.now() + timedelta(hours=2))

    response = client.put(
        f"/api/events/{event.id}",
        json={
            "name": "  Updated Name  ",
            "category": "  Workshops  ",
        },
        headers=bearer_for(admin),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Updated Name"
    assert body["category"] == "workshops"
    assert body["venue"] == event.venue

    db.refresh(event)
    assert event.updated_at.replace(tzinfo=timezone.utc) == frozen_clock.now()


def test_update_allows_event_keeping_its_own_code(client, db_session):
    db = db_session()
    admin = create_user(db, role="admin")
    event = create_event(db, created_by=admin.id, event_code="EVT-SELF")

    response = client.put(
        f"/api/events/{event.id}",
        json={"event_code": " evt-self "},
        headers=bearer_for(admin),
    )

    assert response.status_code == 200
    assert response.json()["event_code"] == "EVT-SELF"


def test_update_rejects_another_events_code_case_variant(
    client,
    db_session,
):
    db = db_session()
    admin = create_user(db, role="admin")
    first = create_event(db, created_by=admin.id, event_code="EVT-FIRST")
    second = create_event(db, created_by=admin.id, event_code="EVT-SECOND")

    response = client.put(
        f"/api/events/{second.id}",
        json={"event_code": " evt-first "},
        headers=bearer_for(admin),
    )

    assert response.status_code == 409
    assert first.id != second.id


def test_update_ignores_or_rejects_seats_available(client, db_session):
    db = db_session()
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        seats_available=100,
    )

    response = client.put(
        f"/api/events/{event.id}",
        json={"name": "Updated", "seats_available": 1},
        headers=bearer_for(admin),
    )

    assert response.status_code in (200, 422)
    db.refresh(event)
    if response.status_code == 200:
        assert event.seats_available == 100


@pytest.mark.parametrize(
    "payload",
    [
        {"ticket_price": -1},
        {"event_date": "2020-01-01T00:00:00Z"},
    ],
)
def test_update_rejects_negative_price_or_past_date(
    client,
    db_session,
    payload,
):
    db = db_session()
    admin = create_user(db, role="admin")
    event = create_event(db, created_by=admin.id)

    response = client.put(
        f"/api/events/{event.id}",
        json=payload,
        headers=bearer_for(admin),
    )

    assert response.status_code == 422


def test_price_change_does_not_change_existing_booking_total(
    client,
    db_session,
):
    db = db_session()
    admin = create_user(db, role="admin")
    attendee = create_user(db)
    event = create_event(
        db,
        created_by=admin.id,
        ticket_price=500,
    )
    booking = create_booking(
        db,
        user_id=attendee.id,
        event_id=event.id,
        tickets=3,
        total_price=1500,
    )

    response = client.put(
        f"/api/events/{event.id}",
        json={"ticket_price": 900},
        headers=bearer_for(admin),
    )

    assert response.status_code == 200
    db.refresh(booking)
    assert booking.total_price == 1500


def test_delete_missing_event_returns_404(client, db_session):
    db = db_session()
    admin = create_user(db, role="admin")

    response = client.delete(
        "/api/events/999999",
        headers=bearer_for(admin),
    )

    assert response.status_code == 404


def test_delete_event_as_non_admin_returns_403(client, db_session):
    db = db_session()
    admin = create_user(db, role="admin")
    user = create_user(db, role="user")
    event = create_event(db, created_by=admin.id)

    response = client.delete(
        f"/api/events/{event.id}",
        headers=bearer_for(user),
    )

    assert response.status_code == 403


def test_delete_event_success_and_disappears_from_list_and_search(
    client,
    db_session,
):
    db = db_session()
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        event_code="EVT-DELETE-ME",
        name="Delete Me Conference",
    )

    delete_response = client.delete(
        f"/api/events/{event.id}",
        headers=bearer_for(admin),
    )

    assert delete_response.status_code == 204

    list_response = client.get(
        "/api/events",
        headers=bearer_for(admin),
    )
    assert list_response.status_code == 200
    assert event.id not in [item["id"] for item in list_response.json()]

    search_response = client.get(
        "/api/events/search",
        params={"name": "Delete Me"},
        headers=bearer_for(admin),
    )
    assert search_response.status_code == 200
    assert search_response.json() == []


def test_second_delete_returns_404(client, db_session):
    db = db_session()
    admin = create_user(db, role="admin")
    event = create_event(db, created_by=admin.id)
    headers = bearer_for(admin)

    first = client.delete(f"/api/events/{event.id}", headers=headers)
    assert first.status_code == 204

    second = client.delete(f"/api/events/{event.id}", headers=headers)
    assert second.status_code == 404


def test_booking_deleted_event_fails(client, db_session):
    db = db_session()
    admin = create_user(db, role="admin")
    attendee = create_user(db)
    event = create_event(db, created_by=admin.id)

    delete_response = client.delete(
        f"/api/events/{event.id}",
        headers=bearer_for(admin),
    )
    assert delete_response.status_code == 204

    booking_response = client.post(
        "/api/bookings",
        json={"event_id": event.id, "tickets": 1},
        headers=bearer_for(attendee),
    )

    assert booking_response.status_code in (404, 409)


def test_prior_booking_remains_visible_in_my_bookings(
    client,
    db_session,
):
    db = db_session()
    admin = create_user(db, role="admin")
    attendee = create_user(db)
    event = create_event(db, created_by=admin.id)
    booking = create_booking(
        db,
        user_id=attendee.id,
        event_id=event.id,
        tickets=2,
    )

    delete_response = client.delete(
        f"/api/events/{event.id}",
        headers=bearer_for(admin),
    )
    assert delete_response.status_code == 204

    response = client.get(
        "/api/bookings/me",
        headers=bearer_for(attendee),
    )

    assert response.status_code == 200
    assert booking.id in [item["id"] for item in response.json()]


def test_deleted_event_code_cannot_be_reused(client, db_session):
    db = db_session()
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        event_code="EVT-RESERVED",
    )

    delete_response = client.delete(
        f"/api/events/{event.id}",
        headers=bearer_for(admin),
    )
    assert delete_response.status_code == 204

    create_response = client.post(
        "/api/events",
        json=valid_event_payload(event_code=" evt-reserved "),
        headers=bearer_for(admin),
    )

    assert create_response.status_code == 409


def test_add_seats_as_non_admin_returns_403(client, db_session):
    db = db_session()
    admin = create_user(db, role="admin")
    attendee = create_user(db, role="user")
    event = create_event(db, created_by=admin.id)

    response = client.post(
        f"/api/events/{event.id}/add-seats",
        json={"seats": 10},
        headers=bearer_for(attendee),
    )

    assert response.status_code == 403


def test_add_seats_missing_event_returns_404(client, db_session):
    db = db_session()
    admin = create_user(db, role="admin")

    response = client.post(
        "/api/events/999999/add-seats",
        json={"seats": 10},
        headers=bearer_for(admin),
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "seats",
    [0, -1, 1.5, "5", None, 10001],
)
def test_add_seats_rejects_invalid_values(
    client,
    db_session,
    seats,
):
    db = db_session()
    admin = create_user(db, role="admin")
    event = create_event(db, created_by=admin.id)

    response = client.post(
        f"/api/events/{event.id}/add-seats",
        json={"seats": seats},
        headers=bearer_for(admin),
    )

    assert response.status_code == 422


@pytest.mark.parametrize("starting_seats", [0, 100])
def test_add_seats_success_increases_exact_amount(
    client,
    db_session,
    starting_seats,
):
    db = db_session()
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        seats_available=starting_seats,
    )

    response = client.post(
        f"/api/events/{event.id}/add-seats",
        json={"seats": 25},
        headers=bearer_for(admin),
    )

    assert response.status_code == 200
    assert response.json()["seats_available"] == starting_seats + 25

    db.refresh(event)
    assert event.seats_available == starting_seats + 25


def test_add_seats_over_total_cap_returns_422_or_409(
    client,
    db_session,
):
    db = db_session()
    admin = create_user(db, role="admin")
    event = create_event(
        db,
        created_by=admin.id,
        seats_available=9990,
    )

    response = client.post(
        f"/api/events/{event.id}/add-seats",
        json={"seats": 11},
        headers=bearer_for(admin),
    )

    assert response.status_code in (422, 409)
