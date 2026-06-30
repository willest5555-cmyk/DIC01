"""Date parsing helpers for inconsistent upstream values."""

from datetime import UTC, date, datetime


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""

    return datetime.now(UTC)


def parse_date(value: str | None) -> date | None:
    """Convert an ISO date string to a date, returning None for missing values."""

    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None
