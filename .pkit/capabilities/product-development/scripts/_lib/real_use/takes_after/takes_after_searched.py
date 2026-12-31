"""How far a product's passages were searched for what an element takes after (product-development
DEC-016 point 2): which of them a reading named as addressing an AI, and, of a question that nothing
written of the thing answers, whether it is *not found* or *not written yet*. Not found stands only
where the passages were searched for it. So it is said only of what the field place itself marks
not found, on the person's yes, or of a question an agent read every passage for as they now stand,
and answered from none. Whoever asks may say neither."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

from _lib.common.writes import Refused
from _lib.real_use.models.field_models import Mention
from _lib.real_use.places import field_places
from _lib.real_use.places.field_places import Part, Statement, UsedThing
from _lib.real_use.takes_after import field_open
from _lib.real_use.takes_after import takes_after_brought as brought
from _lib.real_use.takes_after.field_said import Field
from _lib.real_use.takes_after.takes_after import Link
from _lib.research.facts import fact_passages, fact_questions, fact_readings
from _lib.research.facts.fact_passages import Passage
from _lib.research.facts.fact_readings import Reading


@dataclass(frozen=True)
class Unanswered:
    """A question nothing written of a thing answers: how it is `asked`, a question of the skill's,
    such as `worked-6`, or a part of a used thing; its `words`; whether it was not found or is not
    written yet, `nothing`; the pieces `beside` the thing that may answer it; and whether a reading
    does answer it, `read`."""

    asked: str
    words: str
    nothing: str
    beside: tuple[Mention, ...]
    read: bool = False


@dataclass(frozen=True)
class Searched:
    """What an agent read of a product's passages: its `readings`, by their things' keys, the
    `passages` as they stand, and the `questions` the skill asks, by their kinds."""

    readings: Mapping[str, Reading]
    passages: Mapping[str, Passage]
    questions: Mapping[str, tuple[str, ...]]

    @property
    def addressing(self) -> frozenset[str]:
        """The slugs of the passages that address an AI, as a reading named them."""
        return fact_readings.addressing(self.readings, self.passages)

    def words(self, asked: str) -> str | None:
        """The question named `asked`, or what the part of that name says, in words; None for
        another name."""
        if asked in field_places.THING_PARTS:
            return field_places.SAID[asked]
        kind, _, number = asked.rpartition("-")
        questions = self.questions.get(kind, ())
        in_reach = number.isdecimal() and 0 < int(number) <= len(questions)
        return questions[int(number) - 1] if in_reach else None

    def unanswered(self, link: Link, field: Field, asked: str) -> Unanswered:
        """What stands of the question `asked` of the thing `link` names, which nothing written of
        it answers. Raises Refused for a part that does not apply to it."""
        words = self.words(asked) or asked
        beside = field_open.pieces_that_may_answer(field, link, asked, self.addressing)
        if asked in field_places.THING_PARTS:
            return Unanswered(asked, words, _marked(link, field, asked), beside)
        readings = list(self._of(field.things[link.thing.id][1]))
        answers = [
            each
            for reading in readings
            for each in reading.standing(self.passages)
            if each.question == asked
        ]
        kind = fact_questions.kind_of(asked)
        whole = any(not each.unread(kind, self.questions[kind], self.passages) for each in readings)
        nothing = brought.NOT_FOUND if whole and not answers else brought.NOT_WRITTEN
        read = any(each.passage not in self.addressing for each in answers)
        return Unanswered(asked, words, nothing, beside, read)

    def _of(self, thing: UsedThing) -> Iterator[Reading]:
        """The readings of `thing`, under each name it goes by."""
        for name in (thing.name, *(each.name for each in thing.other_names)):
            reading = self.readings.get(fact_questions.key_of(name))
            if reading is not None:
                yield reading


def of_product(root: Path, location: str, product: str) -> Searched:
    """What was read of the passages of `product`. Raises Refused where they, a reading or the
    skill's questions cannot be read."""
    return Searched(
        readings=fact_readings.of_product(root, location, product),
        passages=fact_passages.of_product(root, location, product),
        questions=fact_questions.by_kind(),
    )


def _marked(link: Link, field: Field, key: str) -> str:
    """Whether the field place marks the part `key` of the thing not found, at it and at each of its
    pieces the part is written at, for every model `link` means."""
    thing = field.things[link.thing.id][1]
    pieces = [
        field.things[each.id][1]
        for each in thing.pieces
        if each.id in field.things and field.set_aside(each.id) is None
    ]
    said_at_pieces = bool(pieces) and key not in field_places.WHOLE_PARTS
    own = [thing.parts[key]] if thing.parts[key].written or not said_at_pieces else []
    marks = [_mark(link, field, part) for part in (*own, *(each.parts[key] for each in pieces))]
    if marks and all(each == field_places.DOES_NOT_APPLY for each in marks):
        raise Refused(
            f"{field_places.SAID[key]} does not apply to `{link.thing.id}`, as its field place "
            f"says, so no line says that it is open"
        )
    return brought.NOT_FOUND if marks and None not in marks else brought.NOT_WRITTEN


def _mark(link: Link, field: Field, part: Part[Statement]) -> str | None:
    """The mark `part` carries for every model `link` means, or for the thing in general where it
    names none, not found where they differ; None where one is left without."""
    if part.mark is not None:
        return None if part.unasked and link.models else part.mark
    marks = [
        next((each.mark for each in part.marked if model in field.read_as(each.of.models)), None)
        for model in link.read_as
    ]
    if not marks or None in marks:
        return None
    same = set(marks) == {field_places.DOES_NOT_APPLY}
    return field_places.DOES_NOT_APPLY if same else field_places.NOT_FOUND
