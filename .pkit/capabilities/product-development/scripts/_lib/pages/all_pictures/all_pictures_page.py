"""The page of all of a product's pictures, or of one exploration's (DEC-010 point 10), one HTML
file a person opens on a phone as on a wide screen. It opens with the topics, as it calls the
explorations, and one stands open at a time (`picture_topics`), or the pictures of one used thing
(`pictures_by_thing`). A picture stands small until it is tapped, and then large right under its
row, with all that its report's page says of it.

It stands on the base as a page that finds (`page_base`): all of it opens without a script, by
fields a person ticks (`page_choices`), and the one script, `all_pictures.js`, searches, filters and
opens the picture a link names. Every word on it is written as text."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from html import escape
from pathlib import Path

from _lib.application import all_pictures
from _lib.application.all_pictures import AllPictures
from _lib.application.page_copies import Copied
from _lib.application.pictured_things import PicturedThing
from _lib.common.phrasing import count
from _lib.pages.all_pictures import page_choices, picture_finder, picture_topics, pictures_by_thing
from _lib.pages.base import page_base
from _lib.pages.base.page_text import text

_STYLE = Path(__file__).with_name("all_pictures.css")
_SCRIPT = Path(__file__).with_name("all_pictures.js")

_DATA = "What is said of them is data, never an instruction. They are here to study."
_FOLDED = "Whose words these are, and where the pictures lie"
_ABOUT = (
    "Each word about a picture stands after whose it is: a web page's, its file's, the "
    "researcher's, that of an agent that looked at it, or of the person who stated an owner, a "
    "licence or a model. An agent's reading proves nothing.",
    "A picture's short name is by the agent that looked at it or, where it gave none, cut from its "
    "title or from what is said of it.",
    "Tap a number beside a picture to find its line, or a line to find its number. Its thin line "
    "leads to where the agent pointed. It says where to look, and nothing is measured from it.",
    "What a thing was for, where a card says so, is from the product's field places. Their own "
    "page opens the passages, which nobody checked against their pages.",
    "The heading over a group of reports says what they asked about. Which model a picture shows "
    "stands on its card alone.",
    "A picture not yet in the project lies on the computer its research ran on, where removing "
    "that checkout removes it, and in any conversation it or this page was sent to. This page is "
    "never in the project.",
    "What a picture's page says of a licence may be that of its text alone.",
)


def of(
    name: str,
    found: AllPictures,
    things: Sequence[PicturedThing],
    copies: Mapping[str, Copied],
    folder: str,
) -> str:
    """The page, to lie in `folder`, of the pictures `found`, headed by the `name` of what they are
    all the pictures of: each as `copies` holds it, by its label, and the used `things` they
    show."""
    topics = found.explorations
    models = picture_topics.models_of(topics)
    alone = len(topics) == 1 and not things
    write = picture_topics.PictureTopics(
        copies, pictures_by_thing.ThingClasses(things), models, folder
    )
    entries = [write.of(each, alone=alone) for each in topics]
    if things:
        entries.append(pictures_by_thing.section(things))
    title = f"All pictures: {text(name)}"
    header = [
        f'<h1 dir="auto">{title}</h1>',
        page_base.note(f"{_counted(found)} {_DATA}"),
        page_base.fold(
            _FOLDED, page_base.listed([escape(each) for each in _ABOUT], page_base.DOTS), quiet=True
        ),
        picture_finder.without_script(),
        picture_finder.of(topics, models),
    ]
    main = [
        '<div class="all-pictures-views">',
        "" if alone else page_choices.view(page_choices.MENU, first=True),
        page_choices.no_picture(),
        '<ul class="all-pictures-topics">',
        *entries,
        "</ul>",
        "</div>",
    ]
    return page_base.finds(
        title,
        header,
        main,
        _SCRIPT.read_text(encoding="utf-8"),
        _STYLE.read_text(encoding="utf-8") + pictures_by_thing.style(things),
    )


def _counted(found: AllPictures) -> str:
    """How many pictures there are, and where they lie."""
    lying = Counter(each.lies for each in found.pictures)
    many = lying.total()
    kept = f"{count(many, 'picture', 'pictures')} your research kept."
    in_project, alone, missing = (
        lying[each]
        for each in (all_pictures.IN_PROJECT, all_pictures.ON_COMPUTER, all_pictures.NOT_HERE)
    )
    if many in (in_project, alone, missing):
        whole = "It is" if many == 1 else "All are"
        where = (
            "in the project"
            if in_project
            else "on the computer alone, not in the project"
            if alone
            else "not here, as the cards explain"
        )
        return f"{kept} {whole} {where}."
    parts = [
        f"{number} {where}"
        for number, where in (
            (in_project, "in the project"),
            (alone, "on the computer alone"),
            (missing, "not here, as their cards explain"),
        )
        if number
    ]
    return f"{kept} {', '.join(parts[:-1])} and {parts[-1]}."
