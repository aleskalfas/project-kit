"""What was judged of a field place, as it waits in the agent workspace until it is written
(product-development DEC-017 points 3 and 7): each subject as soon as its run ended, by its basis,
so that a call cut short loses none and a later one goes on; which are to be judged once more; and
the digest of what the person was shown of it, so that their yes is to just that."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from _lib.common import numbering
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.places import field_place_drafts, field_place_kept, field_place_reviews
from _lib.real_use.places.field_place_kept import LeftOut
from _lib.real_use.places.field_places import WORKSPACE
from _lib.real_use.places.review.place_tried import Tried
from _lib.research.facts import fact_waiting

_SHOWN = "shown"
_ONCE_MORE = "once-more"
_OF = "of"
_BASIS = "basis"
_REVIEWED = "reviewed"
_STILL = "still-left-out"
_NUMBER = "number"
_NOT_GIVEN = "not-given"
_MAY_SAY_MORE = "may-say-more"
_NAMES_ALONE = "names-alone"


@dataclass(frozen=True)
class Which:
    """Which judging of a place waits: that of its draft; of the place as it stands; or of setting
    aside one of its used things, by its number."""

    place: str
    as_it_stands: bool = False
    sets_aside: int | None = None

    @property
    def name(self) -> str:
        """What tells it from another, and its file's name. Raises Refused where the place's id is
        of another form, so that no path is built from anything else."""
        field_place_drafts.lies_at(self.place)
        if self.sets_aside is not None:
            return f"{self.place}.without-{self.sets_aside}"
        return f"{self.place}.as-it-stands" if self.as_it_stands else self.place

    @property
    def rel(self) -> str:
        """Where it waits, relative to the project."""
        return f"{WORKSPACE}/{self.name}.review.json"


@dataclass(frozen=True)
class Waiting:
    """What waits: each subject that was `tried`, by its basis; the bases of those to judge
    `once_more`; and the digest of what was `shown`, None before anything was."""

    tried: Mapping[str, Tried] = field(default_factory=dict)
    once_more: frozenset[str] = frozenset()
    shown: str | None = None

    def judged(self, basis: str) -> Tried | None:
        """What the subject of this basis came to, where it was judged and is not to be judged once
        more."""
        found = self.tried.get(basis)
        return found if found and found.is_judged and basis not in self.once_more else None


def read(root: Path, which: Which) -> Waiting:
    """What waits of `which`, nothing where no file does. Raises Refused for one that cannot be
    read."""
    held = fact_waiting.read(root, which.rel, f"`{which.place}`")
    if held is None:
        return Waiting()
    entries = [_tried(as_mapping(each)) for each in as_list(held.get(_OF))]
    return Waiting(
        tried={each.basis: each for each in entries},
        once_more=frozenset(str(each) for each in as_list(held.get(_ONCE_MORE))),
        shown=as_text(held.get(_SHOWN)),
    )


def add(root: Path, which: Which, tried: Iterable[Tried]) -> Waiting:
    """Have what was `tried` wait with the rest. A subject that was judged before stays so where no
    review could be made once more. Returns all that waits now."""

    def added(held: Waiting) -> Waiting:
        every, left = dict(held.tried), set(held.once_more)
        for each in tried:
            stood = every.get(each.basis)
            if each.is_judged or stood is None or not stood.is_judged:
                every[each.basis] = each
            left.discard(each.basis)
        return replace(held, tried=every, once_more=frozenset(left))

    return _changed(root, which, added)


def once_more(root: Path, which: Which, bases: Iterable[str]) -> Waiting:
    """Have the subjects of these `bases` judged once more. What they came to stands till then."""
    return _changed(
        root, which, lambda held: replace(held, once_more=held.once_more | frozenset(bases))
    )


def shown(root: Path, which: Which, digest: str) -> None:
    """Keep the `digest` of what the person was shown."""
    _changed(root, which, lambda held: replace(held, shown=digest))


def _changed(root: Path, which: Which, change: Callable[[Waiting], Waiting]) -> Waiting:
    with numbering.locked(root):
        held = change(read(root, which))
        fact_waiting.keep(root, which.rel, _data(held))
    return held


# --- the file -------------------------------------------------------------------------------------


def _data(held: Waiting) -> dict[str, Any]:
    return {
        _SHOWN: held.shown,
        _ONCE_MORE: sorted(held.once_more),
        _OF: [
            {
                _BASIS: each.basis,
                _REVIEWED: field_place_reviews.entry_of(each.reviewed),
                _STILL: [{_NUMBER: number, **_left_out(one)} for number, one in each.still.items()],
                _NOT_GIVEN: each.not_given,
                _MAY_SAY_MORE: each.may_say_more,
                _NAMES_ALONE: each.names_alone,
            }
            for each in held.tried.values()
        ],
    }


def _left_out(each: LeftOut) -> dict[str, str]:
    return {
        field_place_kept.PART: each.part,
        field_place_kept.WORDS: each.words,
        field_place_kept.WHY: each.why,
        field_place_kept.BY: each.by,
        field_place_kept.AT: each.moment,
    }


def _tried(entry: Mapping[str, Any]) -> Tried:
    still = [as_mapping(each) for each in as_list(entry.get(_STILL))]
    numbers = [each.get(_NUMBER) for each in still]
    left_out = field_place_kept.of({field_place_kept.LEFT_OUT: still}).left_out
    return Tried(
        basis=as_text(entry.get(_BASIS)) or "",
        reviewed=field_place_reviews.of_entry(as_mapping(entry.get(_REVIEWED))),
        still={
            number: each
            for number, each in zip(numbers, left_out, strict=True)
            if isinstance(number, int)
        },
        not_given=_count(entry.get(_NOT_GIVEN)),
        may_say_more=_count(entry.get(_MAY_SAY_MORE)),
        names_alone=_count(entry.get(_NAMES_ALONE)),
    )


def _count(value: object) -> int:
    return value if isinstance(value, int) else 0
