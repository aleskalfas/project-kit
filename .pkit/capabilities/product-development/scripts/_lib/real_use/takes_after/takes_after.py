"""What a product's elements take after, read from its one file of links for all that tells of one
(product-development DEC-016 point 1). A link names an element, by its number, one used thing of the
product's field places, the models of it that are meant, or none for the thing in general, and the
person's words for what to take. It keeps what the field said of the thing and its pieces as that
stood when the link was written or last answered (`field_said`), with which of those statements were
contested then (`takes_after_contested`), and which of them it is compared by is worked out here
(point 4). What then was set aside, and each gap filled since that
the person is to be asked about, it keeps too, so that whether it needs a look is worked out from
it and the field alone (`takes_after_looks`). Of a model not meant, it is compared by what a sketch
request brought for it (`takes_after_brought`), and by nothing else. A file edited by hand to
another shape reads as holding nothing there, and the backbone's data validation says so."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use import persons_yes
from _lib.real_use.models import field_models
from _lib.real_use.models.field_models import Mention
from _lib.real_use.persons_yes import SetAside, Yes
from _lib.real_use.takes_after import field_said, takes_after_brought, takes_after_contested
from _lib.real_use.takes_after.field_said import Field, OfAThing, Said
from _lib.real_use.takes_after.takes_after_contested import Kept
from _lib.records import fingerprint, look
from _lib.records.elements import elements
from _lib.records.fingerprint import Fingerprint
from _lib.records.shaping import shaping

#: The keys of the file and of a link.
LINKS = "links"
ELEMENT = "element"
USED_THING = field_said.USED_THING
MODELS = field_models.MODELS
TAKE = "take"
SAID = "said"
MODELS_SET_ASIDE = "models-set-aside"
GAPS = "gaps"
PART = "part"
CONFIRMATIONS = "confirmations"
BECAUSE = "because"

#: What a link's history says changed where a change of its element's words answered it.
ELEMENT_WORDS = "element-words"

#: A link's states.
ACTIVE = "active"
DROPPED = "dropped"

#: Why the person is asked about a gap filled, as the file writes each.
_GAPS_ASK = (look.GOES_AGAINST, look.ANSWERS_REQUEST)

#: What the fingerprint a sketch request keeps of a link is taken of.
_LINK = "takes-after-link"

#: How prose names a link, and what parts the element from the used thing in its name.
SPOKEN = "takes-after link"
_AFTER = ":"


@dataclass(frozen=True)
class Differs:
    """A part of a used thing of which the field says other than it said, by the statements a link
    is compared by."""

    thing: Mention
    part: str
    before: tuple[Said, ...]
    now: tuple[Said, ...]


@dataclass(frozen=True)
class Change:
    """A change of a link: what changed, by its keys, with the words and the models that stood
    before where they did, why, who made it and the moment. Where the words of its element changed
    instead, and that answered it, `changed` says `ELEMENT_WORDS`, and nothing stood before."""

    changed: tuple[str, ...]
    take: str
    models: tuple[Mention, ...]
    why: str
    by: str
    moment: str


@dataclass(frozen=True)
class Dropped:
    """That a link is dropped: why, on whose word and since when."""

    why: str
    by: str
    moment: str


@dataclass(frozen=True)
class Confirmed:
    """That a link still holds though what it is compared by changed: why, on whose word and
    when."""

    why: str
    by: str
    moment: str


@dataclass(frozen=True)
class Gap:
    """A part of a used thing of which the link kept nothing until a statement was written that the
    person is to be asked about: why, as `look` names it."""

    at: str
    thing: Mention
    part: str
    why: str


@dataclass(frozen=True)
class Link:
    """One element that takes after one used thing. `element` is the element's number, and
    `element_id` its present id, None where the product holds no such element. `read_as` are the ids
    of the models meant, one set aside by the one that takes its place. `contested` are those of the
    statements it keeps, `said`, that were contested when the person last left it.
    `models_set_aside` are those that had been set aside, none in their stead, when the person last
    answered, and `gaps` what they are to be asked about of what was written since. `brought` are
    the statements that sketch requests brought for it. `retired` says that the element is retired,
    and `set_aside` that the thing, or its place, is set aside now."""

    at: str
    element: int
    element_id: str | None
    retired: bool
    thing: Mention
    models: tuple[Mention, ...]
    read_as: frozenset[str]
    take: str
    said: tuple[OfAThing, ...]
    contested: frozenset[Kept]
    models_set_aside: frozenset[str]
    gaps: tuple[Gap, ...]
    brought: frozenset[Said]
    given: Yes | None
    changes: tuple[Change, ...]
    confirmations: tuple[Confirmed, ...]
    dropped: Dropped | None
    set_aside: SetAside | None

    @property
    def name(self) -> str:
        """How the person names the link: its element and its used thing, by their ids, such as
        `cafe--el-001-order-wheel:cafe--fp-001-baristas-side--ut-001`."""
        return f"{self.element_id or self.element}{_AFTER}{self.thing.id}"

    def is_named(self, name: str) -> bool:
        """Whether `name` names the link, the element by whatever name it had."""
        element_id, thing_id = named(name)
        return (
            self.element_id is not None
            and ids.read_numbered(element_id) == ids.read_numbered(self.element_id)
            and thing_id == self.thing.id
        )

    def fingerprint(self, form: int = fingerprint.FORM) -> Fingerprint:
        """The fingerprint of the link as the person last left it: what they said it takes, of
        which models, and each answer they gave on it. What it keeps of the field is no part, so
        a gap filled changes nothing in it."""
        content = {
            ELEMENT: self.element,
            USED_THING: self.thing.id,
            MODELS: [each.id for each in self.models],
            TAKE: self.take,
            persons_yes.HISTORY: [[each.moment, each.by, each.why] for each in self.changes],
            CONFIRMATIONS: [[each.moment, each.by, each.why] for each in self.confirmations],
            ACTIVE: self.given.moment if self.given is not None else None,
        }
        return fingerprint.take({"of": _LINK, "content": content}, form)

    def compares(self, part: str, said: Said) -> bool:
        """Whether the link is compared by the statement `said` of the part `part` (DEC-016 point
        4): by one it means, and, of another model, by what a sketch request brought for it."""
        if self.means(part, said):
            return True
        return part != field_said.WORKED_TOGETHER and field_said.shown(said) in self.brought

    def means(self, part: str, said: Said) -> bool:
        """Whether the link means the statement `said` of the part `part`: every one where it names
        no model, and else those of its models and those that name none, but for how the pieces
        worked together, which comes only for a link that names no model (DEC-016 point 2)."""
        if not self.models:
            return True
        if part == field_said.WORKED_TOGETHER:
            return False
        return not said.models or bool(self.read_as & said.models)

    def differing(self, now: Iterable[OfAThing]) -> tuple[Differs, ...]:
        """Each part whose statements the link is compared by read otherwise in `now`, what the
        field says of the same thing and its pieces, than in what the link keeps. A statement moved
        to a piece differs at both, and another order of the same statements is no difference."""
        kept, stands = by_thing(self.said), by_thing(now)
        found: list[Differs] = []
        for thing_id, one in {**kept, **stands}.items():
            was = self.compared(kept.get(thing_id, OfAThing(one.thing, {})))
            reads = self.compared(stands.get(thing_id, OfAThing(one.thing, {})))
            found += [
                Differs(one.thing, part, was.get(part, ()), reads.get(part, ()))
                for part in field_said.PARTS
                if not _alike(part, was.get(part, ()), reads.get(part, ()))
            ]
        return tuple(found)

    def compared(self, of: OfAThing) -> dict[str, tuple[Said, ...]]:
        """The statements of `of` the link is compared by, under each part that holds one."""
        held = {
            part: tuple(each for each in said if self.compares(part, each))
            for part, said in of.parts.items()
        }
        return {part: said for part, said in held.items() if said}


def of_product(root: Path, held: Holdings, product: str) -> tuple[Link, ...]:
    """The links of `product`, those dropped among them, in the order they were written."""
    record = held.of_kind(ids.TAKES_AFTER_NAMESPACE).get(ids.takes_after_id(product))
    if record is None:
        return ()
    return read(held, record.data, field_said.of_product(root, held, product))


def read(held: Holdings, data: Mapping[str, Any], field: Field) -> tuple[Link, ...]:
    """The links of `data`, the content of a file of links, by what its product keeps of its
    `field`."""
    present = elements.by_number(held, field.product)
    brought = takes_after_brought.statements(held, field)
    return tuple(
        _link(as_mapping(entry), f"/{LINKS}/{index}", present, field, brought)
        for index, entry in enumerate(as_list(data.get(LINKS)))
    )


def is_name(text: str) -> bool:
    """Whether `text` is meant as a link's name, and not as a record's id."""
    return _AFTER in text


def named(name: str) -> tuple[str, str]:
    """The element and the used thing the link named `name` is of, by the ids it gives."""
    element_id, _, thing_id = name.partition(_AFTER)
    return element_id, thing_id


def standing(links: Iterable[Link]) -> tuple[Link, ...]:
    """The links of `links` that are not dropped."""
    return tuple(each for each in links if each.dropped is None)


def by_thing(said: Iterable[OfAThing]) -> dict[str, OfAThing]:
    """What is said of each used thing, by its id."""
    return {each.thing.id: each for each in said}


def _link(
    entry: Mapping[str, Any],
    at: str,
    present: Mapping[int, Record],
    field: Field,
    brought: Mapping[tuple[int, str], frozenset[Said]],
) -> Link:
    number, thing_id = entry.get(ELEMENT), as_text(entry.get(USED_THING)) or ""
    element = number if isinstance(number, int) else 0
    record = present.get(element)
    models = _mentions(entry.get(MODELS), field)
    written = shaping.first(entry)
    return Link(
        at=at,
        element=element,
        element_id=str(record.data["id"]) if record is not None else None,
        retired=record is not None and elements.is_retired(record.data),
        thing=field.mention(thing_id),
        models=models,
        read_as=field.read_as(models),
        take=as_text(entry.get(TAKE)) or "",
        said=field.kept(entry.get(SAID)),
        contested=takes_after_contested.read(entry.get(takes_after_contested.CONTESTED), field),
        models_set_aside=frozenset(str(each) for each in as_list(entry.get(MODELS_SET_ASIDE))),
        gaps=tuple(
            _gap(as_mapping(each), f"{at}/{GAPS}/{index}", field)
            for index, each in enumerate(as_list(entry.get(GAPS)))
            if as_mapping(each).get(persons_yes.WHY) in _GAPS_ASK
        ),
        brought=brought.get((element, thing_id), frozenset()),
        given=Yes((), *_who(written.entry)) if written is not None else None,
        changes=tuple(
            _change(as_mapping(each), field) for each in as_list(entry.get(persons_yes.HISTORY))
        ),
        confirmations=tuple(
            Confirmed(as_text(each.get(BECAUSE)) or "", *_who(each))
            for each in map(as_mapping, as_list(entry.get(CONFIRMATIONS)))
        ),
        dropped=dropped_in(entry),
        set_aside=field.set_aside(thing_id),
    )


def _alike(part: str, one: tuple[Said, ...], other: tuple[Said, ...]) -> bool:
    """Whether a part says the same twice. Only how the pieces worked together has an order."""
    return one == other if part == field_said.WORKED_TOGETHER else set(one) == set(other)


def _mentions(value: object, field: Field) -> tuple[Mention, ...]:
    return tuple(field.models.mention(str(each)) for each in as_list(value))


def _gap(entry: Mapping[str, Any], at: str, field: Field) -> Gap:
    thing = field.mention(as_text(entry.get(USED_THING)) or "")
    part, why = as_text(entry.get(PART)), as_text(entry.get(persons_yes.WHY))
    return Gap(at, thing, part or "", why or "")


def _change(entry: Mapping[str, Any], field: Field) -> Change:
    before = as_mapping(entry.get(elements.BEFORE))
    return Change(
        tuple(str(each) for each in as_list(entry.get(persons_yes.CHANGED))),
        as_text(before.get(TAKE)) or "",
        _mentions(before.get(MODELS), field),
        as_text(entry.get(persons_yes.WHY)) or "",
        *_who(entry),
    )


def dropped_in(entry: Mapping[str, Any]) -> Dropped | None:
    """That `entry`, of the file of links, is dropped, by its latest state; None where it
    stands."""
    latest = shaping.latest(entry)
    if latest is None or latest.name != DROPPED:
        return None
    return Dropped(as_text(latest.entry.get(persons_yes.WHY)) or "", *_who(latest.entry))


def _who(entry: Mapping[str, Any]) -> tuple[str, str]:
    """Who set a state or made a change, and the moment."""
    return as_text(entry.get(persons_yes.BY)) or "", as_text(entry.get(persons_yes.AT)) or ""
