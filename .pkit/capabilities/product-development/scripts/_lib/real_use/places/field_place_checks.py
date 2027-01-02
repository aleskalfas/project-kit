"""What the check finds broken in a field place, as errors, whether a command or a hand edit wrote
it (product-development DEC-002 point 11; DEC-012 points 1 to 3): a source the product's evidence
file does not hold; a field picture no record holds, or another product's, and a thing the picture's
description does not name; a step naming a used thing its place lacks, or, at another place, one the
product lacks, and a statement naming one the product lacks (DEC-020 point 2); a model the product's
list does not hold, a part marked for a model it also holds a
statement of, and a used thing that is a piece of itself, at any depth
(DEC-020 point 1), or made of one the product lacks (DEC-014); a used thing set aside for one the
product does not hold; a question naming a report that is none of the product's; a number two used
things, or two questions, of a place share, so neither can be told by it; and a fact review of a
used thing its place lacks, or of a place where the location holds none (DEC-017 point 7). A place
set aside for another product's is found with every record that names others, and one set aside for
a place nobody holds is the core's data validation's. A part not written yet is no error. Each
finding's label is listed in the README's "The check"."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

from _lib.common import ids, layout, model, walks
from _lib.common.findings import ERROR, Finding
from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.pictures import field_pictures, picture_things, project_pictures
from _lib.pictures.looking import picture_description as form
from _lib.real_use.models import field_model_checks
from _lib.real_use.places import field_place_pieces, field_places
from _lib.real_use.places import field_place_reviews as reviews
from _lib.real_use.places.field_places import Around, FieldPlace, Shown, UsedThing


def findings(root: Path, held: Holdings) -> list[Finding]:
    """Every finding of the location's field places."""
    found: list[Finding] = []
    records = held.of_kind(ids.FIELD_PLACE_NAMESPACE).values()
    products = dict.fromkeys(field_places.product_of(record) for record in records)
    for product in filter(None, products):
        evidence = layout.evidence_of(held.location, product)
        around = field_places.around(root, held, product)
        unread = model.evidence_slugs(root, evidence) is None
        places = field_places.of_product(root, held, product)
        standing = field_place_pieces.standing(places)
        for place in places:
            checked = _Checking(held, product, place, evidence, unread, around, standing)
            found += checked.findings()
    return [*found, *_reviews(held)]


def _reviews(held: Holdings) -> Iterator[Finding]:
    """Each used thing a fact review is of that its place lacks, and each review where the location
    holds no field place at all, which the core's data validation only warns of."""
    records = held.of_kind(ids.FIELD_PLACE_NAMESPACE)
    for place_id, record in held.place_reviews.items():
        if not records:
            named = ids.reference(ids.FIELD_PLACE_NAMESPACE, place_id)
            message = f"the fact review is of `{named}`, and the location holds no field place"
            yield Finding(ERROR, f"{record.rel}#/{reviews.PLACE}", message, "serves")
        if place_id not in records:
            continue
        things = as_list(records[place_id].data.get(field_places.USED_THINGS))
        # A list, since a hand edit may have put anything where a number belongs.
        numbers = [as_mapping(each).get(field_places.NUMBER) for each in things]
        for index, entry in enumerate(as_list(record.data.get(reviews.OF))):
            number = as_mapping(entry).get(reviews.USED_THING)
            if number is not None and number not in numbers:
                at = f"{record.rel}#/{reviews.OF}/{index}/{reviews.USED_THING}"
                message = (
                    f"the fact review of the field place `{place_id}` is of its used thing "
                    f"{number}, which it lacks"
                )
                yield Finding(ERROR, at, message, "refers")


