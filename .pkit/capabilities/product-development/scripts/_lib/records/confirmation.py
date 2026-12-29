"""The person's confirmation that a judgement still holds (DEC-002 points 7 and 10): its short
reason, who gave it and the day, kept under `confirmed` beside what it confirms, a record's content
or a verdict, where no fingerprint covers it. The command that writes one takes the fingerprints it
answers again, and an edit that takes them again drops it, since the edit is the person's judgement
as it now stands."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common.reading import as_text
from _lib.records.fingerprint import CONFIRMED

#: The key a confirmation is kept under, beside what it confirms.
KEY = CONFIRMED


@dataclass(frozen=True)
class Confirmation:
    """Why the person said a judgement still holds, who said it and the day."""

    because: str
    by: str
    on: str

    def as_data(self) -> dict[str, Any]:
        """The confirmation as a file writes it."""
        return {"because": self.because, "by": self.by, "on": self.on}

    def said(self) -> str:
        """The confirmation as `show` gives it."""
        return f"confirmed by {self.by}, {self.on}: {self.because}"


def of(data: Mapping[str, Any]) -> Confirmation | None:
    """The confirmation `data` keeps, or None where it keeps none that reads as one."""
    kept = data.get(KEY)
    if not isinstance(kept, Mapping):
        return None
    because, by, on = (as_text(kept.get(name)) for name in ("because", "by", "on"))
    if not because or not by or not on:
        return None
    return Confirmation(because, by, on)


def without(data: Mapping[str, Any]) -> dict[str, Any]:
    """`data` with no confirmation."""
    return {key: value for key, value in data.items() if key != KEY}
