"""Where a thing of the product comes from, as the page of a sketch with its layers tells it
(product-development DEC-018 point 7): how much of it from something real, which real things it
takes after and what of them, with what research says of those, what is new in it, and what of them
was left out on purpose. It is the product as it stands now. Where that, or what research says,
changed since the sketch was drawn, it is said, and it is no fault.

How much of a thing is real is `origins`' to say, and is only told here."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from datetime import datetime
from functools import cached_property
from pathlib import Path
from typing import Any

from _lib.application.sketch_layers import layer_acts
from _lib.application.sketch_layers.layer_passages import Passages
from _lib.application.sketch_layers.layer_real_words import RealThings, RealWords
from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.real_use.origins import kept_names, left_out, origins
from _lib.real_use.origins.on_word import OnWord
from _lib.real_use.origins.origins import Extent
from _lib.real_use.places import acts, field_place_lines
from _lib.real_use.takes_after import (
    field_said,
    takes_after,
    takes_after_brought,
    takes_after_lines,
    takes_after_looks,
)
from _lib.real_use.takes_after.takes_after import Link
from _lib.records import look
from _lib.records.elements import element_values
from _lib.records.shaping import shaping

#: What the page says of research that reads otherwise than it did.
_SINCE_DRAWN = "What research says of it changed since the sketch was drawn."
_SINCE_ANSWERED = "What research says of it changed since you last said what to take from it."


@dataclass(frozen=True)
class RealThing:
    """A real thing one of the product takes after: its `name`; its `level`, the models meant, or
    that it is meant in general; what to `take` from it, in the person's words, or neither of these
    where a split kept the name alone; whether it is `set_aside` since; what research `said` of it
    and its pieces; and that this `changed`, a sentence, empty where it did not."""

    name: str
    level: str = ""
    take: str = ""
    set_aside: bool = False
    said: tuple[RealWords, ...] = ()
    changed: str = ""


@dataclass(frozen=True)
class LeftOut:
    """A real thing the product leaves out on purpose, by its name, `because` of what the person
    said, empty where they gave no reason."""

    name: str
    because: str


@dataclass(frozen=True)
class Origin:
    """Where a thing of the product comes from: how much of it from real things; those it takes
    `after`; what is `new` or different in it, empty where the person named nothing; the more
    general thing `whose` origin this is, by its name, empty where it is its own; what of the real
    things was `left_out` on purpose; and whether any of this `changed` since the sketch was
    drawn."""

    extent: Extent
    after: tuple[RealThing, ...] = ()
    new: str = ""
    whose: str = ""
    left_out: tuple[LeftOut, ...] = ()
    changed: bool = False


@dataclass(frozen=True)
class Origins:
    """Where the things of `product`, in the project at `root`, come from, for a sketch drawn for
    the request `request_id` by what the files said at the moment `drawn`, None where that is not
    known. `passages` are what research keeps."""

    root: Path
    held: Holdings
    product: str
    passages: Passages
    request_id: str
    drawn: datetime | None

    def of(self, data: Mapping[str, Any]) -> Origin:
        """Where the element `data` comes from."""
        found = origins.of_element(self.held, data, self._keeps)
        general = self.held.element(found.taken_from) if found.taken_from is not None else None
        number = element_values.number(found.taken_from or str(data["id"]))
        links = [each for each in takes_after.standing(self._keeps.links) if each.element == number]
        near = self._near(links)
        names = [
            RealThing(one_line(each.name))
            for each in kept_names.standing(self._keeps.names)
            if each.element == number
        ]
        return Origin(
            extent=found.extent,
            after=(*map(self._real_thing, links), *names),
            new=one_line(found.new or ""),
            whose=layer_acts.called(general.data) if general is not None else "",
            left_out=tuple(_told(each) for each in self._left_out if each.thing.id in near),
            changed=self._changed(number, near),
        )

    def all_left_out(self) -> tuple[LeftOut, ...]:
        """All that the product leaves out on purpose."""
        return tuple(map(_told, self._left_out))

    # --- what it takes after -------------------------------------------------------------------

    def _real_thing(self, link: Link) -> RealThing:
        return RealThing(
            name=field_place_lines.called(link.thing),
            level=takes_after_lines.meant(link.models),
            take=one_line(link.take),
            set_aside=link.set_aside is not None,
            said=self._real.meant_by(link, frozenset(each.thing.id for each in self._left_out)),
            changed=self._research_changed(link),
        )

    def _research_changed(self, link: Link) -> str:
        """That research says otherwise than what the sketch's request brought for `link`; or, where
        that stands or nothing was brought, than what the person last answered on."""
        now = {
            (each.thing.id, part, field_said.shown(said))
            for each in self._field.says(link.thing.id)
            for part, held in each.parts.items()
            for said in held
        }
        brought = (
            (line.thing, line.part, field_said.shown(line.said))
            for each in self._brought
            if (each.element, each.thing) == (link.element, link.thing.id)
            for line in each.lines
            if line.said is not None
        )
        if any(each not in now for each in brought):
            return _SINCE_DRAWN
        asks = takes_after_looks.reasons(link, self._field)
        aside = (look.SET_ASIDE, look.MODEL_SET_ASIDE)
        return _SINCE_ANSWERED if any(each.why not in aside for each in asks) else ""

    def _near(self, links: Iterable[Link]) -> frozenset[str]:
        """The pieces of the real things `links` name, and what acted on them or they on."""
        found: set[str] = set()
        for each in links:
            if each.thing.id not in self._field.things:
                continue
            found |= {thing.id for _, thing in self._field.pieces(each.thing.id)}
            found |= {act.on.id for act in self._acts.of(each.thing.id)}
            found |= {act.by.id for act in self._acts.on(each.thing.id)}
        return frozenset(found)

    # --- since the sketch was drawn ------------------------------------------------------------

    def _changed(self, element: int, near: frozenset[str]) -> bool:
        """Whether the person said anything else of where the element numbered `element` comes from
        since the sketch was drawn, what they leave out of the things `near` its own among it."""
        drawn = self.drawn
        if drawn is None:
            return False
        said = (shaping.moment(each) for each in self._moments(element, near))
        return any(each is not None and each > drawn for each in said)

    def _moments(self, element: int, near: frozenset[str]) -> Iterator[str]:
        for link in self._keeps.links:
            if link.element == element:
                yield from (each.moment for each in (link.given, link.dropped) if each is not None)
                yield from (
                    each.moment
                    for each in link.changes
                    if takes_after.ELEMENT_WORDS not in each.changed
                )
        for entry in (*self._keeps.names, *self._keeps.invented):
            if entry.element == element:
                yield from _moments_of(entry.word)
        for left in self._keeps.left_out:
            if left.thing.id in near:
                yield from _moments_of(left.word)

    # --- what the product's files say, each read once ------------------------------------------

    @cached_property
    def _field(self) -> field_said.Field:
        return field_said.of_product(self.root, self.held, self.product)

    @cached_property
    def _keeps(self) -> origins.Kept:
        return origins.kept(self.root, self.held, self.product)

    @cached_property
    def _real(self) -> RealThings:
        return RealThings(self.held, self._field, self.passages)

    @cached_property
    def _acts(self) -> acts.Acts:
        return acts.of(self._field.places, self._field.sureness)

    @cached_property
    def _left_out(self) -> tuple[left_out.LeftOut, ...]:
        return left_out.standing(self._keeps.left_out)

    @cached_property
    def _brought(self) -> tuple[takes_after_brought.Brought, ...]:
        record = self.held.brought.get(self.request_id)
        return takes_after_brought.read(record, self._field) if record is not None else ()


def _moments_of(word: OnWord) -> Iterator[str]:
    yield from (each.moment for each in (word.given, *word.changes, word.dropped) if each)


def _told(each: left_out.LeftOut) -> LeftOut:
    return LeftOut(field_place_lines.called(each.thing), one_line(each.because or ""))
