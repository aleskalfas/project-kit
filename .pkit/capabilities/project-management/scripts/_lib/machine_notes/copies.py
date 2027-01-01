"""The first comment that carries a record, which a copy of the record never replaces
([project-management:DEC-101-machine-notes-one-mechanism] point 5)."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import timedelta
from typing import Protocol, TypeVar

# Both forms, since a test may put `_lib` itself on the import path.
try:
    from _lib.instants import instant
except ImportError:  # pragma: no cover
    from instants import instant  # type: ignore[no-redef]

from .notes import Stamp
from .parser import parse

#: How far the time a record states, its writer's clock, may lie from the time GitHub
#: gives its comment: a slow post and a clock a little off, and no more.
SAME_TIME = timedelta(minutes=5)


class Posted(Protocol):
    """What the comparison reads of a comment, such as one of the comment log's."""

    @property
    def id(self) -> int: ...
    @property
    def created_at(self) -> str: ...
    @property
    def body(self) -> str: ...


Comment = TypeVar("Comment", bound=Posted)


def first_carrier(comments: Iterable[Comment], record: Stamp) -> Comment | None:
    """The first of ``comments``, in the order GitHub numbered them, that carries
    ``record`` anywhere in its text, or None."""
    carrying = (comment for comment in comments if _carries(comment.body, record))
    return min(carrying, key=lambda comment: comment.id, default=None)


def counted_from(comments: Iterable[Comment], record: Stamp, stated: str) -> Comment | None:
    """The comment ``record`` counts from: the first that carries it, where GitHub made
    it at ``stated``, the time the record gives for itself. None where the two times
    differ, as they do once the first was deleted and only a copy is left, or where
    either is no time."""
    first = first_carrier(comments, record)
    if first is None:
        return None
    made, said = instant(first.created_at), instant(stated)
    return first if made and said and abs(made - said) <= SAME_TIME else None


def _carries(body: str, record: Stamp) -> bool:
    return any(isinstance(note, Stamp) and _said(note) == _said(record) for note in parse(body))


def _said(record: Stamp) -> tuple[object, ...]:
    """What a record says, wherever it stands."""
    return record.kind, record.form, record.event, record.version, record.fields
