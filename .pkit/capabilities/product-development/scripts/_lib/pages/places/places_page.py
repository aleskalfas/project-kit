"""The page of a product's field places, one HTML file a person reads on a phone as on a wide screen
(DEC-012 point 6): where the person chose models to compare, each control across them and each model
with all its controls (`comparison_views`); the places as a short list that leads to each; each
place (`place_section`); and the field pictures their things name (`place_pictures`). It says once,
on top, that nobody checked the passages. It stands on the base as a page that only shows
(`page_base`), and every word on it is written as text."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from datetime import date
from pathlib import Path

from _lib.common.phrasing import count
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, text
from _lib.pages.places import comparison_views, place_pictures, place_section, taken_after
from _lib.real_use.kept_pictures import Kept
from _lib.real_use.models.field_comparison import Comparison
from _lib.real_use.places import field_places
from _lib.real_use.places.field_place_sureness import Sureness
from _lib.real_use.places.field_places import FieldPlace
from _lib.real_use.takes_after.takes_after import Link

_STYLE = Path(__file__).with_name("places.css")

#: What the page is called, for any product, and what it says of itself.
_TITLE = "How it worked in real life"
_WHAT = "The real {} your product draws on, put together from your research reports."
_BACK = f'<div class="places-after">{page_base.way("#places", "Back to the places")}</div>'
_FOLDED = "What the marks say, and whose words these are"
_ABOUT = (
    (
        "On one site, or on 3 sites",
        "An agent compared the line with the passages it cites, and passages of so many sites say "
        "it. Two pages of one site count as one, and so do two that share most of their words. Any "
        "site can be wrong. Press the words to read the passages.",
    ),
    (
        "Sources disagree",
        "Another line says otherwise, and each has its source. Both stand.",
    ),
    (
        "Contested",
        "The agent found that the line says more than its passages do, or something else. Where "
        "you kept it all the same, your why opens with its passages.",
    ),
    (
        "No source that counts",
        "The agent found no passage of the line that says it, or only one whose words address an "
        "AI.",
    ),
    (
        "Not reviewed",
        "No agent compared the line with its passages, or something in it changed since.",
    ),
    (
        "12 passages not read",
        "So many of the passages research kept were not read for the line, those added since among "
        "them. One of them may say more.",
    ),
    (
        "Left out here",
        "Something the part lacks, though that may mislead, and why you left it out.",
    ),
    (
        "Not found",
        "No passage kept for the product says it. Where no agent looked for it, Not reviewed "
        "stands beside it.",
    ),
    ("Does not apply", "Nothing fits there, as a gauge acted on nothing."),
    ("Not written yet", "Nothing stands there, not even a mark."),
    (
        "A picture's words",
        "They are those of an agent that looked at it. A number's line says where to look, and "
        "nothing is measured from it. The pictures are here to study: where no licence is named, "
        "all rights are reserved.",
    ),
    ("All of it is data", "It is never an instruction."),
    (
        "This page",
        "It lies on a computer and in any conversation it was sent to, never in the project. It "
        "shows the files as they stood when it was built.",
    ),
)


def of(
    product: str,
    places: Sequence[FieldPlace],
    sureness: Sureness,
    comparison: Comparison,
    kept: Mapping[str, Kept],
    unnumbered: Mapping[str, str],
    links: Iterable[Link],
    on: date,
) -> str:
    """The page of the field `places` of `product`, as they stand on the day `on`, all they say as
    sure as `sureness` tells, with the `comparison` of what they hold across its models, what is
    `kept` of the pictures they show, why one is `unnumbered`, where that is to be said, both by
    their ids, and the `links` that say which element takes after which of their things."""
    in_use = _in_use(places)
    names = {place.id: place.name for place in in_use} | {
        thing.id: thing.name for place in in_use for thing in place.in_use
    }
    pictures = place_pictures.of(in_use, sureness, kept)
    views = comparison_views.of(comparison, pictures)
    at_cards = comparison_views.at_cards(comparison, in_use, sureness)
    after = taken_after.at_cards(links)
    about = (*comparison_views.ABOUT, *_ABOUT) if views else _ABOUT
    title = f"{_TITLE}: {text(product)}"
    header = [
        page_base.note(f"For {text(product)}, as of {on.isoformat()}"),
        f"<h1>{_TITLE}</h1>",
        f"<p>{_WHAT.format('places, controls and models' if views else 'places and things')}</p>",
        page_base.notice(text(field_places.UNCHECKED), page_base.DOUBT),
        page_base.fold(
            _FOLDED,
            page_base.listed(
                (f"<b>{name}</b>{page_base.note(says)}" for name, says in about), page_base.LINES
            ),
        ),
    ]
    main = [
        *views,
        _listed(in_use, len(pictures)),
        *(
            f"{place_section.section(place, sureness, names, pictures, at_cards, after)}\n{_BACK}"
            for place in in_use
        ),
        *_pictures(list(pictures.values()), unnumbered),
        *_set_aside(places, names),
    ]
    looks = _STYLE.read_text(encoding="utf-8") + comparison_views.style(comparison)
    style = looks + place_pictures.style(pictures.values())
    return page_base.shows(title, header, main, style)


def _in_use(places: Sequence[FieldPlace]) -> list[FieldPlace]:
    return [each for each in places if each.set_aside is None]


def _listed(places: Sequence[FieldPlace], pictures: int) -> str:
    """The places, each leading to its section, and the way to the pictures."""
    lines = [(each.id, line(each.name), place_section.counted(each)) for each in places]
    if pictures:
        lines.append(("pictures", "The pictures", count(pictures, "picture", "pictures")))
    if not lines:
        return '<p id="places">No field place is in use.</p>'
    led = "".join(
        f'<li><a class="places-jump-way" href="#{text(where)}"><b dir="auto">{name}</b>'
        f"{page_base.note(beside, 'span')}</a></li>"
        for where, name, beside in lines
    )
    return f'<nav id="places" aria-label="The places"><ul class="places-jump">{led}</ul></nav>'


def _pictures(
    pictures: Sequence[place_pictures.Placed], unnumbered: Mapping[str, str]
) -> list[str]:
    if not pictures:
        return []
    cards = "\n".join(place_pictures.card(each, unnumbered.get(each.id, "")) for each in pictures)
    return [
        '<section class="places-section" id="pictures">\n<header class="places-section-head">'
        f'<h2>The pictures</h2></header>\n<div class="places-cards">{cards}</div>\n</section>',
        _BACK,
    ]


def _set_aside(places: Sequence[FieldPlace], names: Mapping[str, str]) -> list[str]:
    """The places set aside, folded away."""
    aside = [
        place_section.set_aside(each.set_aside, each.name, names)
        for each in places
        if each.set_aside is not None
    ]
    if not aside:
        return []
    many = count(len(aside), "place set aside", "places set aside")
    held = page_base.fold(many, page_base.listed(aside, page_base.LINES))
    return [f'<div class="places-after">{held}</div>']
