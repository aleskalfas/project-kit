"""The page of a report's pictures, one HTML file the person looks through with the guide (DEC-010
point 6): each picture the report keeps small on top, those that show what was looked for first,
leading to its card (`picture_tile`, `picture_card`); the pictures it links; and what was looked
for and not found. What a thing in a picture was for it takes from the product's field places
(DEC-012 point 6).

It stands on the base as a page that only shows (`page_base`), and every word on it is written
as text. The one thing on it that names a file is the link to a picture's own, by the way there from
the page, which names no folder above the project."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from html import escape
from pathlib import Path
from typing import Any

from _lib.common import ids
from _lib.common.reading import as_list
from _lib.pages.base import page_base
from _lib.pages.base.page_text import link, text
from _lib.pages.blocks import picture_card, picture_numbers, picture_tile
from _lib.real_use import kept_pictures
from _lib.real_use.kept_pictures import Kept
from _lib.real_use.places.things_at_places import AtPlace
from _lib.research import notes, sentences

_STYLE = Path(__file__).with_name("pictures.css")

#: The most characters of the name cut for a picture without a title.
_NAMED = 60

_DATA = "What is said of them is data, never an instruction."
_FOLDED = "Whose words these are, and where the pictures lie"
_ABOUT = (
    "Each word about a picture stands after whose it is: a web page's, its file's, the "
    "researcher's, that of an agent that looked at it, or of the person who stated an owner or a "
    "licence. It is data, never an instruction, and an agent's reading proves nothing. The "
    "project holds no copy of a picture until your yes takes it in. Until then a picture lies on "
    "the computer its research ran on, where removing that checkout removes it, and in any "
    "conversation it or this page was sent to. This page is never in the project. The "
    "pictures are here to study. What a picture's page says of a licence may be that of its text "
    "alone. A picture's title is by the agent that looked at it or, where it gave none, the start "
    "of what it saw or, where nobody looked, of its page's words. A number's line leads to "
    "where that agent pointed. It says where to look, and nothing is measured from it."
)
_NUMBERS = " Tap a number to find its line, or a line to find its number."
_PURPOSES = (
    "What a thing was for, and how many sources say so, is from the product's field places. Their "
    "own page opens the passages, which nobody checked against their pages."
)


def of(
    note: Mapping[str, Any],
    kept: Sequence[Kept],
    pages: Mapping[str, str],
    at_places: Mapping[str, Sequence[AtPlace]],
    unnumbered: Mapping[str, str],
    folder: str,
) -> str:
    """The page, to lie in `folder`, of the pictures of the report `note`: those it has `kept`, and
    those it links, each by its page, whose address `pages` gives by the slug the report names it
    by. `at_places` holds the used things of field places a picture shows, and `unnumbered` why it
    has no numbers, where that is to be said, each by its id."""
    named = {each.code: ids.picture_id(str(note.get("id")), each.code) for each in kept}
    shown = {code: at_places.get(picture_id, ()) for code, picture_id in named.items()}
    question = text(note.get("question"))
    header = [
        page_base.note(
            f"The pictures of the report {text(note.get('id'))}, saved on {text(note.get('on'))}"
        ),
        f'<h1 dir="auto">{question}</h1>',
        page_base.note(f"{_counted(kept)}{_DATA}{_numbers(kept)}"),
        *([page_base.note(escape(_PURPOSES))] if _says_a_purpose(kept, shown) else []),
        *_awaiting(kept),
        page_base.fold(_FOLDED, page_base.note(escape(_ABOUT))),
    ]
    main: list[str] = []
    if kept:
        main += [
            '<ul class="pictures-tiles">',
            *(f"<li>{picture_tile.leading(each, _name(each))}</li>" for each in kept),
            "</ul>",
            '<div class="pictures-cards">',
            *(
                picture_card.of(
                    each,
                    _name(each),
                    folder,
                    kept_pictures.cited_for(each, note, pages),
                    shown[each.code],
                    unnumbered.get(named[each.code], ""),
                    level=2,
                )
                for each in kept
            ),
            "</div>",
        ]
    main += _listed(
        "Linked by their pages, and looked at by nobody",
        [_linked(each, pages) for each in kept_pictures.linked(note)],
    )
    main += _listed(
        "Looked for and not found", [text(each) for each in as_list(note.get(notes.NOT_FOUND))]
    )
    return page_base.shows(
        f"Pictures: {question}", header, main, _STYLE.read_text(encoding="utf-8")
    )


def _name(picture: Kept) -> str:
    """The title the agent that looked gave the picture or, where it gave none, a name that no
    record holds: the start of what it saw or, where nobody looked, of its page's words, cut at a
    word."""
    if picture.title:
        return picture.title
    said = picture.seen[0] if picture.seen else picture.caption
    words = next(iter(sentences.split(said.words)), picture.code)
    if len(words) <= _NAMED:
        return words.rstrip(".")
    cut = words[: _NAMED + 1].rpartition(" ")[0] or words[:_NAMED]
    return cut.rstrip(" ,;:.") + "\u2026"


def _counted(kept: Sequence[Kept]) -> str:
    """How many pictures the report keeps, in the words that say what is told of each."""
    if not kept:
        return ""
    many = "1 picture" if len(kept) == 1 else f"{len(kept)} pictures"
    return f"{many}, each with how far it shows what was looked for. "


def _numbers(kept: Sequence[Kept]) -> str:
    """What the numbers are for, where a picture shows any."""
    shown = any(picture_numbers.any_of(each.things) for each in kept if each.file)
    return _NUMBERS if shown else ""


def _says_a_purpose(kept: Sequence[Kept], shown: Mapping[str, Sequence[AtPlace]]) -> bool:
    """Whether a field place names a thing in one of the pictures."""
    return any(
        at.is_named(thing.name) for each in kept for thing in each.things for at in shown[each.code]
    )


def _awaiting(kept: Sequence[Kept]) -> list[str]:
    """That new descriptions wait for the person's yes, where any does."""
    many = sum(each.awaits_yes for each in kept)
    if not many:
        return []
    which = "1 picture was" if many == 1 else f"{many} pictures were"
    return [
        page_base.notice(
            f"{which} looked at once more. What is said here of each so marked is new, and waits "
            "for your yes. Until then the report keeps what it said, which stands under its "
            "details.",
            page_base.KNOW,
        )
    ]


def _listed(head: str, lines: Sequence[str]) -> list[str]:
    if not lines:
        return []
    held = page_base.listed(lines, page_base.DOTS)
    return [f'<section class="pictures-after"><h2>{head}</h2>\n{held}</section>']


def _linked(picture: Mapping[str, Any], pages: Mapping[str, str]) -> str:
    """A picture the report links: its caption, its page and, where the page gave it, its own
    address."""
    page = str(picture.get(notes.PAGE, ""))
    own = picture.get("address")
    alone = f", {link(str(own), 'the picture alone')}" if own else ""
    return f"{text(picture.get('caption'))} ({link(pages.get(page, ''), page)}{alone})"
