"""What the check finds broken in a field place, as errors, whether a command or a hand edit wrote
it (product-development DEC-002 point 11; DEC-012 points 1 to 3): a source the product's evidence
file does not hold; a field picture no record holds, or another product's, and a thing the picture's
description does not name; a step naming a used thing its place lacks; a used thing set aside for
one the product does not hold; a question naming a report that is none of the product's; and a
number two used things, or two questions, of a place share, so neither can be told by it. A place
set aside for another product's is found with every record that names others, and one set aside for
a place nobody holds is the core's data validation's. A part not written yet is no error. Each
finding's label is listed in the README's "The check"."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

from _lib import field_pictures, field_places, ids, model, notes, project_pictures
from _lib import picture_description as form
from _lib.field_places import FieldPlace, Part, Shown, Statement
from _lib.findings import ERROR, Finding
from _lib.model import Holdings
from _lib.reading import as_list, as_mapping


def findings(root: Path, held: Holdings) -> list[Finding]:
    """Every finding of the location's field places."""
    places = {
        place_id: field_places.read(root, held, record)
        for place_id, record in held.of_kind(ids.FIELD_PLACE_NAMESPACE).items()
    }
    used = {thing.id for place in places.values() for thing in place.used_things}
    found: list[Finding] = []
    for place_id, place in places.items():
        named = ids.named(place_id)
        if named is None or named.product is None:
            continue
        evidence = field_places.evidence_of(held, held.of_kind(ids.FIELD_PLACE_NAMESPACE)[place_id])
        unread = model.evidence_slugs(root, evidence) is None
        checking = _Checking(held, named.product, place, evidence, unread, used)
        found += checking.findings()
    return found


@dataclass(frozen=True)
class _Checking:
    """A field place under the check: the product it belongs to, that product's evidence file and
    whether it cannot be read, and the id of every used thing the location holds."""

    held: Holdings
    product: str
    place: FieldPlace
    evidence: str
    unread: bool
    used: set[str]

    def findings(self) -> Iterator[Finding]:
        yield from self._sources()
        yield from self._pictures()
        yield from self._steps()
        yield from self._replacements()
        yield from self._claims()
        yield from self._shared("used things", self.place.used_things)
        yield from self._shared("questions", self.place.questions)

    def _found(self, at: str, message: str, label: str) -> Finding:
        said = f"the field place `{self.place.id}` {message}"
        return Finding(ERROR, f"{self.place.rel}#{at}", said, label)

    def _sources(self) -> Iterator[Finding]:
        for statement in _statements(self.place):
            for index, source in enumerate(statement.sources):
                if source.passage is not None:
                    continue
                why = "cannot be read" if self.unread else "holds no such record"
                message = (
                    f"cites `{source.slug}`, and `{self.evidence}` {why}: add the source with "
                    f"`pkit evidence add`, or take it out"
                )
                yield self._found(
                    f"{statement.at}/{field_places.SOURCES}/{index}", message, "study"
                )

    def _pictures(self) -> Iterator[Finding]:
        for thing in self.place.used_things:
            for shown in thing.pictures.holds:
                yield from self._picture(shown)

    def _picture(self, shown: Shown) -> Iterator[Finding]:
        at, names = f"{shown.at}/{field_places.PICTURE}", f"names the picture `{shown.picture}`"
        read = ids.read_picture(shown.picture)
        if read is None:
            return
        if read.product != self.product:
            message = f"{names}, of the product `{read.product}`, and a place names its own's"
            yield self._found(at, message, "product")
            return
        picture = project_pictures.recorded(self.held, shown.picture)
        if picture is None:
            yield self._found(at, f"{names}, which no record of pictures holds", "refers")
            return
        seen = as_mapping(picture.get(field_pictures.DESCRIPTION))
        things = {as_mapping(each).get(form.NAME) for each in as_list(seen.get(form.THINGS))}
        for index, name in enumerate(shown.things):
            if name not in things:
                message = f"{names} for `{name}` in it, which its description does not name"
                yield self._found(f"{shown.at}/{field_places.THINGS}/{index}", message, "refers")

    def _steps(self) -> Iterator[Finding]:
        numbers = {each.number for each in self.place.used_things}
        for order, step in enumerate(self.place.account.steps.holds, 1):
            for index, number in enumerate(step.used_things):
                if number not in numbers:
                    message = f"names the used thing {number} in its step {order}, and lacks it"
                    at = f"{step.at}/{field_places.USED_THINGS}/{index}"
                    yield self._found(at, message, "refers")

    def _replacements(self) -> Iterator[Finding]:
        for thing in self.place.used_things:
            aside = thing.set_aside
            instead = ids.read_used_thing(aside.replaced_by) if aside is not None else None
            if aside is None or instead is None:
                continue
            at = f"{aside.at}/{field_places.REPLACED_BY}"
            says = f"sets aside `{thing.id}` for `{aside.replaced_by}`"
            if instead.product != self.product:
                message = f"{says}, of the product `{instead.product}`: name one of its own"
                yield self._found(at, message, "product")
            elif ids.used_thing_id(instead.place, instead.number) not in self.used:
                yield self._found(at, f"{says}, which the product does not hold", "refers")

    def _claims(self) -> Iterator[Finding]:
        """Each report a question names that is none of the product's, one the location does not
        hold while it holds others left to the core's data validation."""
        for question in self.place.questions:
            claimed = question.claimed
            if claimed is None or claimed.report is None:
                continue
            at = f"{claimed.at}/{field_places.REPORT}"
            token = ids.reference(ids.NOTE_NAMESPACE, claimed.report)
            says = f"names `{token}` in its question {question.number}"
            note = self.held.notes.get(claimed.report)
            if not self.held.notes:
                message = f"{says}, and the location holds no {ids.spoken(ids.NOTE_NAMESPACE)}"
                yield self._found(at, message, "refers")
            elif note is not None and not notes.reports_to(self.held, note, self.product):
                message = f"{says}, no report of an exploration of the product `{self.product}`"
                yield self._found(at, message, "product")

    def _shared(
        self, what: str, numbered: Iterable[field_places.UsedThing | field_places.Question]
    ) -> Iterator[Finding]:
        seen: set[int] = set()
        for each in numbered:
            if each.number in seen:
                message = (
                    f"holds two {what} numbered {each.number}: give the later one a new number"
                )
                yield self._found(f"{each.at}/{field_places.NUMBER}", message, "number")
            seen.add(each.number)


def _statements(place: FieldPlace) -> Iterator[Statement]:
    """Every statement of `place`, of its account and of its used things."""
    account = place.account
    parts: list[Part[Statement]] = [account.purpose, account.received, account.passed_on]
    parts += [part for thing in place.used_things for part in thing.parts.values()]
    for part in parts:
        yield from part.holds
    for step in account.steps.holds:
        yield from step.statements
