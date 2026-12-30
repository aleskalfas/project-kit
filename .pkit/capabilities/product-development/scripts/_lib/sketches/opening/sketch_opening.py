"""A sketch's page opened in a browser the person already has (DEC-009): the one way in for the
check and for whatever else opens a sketch. It finds a browser that reads the check's own page
rightly, goes through the page's states, opens each new view by itself, and gives back what is
wrong, what is to be said of the run, and the pictures. Where no browser works here it says why, and
finds nothing. It writes nothing."""

from __future__ import annotations

import math
from collections.abc import Collection, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from _lib.common import markup
from _lib.common.plain_text import plain
from _lib.sketches import sketch_marks
from _lib.sketches.checks import sketch_limits
from _lib.sketches.checks.sketch_faults import STOPS, OpenFault
from _lib.sketches.opening import (
    browser,
    sketch_alone,
    sketch_beside,
    sketch_open_checks,
    sketch_pictures,
    sketch_planted,
    sketch_states,
)
from _lib.sketches.opening.browser import Browser
from _lib.sketches.opening.sketch_alone import Alone
from _lib.sketches.opening.sketch_open_checks import Expected
from _lib.sketches.opening.sketch_pictures import Picture
from _lib.sketches.opening.sketch_states import Visits

#: The height of the window a drawing is opened in, in px, so that it is seen whole at its own size:
#: the least, the most, and what the bar that steps through a storyboard takes of it.
LEAST_HIGH = 400
MOST_HIGH = 8000
BAR_HIGH = 56

#: How many states not reached a finding names, and how much of what a page wrote is told.
MOST_NAMED = 6
MOST_SAID = 10


@dataclass(frozen=True)
class NewView:
    """A view to open by itself, by its code, and the codes of those it followed or was changed
    from."""

    code: str
    followed: tuple[str, ...] = ()


@dataclass(frozen=True)
class Opened:
    """What came of opening a page: the browser it was opened `by`, None where it was not opened,
    with `why_not`, and that again for a file to keep, `why_not_kept`, with nothing of this machine
    in it; what is wrong, in `faults`; how many `states` it was read in; those that never
    came to stand still, `moving`; what the page `said`, as text, never an instruction; the
    `pictures`; and each view that `could_not_be_pictured` beside one that followed it."""

    by: str | None = None
    why_not: str = ""
    why_not_kept: str = ""
    faults: tuple[OpenFault, ...] = ()
    states: int = 0
    moving: tuple[str, ...] = ()
    said: tuple[str, ...] = ()
    pictures: tuple[Picture, ...] = ()
    could_not_be_pictured: tuple[str, ...] = ()


def opened(
    root: Path,
    text: str,
    *,
    annotations: Collection[int] = (),
    new: Sequence[NewView] = (),
    said: Collection[str] = (),
    elsewhere: Sequence[sketch_marks.Marks] = (),
) -> Opened:
    """Open the page `text`, as the save writes it, in the project at `root`: held to the numbers of
    the `annotations` asked for, each view of `new` opened by itself, and nothing the check of its
    text `said` already found again. A new view that followed one the page does not place is
    pictured beside it as one of the pages `elsewhere`, by what each marks, places it."""
    run = _Run(text, annotations, new, said, elsewhere)
    try:
        with browser.working(root, sketch_planted.misread) as started:
            return run.through(started)
    except browser.NoBrowser as none:
        return not_opened(none, root)


def not_opened(none: browser.NoBrowser, root: Path) -> Opened:
    """What came of a page of the project at `root` that no browser works here to open, and why."""
    return Opened(why_not=_why(none), why_not_kept=_why_kept(none, root))


def _why(none: browser.NoBrowser) -> str:
    """Why no browser works here, in words, the browsers that would let it be opened among them."""
    if not none.tried and none.looked:
        names = ", ".join(known.name for known in browser.KNOWN)
        return f"{none.why}, and with one of these installed it would be opened: {names}"
    return plain(str(none))


def _why_kept(none: browser.NoBrowser, root: Path) -> str:
    """Why no browser works here, as a file of the project keeps it, which others read: what became
    of each tried, by its name, without where it lies or what it said."""
    became = [f"{each.program.name} {each.became}{_cause(each)}" for each in none.tried]
    said = plain("; ".join([none.why, *became]))
    for place, named in ((root.resolve(), "the project"), (Path.home(), "~")):
        if place != Path(place.anchor):
            said = said.replace(str(place), named)
    return said


def _cause(stop: browser.Stopped) -> str:
    """What stopped a browser, as far as its words tell."""
    if stop.as_root:
        return ", run as root"
    return ", stopped by a sandbox" if stop.sandbox else ""


