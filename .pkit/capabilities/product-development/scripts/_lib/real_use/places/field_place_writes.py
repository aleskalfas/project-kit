"""What a person's draft makes of a field place (product-development DEC-012 points 1 to 3; DEC-014
point 3): the place as it would stand, new or changed, with a number for each new used thing that
was never given before, each used thing it names by its id, and who says yes and when kept with each
part written anew. It decides over the files read, and leaves the asking and the writing to the
commands."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib.common import ids, layout, numbering
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping
from _lib.common.writes import Files, Refused
from _lib.real_use.models import field_models
from _lib.real_use.models.field_models import FieldModels
from _lib.real_use.places import field_place_repeats, field_places
from _lib.real_use.places.field_place_document import Answered, AnswerPart, Document, Dropped, Thing
from _lib.real_use.places.field_place_repeats import Repeat
from _lib.real_use.places.field_places import FieldPlace, Part, Statement, Step, UsedThing
from _lib.records import recording
from _lib.records.acting import Context
from _lib.records.shaping import shaping, shaping_writes

#: The state a place and a used thing start in, and the one an answered question takes.
ACTIVE = "active"
ANSWERED = "answered"
DROPPED = "dropped"


@dataclass(frozen=True)
class AnswerStands:
    """A part an answer stands in, as the place would hold it, and the used thing it is a part of,
    None for the account."""

    part: Part[Statement] | Part[Step]
    thing: UsedThing | None


@dataclass(frozen=True)
class Planned:
    """A field place as a draft would leave it: its product, its file, the place read before and
    after, None before for a new one; for each question it answers, by its number, where the answer
    stands; the models of the product's field; and what a used thing it writes and a piece of it
    seem to say alike."""

    product: str
    record: Record
    before: FieldPlace | None
    after: FieldPlace
    answers: Mapping[int, tuple[AnswerStands, ...]]
    models: FieldModels
    repeats: tuple[Repeat, ...]


def new(
    ctx: Context, files: Files, held: Holdings, product: str, slug: str, document: Document
) -> Planned:
    """The new field place of `product` that `document` drafts, put into `files` with the numbers it
    takes. Call under the capability's lock."""
    recording.product_held(held, product)
    if document.name is None:
        raise Refused("a new field place takes a `name`, in your words, such as The barista's side")
    numbered = ids.numbering_of(product, ids.FIELD_PLACE_KIND)
    number = numbering.next_number(numbering.kept(held), held.numbered(), numbered)
    place_id = ids.slugged_id(product, ids.FIELD_PLACE_KIND, number, slug)
    data: dict[str, Any] = {
        "pkit_schema": layout.FIELD_PLACE,
        "schema_version": 1,
        "id": place_id,
        field_places.NAME: document.name,
        field_places.STATES: [shaping_writes.stamped(ctx, {shaping.STATE: ACTIVE})],
    }
    rel = layout.product_record_path(files.location, product, place_id)
    data, numbers = _filled(ctx, held, data, document)
    files.put_new(rel, data)
    files.put(
        layout.numbering_path(files.location),
        numbering.given_all(held, {numbered: number, **numbers}),
    )
    return _planned(files, held, None, Record(rel, data), document)


def changed(
    ctx: Context, files: Files, held: Holdings, record: Record, document: Document
) -> Planned | None:
    """The field place `record` with what `document` changes in it, put into `files`, or None where
    nothing in it would change. Raises Refused for a place set aside. Call under the capability's
    lock."""
    before = field_places.read(files.root, held, record)
    if before.set_aside is not None:
        raise Refused(f"the field place `{before.id}` is set aside, so nothing more is written")
    data, numbers = _filled(ctx, held, record.data, document)
    if not files.put(record.rel, data):
        return None
    if numbers:
        files.put(layout.numbering_path(files.location), numbering.given_all(held, numbers))
    return _planned(files, held, before, Record(record.rel, data), document)


# --- the place as it would stand -----------------------------------------------------------------


