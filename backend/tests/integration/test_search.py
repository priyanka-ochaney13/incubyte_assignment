from datetime import timedelta

import pytest

from app.core.security import create_access_token
from tests.factories import create_event, create_user


def bearer_for(user) -> dict[str, str]:
    from datetime import datetime, timezone

    token = create_access_token(user.id, datetime.now(timezone.utc))
    return {"Authorization": f"Bearer {token}"}


def event_codes(response) -> list[str]:
    assert response.status_code == 200
    return [event["event_code"] for event in response.json()]


@pytest.fixture
def search_setup(db_session, frozen_clock):
    db = db_session()
    user = create_user(db)
    now = frozen_clock.now()

    early = create_event(
        db,
        created_by=user.id,
        event_code="EVT-EARLY",
        name="Python Summit",
        venue="Central Hall",
        category="Technology",
        event_date=now + timedelta(days=5),
        ticket_price=100,
        seats_available=50,
    )
    middle = create_event(
        db,
        created_by=user.id,
        event_code="EVT-MIDDLE",
        name="Music Festival",
        venue="Riverside Arena",
        category="Music",
        event_date=now + timedelta(days=10),
        ticket_price=500,
        seats_available=100,
    )
    late = create_event(
        db,
        created_by=user.id,
        event_code="EVT-LATE",
        name="Art & Design Fair",
        venue="Design Studio",
        category="arts",
        event_date=now + timedelta(days=20),
        ticket_price=1000,
        seats_available=20,
    )
    percent = create_event(
        db,
        created_by=user.id,
        event_code="EVT-PERCENT",
        name="100% Growth Expo",
        venue="Expo Hall",
        category="business",
        event_date=now + timedelta(days=30),
        ticket_price=250,
        seats_available=80,
    )
    underscore = create_event(
        db,
        created_by=user.id,
        event_code="EVT-UNDERSCORE",
        name="Tech_Network Meetup",
        venue="Network Center",
        category="networking",
        event_date=now + timedelta(days=40),
        ticket_price=250,
        seats_available=80,
    )

    return db, user, now, early, middle, late, percent, underscore


def test_search_requires_authentication(client):
    response = client.get("/api/events/search")

    assert response.status_code == 401


@pytest.mark.parametrize(
    ("filter_name", "filter_value", "expected_codes"),
    [
        ("name", "python", ["EVT-EARLY"]),
        ("venue", "RIVER", ["EVT-MIDDLE"]),
        ("category", "ARTS", ["EVT-LATE"]),
    ],
)
def test_search_text_filters_are_case_insensitive_partial_matches(
    client,
    search_setup,
    filter_name,
    filter_value,
    expected_codes,
):
    _db, user, *_events = search_setup

    response = client.get(
        "/api/events/search",
        params={filter_name: filter_value},
        headers=bearer_for(user),
    )

    assert event_codes(response) == expected_codes


def test_search_date_range_is_inclusive(client, search_setup):
    _db, user, now, early, middle, late, _percent, _underscore = search_setup

    response = client.get(
        "/api/events/search",
        params={
            "date_from": (now + timedelta(days=5)).isoformat(),
            "date_to": (now + timedelta(days=10)).isoformat(),
        },
        headers=bearer_for(user),
    )

    assert event_codes(response) == ["EVT-EARLY", "EVT-MIDDLE"]


def test_search_price_range_is_inclusive(client, search_setup):
    _db, user, *_events = search_setup

    response = client.get(
        "/api/events/search",
        params={"price_min": 250, "price_max": 500},
        headers=bearer_for(user),
    )

    assert event_codes(response) == [
        "EVT-MIDDLE",
        "EVT-PERCENT",
        "EVT-UNDERSCORE",
    ]


def test_search_combines_filters(client, search_setup):
    _db, user, now, *_events = search_setup

    response = client.get(
        "/api/events/search",
        params={
            "name": "tech",
            "venue": "network",
            "category": "network",
            "date_from": (now + timedelta(days=30)).isoformat(),
            "date_to": (now + timedelta(days=40)).isoformat(),
            "price_min": 250,
            "price_max": 250,
        },
        headers=bearer_for(user),
    )

    assert event_codes(response) == ["EVT-UNDERSCORE"]


def test_bare_to_date_covers_full_utc_day(client, search_setup):
    _db, user, now, *_events = search_setup
    target_day = (now + timedelta(days=10)).date()

    response = client.get(
        "/api/events/search",
        params={"date_to": target_day.isoformat()},
        headers=bearer_for(user),
    )

    assert event_codes(response) == ["EVT-EARLY", "EVT-MIDDLE"]


@pytest.mark.parametrize(
    "params",
    [
        {
            "date_from": "2024-01-20T00:00:00Z",
            "date_to": "2024-01-10T00:00:00Z",
        },
        {"price_min": 500, "price_max": 100},
        {"price_min": -1},
        {"date_from": "not-a-date"},
    ],
)
def test_search_rejects_invalid_ranges_and_dates(
    client,
    search_setup,
    params,
):
    _db, user, *_events = search_setup

    response = client.get(
        "/api/events/search",
        params=params,
        headers=bearer_for(user),
    )

    assert response.status_code == 422


def test_literal_percent_matches_only_percent_character(client, search_setup):
    _db, user, *_events = search_setup

    response = client.get(
        "/api/events/search",
        params={"name": "%"},
        headers=bearer_for(user),
    )

    assert event_codes(response) == ["EVT-PERCENT"]


def test_literal_underscore_matches_only_underscore_character(client, search_setup):
    _db, user, *_events = search_setup

    response = client.get(
        "/api/events/search",
        params={"name": "_"},
        headers=bearer_for(user),
    )

    assert event_codes(response) == ["EVT-UNDERSCORE"]


def test_no_filters_matches_plain_event_list(client, search_setup):
    _db, user, *_events = search_setup
    headers = bearer_for(user)

    plain = client.get("/api/events", headers=headers)
    searched = client.get("/api/events/search", headers=headers)

    assert plain.status_code == 200
    assert searched.status_code == 200
    assert searched.json() == plain.json()
