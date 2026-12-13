from datetime import datetime, timedelta, timezone

import pytest

from app.core.security import create_access_token
from tests.factories import create_event, create_user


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
