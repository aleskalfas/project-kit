"""How `show`, and the commands that write a link, tell what a product's elements take after
(product-development DEC-016 point 1): from the element, each link with the thing, the models meant,
what to take and its history; from the used thing, the elements that take after it; the whole file
of links, each link with what it keeps of the field; what a command's question puts to the person,
with how sure what the field says now is (DEC-017 point 5); and what still names a used thing or a
model that is to be set aside. A name and a statement of the field come from what others wrote, so
each stands on one line, with no sign a terminal acts on."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import replace

from _lib.common.model import Record
from _lib.common.plain_text import one_line
from _lib.real_use.models.field_models import Mention
from _lib.real_use.places import field_place_lines, field_places
from _lib.real_use.takes_after import field_said, takes_after, takes_after_contested
from _lib.real_use.takes_after.field_open import OpenQuestion
from _lib.real_use.takes_after.field_said import OfAThing, Said
from _lib.real_use.takes_after.takes_after import Change, Link
from _lib.real_use.takes_after.takes_after_writes import Filled, Planned
from _lib.records import look
from _lib.records.look import Look

#: How prose names what a change changed, by its key.
_CHANGED = {takes_after.TAKE: "what to take", takes_after.MODELS: "the models meant"}

_IN_GENERAL = "in general"
_SAYS_NOTHING = "nothing yet"

#: What is said of a gap filled that the person is asked about, by why.
_ASKED = {
    look.GOES_AGAINST: "goes against what to take",
    look.ANSWERS_REQUEST: "answers what a sketch request showed as not found",
}

#: Why each link that needs a look needs one, by its name.
Looks = Mapping[str, Sequence[Look]]


# --- what `show` tells ----------------------------------------------------------------------------


def of_element(links: Iterable[Link], element: int, looks: Looks) -> list[str]:
    """The lines `show` gives the element numbered `element` of what it takes after, each that needs
    a look with why, by `looks`, and those it no longer does after the others."""
    own = [each for each in links if each.element == element]
    stands = takes_after.standing(own)
    lines = ["  takes after:" if stands else "  takes after: nothing"]
    for each in stands:
        lines += [f"    {thing_said(each)}", *_told(each, "      "), *_asks(each, looks, "      ")]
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
            f"{indent}  {element_said(each)}, {meant(each.models)}: {one_line(each.take)}"
            for each in stands
        ),
    ]


def of_file(file_id: str, links: Iterable[Link], looks: Looks) -> list[str]:
    """The lines `show` gives a product's file of links, `file_id`, each link with why it needs a
    look, by `looks`, and what it keeps of the field."""
    lines = [f"{file_id}  what the elements of the product take after"]
    for each in links:
        lines += [
            f"  {element_said(each)} takes after {thing_said(each)}{_dropped(each)}",
            *_told(each, "    "),
            *_asks(each, looks, "    "),
            *_field_lines("what the field said of it, when you last answered", each.said, "    "),
        ]
    return lines


def _told(link: Link, indent: str) -> list[str]:
    """A link's words, on whose word it was written and since when, and each change and each time it
    was said to hold still, the latest of each last."""
    lines = [f"{indent}what to take: {one_line(link.take)}"]
    if link.given is not None:
        lines.append(f"{indent}written on the word of: {link.given.by}, {link.given.moment}")
    for each in link.changes:
        lines += _change_told(each, indent)
    for each in link.confirmations:
        lines.append(
            f"{indent}still holds, confirmed by {each.by}, {each.moment}: {one_line(each.why)}"
        )
    return lines


def _change_told(change: Change, indent: str) -> list[str]:
    """A change of a link with what stood before, or that one of its element's words answered it,
    whose own history says what they were."""
    because = f"because {one_line(change.why)} ({change.by}, {change.moment})"
    if takes_after.ELEMENT_WORDS in change.changed:
        return [f"{indent}answered by a change of the element's words, {because}"]
    what = " and ".join(_CHANGED.get(key, key) for key in change.changed)
    return [
        f"{indent}changed: {what}, {because}",
        *(f"{indent}  before: {_was(key, change)}" for key in change.changed),
    ]


def _asks(link: Link, looks: Looks, indent: str) -> list[str]:
    """Why `link` needs a look; nothing for one dropped, whose name a later link may have."""
    asked = looks.get(link.name, ()) if link.dropped is None else ()
    return [f"{indent}needs a look: {each.said()}" for each in asked]


def _was(key: str, change: Change) -> str:
    return meant(change.models) if key == takes_after.MODELS else one_line(change.take)


def _dropped(link: Link) -> str:
    gone = link.dropped
    if gone is None:
        return ""
    return f", dropped because {one_line(gone.why)} ({gone.by}, {gone.moment})"


def thing_said(link: Link) -> str:
    """The used thing a link names, with its id, whether it is set aside, and the models meant."""
    aside = field_place_lines.aside(link.set_aside)
    named = f"{field_place_lines.called(link.thing)} ({link.thing.id})"
    return f"{named}, {meant(link.models)}{aside}"


def element_said(link: Link) -> str:
    """The element a link names, by its present id."""
    return link.element_id or f"the element {link.element}, not held"


def meant(models: Collection[Mention]) -> str:
    """Which `models` of a thing a link means, or that it means the thing in general."""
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
    sure = f"  ({said.sure.told})" if said.sure is not None else ""
    return f"- {one_line(said.words)}{only}{field_place_lines.of_models(said.of)}{sure}"


# --- what a command asks --------------------------------------------------------------------------


def asks_new(planned: Planned) -> str:
    """What the person says yes to in a new link."""
    return "\n".join([*new_link(planned), "", "Write this link?"])


def new_link(planned: Planned) -> list[str]:
    """A new link as a question puts it, beside what the field says of the thing, but for what it
    says of models not meant, which is only counted, and the questions kept open there."""
    link, says = planned.after, planned.says
    meant = [field_said.of_a_thing(each.thing, link.compared(each)) for each in says]
    others = _statements(says) - _statements(meant)
    beside = f"  and {others} more, of other models or of how the pieces worked together, kept too"
    return [
        f"{element_said(link)} is to take after {thing_said(link)}",
        f"  what to take: {one_line(link.take)}",
        *_field_lines("what the field says of it, which the link keeps", meant, "  "),
        *([beside] if others else []),
        *_open(planned.open),
    ]


def asks_change(planned: Planned, before: Link) -> str:
    """What the person says yes to in a change of a link, as it stood `before`, with each part of
    which the field says other than when they last answered, or something contested since, and the
    questions kept open there."""
    after = planned.after
    change = after.changes[-1]
    lines = [f"{element_said(after)} takes after {thing_said(after)}"]
    if takes_after.MODELS in change.changed:
        lines.append(f"  meant: {meant(after.models)}, where it was {meant(before.models)}")
    if takes_after.TAKE in change.changed:
        lines += [f"  what to take: {one_line(after.take)}", f"    before: {one_line(before.take)}"]
    return "\n".join(
        [
            *lines,
            f"  why: {one_line(change.why)}",
            *since(planned, before),
            *_open(planned.open),
            "",
            "Change this link?",
        ]
    )


def open_said(each: OpenQuestion) -> str:
    """A question the person's notes keep open, with the field place that keeps it."""
    return f'"{each.words}", at {each.place}'


