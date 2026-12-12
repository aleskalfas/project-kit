"""The ids, and the references between the files (DEC-002 point 6): every id lower-case words joined
by single hyphens, its parts by two, so each fits the core's reference token form (COR-019). A
principle's id is its origin and its number, `<origin>--pri-<number>`; a product's id is one part, a
slug the person gives, and each of its records carries it: a factor, a quality, a principle use and
a product choice as `<product>--<kind>-<number>`, and the one intended experience as
`<product>--experience`. A research note is numbered within the folder that holds it: a principle's
note within the repository's origin, `<origin>--rn-<number>`, and a factor's within its product,
`<product>--rn-<number>` (DEC-003 point 1). Each number has three digits or more, and the part
before it names its numbering. The kinds' names are
also the namespaces a reference names. The schemas' shared shapes hold the same patterns, and a
test holds the two equal."""

from __future__ import annotations

import re
from dataclasses import dataclass

#: One part of an id, such as an origin or a product's id.
SEGMENT = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"

#: The kinds of record, each the namespace a reference to one names (COR-029).
PRINCIPLE_NAMESPACE = "principle"
FACTOR_NAMESPACE = "factor"
QUALITY_NAMESPACE = "quality"
EXPERIENCE_NAMESPACE = "experience"
PRINCIPLE_USE_NAMESPACE = "principle-use"
CHOICE_NAMESPACE = "choice"
NOTE_NAMESPACE = "research-note"

#: How prose names a kind whose namespace is not its name in the capability's words.
_SPOKEN = {CHOICE_NAMESPACE: "product choice", EXPERIENCE_NAMESPACE: "intended experience"}

#: Each numbered kind, as its ids write it.
PRINCIPLE_KIND = "pri"
FACTOR_KIND = "fa"
QUALITY_KIND = "qu"
PRINCIPLE_USE_KIND = "pu"
CHOICE_KIND = "ch"
NOTE_KIND = "rn"

#: The numbered kinds of a product's records, by the namespace each is.
PRODUCT_KINDS = {
    FACTOR_NAMESPACE: FACTOR_KIND,
    QUALITY_NAMESPACE: QUALITY_KIND,
    PRINCIPLE_USE_NAMESPACE: PRINCIPLE_USE_KIND,
    CHOICE_NAMESPACE: CHOICE_KIND,
}

#: The fewest digits a number is written with.
DIGITS = 3

#: A study's slug, the form the evidence capability gives a record's id.
SLUG = r"[a-z0-9][a-z0-9-]*"

_SEGMENT = re.compile(rf"{SEGMENT}\Z")
_PRINCIPLE = re.compile(
    rf"(?P<origin>{SEGMENT})--{PRINCIPLE_KIND}-(?P<number>[0-9]{{{DIGITS},}})\Z"
)
_RECORD = re.compile(
    rf"(?P<product>{SEGMENT})--(?P<kind>{'|'.join(PRODUCT_KINDS.values())})"
    rf"-(?P<number>[0-9]{{{DIGITS},}})\Z"
)
_NOTE = re.compile(rf"(?P<owner>{SEGMENT})--{NOTE_KIND}-(?P<number>[0-9]{{{DIGITS},}})\Z")
_EXPERIENCE = re.compile(rf"(?P<product>{SEGMENT})--{EXPERIENCE_NAMESPACE}\Z")
_REFERENCE = re.compile(rf"\[(?P<namespace>{SEGMENT}):(?P<id>[a-z0-9-]+)\]\Z")
_SLUG = re.compile(rf"{SLUG}\Z")


@dataclass(frozen=True)
class Numbered:
    """An id read as its numbering, such as `habits-lab--pri`, and its number."""

    numbering: str
    number: int


@dataclass(frozen=True)
class Named:
    """An id read as what it names: its kind, as a namespace, and the product it belongs to, None
    for a principle."""

    kind: str
    product: str | None


def spoken(kind: str) -> str:
    """How prose names the kind `kind`, a namespace, in the capability's words: its words apart, as
    `principle use`, a choice as a product choice and an experience as an intended experience
    (DEC-001 point 4)."""
    return _SPOKEN.get(kind, kind.replace("-", " "))


def is_segment(text: str) -> bool:
    """Whether `text` is one part of an id, as an origin and a product's id are."""
    return _SEGMENT.match(text) is not None


def is_slug(text: str) -> bool:
    """Whether `text` is a study's slug."""
    return _SLUG.match(text) is not None


def numbering_of(owner: str, kind: str) -> str:
    """The numbering of the records of `kind` that `owner`, an origin or a product, gives."""
    return f"{owner}--{kind}"


def numbered_id(owner: str, kind: str, number: int) -> str:
    """The id of the record of `kind` numbered `number` within `owner`."""
    return f"{numbering_of(owner, kind)}-{number:0{DIGITS}d}"


def principle_numbering(origin: str) -> str:
    """The numbering of the principles of `origin`."""
    return numbering_of(origin, PRINCIPLE_KIND)


def principle_id(origin: str, number: int) -> str:
    """The id of the principle numbered `number` in `origin`."""
    return numbered_id(origin, PRINCIPLE_KIND, number)


def is_note(text: object) -> bool:
    """Whether `text` is a research note's id."""
    return isinstance(text, str) and _NOTE.match(text) is not None


def experience_id(product: str) -> str:
    """The id of `product`'s intended experience."""
    return f"{product}--{EXPERIENCE_NAMESPACE}"


def read_numbered(text: object) -> Numbered | None:
    """`text` read as the id of a numbered record, a principle, one of a product's numbered records
    or a research note, or None."""
    if not isinstance(text, str):
        return None
    found = _PRINCIPLE.match(text)
    if found is not None:
        return Numbered(principle_numbering(found["origin"]), int(found["number"]))
    found = _RECORD.match(text)
    if found is not None:
        return Numbered(numbering_of(found["product"], found["kind"]), int(found["number"]))
    found = _NOTE.match(text)
    if found is not None:
        return Numbered(numbering_of(found["owner"], NOTE_KIND), int(found["number"]))
    return None


def named(text: object) -> Named | None:
    """What the id `text` names, or None where it is no id of the capability's records."""
    if not isinstance(text, str):
        return None
    if _PRINCIPLE.match(text) is not None:
        return Named(PRINCIPLE_NAMESPACE, None)
    found = _RECORD.match(text)
    if found is not None:
        kind = next(name for name, short in PRODUCT_KINDS.items() if short == found["kind"])
        return Named(kind, found["product"])
    found = _EXPERIENCE.match(text)
    if found is not None:
        return Named(EXPERIENCE_NAMESPACE, found["product"])
    return None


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
