"""Which statements a link that says what an element takes after keeps were contested as the person
left it, and which are contested only since (product-development DEC-016 point 4, DEC-017 point 3).
The link records them beside what it keeps and apart from it, so that a review moves no statement
the link is compared by, and a link of before this, which records none, asks for nothing by itself.

A statement is told by the thing, the part and itself, since a part may say the same of two models
and only one of these be contested. Where the part says the same twice of one model, it is contested
only once both are (`said_alike`). One moved unchanged to a piece is the same statement. How the
pieces worked together is told by its part alone: it is one explanation, in steps."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.models.field_models import Mention
from _lib.real_use.takes_after import field_said, said_alike
from _lib.real_use.takes_after.field_said import Field, OfAThing, Said

#: The key of a link that holds them, and of an entry's part.
CONTESTED = "contested"
PART = "part"


@dataclass(frozen=True)
class Kept:
    """A statement where a link keeps it: in the `part` of the used thing `thing`, by its id. For
    how the pieces worked together, recorded as contested, `said` is None."""

    thing: str
    part: str
    said: Said | None


def read(value: object, field: Field) -> frozenset[Kept]:
    """Those the `value` a link keeps under `CONTESTED` records, as `as_data` writes them."""
    found = (_read(as_mapping(each), field) for each in as_list(value))
    return frozenset(each for each in found if each.part in field_said.PARTS)


def _read(entry: Mapping[str, Any], field: Field) -> Kept:
    part = as_text(entry.get(PART)) or ""
    said = field.statement(entry) if part != field_said.WORKED_TOGETHER else None
    return Kept(as_text(entry.get(field_said.USED_THING)) or "", part, said)


def as_data(contested: Iterable[Kept]) -> dict[str, Any]:
    """What a link's entry gains for those `contested`; nothing where none is."""
    entries = [
        {
            field_said.USED_THING: each.thing,
            PART: each.part,
            **(field_said.statement_data(each.said) if each.said is not None else {}),
        }
        for each in sorted(contested, key=_order)
    ]
    return {CONTESTED: entries} if entries else {}


def _order(one: Kept) -> tuple[str, int, str, str, list[str]]:
    """By thing, then as a used thing orders its parts."""
    said = one.said
    told = (said.words, said.holds_for or "", sorted(said.models)) if said else ("", "", [])
    return one.thing, field_said.PARTS.index(one.part), *told


def among(said: Iterable[OfAThing]) -> frozenset[Kept]:
    """Those of `said`, what the field says now, that are contested."""
    return frozenset(_recorded(each) for each in _every(said) if _is_contested(each))


def taken_in(kept: Iterable[OfAThing], after: Iterable[OfAThing]) -> frozenset[Kept]:
    """Those contested of `after`, what a link keeps once a write filled its gaps, that it did not
    keep before, as `kept` has it, wherever they stood: one that only moved was not taken in."""
    stood = {(each.part, each.said) for each in _every(kept)}
    new = (each for each in _every(after) if (each.part, each.said) not in stood)
    return frozenset(_recorded(each) for each in new if _is_contested(each))


def newly(
    kept: Iterable[OfAThing], recorded: frozenset[Kept], now: Iterable[OfAThing]
) -> Iterator[tuple[Mention, str, tuple[Said, ...]]]:
    """Each part of a thing in which the field says, `now`, a statement of those a link has `kept`
    that is contested, and that was not when the person left the link, as it `recorded` them; with
    those statements."""
    says = tuple(now)
    stands = frozenset(_every(says))
    stood = frozenset(_every(kept))
    for each in says:
        for part, held in each.parts.items():
            own = [(one, Kept(each.thing.id, part, one)) for one in _each_once(part, held)]
            found = tuple(
                one
                for one, at in own
                if _is_contested(at)
                and _stood(at, stood, stands)
                and not _stood(_recorded(at), recorded, stands)
            )
            if found:
                yield each.thing, part, found


def _stood(one: Kept, then: frozenset[Kept], stands: frozenset[Kept]) -> bool:
    """Whether `one` was among those of `then`, where it is now or at a thing it has left since, by
    what `stands` now. No explanation moves."""
    if one in then:
        return True
    return one.part != field_said.WORKED_TOGETHER and any(
        (each.part, each.said) == (one.part, one.said) and each not in stands for each in then
    )


def _every(said: Iterable[OfAThing]) -> Iterator[Kept]:
    for each in said:
        for part, held in each.parts.items():
            yield from (Kept(each.thing.id, part, one) for one in _each_once(part, held))


def _each_once(part: str, held: tuple[Said, ...]) -> tuple[Said, ...]:
    """The statements `held` in `part`, those that say the same as one; but each step of how the
    pieces worked together by itself, since the whole explanation is contested once any is."""
    return held if part == field_said.WORKED_TOGETHER else said_alike.each_once(held)


def _recorded(one: Kept) -> Kept:
    """`one` as a link records it."""
    return Kept(one.thing, one.part, None) if one.part == field_said.WORKED_TOGETHER else one


def _is_contested(one: Kept) -> bool:
    return one.said is not None and one.said.contested
