"""What the person left out of a field place though its review found that this would mislead,
brought beside the lines of its part (product-development DEC-017 point 3, DEC-016 point 2). Nobody
picks it: where a part of a thing is brought, or a question whose answer would stand there, what was
left out of that part comes with it, in the guide's words."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import replace

from _lib.common.plain_text import one_line
from _lib.real_use.models.field_models import Mention
from _lib.real_use.takes_after import field_open
from _lib.real_use.takes_after.field_said import Field
from _lib.sketches.brings.sketch_brings import ForLink, LeftOut, Line


def with_what_was_left_out(of: ForLink, field: Field) -> ForLink:
    """`of` with what was left out of each part its lines are of, by what its product keeps of its
    `field`, each after the last line of that part."""
    last = {_part_of(each, of.link.thing): each.key for each in of.lines}
    lines = [
        line
        for each in of.lines
        for line in (each, *_beside(each, _part_of(each, of.link.thing), last, field))
    ]
    return replace(of, lines=tuple(lines))


def _beside(
    line: Line,
    part_of: tuple[Mention, str],
    last: Mapping[tuple[Mention, str], str],
    field: Field,
) -> Iterator[Line]:
    """What was left out of the part `part_of`, where `line` is the last that is of it."""
    if last[part_of] != line.key:
        return
    thing, part = part_of
    for each in field.left_out(thing.id, part):
        yield Line(left_out=LeftOut(thing, part, one_line(each.words)))


def _part_of(line: Line, thing: Mention) -> tuple[Mention, str]:
    """The thing and the part `line` is of; for a question nothing answers, the part of `thing`, the
    one taken after, that would hold the answer."""
    if line.statement is not None:
        return line.statement.thing, line.statement.part
    return thing, field_open.part_of(line.asked or "")