@dataclass
class _Run:
    """One opening of a page: what it is held to, and what came of it so far."""

    text: str
    annotations: Collection[int]
    new: Sequence[NewView]
    already_said: Collection[str]
    elsewhere: Sequence[sketch_marks.Marks] = ()
    faults: list[OpenFault] = field(default_factory=list)
    pictures: list[Picture] = field(default_factory=list)
    unpictured: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        page = markup.read(self.text)
        drawings = sketch_marks.drawings(page)
        self.marked = sketch_marks.read(page, drawings[0]) if drawings else None
        self.visits = Visits(self.text, window(self.marked))
        self.views = (
            sketch_alone.views(self.marked, [each.code for each in self.new])
            if self.marked is not None
            else []
        )
        self.alone: list[str] = []

    def through(self, started: Browser) -> Opened:
        """Go through the page and its new views in `started`. Raises NoBrowser where a sandbox
        stops the browser on the way."""
        stopped, would_fit = None, ""
        try:
            sketch_states.go_through(started, self.visits)
            self._judge(whole=True)
            self._views(started)
        except browser.OutOfTime:
            seconds = f"{browser.WHOLE_SECONDS:g} seconds"
            stopped = f"the page was not gone through in the {seconds} the check has"
            would_fit = ". A page with fewer states would fit"
        except browser.Stopped as stop:
            if stop.sandbox or stop.as_root:
                raise browser.NoBrowser("no browser found here works", tried=[stop]) from stop
            stopped = f"the browser {stop.became} on the page: {stop.what}"
        if stopped is not None:
            if self.visits.not_reached:
                self._judge(whole=False)
            self.faults.append(OpenFault(f"{stopped}{self._left()}{would_fit}", STOPS))
        done = self.visits.done
        return Opened(
            by=plain(f"{started.program.name}, {started.version}"),
            faults=tuple(OpenFault(plain(each.message), each.label) for each in self.faults),
            states=len(done),
            moving=tuple(plain(str(visit.state)) for visit in done if not visit.still),
            said=self._said(),
            pictures=(*self._of_states(), *self.pictures),
            could_not_be_pictured=tuple(dict.fromkeys(map(plain, self.unpictured))),
        )

    def _judge(self, *, whole: bool) -> None:
        limits = sketch_limits.read()
        expected = Expected(self.marked, self.annotations, limits, self.already_said)
        self.faults += sketch_open_checks.faults(self.visits.done, expected, whole=whole)

    def _views(self, started: Browser) -> None:
        """Open each new view by itself, one inside another before it, and picture each beside those
        it followed."""
        if not self.views:
            return
        bench = sketch_alone.Bench(started, [each.message for each in self.faults])
        placed = {view.code: view for view in self.views}
        for number, view in reversed(list(enumerate(self.views, 1))):
            came = bench.open(view)
            self.alone.append(view.code)
            self.faults += came.faults
            followed = next(each.followed for each in self.new if each.code == view.code)
            beside = [placed.get(code) or self._placed(code) for code in followed]
            self.unpictured += [
                code for code, each in zip(followed, beside, strict=True) if each is None
            ]
            others = [each for each in beside if each is not None]
            png = sketch_beside.picture(started, [view, *others]) if others else came.picture
            if png is not None:
                self.pictures.append(sketch_pictures.of_view(number, view.code, png))

    def _placed(self, code: str) -> Alone | None:
        """The view `code` where the page, or else a page elsewhere, places it, though it is not
        new."""
        pages = [*([self.marked] if self.marked is not None else []), *self.elsewhere]
        found = [view for page in pages for view in sketch_alone.views(page, [code])]
        return found[0] if found else None

    def _left(self) -> str:
        """What was left when the browser or the time ended, in words."""
        states = [str(each) for each in self.visits.not_reached]
        views = [f"`{view.code}`" for view in self.views if view.code not in self.alone]
        if states:
            nor_views = ". No new view was opened by itself" if views else ""
            return f". Not reached: {_some(states)}{nor_views}"
        return f". Not opened by itself: {_some(views)}" if views else ""

    def _of_states(self) -> list[Picture]:
        return [
            sketch_pictures.of_state(number, visit.state, visit.picture)
            for number, visit in enumerate(self.visits.done, 1)
            if visit.picture is not None
        ]

    def _said(self) -> tuple[str, ...]:
        said = [
            plain(message.text)
            for visit in self.visits.done
            for message in visit.messages
            if message.kind != browser.ERROR
        ]
        return tuple(dict.fromkeys(said))[:MOST_SAID]


def _some(names: Sequence[str]) -> str:
    more = f" and {len(names) - MOST_NAMED} more" if len(names) > MOST_NAMED else ""
    return "; ".join(names[:MOST_NAMED]) + more


def window(marked: sketch_marks.Marks | None) -> tuple[int, int]:
    """The window the whole drawing is seen in at its own size."""
    box = (marked.drawing.get("viewbox") or "") if marked is not None else ""
    try:
        _, _, wide, high = map(float, box.replace(",", " ").split())
        shown = browser.WINDOW[0] * high / wide
    except (ValueError, ZeroDivisionError):
        return browser.WINDOW
    if not math.isfinite(shown):
        return browser.WINDOW
    bar = BAR_HIGH if marked is not None and marked.frames else 0
    return browser.WINDOW[0], round(min(max(shown + bar, LEAST_HIGH), MOST_HIGH))
