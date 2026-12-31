"""The explorations on the page of all pictures, which it calls topics (DEC-010 point 10): each an
entry of the menu that opens its reports, in groups by the model they asked about, each report
folded; and in a report its pictures, small, each followed by its card, which stands right under its
row once it is opened."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace

from _lib.application import all_pictures, pictured_things
from _lib.application.all_pictures import Exploration, Group, Picture, Report
from _lib.application.page_copies import Copied
from _lib.common.phrasing import count
from _lib.pages.all_pictures import page_choices
from _lib.pages.all_pictures.pictures_by_thing import ThingClasses
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, text
from _lib.pages.blocks import picture_card, picture_tile
from _lib.real_use.kept_pictures import Kept

#: What stands between two of the words a picture is looked for by.
_BETWEEN = " | "

_LIES = {
    all_pictures.IN_PROJECT: "In the project, and on the computer.",
    all_pictures.ON_COMPUTER: "On the computer alone, not in the project.",
    all_pictures.NOT_HERE: "Not here, as its place below says.",
}


class PictureTopics:
    """What writes the topics of one page, which lies in `folder`: its pictures' `copies`, by their
    labels, the classes of its used `things`, and the number of each of its `models`, by its
    name."""

    def __init__(
        self,
        copies: Mapping[str, Copied],
        things: ThingClasses,
        models: Mapping[str, int],
        folder: str,
    ) -> None:
        self._copies = copies
        self._things = things
        self._models = models
        self._folder = folder

    def of(self, topic: Exploration, *, alone: bool) -> str:
        """The `topic` as an entry of the menu, with all it opens; one that stands `alone` on the
        page is open from the start, with no menu to go back to."""
        name = f"all-pictures-topic-{topic.number}"
        title, sentence = line(topic.short_name), line(topic.sentence)
        pictures = [each.label for each in topic.pictures]
        many = _many(len(pictures), len(list(topic.reports)))
        entry = page_choices.entry(name, title, sentence, page_base.note(many, "span"))
        head = (
            f"<h2>{title}</h2>"
            + (f'<p dir="auto">{sentence}</p>' if alone else "")
            + '<div class="all-pictures-topic-many">'
            + page_base.note(f"{many}. Tap a report to see its pictures.")
            + "</div>"
        )
        back = "" if alone else page_choices.back(page_choices.MENU, "All topics")
        groups = "".join(
            self._group(topic, each, headed=len(topic.groups) > 1) for each in topic.groups
        )
        return (
            f'<li class="all-pictures-topic all-pictures-part{self._things.of(pictures)}" '
            f'data-topic="{topic.number}">{page_choices.view(name, first=alone)}'
            f'{"" if alone else entry}<section class="all-pictures-held">{back}{head}{groups}'
            "</section></li>"
        )

    def _group(self, topic: Exploration, group: Group, *, headed: bool) -> str:
        reports = "".join(self._report(topic, each) for each in group.reports)
        if not headed:
            return reports
        about = "about it" if group.model else "about no one model"
        pictures = sum(len(each.pictures) for each in group.reports)
        asked = f"{_many(pictures, len(group.reports))} that asked {about}"
        return (
            '<div class="all-pictures-group"><h3 class="all-pictures-group-name" dir="auto">'
            f"{line(group.model or 'In general')}</h3>{page_base.note(asked)}</div>{reports}"
        )

    def _report(self, topic: Exploration, report: Report) -> str:
        """The report folded, and its pictures beside the fold, not in it, so that the style can
        show them with the fold closed, as where a used thing is chosen."""
        title = line(report.short_name)
        many = page_base.note(count(len(report.pictures), "picture", "pictures"), "span")
        pictures = "".join(self._picture(each) for each in report.pictures)
        held = self._things.of([each.label for each in report.pictures])
        return (
            f'<div class="all-pictures-report all-pictures-part{held}" '
            f'data-report="{topic.number}-{report.number}"><details class="all-pictures-fold">'
            '<summary class="all-pictures-fold-says">'
            f'<b class="all-pictures-report-name" dir="auto">{title}</b>'
            f'<span class="all-pictures-asks" dir="auto">{line(report.question)}</span>'
            f'<span class="all-pictures-asks">{many}</span></summary></details>'
            '<div class="all-pictures-shown"><p class="all-pictures-of-report">'
            f'<b dir="auto">{title}</b> <span class="all-pictures-of-many"></span></p>'
            f'<ul class="all-pictures-grid">{pictures}</ul></div></div>'
        )

    def _picture(self, picture: Picture) -> str:
        """The picture small, with what the script finds it by, and its card."""
        copied, label = self._copies[picture.label], picture.label
        small, opened = (replace(each, code=label) for each in (copied.small, copied.opened))
        held = f"all-pictures-part{self._things.of([label])}"
        words = text(_BETWEEN.join(pictured_things.searched_by(picture)))
        of = picture.kept.of
        models = " ".join(str(self._models[each]) for each in of.names) if of is not None else ""
        shows = f' data-models="{models}"' if models else ""
        return (
            f'<li class="all-pictures-tile {held}" data-shown="{picture.kept.shown}"{shows} '
            f'data-words="{words}">{page_choices.picture(label)}'
            f"{picture_tile.opening(small, picture.short_name, page_choices.opens(label))}</li>"
            f'<li class="all-pictures-large {held}"><div class="all-pictures-bar"><b>{label}</b>'
            f'<label class="all-pictures-press" for="{page_choices.NO_PICTURE}">Close the picture'
            f"</label></div>{self._card(picture, opened)}</li>"
        )

    def _card(self, picture: Picture, opened: Kept) -> str:
        title = picture.kept.title
        whole = f'<p dir="auto">{line(title)}</p>' if title and title != picture.short_name else ""
        return picture_card.of(
            opened,
            picture.short_name,
            self._folder,
            picture.cited,
            picture.at_places,
            picture.unnumbered,
            level=3,
            under=whole + page_base.note(_LIES[picture.lies]),
            smaller=opened.file is not picture.kept.file,
            listed=True,
        )


def _many(pictures: int, reports: int) -> str:
    return f"{count(pictures, 'picture', 'pictures')} in {count(reports, 'report', 'reports')}"


def models_of(topics: Sequence[Exploration]) -> dict[str, int]:
    """The number of each model a picture of `topics` is said to show, by its name, in the order of
    their names."""
    named = {
        name
        for topic in topics
        for picture in topic.pictures
        if picture.kept.of is not None
        for name in picture.kept.of.names
    }
    return {name: number for number, name in enumerate(sorted(named, key=str.casefold), 1)}
