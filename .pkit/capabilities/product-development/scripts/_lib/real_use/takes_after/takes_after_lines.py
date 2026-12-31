"""How `show`, and the commands that write a link, tell what a product's elements take after
(product-development DEC-016 point 1): from the element, each link with the thing, the models meant,
what to take and its history; from the used thing, the elements that take after it; the whole file
of links, each link with what it keeps of the field; what a command's question puts to the person;
and what still names a used thing or a model that is to be set aside. A name and a statement of the
field come from what others wrote, so each stands on one line, with no sign a terminal acts on."""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import replace

from _lib.common.model import Record
from _lib.common.plain_text import one_line
from _lib.real_use.models.field_models import Mention
from _lib.real_use.places import field_place_lines, field_places
from _lib.real_use.takes_after import field_said, takes_after
from _lib.real_use.takes_after.field_said import OfAThing, Said
from _lib.real_use.takes_after.takes_after import Change, Link

#: How prose names what a change changed, by its key.
_CHANGED = {takes_after.TAKE: "what to take", takes_after.MODELS: "the models meant"}

_IN_GENERAL = "in general"
_SAYS_NOTHING = "nothing yet"


# --- what `show` tells ----------------------------------------------------------------------------


def of_element(links: Iterable[Link], element: int) -> list[str]:
    """The lines `show` gives the element numbered `element` of what it takes after, those it no
    longer does after the others."""
    own = [each for each in links if each.element == element]
    stands = takes_after.standing(own)
    lines = ["  takes after:" if stands else "  takes after: nothing"]
    for each in stands:
        lines += [f"    {thing_said(each)}", *_told(each, "      ")]
    gone = [each for each in own if each.dropped is not None]
    lines += ["  no longer takes after:"] if gone else []
    for each in gone:
        lines += [f"    {thing_said(each)}{_dropped(each)}", *_told(each, "      ")]
    return lines


def of_used_thing(links: Iterable[Link], thing_id: str, indent: str) -> list[str]:
    """The lines `show` gives the used thing `thing_id` of the elements that take after it, none
    where none does."""
    stands = [each for each in takes_after.standing(links) if each.thing.id == thing_id]
    if not stands:
        return []
    return [
        f"{indent}what takes after it:",
        *(
            f"{indent}  {element_said(each)}, {_meant(each.models)}: {one_line(each.take)}"
            for each in stands
        ),
    ]


def of_file(file_id: str, links: Iterable[Link]) -> list[str]:
    """The lines `show` gives a product's file of links, `file_id`, each link with what it keeps of
    the field."""
    lines = [f"{file_id}  what the elements of the product take after"]
    for each in links:
        lines += [
            f"  {element_said(each)} takes after {thing_said(each)}{_dropped(each)}",
            *_told(each, "    "),
            *_field_lines("what the field said of it, when you last answered", each.said, "    "),
        ]
    return lines


def _told(link: Link, indent: str) -> list[str]:
    """A link's words, on whose word it was written and since when, and each change, the latest
    last."""
    lines = [f"{indent}what to take: {one_line(link.take)}"]
    if link.given is not None:
        lines.append(f"{indent}written on the word of: {link.given.by}, {link.given.moment}")
    for each in link.changes:
        what = " and ".join(_CHANGED.get(key, key) for key in each.changed)
        lines.append(
            f"{indent}changed: {what}, because {one_line(each.why)} ({each.by}, {each.moment})"
        )
        lines += [f"{indent}  before: {_was(key, each)}" for key in each.changed]
    return lines


def _was(key: str, change: Change) -> str:
    return _meant(change.models) if key == takes_after.MODELS else one_line(change.take)


def _dropped(link: Link) -> str:
    gone = link.dropped
    if gone is None:
        return ""
    return f", dropped because {one_line(gone.why)} ({gone.by}, {gone.moment})"


def thing_said(link: Link) -> str:
    """The used thing a link names, with its id, whether it is set aside, and the models meant."""
    aside = field_place_lines.aside(link.set_aside)
    named = f"{field_place_lines.called(link.thing)} ({link.thing.id})"
    return f"{named}, {_meant(link.models)}{aside}"


def element_said(link: Link) -> str:
    """The element a link names, by its present id."""
    return link.element_id or f"the element {link.element}, not held"


def _meant(models: Collection[Mention]) -> str:
    if not models:
        return _IN_GENERAL
    return f"of {'; '.join(field_place_lines.called(each) for each in models)}"


# --- what the field says --------------------------------------------------------------------------


