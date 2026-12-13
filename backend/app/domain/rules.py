from datetime import datetime


class DomainValidationError(ValueError):
    """Raised when a domain rule is violated."""


def validate_ticket_count(tickets: object, seats_available: object) -> None:
    if (
        isinstance(tickets, bool)
        or not isinstance(tickets, int)
        or isinstance(seats_available, bool)
        or not isinstance(seats_available, int)
    ):
        raise DomainValidationError(
            "Tickets and seats available must be whole numbers"
        )

    if tickets < 1:
        raise DomainValidationError("Tickets must be at least 1")

    if tickets > seats_available:
        raise DomainValidationError(
            "Tickets cannot exceed the number of seats available"
        )


def has_started(event_date: datetime, now: datetime) -> bool:
    return event_date <= now


def calculate_total_price(price: int, tickets: int) -> int:
    return price * tickets
