"""The field pictures on the page of a product's field places (DEC-012 point 6): small beside each
used thing it shows, leading to its card; and its card, once on the page however many things it
shows, with its owner, its licence and any warning, leading back to each of them. One that was
removed, or whose file is not in this checkout, says so on both.

A picture may show many things, and a page is sent to a phone, so each picture's bytes stand on the
page twice at the most: in the style, which every small one takes them from, and in its card."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from _lib import ids, kept_pictures
from _lib.field_places import FieldPlace, Shown, UsedThing
from _lib.kept_pictures import Kept
from _lib.page_text import line, link, picture_address, text


@dataclass(frozen=True)
class Placed:
    """A field picture on the page: its id, its place among the page's pictures, what is kept of it,
    None where no record holds it, and each used thing it shows, with the field place of each."""

    id: str
    number: int
    kept: Kept | None
    shows: tuple[tuple[UsedThing, FieldPlace], ...]

    @property
    def code(self) -> str:
        read = ids.read_picture(self.id)
        return read.code if read is not None else self.id


def named(places: Iterable[FieldPlace]) -> list[str]:
    """The id of each picture the used things of `places` name, once each, in the page's order."""
    return list(_shows(places))


def of(places: Iterable[FieldPlace], kept: Mapping[str, Kept]) -> dict[str, Placed]:
    """Each picture the used things of `places` name, by its id, with what `kept` holds of it."""
    return {
        picture: Placed(picture, number, kept.get(picture), tuple(shows))
        for number, (picture, shows) in enumerate(_shows(places).items(), 1)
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
    called = ", ".join(text(each) for each in shown.things)
    warned = "".join(f'<span class="state warn">{each}</span>' for each in _warnings(picture.kept))
    return (
        f'<li><a class="small" href="#{text(picture.id)}">{image}<span class="about">'
        f"<b>See {text(picture.code)}</b>"
        f'<span class="soft" dir="auto">An agent named there: {called}</span>'
        f"{warned}</span></a></li>"
    )


def card(picture: Placed) -> str:
    """The card of the picture, with the way back to each used thing it shows."""
    shows = "".join(
        f'<li><a href="#{text(thing.id)}" dir="auto">{line(thing.name)}</a> '
        f'<span class="soft" dir="auto">{line(place.name)}</span></li>'
        for thing, place in picture.shows
    )
    kept = picture.kept
    waits = f'<p class="waits" dir="auto">{line(kept.waits)}</p>' if kept and kept.waits else ""
    return (
        f'<article class="picture" id="{text(picture.id)}">\n'
        f"<header><h3>{text(picture.code)}</h3>{_report(picture.id)}{waits}</header>\n"
        f"{_large(kept)}\n"
        f'<dl><div><dt>What it shows</dt><dd><ul class="lines">{shows}</ul></dd></div>'
        f"{_rights(kept) if kept is not None else ''}</dl>\n</article>"
    )


def _shows(places: Iterable[FieldPlace]) -> dict[str, list[tuple[UsedThing, FieldPlace]]]:
    found: dict[str, list[tuple[UsedThing, FieldPlace]]] = {}
    for place in places:
        for thing in place.in_use:
            for shown in thing.pictures.holds:
                shows = found.setdefault(shown.picture, [])
                if (thing, place) not in shows:
                    shows.append((thing, place))
    return found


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


def _report(picture_id: str) -> str:
    """Which report keeps the picture, since each report numbers its own."""
    read = ids.read_picture(picture_id)
    return f'<p class="soft">Of the report {text(read.report)}</p>' if read is not None else ""


def _large(kept: Kept | None) -> str:
    """The picture itself, or why it is not shown."""
    if kept is None or kept.file is None:
        why = "no record holds it" if kept is None else kept.missing
        return f'<figure><p class="gone">Not shown: {text(why)}</p></figure>'
    in_its_place = text(kept.seen[0].words if kept.seen else kept.waits)
    address = picture_address(kept.kind, kept.file.image)
    return f'<figure><img alt="{in_its_place}" src="{address}"></figure>'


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
