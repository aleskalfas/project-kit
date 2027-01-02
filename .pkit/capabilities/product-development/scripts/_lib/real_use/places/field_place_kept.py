"""What the person kept of a field place against its fact review, and what they left out of it
though the review found that this would mislead, each with their why (product-development DEC-017
points 3 and 7). Both stand in the account and in each used thing, beside the parts. What was kept
is told by its part and its words as they stood, so that an entry is of nothing once the place says
it otherwise. What was left out is told in the guide's words, never the review's."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import model
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use import cited, persons_yes
from _lib.real_use.models import field_models

#: The keys the entries stand under, in the account and in a used thing.
KEPT_AGAINST = "kept-against"
LEFT_OUT = "left-out"

#: The keys of an entry, which tell a statement, or a mark, as a part holds it.
PART = "part"
WORDS = "words"
MARK = "mark"
HOLDS_FOR = "holds-for"
MODELS = field_models.MODELS
SOURCES = cited.SOURCES
USED_THINGS = model.USED_THINGS
WHY = persons_yes.WHY
BY = persons_yes.BY
AT = persons_yes.AT


@dataclass(frozen=True)
class KeptAgainst:
    """Something the person kept against the review, as it stood then: its part; its words, or the
    mark it is, the other of the two None; its limit; its models, by their ids, none where none is
    said; the slugs of the passages it cited; the used things it named, by their ids; and why, on
    whose word and since when."""

    part: str
    words: str | None
    mark: str | None
    holds_for: str | None
    models: tuple[str, ...]
    sources: tuple[str, ...]
    used_things: tuple[str, ...]
    why: str
    by: str
    moment: str


@dataclass(frozen=True)
class LeftOut:
    """Something the person left out of a part though that would mislead: what, in the guide's
    words, and why, on whose word and since when."""

    part: str
    words: str
    why: str
    by: str
    moment: str


@dataclass(frozen=True)
class Kept:
    """What an account, or a used thing, keeps of the person's whys."""

    against: tuple[KeptAgainst, ...] = ()
    left_out: tuple[LeftOut, ...] = ()


#: What one nobody kept anything of keeps.
NOTHING = Kept()


def of(entry: Mapping[str, Any]) -> Kept:
    """The person's whys the account or the used thing `entry` keeps."""
    return Kept(
        against=tuple(_against(as_mapping(each)) for each in as_list(entry.get(KEPT_AGAINST))),
        left_out=tuple(_left_out(as_mapping(each)) for each in as_list(entry.get(LEFT_OUT))),
    )


def _against(entry: Mapping[str, Any]) -> KeptAgainst:
    return KeptAgainst(
        part=_text(entry, PART),
        words=as_text(entry.get(WORDS)),
        mark=as_text(entry.get(MARK)),
        holds_for=as_text(entry.get(HOLDS_FOR)),
        models=tuple(str(each) for each in as_list(entry.get(MODELS))),
        sources=tuple(str(each) for each in as_list(entry.get(SOURCES))),
        used_things=tuple(str(each) for each in as_list(entry.get(USED_THINGS))),
        why=_text(entry, WHY),
        by=_text(entry, BY),
        moment=_text(entry, AT),
    )


def _left_out(entry: Mapping[str, Any]) -> LeftOut:
    return LeftOut(
        part=_text(entry, PART),
        words=_text(entry, WORDS),
        why=_text(entry, WHY),
        by=_text(entry, BY),
        moment=_text(entry, AT),
    )


def _text(entry: Mapping[str, Any], key: str) -> str:
    return as_text(entry.get(key)) or ""