def _filled(
    ctx: Context, held: Holdings, data: Mapping[str, Any], document: Document
) -> tuple[dict[str, Any], dict[str, int]]:
    """The place `data` with all `document` writes, and the highest number of its used things, by
    their numbering, where it takes new ones. A new place, which no yes was given to yet, keeps no
    history of its first words."""
    started = str(data["id"]) not in held.of_kind(ids.FIELD_PLACE_NAMESPACE)
    things, numbers = _things(ctx, held, data, document.things)
    account = {
        key: _steps(held, str(data["id"]), part, things) if key == field_places.STEPS else part
        for key, part in document.account.items()
    }
    questions = _questions(ctx, data, document)
    after = {**data}
    if things:
        after[field_places.USED_THINGS] = things
    if questions:
        after[field_places.QUESTIONS] = questions
    stood = as_mapping(data.get(field_places.ACCOUNT))
    differs = [key for key, part in account.items() if stood.get(key) != part]
    if differs:
        after[field_places.ACCOUNT] = {**stood, **account}
    if document.name is not None and document.name != data.get(field_places.NAME):
        after[field_places.NAME] = document.name
        differs = [field_places.NAME, *differs]
    return after if started else _with_history(ctx, after, differs), numbers


def _with_history(ctx: Context, data: Mapping[str, Any], differs: Sequence[str]) -> dict[str, Any]:
    """The place or the used thing `data`, its history keeping that the parts `differs` were written
    anew, with who said yes and the moment, where any was."""
    if not differs:
        return dict(data)
    entry = {field_places.CHANGED: list(differs)}
    return shaping_writes.with_entry(ctx, data, field_places.HISTORY, entry)


