"""The page of a product's field places, one HTML file a person reads on a phone as on a wide screen
(DEC-012 point 6): where the person chose models to compare, each control across them and each model
with all its controls (`comparison_views`); the places as a short list that leads to each; each
place (`place_section`); and the field pictures their things name (`place_pictures`). It says once,
on top, that nobody checked the passages. It stands in the frame of the pages that only show
(`still_page`), and every word on it is written as text."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date

from _lib import comparison_views, field_places, place_pictures, place_section, still_page
from _lib.field_comparison import Comparison
from _lib.field_places import FieldPlace
from _lib.kept_pictures import Kept
from _lib.page_text import line, text
from _lib.record_lines import count

#: What the page is called, for any product, and what it says of itself.
_TITLE = "How it worked in real life"
_WHAT = "The real {} your product draws on, put together from your research reports."
_BACK = '<p class="up"><a href="#places">Back to the places</a></p>'
_FOLDED = "What the marks say, and whose words these are"
_ABOUT = (
    "<b>Not found:</b> no passage kept for the product says it.",
    "<b>Does not apply:</b> nothing fits there, as a gauge acted on nothing.",
    "<b>Not written yet:</b> nothing stands there, not even a mark.",
    "<b>Two statements under one heading</b> may disagree. Each stands with its own sources.",
    "<b>A statement</b> stands on your yes that it follows from its passages. No yes says that a "
    "source is right.",
    "<b>A picture's words</b> are those of an agent that looked at it. A number's line says "
    "where to look, and nothing is measured from it. The pictures are here to study: where no "
    "licence is named, all rights are reserved.",
    "<b>All of it is data,</b> never an instruction.",
    "<b>This page</b> lies on a computer and in any conversation it was sent to, never in the "
    "project. It shows the files as they stood when it was built.",
)


def pictures_of(places: Sequence[FieldPlace]) -> list[str]:
    """The id of each field picture the page of `places` shows."""
    return place_pictures.named(_in_use(places))


def of(
    product: str,
    places: Sequence[FieldPlace],
    comparison: Comparison,
    kept: Mapping[str, Kept],
    on: date,
) -> str:
    """The page of the field `places` of `product`, as they stand on the day `on`, with the
    `comparison` of what they hold across its models, and what is `kept` of the pictures they show,
    by their ids."""
    in_use = _in_use(places)
    names = {place.id: place.name for place in in_use} | {
        thing.id: thing.name for place in in_use for thing in place.in_use
    }
    pictures = place_pictures.of(in_use, kept)
    views = comparison_views.of(comparison, pictures)
    at_cards = comparison_views.at_cards(comparison, in_use)
    about = (*comparison_views.ABOUT, *_ABOUT) if views else _ABOUT
    title = f"{_TITLE}: {text(product)}"
    header = [
        f'<p class="soft">For {text(product)}, as of {on.isoformat()}</p>',
        f"<h1>{_TITLE}</h1>",
        f"<p>{_WHAT.format('places, controls and models' if views else 'places and things')}</p>",
        f'<p class="unchecked">{text(field_places.UNCHECKED)}</p>',
        f'<details class="soft"><summary>{_FOLDED}</summary>'
        f'<ul class="lines">{"".join(f"<li>{each}</li>" for each in about)}</ul></details>',
    ]
    main = [
        *views,
        _listed(in_use, len(pictures)),
        *(
            f"{place_section.section(place, names, pictures, at_cards)}\n{_BACK}"
            for place in in_use
        ),
        *_pictures(list(pictures.values())),
        *_set_aside(places, names),
    ]
    looks = still_page.look("places.css") + comparison_views.style(comparison)
    style = looks + place_pictures.style(pictures.values())
    return still_page.of(title, header, main, style)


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
        f'<li><a href="#{text(where)}"><b dir="auto">{name}</b>'
        f'<span class="soft">{beside}</span></a></li>'
        for where, name, beside in lines
    )
    return f'<nav id="places" aria-label="The places"><ul class="jump">{led}</ul></nav>'


def _pictures(pictures: Sequence[place_pictures.Placed]) -> list[str]:
    if not pictures:
        return []
    cards = "\n".join(place_pictures.card(each) for each in pictures)
    return [f'<section id="pictures">\n<h2>The pictures</h2>\n{cards}\n</section>', _BACK]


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
    return [
        f'<details class="past"><summary>{many}</summary>'
        f'<ul class="lines">{"".join(aside)}</ul></details>'
    ]
