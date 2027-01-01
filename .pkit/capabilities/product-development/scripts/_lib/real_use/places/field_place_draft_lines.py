"""How a draft of a field place is put before the person (product-development DEC-012 point 3;
DEC-014 points 2 and 3): each statement with the models it is of and the passage its sources quote,
each mark, each part not written yet, each control followed by its pieces, and, for a change, what
stood there before. A new place is told whole, and a changed one by what differs, with the parts
still to be written named at the end. A piece and a model are told by their names alone, never by
what is said of them elsewhere, so a name changed since is seen, and nothing else asks for a new
yes. It says nothing of who or when, so the same draft over the same files reads the same each time,
and the yes to it can be held to it."""

from __future__ import annotations

from collections.abc import Sequence

from _lib.common.plain_text import one_line
from _lib.real_use.models import field_models
from _lib.real_use.places import field_place_lines, field_places
from _lib.real_use.places.field_place_repeats import Repeat
from _lib.real_use.places.field_place_writes import AnswerStands, Planned
from _lib.real_use.places.field_places import (
    FieldPlace,
    Part,
    Question,
    Shown,
    Statement,
    Step,
    UsedThing,
)

AnyPart = Part[Statement] | Part[Step] | Part[Shown]


def yes_says(planned: Planned, *, is_reviewed: bool) -> str:
    """What the person's yes says, and what it does not (DEC-012 point 3; DEC-017 point 4): which
    things are one, and the rest on the reviewer's word, or unchecked. No command can tell whether a
    passage names a model, so where no agent looked either the person is told to, once the product
    has any."""
    rest = "on the reviewer's word" if is_reviewed else "unchecked where it was not reviewed"
    says = (
        f"Your yes says that each used thing is one thing, and keeps the rest {rest}, never that a "
        f"source is right."
    )
    if is_reviewed or not planned.models.in_use:
        return says
    return (
        f"{says} Look at each passage beside its models: where the source names none, the "
        f"statement is to read *{field_models.SAID_NONE}*."
    )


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
        *_parts(after.account.parts, before.account.parts if before else None, "  "),
        *_things(before, after),
        *_questions(planned),
        *(_unwritten(before, after) if before is not None else []),
        *_of_nothing_compared(planned),
        *(_said_twice(each) for each in planned.repeats),
    ]


def outline(planned: Planned) -> list[str]:
    """What the person decides themselves of `planned`, once an agent judged what it says: which
    things are one, what each was made of, and which pictures show it; and its questions."""
    before, after = planned.before, planned.after
    stood = {each.number: each for each in before.used_things} if before is not None else {}
    told = [line for each in _in_order(after) for line in _outlined(each, stood.get(each.number))]
    return [
        *lines(planned)[:2],
        *(["  used things, each of them one thing:", *told] if told else []),
        *_questions(planned),
        *_of_nothing_compared(planned),
        *(_said_twice(each) for each in planned.repeats),
    ]


def _outlined(thing: UsedThing, stood: UsedThing | None) -> list[str]:
    """The name of `thing`, its pieces and the pictures that show it, where the draft writes one of
    these, and none where it writes no more than what is said of it."""
    is_named = stood is None or thing.name != stood.name
    told = []
    if thing.pieces != (stood.pieces if stood is not None else ()):
        told += field_place_lines.beside_lines(thing, field_places.PIECES, "      ")
    if thing.pictures.holds and (stood is None or thing.pictures != stood.pictures):
        told += field_place_lines.part_lines(thing.pictures, "      ")
    return [f"    {thing.id}  {one_line(thing.name)}", *told] if is_named or told else []


def _parts(parts: Sequence[AnyPart], stood: Sequence[AnyPart] | None, indent: str) -> list[str]:
    """The lines of `parts`, each whole where nothing stood, and else those that differ from
    `stood`, with what stood there."""
    if stood is None:
        return [line for part in parts for line in field_place_lines.part_lines(part, indent)]
    told: list[str] = []
    for part, before in zip(parts, stood, strict=True):
        if part == before:
            continue
        told += field_place_lines.part_lines(part, indent)
        told.append(f"{indent}  before:{field_place_lines.nothing(before)}")
        told += field_place_lines.held_lines(before, f"{indent}    ")
    return told


