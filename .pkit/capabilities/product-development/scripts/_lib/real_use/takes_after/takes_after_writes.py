"""What the commands that say what an element takes after write (product-development DEC-016 point
1): a link, new, changed or dropped, in the product's one file of links, with who said so and the
moment, a change and a drop with why; each new link and each change with what the field then says of
the thing and its pieces, and what of that is contested; and, as a field place is written, each
statement that fills a gap in what a link keeps. What an answer leaves a link keeping is
`takes_after_answers`'. It decides over the files read, and leaves the asking and the writing to the
commands."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib.common import ids, layout
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping
from _lib.common.writes import Files, Refused
from _lib.real_use.models import field_model_writes
from _lib.real_use.places import used_thing_named
from _lib.real_use.takes_after import (
    field_open,
    field_said,
    takes_after,
    takes_after_answers,
    takes_after_contested,
)
from _lib.real_use.takes_after.field_open import OpenQuestion
from _lib.real_use.takes_after.field_said import Field, OfAThing, Said
from _lib.real_use.takes_after.takes_after import Differs, Link
from _lib.records import words
from _lib.records.acting import Context
from _lib.records.elements import element_writes, elements
from _lib.records.recording import Acted
from _lib.records.shaping import shaping, shaping_writes

#: What the person says in words: what to take.
WORDS = words.Words(
    layout.TAKES_AFTER,
    {
        takes_after.TAKE: words.Field(
            "what to take",
            "What to take from the thing, in your words, such as `One slow pull, then it goes back "
            "by itself` of an old lever, or `The mend stays in sight` of a mended cup.",
        ),
    },
)

#: Where a refusal says that a used thing or a model is named.
_WHERE = "the link"


@dataclass(frozen=True)
class Planned:
    """A link as a command would leave it: the file of links as it would stand, all its links read,
    and of the one written, how it stood before, None for a new one, how it would stand, what the
    field `says` now of its thing and the pieces, and the questions the person's notes keep `open`
    where that stood."""

    record: Record
    links: tuple[Link, ...]
    before: Link | None
    after: Link
    says: tuple[OfAThing, ...]
    open: tuple[OpenQuestion, ...]


@dataclass(frozen=True)
class _Kept:
    """The file of links of the product acted on, as it stands, or as it starts, with its links and
    what the product keeps of its field."""

    record: Record
    started: bool
    links: tuple[Link, ...]
    field: Field

    @property
    def entries(self) -> list[Mapping[str, Any]]:
        return [as_mapping(each) for each in as_list(self.record.data.get(takes_after.LINKS))]


def new(ctx: Context, acted: Acted, thing_id: str, models: Sequence[str], take: str) -> Planned:
    """The new link of the element `acted` to the used thing `thing_id`, of `models`, each given by
    its id or its name, or of the thing in general. Raises Refused for an element retired, a used
    thing or a model the product does not hold, or that is set aside, and a second link of the
    element to the thing."""
    if elements.is_retired(acted.record.data):
        raise Refused(f"the element `{acted.id}` is retired, and no new link names one")
    kept = _kept(acted)
    _, thing = used_thing_named.in_use(kept.field.places, acted.product, thing_id, _WHERE)
    if _index(kept.links, acted, thing.id) is not None:
        raise Refused(
            f"the element `{acted.id}` takes after `{thing.id}` already: change what to take, "
            f"`pkit product element takes-after change`"
        )
    meant = _models(kept.field, models)
    says = kept.field.says(thing.id)
    entry = {
        takes_after.ELEMENT: _number(acted),
        takes_after.USED_THING: thing.id,
        **({takes_after.MODELS: meant} if meant else {}),
        takes_after.TAKE: take,
        takes_after.SAID: field_said.as_data(says),
        **takes_after_contested.as_data(takes_after_contested.among(says)),
        shaping.STATES: [shaping_writes.stamped(ctx, {shaping.STATE: takes_after.ACTIVE})],
    }
    return _planned(acted, kept, len(kept.links), entry)


def changed(
    ctx: Context,
    acted: Acted,
    thing_id: str,
    take: str | None,
    models: Sequence[str] | None,
    why: str,
) -> Planned | None:
    """The link of the element `acted` to the used thing `thing_id` with `take` in place of its
    words and `models` in place of those meant, none for the thing in general, each where it is
    given, and with what the field now says; None where neither differs. Raises Refused where the
    element has no such link, and for a model as `new` does."""
    kept = _kept(acted)
    index = _held(kept, acted, thing_id)
    given: dict[str, Any] = {takes_after.TAKE: take} if take is not None else {}
    if models is not None:
        given[takes_after.MODELS] = _models(kept.field, models) or None
    entry = kept.entries[index]
    after = element_writes.changed(ctx, entry, given, why)
    if after == entry:
        return None
    answered = takes_after_answers.answered(after, kept.links[index].thing.id, kept.field)
    return _planned(acted, kept, index, answered)


def dropped(ctx: Context, acted: Acted, thing_id: str, why: str) -> Planned:
    """The link of the element `acted` to the used thing `thing_id`, dropped. Raises Refused where
    the element has no such link."""
    kept = _kept(acted)
    index = _held(kept, acted, thing_id)
    state = {shaping.STATE: takes_after.DROPPED, shaping.WHY: why}
    entry = shaping_writes.with_entry(ctx, kept.entries[index], shaping.STATES, state)
    return _planned(acted, kept, index, entry)


# --- the file of links ----------------------------------------------------------------------------


def _kept(acted: Acted) -> _Kept:
    held, product = acted.held, acted.product
    field = field_said.of_product(acted.files.root, held, product)
    list_id = ids.takes_after_id(product)
    record = held.of_kind(ids.TAKES_AFTER_NAMESPACE).get(list_id)
    if record is not None:
        return _Kept(record, False, takes_after.read(held, record.data, field), field)
    started = {"pkit_schema": layout.TAKES_AFTER, "schema_version": 1, "id": list_id}
    rel = layout.product_record_path(acted.files.location, product, list_id)
    return _Kept(Record(rel, started), True, (), field)


def _planned(acted: Acted, kept: _Kept, index: int, entry: Mapping[str, Any]) -> Planned:
    """The file of links with `entry` as its link at `index`, a new one after the last, put into the
    write."""
    entries = kept.entries
    entries[index : index + 1] = [entry]
    data = {**kept.record.data, takes_after.LINKS: entries}
    rel = kept.record.rel
    if kept.started:
        acted.files.put_new(rel, data)
    else:
        acted.files.put(rel, data)
    links = takes_after.read(acted.held, data, kept.field)
    before = kept.links[index] if index < len(kept.links) else None
    after = links[index]
    thing_id = after.thing.id
    says, kept_open = kept.field.says(thing_id), field_open.questions(kept.field, thing_id)
    return Planned(Record(rel, data), links, before, after, says, kept_open)


def _index(links: Sequence[Link], acted: Acted, thing_id: str) -> int | None:
    """Where the link of the element `acted` to the used thing `thing_id` stands in `links`, or None
    where it has none, or it is dropped."""
    number = _number(acted)
    return next(
        (
            index
            for index, each in enumerate(links)
            if (each.element, each.thing.id) == (number, thing_id) and each.dropped is None
        ),
        None,
    )


def _held(kept: _Kept, acted: Acted, thing_id: str) -> int:
    index = _index(kept.links, acted, thing_id)
    if index is None:
        raise Refused(f"the element `{acted.id}` does not take after `{thing_id}`")
    return index


def _number(acted: Acted) -> int:
    read = ids.read_numbered(acted.id)
    assert read is not None
    return read.number


def _models(field: Field, given: Iterable[str]) -> list[str]:
    """The ids of the models `given`, each by its id or its name, each once. Raises Refused for one
    the product's list lacks or that is set aside."""
    found = (
        field_model_writes.in_use(field.models, field.product, str(each), _WHERE).id
        for each in given
    )
    return list(dict.fromkeys(found))


