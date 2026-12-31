"""The search and the filters on the page of all pictures (DEC-010 point 10), which look through
every topic at once. Only the script works them, so they stand unseen until it runs, and until then
the page says that they do not work."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

from _lib.application.all_pictures import Exploration
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line
from _lib.real_use import kept_pictures

#: How a filter names each way a picture may show what was looked for.
_SHOWN = {
    "clearly": "Shows it clearly",
    "in-part": "Shows part of it",
    kept_pictures.UNSEEN: "Nobody looked at it",
    "not": "Does not show it",
}


def without_script() -> str:
    """That the search does not work, which the script takes away."""
    said = page_base.notice(
        "This viewer runs no script, so searching and filtering do not work in it. All else does.",
        page_base.DOUBT,
    )
    return f'<div class="all-pictures-no-script">{said}</div>'


def of(topics: Sequence[Exploration], models: Mapping[str, int]) -> str:
    """The search over `topics`, with the filters that have something to choose between: the models
    are those a picture is said to show, each by its number."""
    pictures = [picture for topic in topics for picture in topic.pictures]
    where = "all topics" if len(topics) > 1 else "the pictures"
    shown = {picture.kept.shown for picture in pictures}
    filters = (
        _filter("topic", "Topic", "All topics", _topics(topics)),
        _filter("report", "Report", "All reports", _reports(topics)),
        _filter(
            "shown",
            "How clearly it shows",
            "All of them",
            [(each, words) for each, words in _SHOWN.items() if each in shown],
        ),
        _filter(
            "models",
            "Model",
            "All models",
            [(str(number), line(name)) for name, number in models.items()],
            least=1,
        ),
    )
    some = "".join(filters)
    folded = page_base.fold("Filters", f'<div class="all-pictures-filters">{some}</div>', wide=True)
    such = line(pictures[0].short_name) if pictures else ""
    return (
        '<div class="all-pictures-finder" hidden><label class="all-pictures-field">'
        f"Search {where}: titles, things in the pictures, captions"
        f'<input class="all-pictures-input" type="search" autocomplete="off" '
        f'placeholder="such as: {such}"></label>'
        f"{folded if some else ''}"
        '<div class="all-pictures-answer"><p class="all-pictures-found" role="status"></p>'
        '<button class="all-pictures-input all-pictures-clear" type="button" hidden>Clear</button>'
        "</div></div>"
    )


def _topics(topics: Iterable[Exploration]) -> list[tuple[str, str]]:
    return [(str(each.number), line(each.short_name)) for each in topics]


def _reports(topics: Iterable[Exploration]) -> list[tuple[str, str]]:
    return [
        (f"{topic.number}-{each.number}", line(each.short_name))
        for topic in topics
        for each in topic.reports
    ]


def _filter(
    what: str, name: str, every: str, choices: Sequence[tuple[str, str]], least: int = 2
) -> str:
    """The filter by `what` a picture's place on the page says of it, named `name`; none where
    there are fewer `choices` than the `least` worth choosing between."""
    if len(choices) < least:
        return ""
    listed = "".join(f'<option value="{value}">{words}</option>' for value, words in choices)
    return (
        f'<label class="all-pictures-field">{name}<select class="all-pictures-input" '
        f'name="{what}" autocomplete="off"><option value="">{every}</option>{listed}</select>'
        "</label>"
    )