@dataclass(frozen=True)
class _Checking:
    """A field place under the check: the product it belongs to, that product's evidence file and
    whether it cannot be read, what else the product holds that the place may name, and the used
    things in use at its places, by their ids."""

    held: Holdings
    product: str
    place: FieldPlace
    evidence: str
    unread: bool
    around: Around
    standing: Mapping[str, UsedThing]

    def findings(self) -> Iterator[Finding]:
        yield from self._sources()
        yield from self._pictures()
        yield from self._steps()
        yield from self._said_of()
        yield from self._models()
        yield from self._marks()
        yield from self._pieces()
        yield from self._replacements()
        yield from self._claims()
        yield from self._shared("used things", self.place.used_things)
        yield from self._shared("questions", self.place.questions)

    def _found(self, at: str, message: str, label: str) -> Finding:
        said = f"the field place `{self.place.id}` {message}"
        return Finding(ERROR, f"{self.place.rel}#{at}", said, label)

    def _sources(self) -> Iterator[Finding]:
        for each in self.place.cites:
            for index, source in enumerate(each.sources):
                if source.passage is not None:
                    continue
                why = "cannot be read" if self.unread else "holds no such record"
                message = (
                    f"cites `{source.slug}`, and `{self.evidence}` {why}: add the source with "
                    f"`pkit evidence add`, or take it out"
                )
                yield self._found(f"{each.at}/{field_places.SOURCES}/{index}", message, "study")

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
        things = {
            picture_things.called(as_text(as_mapping(each).get(form.NAME)) or "")
            for each in as_list(seen.get(form.THINGS))
        }
        for index, name in enumerate(shown.things):
            if picture_things.called(name) not in things:
                message = f"{names} for `{name}` in it, which its description does not name"
                yield self._found(f"{shown.at}/{field_places.THINGS}/{index}", message, "refers")

    def _steps(self) -> Iterator[Finding]:
        for order, step in enumerate(self.place.account.steps.holds, 1):
            for index, used in enumerate(step.used_things):
                at = f"{step.at}/{field_places.USED_THINGS}/{index}"
                yield from self._used_thing(used.id, at, f"names `{used.id}` in its step {order}")

    def _said_of(self) -> Iterator[Finding]:
        """Each used thing a statement names that the product lacks."""
        for each in self.place.statements:
            for index, used in enumerate(each.used_things):
                at = f"{each.at}/{field_places.USED_THINGS}/{index}"
                says = f"names `{used.id}` in the statement {one_line(each.words)}"
                yield from self._used_thing(used.id, at, says)

    def _used_thing(self, used_id: str, at: str, says: str) -> Iterator[Finding]:
        """Why the used thing `used_id`, which the place names at `at`, as `says` tells, is none the
        product holds, where it is none."""
        used = ids.read_used_thing(used_id)
        if used is None:
            return
        if used.product != self.product:
            message = f"{says}, of the product `{used.product}`: name one of its own"
            yield self._found(at, message, "product")
        elif used_id not in self.around.things:
            lacks = "and lacks it" if used.place == self.place.id else "which the product lacks"
            yield self._found(at, f"{says}, {lacks}", "refers")

    def _models(self) -> Iterator[Finding]:
        """Each model a statement, a mark or another name names that the product's list lacks."""
        marked = (each for part in self.place.parts for each in part.marked)
        for each in (*self.place.cites, *marked):
            for index, named in enumerate(each.of.models if each.of is not None else ()):
                wrong = field_model_checks.wrong(self.around.models, self.product, named.id)
                if wrong is not None:
                    at = f"{each.at}/{field_places.MODELS}/{index}"
                    yield self._found(at, f"names {wrong.said}", wrong.label)

    def _marks(self) -> Iterator[Finding]:
        """Each mark that names a model its part also holds a statement of, both by the ids the
        file gives. A model set aside is not read here as the one that takes its place: two found to
        be one may hold a mark and a statement between them, and an error there would refuse the
        very draft that makes them one."""
        for part in self.place.parts:
            said = {
                named.id
                for each in field_places.statements_of(part)
                for named in (each.of.models if each.of is not None else ())
            }
            for marked in part.marked:
                for index, named in enumerate(marked.of.models):
                    if named.id not in said:
                        continue
                    message = (
                        f"marks {field_places.SAID[part.key]} as "
                        f"{field_places.MARKS[marked.mark]} for the model `{named.id}`, and holds "
                        f"a statement of it there: take one of the two out"
                    )
                    yield self._found(
                        f"{marked.at}/{field_places.MODELS}/{index}", message, "marked"
                    )

    def _pieces(self) -> Iterator[Finding]:
        for thing in self.place.used_things:
            for index, piece in enumerate(thing.pieces):
                yield from self._piece(thing, piece.id, f"{thing.at}/{field_places.PIECES}/{index}")

    def _piece(self, thing: UsedThing, piece_id: str, at: str) -> Iterator[Finding]:
        says = f"has `{thing.id}` made of `{piece_id}`"
        if piece_id == thing.id:
            yield self._found(at, f"{says}, itself: name what it was made of", "made-of")
        elif (way := self._way_back(thing, piece_id)) is not None:
            passed = ", which is made of ".join(f"`{each}`" for each in way)
            message = (
                f"has `{thing.id}` made of {passed}: nothing is a piece of itself, at any depth, "
                f"so take one of these out of the pieces of the one before it"
            )
            yield self._found(at, message, "made-of")
        else:
            yield from self._used_thing(piece_id, at, says)

    def _way_back(self, thing: UsedThing, piece_id: str) -> tuple[str, ...] | None:
        """The way from the piece `piece_id` of `thing`, by what each is made of, back to `thing`;
        None where there is none. What is set aside is made of nothing any more."""
        if thing.id not in self.standing or piece_id not in self.standing:
            return None

        def pieces(thing_id: str) -> list[str]:
            return [each.id for each in self.standing[thing_id].pieces if each.id in self.standing]

        way = walks.ways(piece_id, pieces).get(thing.id)
        return (piece_id, *way) if way is not None else None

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
            elif aside.replaced_by not in self.around.things:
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
            elif note is not None and not model.reports_to(self.held, note, self.product):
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
