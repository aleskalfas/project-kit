"""What the parser gives back: a note it read, or one it could not."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

#: A note's fields in the order it writes them, each value decoded as its kind
#: encodes it.
Fields = tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Place:
    """Where a note stands: the index of its line, whether it is alone on that
    line, and whether a fenced code block holds the line."""

    line: int
    alone: bool
    fenced: bool


class Cause(Enum):
    """Why a note could not be read."""

    #: Its kind's grammar holds, at a version later than this code knows.
    LATER_VERSION = "later-version"
    #: It opens as its kind does, and its kind's rules refuse the rest.
    REFUSED = "refused"


def _value(fields: Fields, name: str) -> str | None:
    return next((value for field, value in fields if field == name), None)


@dataclass(frozen=True)
class Stamp:
    """A note its kind's rules read. ``form`` names which of the kind's spellings
    it takes, an earlier one among them. ``event`` is an audit stamp's event
    type, and ``version`` is None for a form that carries none."""

    kind: str
    form: str
    place: Place
    fields: Fields = ()
    event: str | None = None
    version: int | None = None

    def get(self, name: str) -> str | None:
        """The value of the field ``name``, or None where the note has none."""
        return _value(self.fields, name)


@dataclass(frozen=True)
class Unreadable:
    """A note of a known kind that could not be read, and why. ``event``,
    ``version`` and ``fields`` hold what could be made out all the same: a hint,
    never a reading, since the note's own grammar may mean them otherwise."""

    kind: str
    form: str
    place: Place
    cause: Cause
    fields: Fields = ()
    event: str | None = None
    version: int | None = None

    def get(self, name: str) -> str | None:
        """The value made out for the field ``name``, or None."""
        return _value(self.fields, name)


Note = Stamp | Unreadable
