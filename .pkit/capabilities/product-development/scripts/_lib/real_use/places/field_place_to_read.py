"""What of a field place the product's passages are to be read for before the place is judged
(product-development DEC-017 point 1): each used thing its draft writes, and its account where the
draft writes that; or, of a place as it stands, all of it. It gives names alone, so that nothing the
draft says reaches whoever reads."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path

from _lib.common import ids, numbering, writes
from _lib.common.model import Holdings
from _lib.common.writes import Files, Refused
from _lib.real_use.places import field_place_drafted, field_place_drafts, field_places
from _lib.real_use.places.field_places import FieldPlace
from _lib.records import recording
from _lib.records.acting import Context
from _lib.research.facts import fact_questions
from _lib.research.facts.fact_readings import Reading


@dataclass(frozen=True)
class ToRead:
    """A field place, kept or as its waiting draft would leave it: its id; its name, under which its
    account is read for; the names of the used things it holds; and, of these, `things`, those to
    read for, and whether its `account` is. And its `namesakes`, the other places of its name."""

    place: str
    name: str
    holds: tuple[str, ...]
    things: tuple[str, ...]
    account: bool
    namesakes: tuple[str, ...] = ()


def of(ctx: Context, held: Holdings, product: str, place_id: str) -> ToRead:
    """What to read for of the place `place_id` of `product`, by its draft where one waits. Raises
    Refused for a place of another product, one that is neither kept nor drafted, and one set
    aside."""
    to_read = _of(ctx, held, product, place_id)
    others = _namesakes(ctx.root, held, product, place_id, to_read.name)
    return replace(to_read, namesakes=others)


def _of(ctx: Context, held: Holdings, product: str, place_id: str) -> ToRead:
    rel = field_place_drafts.lies_at(place_id)
    named = ids.named(place_id)
    if named is None or named.product != product:
        raise Refused(f"`{place_id}` is no field place of `{product}`")
    if (ctx.root / rel).is_file():
        return _drafted(ctx, place_id)
    record = recording.found(held, place_id, [ids.FIELD_PLACE_NAMESPACE]).record
    place = field_places.read(ctx.root, held, record)
    if place.set_aside is not None:
        raise Refused(f"the field place `{place_id}` is set aside, so nothing is read for it")
    return _to_read(None, place)


def refuse_others(to_read: ToRead, names: Iterable[str]) -> None:
    """Raise Refused where one of `names` is no used thing of the place."""
    holds = {fact_questions.key_of(each) for each in to_read.holds}
    other = next((each for each in names if fact_questions.key_of(each) not in holds), None)
    if other is not None:
        held = ", ".join(f"`{each}`" for each in to_read.holds) or "none"
        raise Refused(
            f"`{other}` is no used thing of `{to_read.place}`, which holds {held}: name a thing as "
            f"its place does"
        )


def left(to_read: ToRead, readings: Mapping[str, Reading]) -> list[str]:
    """Which of what is to be read for no reading was made for yet, in a line, none where each was;
    and, where another place bears the same name, that their accounts share one reading."""
    names = [
        f"`{each}`"
        for each in to_read.things
        if not was_read(readings.get(fact_questions.key_of(each)), fact_questions.PART)
    ]
    account = readings.get(fact_questions.key_of(to_read.name))
    if to_read.account and not was_read(account, fact_questions.ACCOUNT):
        names.append("its account, `--account`")
    lines = [f"Of `{to_read.place}`, not read for yet: {', '.join(names)}."] if names else []
    if to_read.namesakes:
        others = ", ".join(f"`{each}`" for each in to_read.namesakes)
        lines.append(
            f"Called `{to_read.name}` too: {others}. Whoever reads is told a place's name alone, "
            f"so their accounts share one reading, which may hold what was said of either."
        )
    return lines


def was_read(reading: Reading | None, own: str) -> bool:
    """Whether `reading` was made for a field place, of a used thing or of an account as `own` says,
    the set of questions a place adds, as that set now stands."""
    questions = tuple(fact_questions.OF_PLACE[own].values())
    return reading is not None and reading.asked.get(own) == questions


def _namesakes(
    root: Path, held: Holdings, product: str, place_id: str, name: str
) -> tuple[str, ...]:
    """The other places of `product` called `name`, kept, set aside or only drafted."""
    called = [(each.id, each.name) for each in field_places.of_product(root, held, product)]
    called += field_place_drafts.named(root, product)
    key = fact_questions.key_of(name)
    return tuple(
        dict.fromkeys(
            other
            for other, its in called
            if other != place_id and fact_questions.key_of(its) == key
        )
    )


def _drafted(ctx: Context, place_id: str) -> ToRead:
    kept = field_place_drafts.read(ctx.root, place_id)
    with numbering.locked(ctx.root):
        # The draft is worked out into files that nothing writes.
        files = Files(ctx.root, writes.for_writing(ctx.root))
        planned = field_place_drafted.planned(ctx, files, recording.held(files), place_id, kept)
    return _to_read(planned.before, planned.after)


def _to_read(before: FieldPlace | None, after: FieldPlace) -> ToRead:
    """What is written in `after` that did not stand so in `before`, all of it where that is
    None."""
    stood = {each.id: each for each in before.used_things} if before is not None else {}
    return ToRead(
        place=after.id,
        name=after.name,
        holds=tuple(each.name for each in after.in_use),
        things=tuple(each.name for each in after.in_use if stood.get(each.id) != each),
        account=before is None or before.account != after.account,
    )
