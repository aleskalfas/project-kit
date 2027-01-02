"""Whether a line that a sketch request brought of a real thing still stands as the person let it
through (product-development DEC-020 point 5; DEC-007 point 5), looked up among what the research
model offers now: by what it says, never by the name of a level or of a thing. It does not once it
was changed, taken away or contested, once its review goes against a thing it said it of or against
the tie to the more general level it is of, or once a passage it rests on addresses an AI."""

from __future__ import annotations

from collections.abc import Iterable

from _lib.common.phrasing import joined
from _lib.common.plain_text import one_line
from _lib.real_use.models import field_level_words
from _lib.real_use.models.field_models import Of
from _lib.real_use.places import field_place_lines, field_places
from _lib.real_use.takes_after import field_said, takes_after_offers
from _lib.real_use.takes_after.field_said import Field
from _lib.sketches.real_words.real_word import Line, Offers
from _lib.sketches.real_words.real_word_file import Kept
from _lib.sketches.real_words.real_word_offers import Research


def name_of(kept: Kept, field: Field) -> str:
    """The name of the line `kept` beside a request, as the field would now offer it."""
    return takes_after_offers.name_of(
        field.mention(kept.thing), kept.part, field_said.shown(kept.said(field))
    )


def offering(research: Research, kept: Kept, meant: Of | None, offers: Offers) -> Offers:
    """What the line `kept` is looked up in, for the models `meant`: the `offers` of the thing its
    element shows, or, for an other side, those of the thing it is of. So it stands though nothing
    is said against it any longer."""
    return research.of(kept.thing, meant) if kept.other_side else offers


def lost(kept: Kept, offers: Offers, field: Field) -> str | None:
    """Why the line `kept` does not stand among `offers` as it was given, None where it does."""
    said, name = quoted(kept.says), name_of(kept, field)
    line = offers.named(name)
    if line is None and name in offers.held_back:
        return f"{said} rests on a passage that a reading says addresses an AI"
    why = next((why for each, why in offers.barred if each.name == name), None)
    if why is not None:
        return f"{said} may be brought no longer, since {why}"
    if line is None:
        still = _still_said(kept, name, field)
        return f"{said} is said there {'of none of the models meant now' if still else 'no longer'}"
    if bool(line.level) != bool(kept.level):
        return f"{said} reads there now {quoted(line.words)}"
    if line.contested and not kept.contested:
        return f"{said} is contested now"
    return _naming_lost(said, kept, line, field) or _tie_lost(said, kept, line)


def _still_said(kept: Kept, name: str, field: Field) -> bool:
    """Whether the field says the line `kept`, which goes by `name`, as it did, of whichever
    models."""
    found = field.things.get(kept.thing)
    if found is None or field.set_aside(kept.thing) is not None:
        return False
    place, thing = found
    part = thing.had_none if kept.part == field_places.HAD_NONE else thing.parts.get(kept.part)
    every = (field.said(place, each) for each in field_places.statements_of(part)) if part else ()
    mention = field.mention(kept.thing)
    return any(
        takes_after_offers.name_of(mention, kept.part, field_said.shown(each)) == name
        for each in every
    )


def _naming_lost(said: str, kept: Kept, line: Line, field: Field) -> str | None:
    """That the `line`, whose words are `said`, says so no longer of a thing that it did as it was
    `kept`, or that its review goes against that."""
    gone = kept.on - line.on
    if against := gone & line.contested_on:
        return f"that {said} is said of {named_things(against, field)} is contested now"
    return f"{said} names {named_things(gone, field)} no longer" if gone else None


def _tie_lost(said: str, kept: Kept, line: Line) -> str | None:
    if field_level_words.goes_against_a_tie(kept.known) or not (
        field_level_words.goes_against_a_tie(line.known)
    ):
        return None
    return f"{said} is of {line.level}, and the tie to that is contested now"


def named_things(things: Iterable[str], field: Field) -> str:
    """The used `things`, each by its id, as prose names them."""
    return joined([field_place_lines.called(field.mention(each)) for each in sorted(things)])


def quoted(words: str) -> str:
    """`words` in one line, quoted as what research says is told."""
    return f"“{one_line(words)}”"
