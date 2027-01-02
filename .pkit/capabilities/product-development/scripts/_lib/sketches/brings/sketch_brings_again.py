"""What a request that draws a sketch again proposes to bring for a link (product-development
DEC-016 point 2): the lines of the request before it, as the field then stands. A statement the
field still says comes again. In place of one it says no longer comes what it now says there, of the
same models. A question comes again with what stands of it now, and where the thing's part it asked
of holds something by now, that comes in its place. A statement that comes again as it was still
goes against what to take, where they were told so. What was left out beside a line comes as it
stands now, whatever came before (`sketch_brings_left_out`). The person sees them all, and what was
brought before and is said no longer."""

from __future__ import annotations

from collections.abc import Iterator

from _lib.common.writes import Refused
from _lib.real_use.places import field_places
from _lib.real_use.takes_after.field_said import Field, Said
from _lib.real_use.takes_after.takes_after_brought import Brought
from _lib.real_use.takes_after.takes_after_brought import Line as Before
from _lib.real_use.takes_after.takes_after_offers import Offered, Offers
from _lib.real_use.takes_after.takes_after_searched import Searched
from _lib.sketches.brings.sketch_brings import ForLink, Line
from _lib.sketches.brings.sketch_brings_picking import once


def proposed(brought: Brought, offers: Offers, searched: Searched, field: Field) -> ForLink:
    """What is proposed for a link, of what the field `offers`, where the request before `brought`
    its lines for it."""
    lines = [line for each in brought.lines for line in _again(each, offers, searched, field)]
    says = {each.said for each in (*offers.statements, *offers.held_back)}
    gone = (each.said for each in brought.lines if each.said is not None and each.said not in says)
    told = {(each.part, each.said) for each in brought.lines if each.against}
    against = tuple(each for each in offers.statements if (each.part, each.said) in told)
    return ForLink(offers, once(lines), against, no_longer=tuple(each.words for each in gone))


def _again(before: Before, offers: Offers, searched: Searched, field: Field) -> Iterator[Line]:
    """What comes in the stead of the line `before`."""
    if before.left_out is not None:
        return
    if before.said is None or before.part is None:
        yield from _still_open(before.asked or "", offers, searched, field)
        return
    words = searched.words(before.asked) if before.asked else None
    asked = before.asked if words else None
    in_part = [each for each in offers.statements if each.part == before.part]
    same = [each for each in in_part if each.said == before.said]
    held_back = any(each.said == before.said for each in offers.held_back)
    if not same and not held_back:
        same = [each for each in in_part if _of_the_same_models(each, before.said, offers)]
    for each in same:
        if each.meant or each.known or asked or offers.leaves_open(each.part):
            yield Line(each, asked, words)
        else:
            yield from (Line(own) for own in in_part if own.meant)


def _still_open(asked: str, offers: Offers, searched: Searched, field: Field) -> Iterator[Line]:
    """The question `asked` again, or what the field now says in the part of that name."""
    words = searched.words(asked)
    if asked in field_places.THING_PARTS and not offers.leaves_open(asked):
        yield from (Line(each) for each in offers.meant if each.part == asked)
        return
    if words is None:
        return
    try:
        nothing = searched.unanswered(offers.link, field, asked)
    except Refused:
        return  # The field place says by now that the part does not apply to the thing.
    yield Line(asked=asked, words=words, nothing=nothing)


def _of_the_same_models(one: Offered, before: Said, offers: Offers) -> bool:
    """Whether `one` may stand for the statement `before`, which the field says no longer: both are
    of the models the link means, or both of another model alike."""
    meant = offers.link.means(one.part, before)
    return one.meant if meant else bool(one.said.models & before.models)
