"""The words of a deferral's reason (COR-085): whether one entry holds another's, and how one
entry holds the reasons of several.

An answer file holds one entry per anchor. So where two deferrals of one anchor were made
apart, the answer that reads both states them in one entry, their reasons set side by side
with `ALSO` between them. A reason is thus one part, or several.
"""

from __future__ import annotations

from collections.abc import Iterable

#: What stands between two reasons one entry holds. Blanks on both sides, so each reason's
#: own words stay whole.
ALSO = " — also: "


def holds(words: str | None, reason: str | None) -> bool:
    """Whether `words` hold `reason` word for word, whitespace apart (COR-085, "Terms"):
    each part of it as a run of whole words, so `until #12` is not held by `until #123`."""
    return all(f" {part} " in f" {_folded(words)} " for part in _parts(reason))


def joined(reasons: Iterable[str]) -> str:
    """One reason that holds each of `reasons` word for word (COR-085 point 1): the only
    one as it is written, else every part once, a part another holds left out."""
    given = list(reasons)
    kept: list[str] = []
    for reason in given:
        if any(holds(other, reason) for other in kept):
            continue
        kept = [other for other in kept if not holds(reason, other)]
        kept.append(reason)
    if len(kept) == 1:
        return kept[0]
    parts = list(dict.fromkeys(part for reason in kept for part in _parts(reason)))
    return ALSO.join(part for part in parts if not any(o != part and holds(o, part) for o in parts))


def as_it_was(reason: str | None, earlier: Iterable[str | None]) -> bool:
    """Whether `reason` says only what the `earlier` ones it replaces say, each part as one
    of them has it: kept as it was, one entry holding two among them, and not reworded."""
    said = {part for before in earlier for part in _parts(before)}
    return said.issuperset(_parts(reason))


def _parts(reason: str | None) -> list[str]:
    return [part for part in _folded(reason).split(ALSO) if part]


def _folded(text: str | None) -> str:
    return " ".join((text or "").split())
