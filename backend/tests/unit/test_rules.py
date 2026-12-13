from datetime import datetime, timedelta, timezone

import pytest

from app.domain.rules import (
    calculate_total_price,
    has_started,
    validate_ticket_count,
)


@pytest.mark.parametrize(
    ("tickets", "seats_available"),
    [
        (0, 10),
        (-1, 10),
        (1.5, 10),
        (True, 10),
        (False, 10),
        (11, 10),
    ],
)
def test_validate_ticket_count_rejects_invalid_values(tickets, seats_available):
    with pytest.raises(ValueError):
        validate_ticket_count(tickets, seats_available)


@pytest.mark.parametrize(
    ("tickets", "seats_available"),
    [
        (1, 10),
        (10, 10),
        (5, 5),
    ],
)
def test_validate_ticket_count_accepts_valid_counts(tickets, seats_available):
    validate_ticket_count(tickets, seats_available)


def test_has_started_at_exactly_event_time():
    now = datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc)

    assert has_started(now, now) is True


def test_has_started_for_past_event():
    now = datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc)
    event_date = now - timedelta(hours=1)

    assert has_started(event_date, now) is True


def test_has_not_started_for_future_event():
    now = datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc)
    event_date = now + timedelta(hours=1)

    assert has_started(event_date, now) is False


@pytest.mark.parametrize(
    ("price", "tickets", "expected"),
    [
        (500, 1, 500),
        (500, 3, 1500),
        (0, 1, 0),
        (0, 5, 0),
    ],
)
def test_calculate_total_price(price, tickets, expected):
    assert calculate_total_price(price, tickets) == expected
