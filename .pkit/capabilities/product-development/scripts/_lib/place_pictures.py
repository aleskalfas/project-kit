"""The field pictures on the page of a product's field places (DEC-012 point 6): small beside each
used thing it shows, leading to its card; and its card, once on the page however many things it
shows, with the things in it, each after the number the page of its report's pictures shows on it,
its owner, its licence and any warning, leading back to each used thing. One that was removed, or
whose file is not in this checkout, says so on both.

A picture may show many things, and a page is sent to a phone, so each picture's bytes stand on the
page twice at the most: in the style, which every small one takes them from, and in its card."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from _lib import (
    ids,
    kept_pictures,
    picture_numbers,
    picture_thing_lines,
    picture_things,
    things_at_places,
)
from _lib.field_places import FieldPlace, Shown
from _lib.kept_pictures import Kept
from _lib.page_text import line, link, picture_address, text
from _lib.picture_things import Thing
from _lib.things_at_places import AtPlace


@dataclass(frozen=True)
class Placed:
    """A field picture on the page: its id, its place among the page's pictures, what is kept of it,
    None where no record holds it, and each used thing it shows."""

    id: str
    number: int
    kept: Kept | None
    shows: tuple[AtPlace, ...]

    @property
    def code(self) -> str:
        read = ids.read_picture(self.id)
        return read.code if read is not None else self.id

    @property
    def title(self) -> str:
        """The title the agent that looked gave it, or its code, where it has none."""
        return self.kept.title if self.kept is not None and self.kept.title else self.code


def named(places: Iterable[FieldPlace]) -> list[str]:
    """The id of each picture the used things of `places` name, once each, in the page's order."""
    return list(things_at_places.by_picture(places))


def of(places: Iterable[FieldPlace], kept: Mapping[str, Kept]) -> dict[str, Placed]:
    """Each picture the used things of `places` name, by its id, with what `kept` holds of it."""
    return {
        picture: Placed(picture, number, kept.get(picture), shows)
        for number, (picture, shows) in enumerate(things_at_places.by_picture(places).items(), 1)
    }


def style(pictures: Iterable[Placed]) -> str:
    """The style that gives each small picture its bytes."""
    return "".join(
        f".{_look(each)}{{background-image:url("
        f"{picture_address(each.kept.kind, each.kept.file.image)})}}\n"
        for each in pictures
        if each.kept is not None and each.kept.file is not None
    )


def small(picture: Placed, shown: Shown) -> str:
    """The picture small beside a used thing, with what the agent that looked named in it that is
    that thing, as `shown` says."""
    there = picture.kept is not None and picture.kept.file is not None
    image = (
        f'<span class="thumb {_look(picture)}"></span>'
        if there
        else '<span class="thumb none">Not shown</span>'
    )
    called = "; ".join(text(_called(picture.kept, each)) for each in shown.things)
    warned = "".join(f'<span class="state warn">{each}</span>' for each in _warnings(picture.kept))
    return (
        f'<li><a class="small" href="#{text(picture.id)}">{image}<span class="about">'
        f'<b dir="auto">See {text(picture.title)}</b>'
        f'<span class="soft" dir="auto">An agent named there: {called}</span>'
        f"{warned}</span></a></li>"
    )


def card(picture: Placed) -> str:
    """The card of the picture, with the way back to each used thing it shows: from the line of what
    the agent named, or, where no line names it, from a list of its own."""
    kept = picture.kept
    waits = f'<p class="waits" dir="auto">{line(kept.waits)}</p>' if kept and kept.waits else ""
    things = _things(picture, kept) if kept is not None else []
    told = "".join(_told(f"{head}, by the agent that looked", held) for head, held in things)
    return (
        f'<article class="picture" id="{text(picture.id)}">\n'
        f'<header><h3 dir="auto">{line(picture.title)}</h3>{_whence(picture)}{waits}</header>\n'
        f"{_large(picture)}\n"
        f"<dl>{told}{_unnamed(picture)}{_rights(kept) if kept is not None else ''}</dl>\n</article>"
    )


