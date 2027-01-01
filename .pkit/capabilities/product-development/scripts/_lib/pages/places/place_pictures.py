"""The field pictures on the page of a product's field places (DEC-012 point 6): small beside each
used thing it shows, or whole where that is compared across models, leading to its card; and its
card, once on the page however many things it shows, with the things in it, each after the number
the page of its report's pictures gives it, its owner, its licence and any warning, leading back to
each used thing. One that was removed, or whose file is not in this checkout, says so on each.

A picture may show many things, and a page is sent to a phone, so each picture's bytes stand on the
page twice at the most: in the style, which all but its card take them from, and in its card."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from _lib.common import ids
from _lib.common.plain_text import capital
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, link, picture_address, text
from _lib.pages.blocks import picture_frame, picture_numbers
from _lib.pictures import picture_things
from _lib.pictures.picture_things import Thing
from _lib.real_use import kept_pictures
from _lib.real_use.kept_pictures import Kept
from _lib.real_use.places import things_at_places
from _lib.real_use.places.field_place_sureness import Sureness
from _lib.real_use.places.field_places import FieldPlace, Shown
from _lib.real_use.places.things_at_places import AtPlace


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


def of(
    places: Iterable[FieldPlace], sureness: Sureness, kept: Mapping[str, Kept]
) -> dict[str, Placed]:
    """Each picture the used things of `places` name, by its id, with what `kept` holds of it. All
    the places say is as sure as `sureness` tells."""
    shown = things_at_places.by_picture(places, sureness)
    return {
        picture: Placed(picture, number, kept.get(picture), shows)
        for number, (picture, shows) in enumerate(shown.items(), 1)
    }


def style(pictures: Iterable[Placed]) -> str:
    """The style that gives each small picture its bytes."""
    return "".join(
        f".{_look(each)}{{background-image:url("
        f"{picture_address(each.kept.kind, each.kept.file.image)})}}\n"
        for each in pictures
        if each.kept is not None and each.kept.file is not None
    )


def small(picture: Placed, shown: Shown, whose: str = "", *, less: bool = False) -> str:
    """The picture small beside a used thing, with what the agent that looked named in it that is
    that thing, as `shown` says, and the markup that says `whose` it is, where that needs saying. It
    takes `less` room where models stand beside one another."""
    there = picture.kept is not None and picture.kept.file is not None
    image = (
        f'<span class="places-thumb {_look(picture)}"></span>'
        if there
        else '<span class="places-thumb places-thumb-none">Not shown</span>'
    )
    look = "places-small places-small-less" if less else "places-small"
    return (
        f'<a class="{look}" href="#{text(picture.id)}">{image}<span class="places-small-says">'
        f'<b class="places-small-title" dir="auto">See {text(picture.title)}</b>'
        f"{_named_there(picture, shown)}{_warned(picture)}{whose}</span></a>"
    )


def whole(picture: Placed, shown: Shown, what: str, whose: str = "") -> str:
    """The picture whole at the used thing named `what`, leading to its card, with what `small`
    says, and whose the picture is, folded away."""
    kept = picture.kept
    if kept is None or kept.file is None:
        why = text(picture_frame.why_not_shown(kept))
        image = f'<span class="places-figure-gone">Not shown: {why}</span>'
    else:
        ratio = f"{kept.file.width}/{kept.file.height}"
        image = (
            f'<span class="places-whole {_look(picture)}" role="img" '
            f'aria-label="{text(picture.title)}" style="--places-ratio:{ratio}"></span>'
        )
    rights = (
        page_base.fold("About this picture", page_base.facts(_rights(kept)))
        if kept is not None
        else ""
    )
    return (
        f'<figure class="places-figure"><a class="places-figure-way" href="#{text(picture.id)}">'
        f'{image}</a><figcaption class="places-figure-says">'
        f'<b dir="auto">{line(what)}</b><span dir="auto">{text(picture.title)}</span>'
        f"{_named_there(picture, shown)}{_warned(picture)}{whose}{rights}</figcaption></figure>"
    )


def card(picture: Placed, unnumbered: str) -> str:
    """The card of the picture, with the way back to each used thing it shows: from the line of what
    the agent named, or, where no line names it, from a list of its own. What is `unnumbered` says
    why it has no numbers, empty where nothing is to be said."""
    kept = picture.kept
    things = _things(picture, kept) if kept is not None else []
    told = [
        *(page_base.fact(f"{head}, by the agent that looked", held) for head, held in things),
        *_unnamed(picture),
        *(_rights(kept) if kept is not None else ()),
    ]
    return picture_frame.of(
        picture.id,
        kept,
        capital(picture.title),
        page_base.facts(told),
        level=3,
        unnumbered=unnumbered,
        under=_whence(picture),
    )


def _named_there(picture: Placed, shown: Shown) -> str:
    called = "; ".join(text(_called(picture.kept, each)) for each in shown.things)
    return page_base.note(f"An agent named there: {called}", "span")


def _warned(picture: Placed) -> str:
    return "".join(page_base.warning(each, "span") for each in _warnings(picture.kept))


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
    return picture_numbers.lists(picture.id, kept, lambda each: _back(picture, each))


def _back(picture: Placed, thing: Thing) -> str:
    """The way from the line of `thing` to each used thing it is."""
    return "".join(
        page_base.way(f"#{each.thing.id}", line(each.asks(thing.name)))
        for each in picture.shows
        if each.is_named(thing.name)
    )


def _unnamed(picture: Placed) -> list[str]:
    """The used things the picture shows that no line on its card names, since no record holds it,
    nobody looked at it, or what the agent named there is not what the place says."""
    named = {each.name for each in picture.kept.things} if picture.kept is not None else set()
    shows = [
        page_base.way(f"#{each.thing.id}", line(each.thing.name))
        + page_base.note(line(each.place.name))
        for each in picture.shows
        if named.isdisjoint(each.names)
    ]
    if not shows:
        return []
    return [page_base.fact("What it shows", page_base.listed(shows, page_base.LINES))]


def _look(picture: Placed) -> str:
    """The name the picture's bytes have in the style."""
    return f"places-shows-{picture.number}"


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
    return page_base.note(f"{text(picture.code)}{of}")


def _rights(kept: Kept) -> list[str]:
    """Which models the picture shows, where its product has any, whose it is, and the page it is
    from."""
    page = kept.page
    told = (
        *([(kept.models.what, line(kept.models.words))] if kept.models is not None else []),
        (kept.owner.what, line(kept.owner.words)),
        (kept.licence.what, line(kept.licence.words)),
        (page.what, link(page.address or "", page.words)),
    )
    return [page_base.fact(text(what), words) for what, words in told]