# --- a gap in what a link keeps, filled -----------------------------------------------------------


@dataclass(frozen=True)
class Took:
    """A link that took statements in: where it stands in the file of links, and each part of a
    thing that then holds one the link is compared by, where it held none."""

    index: int
    link: Link
    parts: tuple[Differs, ...]


@dataclass(frozen=True)
class Filled:
    """The file of links as a write of a field place leaves it, and each link that took in what that
    wrote."""

    record: Record
    took: tuple[Took, ...]


def fill(files: Files, held: Holdings, product: str) -> Filled | None:
    """Put into `files` what the links of `product` keep, with each statement that fills a gap in
    it, by the field as `held` has it, or None where none did. One contested as it is taken in is
    recorded so, since the person just let it stand. A link dropped takes in nothing. Call as a
    field place is written, with that place, and its review, in `held`."""
    record = held.of_kind(ids.TAKES_AFTER_NAMESPACE).get(ids.takes_after_id(product))
    if record is None:
        return None
    field = field_said.of_product(files.root, held, product)
    links = takes_after.read(held, record.data, field)
    entries = [as_mapping(each) for each in as_list(record.data.get(takes_after.LINKS))]
    took: list[Took] = []
    for index, link in enumerate(links):
        said = with_gaps_filled(link, field.says(link.thing.id))
        if link.dropped is None and said != link.said:
            contested = link.contested | takes_after_contested.taken_in(link.said, said)
            entries[index] = {
                **entries[index],
                takes_after.SAID: field_said.as_data(said),
                **takes_after_contested.as_data(contested),
            }
            filled = (each for each in link.differing(said) if set(each.now) - set(each.before))
            took.append(Took(index, link, tuple(filled)))
    if not took:
        return None
    after = Record(record.rel, {**record.data, takes_after.LINKS: entries})
    files.put(after.rel, after.data)
    return Filled(after, tuple(took))


