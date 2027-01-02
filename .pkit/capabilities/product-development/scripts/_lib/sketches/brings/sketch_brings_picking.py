"""Which lines a sketch request brings for one link that says what an element takes after, as the
guide names them (product-development DEC-016 point 2). A statement comes as it is where the link
means its models, it names none, or it is of a more general level that may be brought
(`sketch_brings_levels`). Any other of another model comes only for a question the models meant
leave open: where they say nothing in its part, or the guide names the question. Nothing else can
be named. Whether a question that nothing answers was not found or is not written yet is worked out
(`takes_after_searched`), and never the guide's word. What goes against what to take, and what was
read otherwise, only the guide can tell, and the question shows it beside the lines."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import replace

from _lib.common.writes import Refused
from _lib.real_use.takes_after.field_said import Field
from _lib.real_use.takes_after.takes_after_offers import Offered, Offers
from _lib.real_use.takes_after.takes_after_searched import Searched
from _lib.sketches.brings import sketch_brings_lines
from _lib.sketches.brings.sketch_brings import ForLink, Line
from _lib.sketches.brings.sketch_brings_flags import AGAINST_FLAG, OTHERWISE_FLAG, QUESTIONS, Given

#: What stands between a question and the statement that answers it.
_ANSWERED_BY = "="


def picked(offers: Offers, names: Sequence[str], searched: Searched, field: Field) -> ForLink:
    """What is brought of what the field `offers` for a link: the lines `names` names, each once.
    Raises Refused for a name that is of none, a statement of another model that answers no question
    left open, and a part said to be open that holds a statement."""
    return ForLink(offers, once(_line(offers, each, searched, field) for each in names))


def once(lines: Iterable[Line]) -> tuple[Line, ...]:
    """`lines`, each of them once."""
    found: dict[str, Line] = {}
    for each in lines:
        found.setdefault(each.key, each)
    return tuple(found.values())


def with_what_stands_beside(of: ForLink, given: Given) -> ForLink:
    """`of` with the statements that go against what to take, those `given` after those it has, and
    what is said otherwise than one it shows. Raises Refused for a statement that is none the field
    offers, and for one said otherwise that is not shown."""
    name = of.link.name
    also = (_statement(of.offers, e, f"`{AGAINST_FLAG}`") for e in given.against.get(name, ()))
    against = {each.name: each for each in (*of.against, *also)}
    found = replace(of, against=tuple(against.values()))
    otherwise = dict(given.otherwise.get(name, ()))
    for each in otherwise:
        if each not in found.shown:
            raise Refused(
                f"`{OTHERWISE_FLAG}` names `{each}`, which the question does not show for "
                f"`{name}`: bring it, or leave that out"
            )
    return replace(found, otherwise=otherwise)


def _line(offers: Offers, given: str, searched: Searched, field: Field) -> Line:
    asked, answered, name = given.partition(_ANSWERED_BY)
    words = searched.words(asked)
    if not answered:
        return _open(offers, asked, searched, field) if words else _alone(offers, asked)
    if words is None:
        raise Refused(f"`{given}` begins with no question: {QUESTIONS}")
    return Line(_statement(offers, name, f"`{given}`"), asked, words)


def _alone(offers: Offers, name: str) -> Line:
    """The statement named `name`, given with no question."""
    statement = _statement(offers, name, "a line")
    may = statement.meant or statement.known
    if not may and not offers.leaves_open(statement.part):
        raise Refused(
            f"`{name}` is of another model than those `{offers.link.name}` means, and of those "
            f"something is said there too: name the question they leave open before it, such as "
            f"`worked-2{_ANSWERED_BY}{name}`, or leave it out"
        )
    return Line(statement)


def _open(offers: Offers, asked: str, searched: Searched, field: Field) -> Line:
    """That nothing answers the question, or is said in the part, named `asked`."""
    if held := [each.name for each in offers.meant if each.part == asked]:
        listed = ", ".join(f"`{each}`" for each in held)
        raise Refused(f"`{asked}` is not open: the field says {listed} there, so bring that")
    nothing = searched.unanswered(offers.link, field, asked)
    return Line(asked=asked, words=nothing.words, nothing=nothing)


def _statement(offers: Offers, name: str, where: str) -> Offered:
    """The statement named `name`, which `where` gives. Raises Refused where the field offers none
    of that name."""
    found = offers.named(name)
    if found is not None:
        return found
    if any(each.name == name for each in offers.held_back):
        raise Refused(
            f"{where} names `{name}`, which rests on a passage that addresses an AI, so no "
            f"sketcher is given it"
        )
    says = sketch_brings_lines.to_pick_from([offers])
    raise Refused(
        f"{where} names `{name}`, which is no statement the field now says of what "
        f"`{offers.link.name}` names, and no question.\n{says}"
    )
