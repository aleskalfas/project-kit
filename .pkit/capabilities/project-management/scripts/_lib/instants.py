"""A moment the host's read gives, parsed in one place. Pure: no read of its own."""

from __future__ import annotations

from datetime import datetime, timezone


def instant(value: object) -> datetime | None:
    """The moment the host's read gives as ``value``, in UTC where it names no zone;
    None where it gives none."""
    if not isinstance(value, str) or not value:
        return None
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=timezone.utc)