def _things(
    ctx: Context, held: Holdings, data: Mapping[str, Any], drafted: Iterable[Thing]
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """The used things of the place `data` with those `drafted` changed or added, and the highest
    number given, by their numbering, where one was added."""
    place_id = str(data["id"])
    things = [dict(as_mapping(each)) for each in as_list(data.get(field_places.USED_THINGS))]
    stood = len(things)
    own = ids.numbering_of(place_id, ids.USED_THING_KIND)
    following = numbering.next_number(numbering.kept(held), held.numbered(), own)
    given: dict[str, int] = {}
    placed: list[tuple[int, Thing]] = []
    for thing in drafted:
        if thing.number is not None:
            placed.append((_place_of(things, thing.number), thing))
            continue
        given[own] = following
        started = shaping_writes.stamped(ctx, {shaping.STATE: ACTIVE})
        placed.append((len(things), thing))
        things.append({field_places.NUMBER: following, field_places.STATES: [started]})
        following += 1
    named = _named_anew(things, placed)
    for at, thing in placed:
        called = named[at].get(field_places.NAME)
        parts = {
            key: _with_ids(held, place_id, named, called, key, part)
            for key, part in thing.parts.items()
        }
        if thing.name is not None:
            parts = {field_places.NAME: thing.name, **parts}
        things[at] = _written(ctx, things[at], parts, started=at >= stood)
    return things, given


def _with_ids(
    held: Holdings,
    place_id: str,
    things: Sequence[Mapping[str, Any]],
    called: str,
    key: str,
    part: Any,
) -> Any:
    """The `part` `key` of the used thing `called` so, at the place `place_id`, each used thing it
    names, as a piece or in a statement, by its id."""
    what = field_places.SAID[key]
    if key == field_places.PIECES:
        return _all_used(held, place_id, things, part, f"{what}, of `{called}`,")
    if key not in field_places.NAMING_PARTS or isinstance(part, str):
        return part
    used = field_places.USED_THINGS
    return [
        {
            **each,
            used: _all_used(
                held, place_id, things, each[used], f"{what}, of `{called}`, statement {order},"
            ),
        }
        if used in each
        else each
        for order, each in enumerate(part, 1)
    ]


def _all_used(
    held: Holdings,
    place_id: str,
    things: Sequence[Mapping[str, Any]],
    named: Iterable[str],
    where: str,
) -> list[str]:
    """The id of each used thing `named`, once each, as `_used` finds it."""
    return list(dict.fromkeys(_used(held, place_id, things, each, where) for each in named))


def _named_anew(
    things: Sequence[Mapping[str, Any]], placed: Iterable[tuple[int, Thing]]
) -> list[dict[str, Any]]:
    """`things`, each of those `placed` among them by the name the draft gives it, so that a used
    thing may be named by its name before it is written."""
    named = [dict(each) for each in things]
    for at, thing in placed:
        if thing.name is not None:
            named[at][field_places.NAME] = thing.name
    return named


def _written(
    ctx: Context, thing: Mapping[str, Any], parts: Mapping[str, Any], *, started: bool
) -> dict[str, Any]:
    """The used thing `thing` with its `parts` written anew, one that is an empty list taken away. A
    thing `started` by the draft keeps no history of its first words. Raises Refused where it would
    say how its pieces worked together and have none."""
    after = {key: part for key, part in {**thing, **parts}.items() if parts.get(key) != []}
    if field_places.WORKED_TOGETHER in after and field_places.PIECES not in after:
        raise Refused(
            f"`{after.get(field_places.NAME)}` says how its pieces worked together, and names "
            f"none: give its `{field_places.PIECES}`, or take the explanation out, "
            f"`{field_places.WORKED_TOGETHER}: []`"
        )
    differs = [key for key in parts if after.get(key) != thing.get(key)]
    return after if started else _with_history(ctx, after, differs)


def _place_of(things: Sequence[Mapping[str, Any]], number: int) -> int:
    """Where in `things` the used thing `number` stands. Raises Refused where none does, or it is
    set aside."""
    for index, each in enumerate(things):
        if each.get(field_places.NUMBER) != number:
            continue
        if _aside(each):
            raise Refused(f"the used thing {number} is set aside, so nothing more is written of it")
        return index
    raise Refused(f"the place holds no used thing {number}: a new one takes no `number`")


def _steps(held: Holdings, place_id: str, part: Any, things: Sequence[Mapping[str, Any]]) -> Any:
    """How the work ran at the place `place_id`, `part`, a mark or its steps, each used thing a step
    names, among `things` or at another place, by its id."""
    if isinstance(part, str):
        return part
    steps: list[dict[str, Any]] = []
    for order, step in enumerate(part, 1):
        named = step.get(field_places.USED_THINGS, [])
        where = f"step {order} of how the work ran"
        used = _all_used(held, place_id, things, named, where)
        steps.append({**step, **({field_places.USED_THINGS: used} if used else {})})
    return steps


def _used(
    held: Holdings, place_id: str, things: Sequence[Mapping[str, Any]], named: str, where: str
) -> str:
    """The id of the used thing `named`, by its id or its name, among the `things` of the place
    `place_id`, or, by its id, at another place. Raises Refused as `_numbered` does."""
    used = ids.read_used_thing(named)
    if used is None or used.place == place_id:
        return ids.used_thing_id(place_id, _numbered(things, named, where))
    record = held.of_kind(ids.FIELD_PLACE_NAMESPACE).get(used.place)
    if record is None:
        raise Refused(f"{where} names the used thing `{named}`, and no field place `{used.place}`")
    if _aside(record.data):
        raise Refused(f"{where} names the used thing `{named}`, whose place is set aside")
    others = [as_mapping(each) for each in as_list(record.data.get(field_places.USED_THINGS))]
    return ids.used_thing_id(used.place, _numbered(others, named, where))


def _numbered(things: Sequence[Mapping[str, Any]], named: str, where: str) -> int:
    """The number of the used thing `named`, by its id or its name, among those of `things`, one
    place's, in use. Raises Refused, saying `where` it is named, where none is it, or more than one
    has the name."""
    used = ids.read_used_thing(named)
    key, wanted = (field_places.NAME, named) if used is None else (field_places.NUMBER, used.number)
    found = [each for each in things if each.get(key) == wanted]
    in_use = [each[field_places.NUMBER] for each in found if not _aside(each)]
    if len(in_use) == 1:
        return in_use[0]
    if in_use:
        numbers = ", ".join(str(each) for each in in_use)
        raise Refused(f"{where} names the used thing `{named}`, and {numbers} have that name")
    why = "is set aside" if found else "the place lacks"
    raise Refused(f"{where} names the used thing `{named}`, which {why}")


def _aside(entry: Mapping[str, Any]) -> bool:
    return shaping_writes.latest_name(entry) == field_places.SET_ASIDE


# --- its questions -------------------------------------------------------------------------------


def _questions(ctx: Context, data: Mapping[str, Any], document: Document) -> list[dict[str, Any]]:
    """The questions of the place `data` with those `document` answers and drops, and those it
    keeps added, open."""
    questions = [dict(as_mapping(each)) for each in as_list(data.get(field_places.QUESTIONS))]
    ended: list[Answered | Dropped] = [*document.answered, *document.dropped]
    for each in ended:
        at = _open_question(questions, each.number)
        state = (
            {shaping.STATE: DROPPED, field_places.WHY: each.why}
            if isinstance(each, Dropped)
            else {shaping.STATE: ANSWERED}
        )
        questions[at] = shaping_writes.with_entry(ctx, questions[at], field_places.STATES, state)
    highest = max((_number(each) for each in questions), default=0)
    opened = shaping_writes.stamped(ctx, {shaping.STATE: field_places.OPEN})
    return questions + [
        {field_places.NUMBER: number, **kept, field_places.STATES: [opened]}
        for number, kept in enumerate(document.kept, highest + 1)
    ]


def _number(entry: Mapping[str, Any]) -> int:
    number = entry.get(field_places.NUMBER)
    return number if isinstance(number, int) else 0


def _open_question(questions: Sequence[Mapping[str, Any]], number: int) -> int:
    for index, each in enumerate(questions):
        if each.get(field_places.NUMBER) != number:
            continue
        state = shaping_writes.latest_name(each)
        if state != field_places.OPEN:
            raise Refused(f"the question {number} is {shaping.called(state)} already")
        return index
    raise Refused(f"the place holds no question {number}")


# --- read as it would stand ----------------------------------------------------------------------


def _planned(
    files: Files, held: Holdings, before: FieldPlace | None, record: Record, document: Document
) -> Planned:
    after = field_places.read(files.root, held, record)
    things = as_list(record.data.get(field_places.USED_THINGS))
    answers = {
        each.number: tuple(_stands(after, things, each.number, part) for part in each.parts)
        for each in document.answered
    }
    named = ids.named(after.id)
    assert named is not None and named.product is not None
    others = field_places.of_product(files.root, held, named.product)
    return Planned(
        product=named.product,
        record=record,
        before=before,
        after=after,
        answers=answers,
        models=field_models.of_product(files.root, held, named.product),
        repeats=field_place_repeats.found(before, after, others),
    )


def _stands(
    after: FieldPlace, things: Sequence[Mapping[str, Any]], question: int, named: AnswerPart
) -> AnswerStands:
    """Where the answer of the question `question` stands. Raises Refused for a part that holds no
    statement, since an answer has a source as any statement does (DEC-012 point 2)."""
    thing: UsedThing | None = None
    if named.thing is None:
        part = next(each for each in after.account.parts if each.key == named.part)
    else:
        where = f"the answer of question {question}"
        used = ids.read_used_thing(named.thing)
        if used is not None and used.place != after.id:
            raise Refused(f"{where} is to stand at `{named.thing}`, which is at another place")
        number = _numbered(things, named.thing, where)
        thing = next(each for each in after.used_things if each.number == number)
        part = next(each for each in thing.all_said if each.key == named.part)
    if not part.holds:
        of = f", of `{thing.name}`," if thing is not None else ""
        raise Refused(
            f"the answer of question {question} is to stand in {field_places.SAID[named.part]}"
            f"{of} and that part holds no statement: write there what a source says of it, or "
            f"leave the question open"
        )
    return AnswerStands(part, thing)