def with_gaps_filled(link: Link, now: Iterable[OfAThing]) -> tuple[OfAThing, ...]:
    """What `link` keeps of the field, with each statement of `now`, what the field says, that fills
    a gap: one in a part of which the link kept nothing, or nothing it is compared by. A statement
    that joins one it is compared by is left out, since the link is then asked about (DEC-016 point
    4). All it kept stays, but for one that moved to the piece whose gap it fills: it is kept there
    alone, so that it does not read as one the piece said all along."""
    says = takes_after.by_thing(now)
    stood = takes_after.by_thing(link.said)
    kept = dict(stood)
    for thing_id, each in says.items():
        before = _parts(stood, thing_id)
        parts = {
            part: _filled(link, part, before.get(part, ()), each.parts.get(part, ()))
            for part in field_said.PARTS
        }
        kept[thing_id] = field_said.of_a_thing(each.thing, parts)
    for thing_id, part, said in _moved(link, stood, kept, says):
        parts = _parts(kept, thing_id)
        left = {**parts, part: tuple(each for each in parts[part] if each != said)}
        kept[thing_id] = field_said.of_a_thing(kept[thing_id].thing, left)
    return tuple(kept.values())


def _parts(of: Mapping[str, OfAThing], thing_id: str) -> Mapping[str, tuple[Said, ...]]:
    found = of.get(thing_id)
    return found.parts if found is not None else {}


def _moved(
    link: Link,
    stood: Mapping[str, OfAThing],
    kept: Mapping[str, OfAThing],
    says: Mapping[str, OfAThing],
) -> list[tuple[str, str, Said]]:
    """Each statement `link` kept, as `stood` has it, that left its thing for the gap of a piece,
    which `kept` has taken it into: the thing it left, its part, and the statement. Where another
    came in its stead, by what the field `says`, it is left out, since the link is then asked
    about."""
    taken = {
        (part, said)
        for thing_id in says
        if thing_id != link.thing.id
        for part, held in _parts(kept, thing_id).items()
        for said in set(held) - set(_parts(stood, thing_id).get(part, ()))
    }
    return [
        (thing_id, part, said)
        for thing_id, one in stood.items()
        for part, held in one.parts.items()
        if part != field_said.WORKED_TOGETHER
        and not set(_parts(says, thing_id).get(part, ())) - set(held)
        for said in held
        if (part, said) in taken and said not in _parts(says, thing_id).get(part, ())
    ]


def _filled(
    link: Link, part: str, kept: tuple[Said, ...], now: tuple[Said, ...]
) -> tuple[Said, ...]:
    if not kept:
        return now
    if any(link.compares(part, each) for each in kept):
        return kept
    return *kept, *(each for each in now if each not in kept and link.compares(part, each))