def _open(kept_open: Collection[OpenQuestion]) -> list[str]:
    if not kept_open:
        return []
    return ["  open in your notes there:", *(f"    - {open_said(each)}" for each in kept_open)]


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


def since(planned: Planned, before: Link) -> list[str]:
    """What the field says now, and said when the person last answered, in each part of which it
    differs for the models then meant, and what it says that is contested since, as a changed link
    keeps what the field says now and which of it is contested."""
    after = planned.after
    if after.set_aside is not None:
        return ["  the thing is set aside, so the link keeps nothing more of what the field says"]
    lines: list[str] = []
    for each in replace(after, said=before.said).differing(planned.says):
        lines.append(_part_of(each.thing, each.part))
        lines += _sides("now", each.now)
        lines += _sides("before", each.before)
    head = "  what the field says otherwise since you last answered, which the link then keeps:"
    return [*([head, *lines] if lines else []), *_contested(planned, before)]


def _contested(planned: Planned, before: Link) -> list[str]:
    """What the field says that is contested, and was not when the person left the link as it stood
    `before`, of what the link is then compared by."""
    lines: list[str] = []
    newly = takes_after_contested.newly(before.said, before.contested, planned.says)
    for thing, part, said in newly:
        if own := [each for each in said if planned.after.compares(part, each)]:
            lines += [_part_of(thing, part), *(f"      {_statement(each)}" for each in own)]
    head = "  what is contested since you last answered, which the link then keeps as contested:"
    return [head, *lines] if lines else []


def _part_of(thing: Mention, part: str) -> str:
    return f"    {field_places.SAID[part]}, of {field_place_lines.called(thing)} ({thing.id}):"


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


def fills(filled: Filled) -> list[str]:
    """What a draft says of each link that would take in what it writes, and how to have the person
    asked about it; nothing where it says nothing the links are compared by."""
    told: list[str] = []
    for each in filled.took:
        parts = [
            f"{field_places.SAID[one.part]}, of {field_place_lines.called(one.thing)}"
            for one in each.parts
        ]
        if parts:
            take = one_line(each.link.take)
            told.append(f'  {each.link.name}, to take "{take}": {"; ".join(parts)}')
    if not told:
        return []
    return [
        "",
        "This fills what these links kept nothing of, by the element and the thing it takes after:",
        *told,
        "Where that goes against what to take, or answers what a sketch request showed as not "
        "found, have the link asked about: write it with `--goes-against <link>` or "
        "`--answers-request <link>`.",
    ]


def gaps_asked(given: Mapping[str, Collection[str]]) -> list[str]:
    """That each link `given` names, by why, is to need a look for the gap a write fills."""
    return [
        f"`{name}` then needs a look: this {_ASKED[why]}." for why in given for name in given[why]
    ]


def took_in(filled: Filled, place: Record) -> str:
    """That links took in what a write added in the field place `place`."""
    named = "; ".join(
        f"{element_said(each.link)}, after {field_place_lines.called(each.link.thing)}"
        for each in filled.took
    )
    return (
        f"These links took in what was written where they kept nothing yet: {named}. So "
        f"`{filled.record.rel}` changed with `{place.rel}`."
    )