def _field_lines(head: str, said: Collection[OfAThing], indent: str) -> list[str]:
    """What the field says, or said, of a thing and its pieces, under `head`."""
    if not any(each.parts for each in said):
        return [f"{indent}{head}: {_SAYS_NOTHING}"]
    lines = [f"{indent}{head}:"]
    for each in said:
        if each.parts:
            lines.append(f"{indent}  {field_place_lines.called(each.thing)} ({each.thing.id})")
        for part, held in each.parts.items():
            lines.append(f"{indent}    {field_places.SAID[part]}:")
            lines += [f"{indent}      {_statement(one)}" for one in held]
    return lines


def _statements(said: Iterable[OfAThing]) -> int:
    return sum(len(held) for each in said for held in each.parts.values())


def _statement(said: Said) -> str:
    only = f"  (holds for: {one_line(said.holds_for)})" if said.holds_for else ""
    return f"- {one_line(said.words)}{only}{field_place_lines.of_models(said.of)}"


# --- what a command asks --------------------------------------------------------------------------


def asks_new(link: Link) -> str:
    """What the person says yes to in a new link, beside what the field says of the thing, but for
    what it says of models not meant, which is only counted."""
    meant = [field_said.of_a_thing(each.thing, link.compared(each)) for each in link.said]
    others = _statements(link.said) - _statements(meant)
    beside = f"  and {others} more, of other models or of how the pieces worked together, kept too"
    return "\n".join(
        [
            f"{element_said(link)} is to take after {thing_said(link)}",
            f"  what to take: {one_line(link.take)}",
            *_field_lines("what the field says of it, which the link keeps", meant, "  "),
            *([beside] if others else []),
            "",
            "Write this link?",
        ]
    )


def asks_change(before: Link, after: Link) -> str:
    """What the person says yes to in a change of a link, with each part of which the field says
    other than when they last answered."""
    change = after.changes[-1]
    lines = [f"{element_said(after)} takes after {thing_said(after)}"]
    if takes_after.MODELS in change.changed:
        lines.append(f"  meant: {_meant(after.models)}, where it was {_meant(before.models)}")
    if takes_after.TAKE in change.changed:
        lines += [f"  what to take: {one_line(after.take)}", f"    before: {one_line(before.take)}"]
    return "\n".join(
        [
            *lines,
            f"  why: {one_line(change.why)}",
            *since(before, after),
            "",
            "Change this link?",
        ]
    )


def asks_drop(after: Link) -> str:
    """What the person says yes to in dropping a link."""
    why = one_line(after.dropped.why) if after.dropped is not None else ""
    return "\n".join(
        [
            f"{element_said(after)} takes after {thing_said(after)}",
            f"  what to take: {one_line(after.take)}",
            f"  why it no longer does: {why}",
            "",
            "Drop this link?",
        ]
    )


def since(before: Link, after: Link) -> list[str]:
    """What the field says now, and said when the person last answered, in each part of which it
    differs for the models then meant, since a changed link keeps what the field says now."""
    if after.set_aside is not None:
        return ["  the thing is set aside, so the link keeps nothing more of what the field says"]
    lines: list[str] = []
    for each in replace(after, said=before.said).differing(after.said):
        said = field_places.SAID[each.part]
        lines.append(f"    {said}, of {field_place_lines.called(each.thing)} ({each.thing.id}):")
        lines += _sides("now", each.now)
        lines += _sides("before", each.before)
    head = "  what the field says otherwise since you last answered, which the link then keeps:"
    return [head, *lines] if lines else []


def _sides(when: str, held: Collection[Said]) -> list[str]:
    if not held:
        return [f"      {when}: nothing"]
    return [f"      {when}:", *(f"        {_statement(each)}" for each in held)]


# --- what still names what is to be set aside -----------------------------------------------------


def still(links: Iterable[Link], things: Collection[str]) -> list[str]:
    """A sentence for each element that takes after one of the used `things`, by their ids, and
    goes on doing so once those are set aside."""
    return [
        f"{element_said(each)} still takes after {field_place_lines.called(each.thing)} "
        f"(`{each.thing.id}`), until you drop that link."
        for each in takes_after.standing(links)
        if each.thing.id in things
    ]


def took_in(file: Record, links: Iterable[Link], place: Record) -> str:
    """That the `links` of the file of links `file` took in what a write added in the field place
    `place`."""
    named = "; ".join(
        f"{element_said(each)}, after {field_place_lines.called(each.thing)}" for each in links
    )
    return (
        f"These links took in what was written where they kept nothing yet: {named}. So "
        f"`{file.rel}` changed with `{place.rel}`: commit the two together."
    )
