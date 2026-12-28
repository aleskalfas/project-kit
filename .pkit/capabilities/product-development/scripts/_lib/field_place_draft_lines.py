"""How a draft of a field place is put before the person (product-development DEC-012 point 3): each
statement with the passage its sources quote, each mark, each part not written yet, and, for a
change, what stood there before. A new place is told whole, and a changed one by what differs, with
the parts still to be written named at the end. It says nothing of who or when, so the same draft
over the same files reads the same each time, and the yes to it can be held to it."""

from __future__ import annotations

from collections.abc import Sequence

from _lib import field_place_lines, field_places
from _lib.field_place_writes import AnswerStands, Planned
from _lib.field_places import FieldPlace, Part, Question, Shown, Statement, Step, UsedThing
from _lib.plain_text import one_line

#: What the person's yes says, and what it does not (DEC-012 point 3).
YES_SAYS = (
    "Your yes says that each statement follows from its passage, and that each used thing is one "
    "thing, never that a source is right."
)

AnyPart = Part[Statement] | Part[Step] | Part[Shown]


def lines(planned: Planned) -> list[str]:
    """The lines that tell the person all that `planned` would write."""
    before, after = planned.before, planned.after
    what = "a new field place" if before is None else "a change to a field place"
    named = one_line(after.name)
    if before is not None and before.name != after.name:
        named = f"{named}, where it read {one_line(before.name)}"
    return [
        f"A draft of {what}, {after.id}",
        f"  name: {named}",
        f"  {field_place_lines.DATA}",
        *_parts(after.account.parts, before.account.parts if before else None, "  ", _names(after)),
        *_things(before, after),
        *_questions(planned),
        *(_unwritten(before, after) if before is not None else []),
    ]


def _names(place: FieldPlace) -> dict[int, str]:
    return field_place_lines.names_of(place)


def _parts(
    parts: Sequence[AnyPart], stood: Sequence[AnyPart] | None, indent: str, names: dict[int, str]
) -> list[str]:
    """The lines of `parts`, each whole where nothing stood, and else those that differ from
    `stood`, with what stood there."""
    if stood is None:
        return [
            line for part in parts for line in field_place_lines.part_lines(part, indent, names)
        ]
    told: list[str] = []
    for part, before in zip(parts, stood, strict=True):
        if part == before:
            continue
        told += field_place_lines.part_lines(part, indent, names)
        told.append(f"{indent}  before:{f' {before.missing}' if before.missing else ''}")
        told += field_place_lines.held_lines(before, f"{indent}    ", names)
    return told


def _things(before: FieldPlace | None, after: FieldPlace) -> list[str]:
    stood = {each.number: each for each in before.used_things} if before is not None else {}
    told: list[str] = []
    for thing in after.used_things:
        told += _thing(thing, stood.get(thing.number), new_place=before is None)
    if not told:
        return ["  used things: none yet"] if before is None else []
    return ["  used things:", *told]


def _thing(thing: UsedThing, stood: UsedThing | None, *, new_place: bool) -> list[str]:
    """The lines of a used thing, none for one that stays as it stood."""
    named = f"    {thing.id}  {one_line(thing.name)}"
    if stood is None:
        told = _parts(thing.all_parts, None, "      ", {})
        return [named if new_place else f"{named}, new", *told]
    told = _parts(thing.all_parts, stood.all_parts, "      ", {})
    if thing.name != stood.name:
        named = f"{named}, where it read {one_line(stood.name)}"
    elif not told:
        return []
    return [named, *told]


def _questions(planned: Planned) -> list[str]:
    before = planned.before
    stood = {each.number: each for each in before.questions} if before is not None else {}
    told: list[str] = []
    for each in planned.after.questions:
        if each != stood.get(each.number):
            told += _question(each, planned.answers.get(each.number), _names(planned.after))
    if not told:
        return ["  questions: none"] if before is None else []
    return ["  questions:", *told]


def _question(
    question: Question, answer: tuple[AnswerStands, ...] | None, names: dict[int, str]
) -> list[str]:
    """The lines of a question that is kept, dropped with why, or answered, with the statements its
    answer stands as."""
    head = f"    {question.number}. {question.state}"
    why = f", because {one_line(question.why)}" if question.why else ""
    told = [
        f"{head}{why}: {one_line(question.words)}",
        *field_place_lines.beside_question(question, "       "),
    ]
    for stands in answer or ():
        of = f", of {stands.thing.id} {one_line(stands.thing.name)}" if stands.thing else ""
        told.append(f"       its answer stands in {field_places.SAID[stands.part.key]}{of}:")
        told += field_place_lines.held_lines(stands.part, "         ", names)
    return told


def _unwritten(before: FieldPlace, after: FieldPlace) -> list[str]:
    """The line that names each part that would still not be written, but for a new used thing's,
    which is told whole."""
    stood = {each.number for each in before.used_things}
    named = [
        *(field_places.SAID[part.key] for part in after.account.parts if not part.written),
        *(
            f"{field_places.SAID[part.key]}, of {thing.id} {one_line(thing.name)}"
            for thing in after.in_use
            if thing.number in stood
            for part in thing.all_parts
            if not part.written
        ),
    ]
    return [f"  still {field_places.NOT_WRITTEN}: {'; '.join(named)}"] if named else []
