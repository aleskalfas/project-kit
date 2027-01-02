"""The words in which a sketch request's commands tell what it brings of the real things its
elements take after (product-development DEC-016 point 2): what the field says of a link, for the
guide to pick from; and each line, as the question that takes the person's yes shows it, with all
that stands beside it, how sure it is among that (DEC-017 point 5). The sketcher is given nothing
the question did not show. A name and a statement come from what others wrote, so each stands on one
line, with no sign a terminal acts on."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence

from _lib.common.phrasing import count
from _lib.common.plain_text import one_line
from _lib.real_use.models import field_models
from _lib.real_use.models.field_models import Mention
from _lib.real_use.places import field_place_lines, field_place_sureness, field_places
from _lib.real_use.places.field_place_sureness import Sure
from _lib.real_use.takes_after import field_open, said_alike, takes_after_lines
from _lib.real_use.takes_after import takes_after_brought as brought
from _lib.real_use.takes_after.takes_after import Link
from _lib.real_use.takes_after.takes_after_offers import Offered, Offers
from _lib.records.shaping.shaping_writes import quoted
from _lib.sketches.brings.sketch_brings import Brings, ForLink, Line
from _lib.sketches.brings.sketch_brings_flags import FLAG, NOTHING_FLAG, QUESTIONS

#: What is said of what was left out of a part, beside that part.
LEFT_OUT = "left out, though it would mislead"

#: How the models of a statement of another model than those a link means go on.
_ANOTHER = ", another model"


# --- what the field says, to pick from ------------------------------------------------------------


def to_pick_from(unsaid: Sequence[Offers]) -> str:
    """That nobody said what is brought of the links of `unsaid`, with what the field says of each,
    every statement by the name that picks it."""
    lines = [
        "an element drawn here takes after a real thing, so say what the sketcher is given of it: "
        f"the few lines that matter, `{FLAG} <link> <line>...`, or nothing, `{NOTHING_FLAG} "
        "<link>`. Take those that answer what is to be asked of such a thing, and name each that "
        "goes against what to take, `--goes-against <link> <line>...`. Where two disagree, bring "
        "both."
    ]
    for offers in unsaid:
        link = offers.link
        lines += [
            f"  {link.name}: {takes_after_lines.thing_said(link)}",
            f"    to take: {one_line(link.take)}",
            *(f"    {each.name}  {_statement(link, each)}" for each in offers.meant),
        ]
        if offers.in_general:
            lines.append("    of a more general level, each of which may be brought as it is:")
        lines += [f"    {each.name}  {_statement(link, each)}" for each in offers.in_general]
        if offers.of_others:
            lines.append(
                "    of other models, each only for a question those above leave open, "
                "`<question>=<line>`:"
            )
        lines += [f"    {each.name}  {_statement(link, each)}" for each in offers.of_others]
        lines += [f"    {each}" for each in (*_held_back(offers), *_open(offers))]
        if not offers.statements:
            lines.append("    the field says nothing of it that may be brought")
    return "\n".join([*lines, f"  A question nothing answers is a line too: {QUESTIONS}."])


# --- in the question that takes the person's yes --------------------------------------------------


def asked(brings: Brings) -> Iterator[str]:
    """What a request brings of the real things its elements take after, as a question lists it, and
    each link it brings nothing for, with why."""
    for each in brings.links:
        yield from _for_link(each)
    for link in brings.left_out:
        yield f"{_nothing_of(link)}, left out"
    for link, looks in brings.need_a_look:
        why = "; ".join(look.said() for look in looks)
        yield f"{_nothing_of(link)}, since that link needs a look until you answer it: {why}"
    for link in brings.set_aside:
        yield f"{_nothing_of(link)}, since that is set aside"
    for link in brings.real:
        yield (
            f"{_nothing_of(link)}, which it takes after, since the sketch shows it as the real "
            f"thing it was"
        )
    if told := judged(line.sure for each in brings.links for line in each.lines):
        yield told


def judged(lines: Iterable[Sure | None]) -> str:
    """How many of the `lines`, each by how sure it is, no reviewer judged, said once of them all.
    Those a review may judge are counted, None for any other; empty where there are none."""
    may = [each for each in lines if each is not None]
    left = sum(each.state == field_place_sureness.NOT_REVIEWED for each in may)
    if not may:
        return ""
    if len(may) == 1:
        return f"{'no' if left else 'a'} reviewer judged the one line that can be judged"
    if not left:
        return f"a reviewer judged each of the {len(may)} lines that can be judged"
    many = "any" if left == len(may) else str(left)
    return f"no reviewer judged {many} of the {len(may)} lines that can be judged"


def _nothing_of(link: Link) -> str:
    thing = field_place_lines.called(link.thing)
    return f"`{link.element_id}` brings nothing of {thing} (`{link.thing.id}`)"


def _for_link(of: ForLink) -> Iterator[str]:
    link = of.link
    yield (
        f"`{link.element_id}` takes after {takes_after_lines.thing_said(link)}, and the sketcher "
        f"is given of it what you said to take, {quoted(one_line(link.take))}"
    )
    against = {each.name for each in of.against}
    for each in of.lines:
        name = each.statement.name if each.statement is not None else ""
        goes = ", which goes against what to take or the element's words" if name in against else ""
        beside = f"{_otherwise(of, name)}{_read(each)}{_may_be_answered(of, each)}"
        yield f"{line_said(link, each)}{goes}{beside}"
    for each in of.against:
        if each.name not in of.statements:
            yield (
                f"not given, though it goes against what to take or the element's words: "
                f"{_statement(link, each)}{_otherwise(of, each.name)}"
            )
    for words in of.no_longer:
        yield f"given before, and said by the field no longer: {quoted(words)}"
    if of.left:
        more = count(of.left, "more statement", "more statements")
        yield (
            f"{more} of it not given, none said to go against what to take, and shown where you ask"
        )
    yield from _held_back(of.offers)
    yield from _open(of.offers)


def _otherwise(of: ForLink, name: str) -> str:
    words = of.otherwise.get(name)
    return f" (said otherwise, which the sketcher is not given: {words})" if words else ""


def _read(line: Line) -> str:
    """That an agent read an answer the field place does not hold yet, which is no line itself."""
    if line.nothing is None or not line.nothing.read:
        return ""
    return (
        ", though an agent read an answer in what research quoted: better written down first, "
        "`pkit product place draft`"
    )


def _may_be_answered(of: ForLink, line: Line) -> str:
    """Where else to look before a question is said to be open: at a piece that says something where
    its answer would stand, and at what the person's notes keep open."""
    if line.nothing is None:
        return ""
    pieces = "; ".join(
        f"{field_place_lines.called(each)} (`{each.id}`)" for each in line.nothing.beside
    )
    part = field_places.SAID[field_open.part_of(line.nothing.asked)]
    told = f", though a piece says {part}, which may answer it: {pieces}"
    kept = ", or *open in your notes* where one below asks the same" if of.offers.open else ""
    return f"{told if pieces else ''}{kept}"


