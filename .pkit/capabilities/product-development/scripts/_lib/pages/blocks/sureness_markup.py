"""How sure what a field place says is, as each page that shows some of it writes it (DEC-017
points 3 and 5): in words beside a statement, another name, a step of how pieces worked together or
a mark, quiet where it stands on a site, and plain to see where its sources disagree, no source
counts or its review goes against it; how many passages were not read for it; the person's why,
where they kept it against its review; and what they left out of a part, in the guide's words. None
of it says that something is true. Its look is `sureness_markup.css`."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from _lib.common.phrasing import count
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, text
from _lib.real_use.places import field_place_sureness
from _lib.real_use.places.field_place_kept import KeptAgainst, LeftOut
from _lib.real_use.places.field_place_review_lines import Beside
from _lib.real_use.places.field_place_sureness import Sure
from _lib.real_use.places.field_places import Marked

#: The look of each state that is no quiet one.
_LOOKS = {
    field_place_sureness.CONTESTED: "contested",
    field_place_sureness.DISAGREE: "doubt",
    field_place_sureness.NO_SOURCE: "doubt",
    field_place_sureness.NOT_REVIEWED: "open",
}


def of(beside: Beside, at: str) -> str:
    """How sure what lies `at` is, and how many passages were not read for it; empty on a page that
    asks nobody. Of a mark that holds, only the second is said, so what needs a look stands out."""
    if beside.sure is None:
        return ""
    sure = beside.sure(at)
    unread = count(sure.unread, "passage", "passages")
    told = [
        *([state(sure)] if sure.state != field_place_sureness.HELD else []),
        *(
            [f'<span class="sureness-markup-unread">{unread} not read</span>']
            if sure.unread
            else []
        ),
    ]
    return f'<span class="sureness-markup-of">{" ".join(told)}</span>' if told else ""


def state(sure: Sure) -> str:
    """The state of something, in words, by the look that state has."""
    look = _LOOKS.get(sure.state, "quiet")
    return f'<span class="sureness-markup-state sureness-markup-{look}">{line(sure.said)}</span>'


def whys(kept: Iterable[KeptAgainst]) -> str:
    """Why the person kept something its review went against, each with whose word it is."""
    return "".join(_entry("Why it was kept all the same", each.why, "", each) for each in kept)


def whys_folded(beside: Beside, part: str, said: Marked | str) -> str:
    """The same of a mark, or of a step of how pieces worked together, which open no passage: folded
    away, and empty where the person kept nothing so."""
    kept = beside.against(part, said)
    return page_base.fold("Why it was kept", whys(kept), quiet=True) if kept else ""


def left_out(beside: Beside, part: str) -> str:
    """What the person left out of the `part`, though its review found that this would mislead;
    empty where nothing was."""
    return left_out_of(beside, {part: "Left out here"})


def left_out_of(beside: Beside, heads: Mapping[str, str]) -> str:
    """The same of several parts, one under another, each under its own of `heads`."""
    found = "".join(
        f'<div class="sureness-markup-left-out">{_entry(head, each.words, each.why, each)}</div>'
        for part, head in heads.items()
        for each in beside.kept.left_out
        if each.part == part
    )
    return f'<div class="sureness-markup-all-left-out">{found}</div>' if found else ""


def _entry(head: str, words: str, why: str, given: KeptAgainst | LeftOut) -> str:
    """Words of the person's or the guide's under a short name, with why, where that is another's,
    and on whose word and since which day they stand."""
    reason = page_base.note(f"Why: {line(why)}") if why else ""
    day = given.moment.partition("T")[0]
    return (
        f'<div class="sureness-markup-entry"><b class="sureness-markup-head">{text(head)}</b>'
        f'<p dir="auto">{line(words)}</p>{reason}'
        f"{page_base.note(f'On the word of {text(given.by)}, {text(day)}')}</div>"
    )
