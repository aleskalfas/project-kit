"""The ids, and the references between the files (DEC-002 point 6): every id lower-case words joined
by single hyphens, its parts by two, so each fits the core's reference token form (COR-019). A
principle's id is its origin and its number, `<origin>--pri-<number>`, the number of three digits or
more; the part before the number names its numbering. The schemas' shared shapes hold the same
patterns, and a test holds the two equal."""

from __future__ import annotations

import re
from dataclasses import dataclass

#: One part of an id, such as an origin.
SEGMENT = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"

#: A principle's kind, as its ids write it.
PRINCIPLE_KIND = "pri"

#: The fewest digits a number is written with.
DIGITS = 3

#: The namespace a reference to a principle names (COR-029).
PRINCIPLE_NAMESPACE = "principle"

#: A study's slug, the form the evidence capability gives a record's id.
SLUG = r"[a-z0-9][a-z0-9-]*"

_SEGMENT = re.compile(rf"{SEGMENT}\Z")
_PRINCIPLE = re.compile(
    rf"(?P<origin>{SEGMENT})--{PRINCIPLE_KIND}-(?P<number>[0-9]{{{DIGITS},}})\Z"
)
_REFERENCE = re.compile(rf"\[(?P<namespace>{SEGMENT}):(?P<id>[a-z0-9-]+)\]\Z")
_SLUG = re.compile(rf"{SLUG}\Z")


@dataclass(frozen=True)
class Numbered:
    """An id read as its numbering, such as `habits-lab--pri`, and its number."""

    numbering: str
    number: int


def is_segment(text: str) -> bool:
    """Whether `text` is one part of an id, as an origin is."""
    return _SEGMENT.match(text) is not None


def is_slug(text: str) -> bool:
    """Whether `text` is a study's slug."""
    return _SLUG.match(text) is not None


def principle_numbering(origin: str) -> str:
    """The numbering of the principles of `origin`."""
    return f"{origin}--{PRINCIPLE_KIND}"


def principle_id(origin: str, number: int) -> str:
    """The id of the principle numbered `number` in `origin`."""
    return f"{principle_numbering(origin)}-{number:0{DIGITS}d}"


def read_principle_id(text: object) -> Numbered | None:
    """`text` read as a principle's id, or None where it is none."""
    if not isinstance(text, str):
        return None
    found = _PRINCIPLE.match(text)
    if found is None:
        return None
    return Numbered(principle_numbering(found["origin"]), int(found["number"]))


def reference(namespace: str, id_: str) -> str:
    """The reference token that names `id_` in `namespace`."""
    return f"[{namespace}:{id_}]"


def referred(text: object, namespace: str) -> str | None:
    """The id the token `text` names in `namespace`, or None where it is no such token."""
    if not isinstance(text, str):
        return None
    found = _REFERENCE.match(text)
    if found is None or found["namespace"] != namespace:
        return None
    return found["id"]