def _things(before: FieldPlace | None, after: FieldPlace) -> list[str]:
    stood = {each.number: each for each in before.used_things} if before is not None else {}
    controls: dict[str, list[str]] = {}
    for control in after.in_use:
        for piece in control.pieces:
            controls.setdefault(piece.id, []).append(one_line(control.name))
    told: list[str] = []
    for thing in _in_order(after):
        of = f"  (a piece of: {'; '.join(controls[thing.id])})" if thing.id in controls else ""
        told += _thing(thing, stood.get(thing.number), of, new_place=before is None)
    if not told:
        return ["  used things: none yet"] if before is None else []
    return ["  used things:", *told]


def _in_order(place: FieldPlace) -> list[UsedThing]:
    """The used things of `place`, each followed by those of its pieces that stand there, in the
    order they worked, a piece of several after the first."""
    here = {each.id: each for each in place.used_things}
    pieces = {piece.id for each in place.used_things for piece in each.pieces}
    ordered: dict[str, UsedThing] = {}
    for each in place.used_things:
        if each.id not in pieces:
            ordered[each.id] = each
            ordered |= {
                piece.id: here[piece.id]
                for piece in each.pieces
                if piece.id in here and piece.id not in ordered
            }
    return [*ordered.values(), *(here[each] for each in here if each not in ordered)]


def _thing(thing: UsedThing, stood: UsedThing | None, of: str, *, new_place: bool) -> list[str]:
    """The lines of a used thing, `of` saying what it is a piece of, none for one that stays as it
    stood."""
    named = f"    {thing.id}  {one_line(thing.name)}"
    if stood is None:
        told = field_place_lines.whole_lines(thing, thing.unwritten, "      ")
        return [f"{named}{'' if new_place else ', new'}{of}", *told]
    told = [*_beside(thing, stood), *_parts(thing.all_parts, stood.all_parts, "      ")]
    if thing.name != stood.name:
        named = f"{named}, where it read {one_line(stood.name)}"
    elif not told:
        return []
    return [f"{named}{of}", *told]


def _beside(thing: UsedThing, stood: UsedThing) -> list[str]:
    """The lines of what a used thing keeps beside its parts, where it differs from what it kept as
    it `stood`, with that."""
    kept_now, kept_then = (
        (each.other_names, each.pieces, each.worked_together) for each in (thing, stood)
    )
    told: list[str] = []
    for key, now, then in zip(field_places.BESIDE, kept_now, kept_then, strict=True):
        if now == then:
            continue
        held = field_place_lines.beside_held(thing, key, "        ")
        told.append(f"{field_place_lines.beside_head(key, '      ')}{'' if held else ' none'}")
        told += held
        before = field_place_lines.beside_held(stood, key, "          ")
        told.append(f"        before:{'' if before else ' none'}")
        told += before
    return told


def _questions(planned: Planned) -> list[str]:
    before = planned.before
    stood = {each.number: each for each in before.questions} if before is not None else {}
    told: list[str] = []
    for each in planned.after.questions:
        if each != stood.get(each.number):
            told += _question(each, planned.answers.get(each.number))
    if not told:
        return ["  questions: none"] if before is None else []
    return ["  questions:", *told]


def _question(question: Question, answer: tuple[AnswerStands, ...] | None) -> list[str]:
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
        told += field_place_lines.held_lines(stands.part, "         ")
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
            for part in thing.unwritten
        ),
    ]
    return [f"  still {field_places.NOT_WRITTEN}: {'; '.join(named)}"] if named else []


def _of_nothing_compared(planned: Planned) -> list[str]:
    """The line that names each model set aside with nothing in its place that the place still
    names, since what is said of it is compared with nothing (DEC-014 point 1)."""
    models = planned.models
    gone = [
        one_line(models.by_id[each.id].name)
        for each in planned.after.models_named(planned.after.in_use)
        if each.id in models.by_id and models.read_as(each.id) is None
    ]
    if not gone:
        return []
    named = "; ".join(dict.fromkeys(gone))
    return [f"  set aside with nothing in its place, so compared with nothing: {named}"]


def _said_twice(repeat: Repeat) -> str:
    """The line that points out what a used thing and a piece of it seem to say alike."""
    whole, piece = one_line(repeat.whole.name), one_line(repeat.piece.name)
    return (
        f"  perhaps said twice: {field_places.SAID[repeat.part]}, of {whole}, "
        f"and {field_places.SAID[repeat.piece_part]}, of its piece {piece}. "
        f"What is said at a piece is not said again at what it is a piece of."
    )
