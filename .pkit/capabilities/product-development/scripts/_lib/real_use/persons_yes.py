"""On whose yes, and since when, what is known of a field stands (product-development DEC-012 point
3; DEC-014 point 1): a field place, a used thing, a model and a tie of one each keep the yes that
wrote them first, each later one with what it wrote anew, and, once found wrong or double, that they
are set aside, with why and what takes their place."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common.reading import as_list, as_mapping, as_text
from _lib.records.shaping import shaping

#: The keys the states and the later yeses are kept under, and what one of those wrote anew.
STATES = shaping.STATES
HISTORY = "history"
CHANGED = "changed"
BY = "by"
AT = shaping.AT
WHY = shaping.WHY

#: The state that sets something aside, and what it names in its place.
SET_ASIDE = shaping.SET_ASIDE
REPLACED_BY = "replaced-by"


@dataclass(frozen=True)
class Yes:
    """A yes of the person's: what it wrote anew, by the keys of the file, none for the yes that
    wrote it first, who said it and the moment."""

    changed: tuple[str, ...]
    by: str
    moment: str


@dataclass(frozen=True)
class SetAside:
    """That something is set aside: why, what takes its place, as the file names it, None where
    nothing does, who set it aside and the moment."""

    at: str
    why: str
    replaced_by: str | None
    by: str
    moment: str


def given(data: Mapping[str, Any]) -> tuple[Yes, ...]:
    """Each yes to `data`: the one that wrote it first, then each of its history."""
    first = shaping.first(data)
    entries = [
        *([first.entry] if first is not None else []),
        *(as_mapping(each) for each in as_list(data.get(HISTORY))),
    ]
    return tuple(
        Yes(
            changed=tuple(str(each) for each in as_list(entry.get(CHANGED))),
            by=as_text(entry.get(BY)) or "",
            moment=as_text(entry.get(AT)) or "",
        )
        for entry in entries
    )


def set_aside(data: Mapping[str, Any], at: str) -> SetAside | None:
    """That `data`, which lies at `at`, is set aside, by its latest state, or None where it is
    not."""
    latest = shaping.latest(data)
    if latest is None or latest.name != SET_ASIDE:
        return None
    entry = latest.entry
    replaced_by = entry.get(REPLACED_BY)
    return SetAside(
        at=f"{at}/{STATES}/{latest.index}",
        why=as_text(entry.get(WHY)) or "",
        replaced_by=str(replaced_by) if replaced_by is not None else None,
        by=as_text(entry.get(BY)) or "",
        moment=as_text(entry.get(AT)) or "",
    )