def _open(offers: Offers) -> list[str]:
    """The questions the person's notes keep open where the thing stood. Which of them is about the
    thing, no data says."""
    if not offers.open:
        return []
    return [f"open in your notes there: {'; '.join(map(takes_after_lines.open_said, offers.open))}"]


def _held_back(offers: Offers) -> list[str]:
    """That lines were held back, one of another model that a question may have brought too."""
    held = len(offers.held_back)
    if not held:
        return []
    since = "it rests" if held == 1 else "each rests"
    lines = count(held, "line", "lines")
    return [f"{lines} held back, since {since} on a passage that addresses an AI"]


# --- a line, as the person and the sketcher read it -----------------------------------------------


def line_said(link: Link, line: Line) -> str:
    """The line `line` brought for `link`, as a question lists it."""
    if (left := line.left_out) is not None:
        about = f"{field_places.SAID[left.part]}{_of_piece(link, left.thing)}"
        return f"{about}, {LEFT_OUT}: {quoted(left.words)}"
    if line.statement is None:
        nothing = line.nothing.nothing if line.nothing is not None else brought.NOT_WRITTEN
        sure = f" ({line.sure.told})" if line.sure is not None else ""
        return f"{question_said(line.words or '')}{brought.SAID_NOTHING[nothing]}{sure}"
    return f"{question_said(line.words or '')}{_statement(link, line.statement)}"


def question_said(words: str) -> str:
    """How a line opens that a question, `words`, was asked for, a part of the thing told by what it
    says; empty where none was."""
    if not words:
        return ""
    asked = f"asked {quoted(words)}" if words.endswith("?") else words
    return f"{asked}: "


def of_models(link: Link, offered: Offered) -> str | None:
    """Which models a statement is of, as prose says it beside the line; None where the link names
    them, or the product has none to ask about."""
    of = offered.said.of
    if of is None or (offered.said.models and offered.said.models == link.read_as):
        return None
    if of.models:
        named = "; ".join(map(one_line, of.names))
        if offered.meant:
            return named
        return f"{named}, {offered.known}" if offered.known else f"{named}{_ANOTHER}"
    return of.missing if of.asked else f"model {field_models.NOT_ASKED}"


def _of_piece(link: Link, thing: Mention) -> str:
    """Of which piece of the thing `link` names a line is, empty where it is of the thing itself."""
    return f", of {field_place_lines.called(thing)}" if thing.id != link.thing.id else ""


def _statement(link: Link, offered: Offered) -> str:
    """A statement with the part of the thing it is said of, or of which piece, what it holds for,
    its models, how sure it is, and that another which says the same is contested."""
    said = offered.said
    beside = [
        *([f"holds for: {said.holds_for}"] if said.holds_for else []),
        *([of] if (of := of_models(link, offered)) else []),
        *([said.sure.told] if said.sure is not None else []),
        *([said_alike.ALSO_CONTESTED] if offered.also_contested else []),
    ]
    only = f" ({'; '.join(beside)})" if beside else ""
    piece = _of_piece(link, offered.thing)
    return f"{field_places.SAID[offered.part]}{piece}, {quoted(said.words)}{only}"