def _called(kept: Kept | None, name: str) -> str:
    """The thing written as `name` in what is `kept` of the picture, with its number, where it has
    one, and how the agent that looked knows it, where that is not simply that it saw it."""
    called = picture_things.called(name)
    for thing in kept.things if kept is not None else ():
        if thing.name == called:
            number = f"number {thing.number}" if thing.number else ""
            beside = ", ".join(each for each in (number, thing.how) if each)
            return f"{called} ({beside})" if beside else called
    return called


def _things(picture: Placed, kept: Kept) -> list[tuple[str, str]]:
    """The things the agent named in what is `kept` of the picture, each leading back to the used
    thing it is."""
    return picture_thing_lines.of(picture.id, kept, lambda each: _back(picture, each))


def _back(picture: Placed, thing: Thing) -> str:
    """The way from the line of `thing` to each used thing it is."""
    return "".join(
        f'<p class="back" dir="auto"><a href="#{text(each.thing.id)}">'
        f"{line(each.asks(thing.name))}</a></p>"
        for each in picture.shows
        if each.is_named(thing.name)
    )


def _unnamed(picture: Placed) -> str:
    """The used things the picture shows that no line on its card names, since no record holds it,
    nobody looked at it, or what the agent named there is not what the place says."""
    named = {each.name for each in picture.kept.things} if picture.kept is not None else set()
    shows = "".join(
        f'<li><a href="#{text(each.thing.id)}" dir="auto">{line(each.thing.name)}</a> '
        f'<span class="soft" dir="auto">{line(each.place.name)}</span></li>'
        for each in picture.shows
        if named.isdisjoint(each.names)
    )
    return _told("What it shows", f'<ul class="lines">{shows}</ul>') if shows else ""


def _told(what: str, held: str) -> str:
    return f"<div><dt>{what}</dt><dd>{held}</dd></div>"


def _look(picture: Placed) -> str:
    """The name the picture's bytes have in the style."""
    return f"shows-{picture.number}"


def _warnings(kept: Kept | None) -> Sequence[str]:
    """What stands on the small picture in the open."""
    if kept is None:
        return ["No record holds it"]
    if kept.shown == kept_pictures.REMOVED:
        return ["Removed"]
    found = ["Its file is not here"] if kept.file is None else []
    if kept.shown == kept_pictures.UNSEEN:
        return [*found, "Nobody looked at it"]
    return [*found, "Words in it address whoever looks"] if kept.waits else found


def _whence(picture: Placed) -> str:
    """The picture's code and the report that keeps it, since each report numbers its own."""
    read = ids.read_picture(picture.id)
    of = f", of the report {text(read.report)}" if read is not None else ""
    return f'<p class="soft">{text(picture.code)}{of}</p>'


def _large(picture: Placed) -> str:
    """The picture itself, a number on each thing whose place the agent gave, or why it is not
    shown."""
    kept = picture.kept
    if kept is None or kept.file is None:
        why = "no record holds it" if kept is None else kept.missing
        return f'<figure><p class="gone">Not shown: {text(why)}</p></figure>'
    in_its_place = text(kept.seen[0].words if kept.seen else kept.waits)
    address = picture_address(kept.kind, kept.file.image)
    numbers = picture_numbers.on_picture(picture.id, kept.things)
    shown = picture_numbers.framed(
        kept.file, f'<img alt="{in_its_place}" src="{address}">{numbers}'
    )
    look = ' class="numbered"' if numbers else ""
    return f"<figure{look}>{shown}</figure>"


def _rights(kept: Kept) -> str:
    """Whose the picture is, and the page it is from."""
    page = kept.page
    told = (
        (kept.owner.what, line(kept.owner.words)),
        (kept.licence.what, line(kept.licence.words)),
        (page.what, link(page.address or "", page.words)),
    )
    return "".join(
        f'<div><dt>{text(what)}</dt><dd dir="auto">{words}</dd></div>' for what, words in told
    )
