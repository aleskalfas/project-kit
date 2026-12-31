"""The view of the page of all pictures by used thing (DEC-010 point 10): the list of the things
field places name in the pictures, each leading to its pictures from every report. A picture stands
on the page once, so a chosen thing shows the topics with its own pictures alone, by the class each
part that holds one of them carries."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence

from _lib.application.pictured_things import PicturedThing
from _lib.common.phrasing import count
from _lib.pages.all_pictures import page_choices
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line

_VIEW = "all-pictures-things"


class ThingClasses:
    """The classes by which the style tells which used things a part of the page holds a picture
    of."""

    def __init__(self, things: Sequence[PicturedThing]) -> None:
        shown: dict[str, list[int]] = {}
        for number, thing in enumerate(things, 1):
            for label in thing.pictures:
                shown.setdefault(label, []).append(number)
        self._shown: Mapping[str, Sequence[int]] = shown

    def of(self, labels: Collection[str]) -> str:
        """The classes of a part that holds the pictures `labels`."""
        held = sorted({number for label in labels for number in self._shown.get(label, ())})
        return "".join(f" {_shows(number)}" for number in held)


def section(things: Sequence[PicturedThing]) -> str:
    """The menu's entry for the `things`, and the list it opens."""
    many = _note(count(len(things), "thing", "things"))
    entry = page_choices.entry(
        _VIEW, "By thing", "Each thing people used, with its pictures from every report", many
    )
    listed = "".join(_thing(number, each) for number, each in enumerate(things, 1))
    return (
        f'<li class="all-pictures-by-thing">{page_choices.view(_VIEW)}{entry}'
        f'<div class="all-pictures-held"><div class="all-pictures-list-head">'
        f"{page_choices.back(page_choices.MENU, 'All topics')}<h2>By thing</h2>"
        f"{page_base.note('The things the field places name in these pictures.')}</div>"
        f'<ul class="all-pictures-things">{listed}</ul></div></li>'
    )


def style(things: Sequence[PicturedThing]) -> str:
    """The style that leaves a chosen thing's own pictures alone on the page, while nothing is
    searched for."""
    return "".join(
        f".all-pictures-views:not(.all-pictures-finding):has(#{_name(number)}:checked) "
        f".all-pictures-part:not(.{_shows(number)}){{display:none}}\n"
        for number, _ in enumerate(things, 1)
    )


def _thing(number: int, thing: PicturedThing) -> str:
    name, title = _name(number), line(thing.name)
    pictures = count(len(thing.pictures), "picture", "pictures")
    reports = count(thing.reports, "report", "reports")
    entry = page_choices.entry(name, title, line(thing.place), _note(pictures))
    other = (
        page_base.note(f"Also called {', '.join(map(line, thing.other_names))}")
        if thing.other_names
        else ""
    )
    return (
        f'<li class="all-pictures-thing">{page_choices.view(name)}{entry}'
        f'<div class="all-pictures-held">{page_choices.back(_VIEW, "All things")}'
        f'<h2 dir="auto">{title}</h2>{page_base.note(line(thing.place))}{other}'
        f"{page_base.note(f'{pictures} from {reports}')}</div></li>"
    )


def _note(words: str) -> str:
    return page_base.note(words, "span")


def _name(number: int) -> str:
    """The name of the view of the thing `number`."""
    return f"all-pictures-thing-{number}"


def _shows(number: int) -> str:
    return f"all-pictures-shows-{number}"
