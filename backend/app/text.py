"""Small helpers that turn values into words."""

from datetime import date


def euro(cents: int) -> str:
    """144000 -> "€1,440" and 2650 -> "€26.50"."""
    whole, rest = divmod(cents, 100)
    return f"€{whole:,}.{rest:02d}" if rest else f"€{whole:,}"


def long_date(day: date) -> str:
    return f"{day.day} {day:%B %Y}"
