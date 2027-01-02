"""One press of one candidate at one size, on a page opened afresh for it
([software-engineering:DEC-022-page-looked-at-in-browser] point 2).

1. **A fresh page.** The page opens in a tab of its own, whose browser context starts empty, so
   nothing an earlier press stored, such as local storage or a service worker, reaches it.
2. **The same candidate.** It is found again by its name, its link and its place among those
   that share both, never by its place in the page alone, and that element is kept while it
   stays on the page, so words the mouse changes on it do not lose it. Where it does not show
   at once, or lies wholly outside the window once scrolled to, as a bar moved off it does, it
   is waited for, as long as the first tab at the size had to draw it, as a page that reads its
   data first needs. Where it still does not, the page is scrolled down, a window at a time, as
   a page that adds, shows or unfolds a part once it is scrolled to needs. Where it is still
   not there, it is listed as gone, and where it is there but does not show, as hidden, as
   clipped where the boxes around it still clip it, or as outside the window where it still
   lies there.
3. **Checked first, at rest.** Scrolled into the window's middle, it is waited for to come to
   rest: the page's animations that end have ended and its box stays put over two readings, at
   most two seconds for each, as a bar that slides in or a card that fades up needs. It is then
   scrolled into the window's middle again, and waited for once more where that moved it, as a
   card that slides up by its own height needs. One that never stops moving, as one that sways
   without end, is checked where it then stands. Then it is pressed only where it shows, what
   the boxes around it leave of it is more than a pixel across and lies inside the window, and
   it is hit there. Where something else is hit, it is listed as hidden, fails as covered, or
   is listed as one the look could not tell shows (`look_page.place`). A further link to an
   address a press already took is only checked for cover.
4. **Pressed,** by a finger on a phone and a mouse on a computer, which first rests on it, so
   what its hover shows is in the picture before the press too. Just before the press, the
   point is checked to land on it still. Where it does not, it is waited for again, scrolled
   to again, and checked afresh, and where the point misses it again, it is listed as moving,
   never pressed.
5. **Compared.** The page after the scroll is compared with the page after the press, by what
   it holds and by the window's picture. A press that changed what it holds, or that changed
   the picture without scrolling, changed the page. A press that scrolled changed it too where
   putting the scroll back leaves the picture changed, as a link that shows a part by the `#`
   does. One that changed the page gets a picture of the window, and the layout is read again
   for text the press revealed.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from _lib import look_page as page
from _lib import look_report as rep
from _lib.browser import Browser, Tab

#: Seconds a press, or a scroll, is given to take effect before the page is read again.
AFTER_PRESS = 0.3
AFTER_SCROLL = 0.15

#: The most windows a page is scrolled down to find a candidate again.
WINDOWS_AT_MOST = 40

#: How many times a press is aimed at a candidate before it is listed as moving.
AIMS_AT_MOST = 2

#: What a script error or a dialog is heard as: the size, then what was happening.
ON_LOADING = "on loading"

#: Why a candidate the boxes around it clip is not pressed.
CLIPPED_TEXT = (
    "is clipped to a pixel across or less by a box around it, as a closed panel's content or a"
    " link kept out of sight until it has the focus is"
)

#: Why a candidate the press cannot be aimed at is not pressed.
MOVING_TEXT = "kept moving away from where it was found, so no press could be aimed at it"


@dataclass
class Presser:
    """What each press at one size shares: the browser, the page's address, where pictures go,
    the report they go in, the links already pressed, each span of text found running off a
    side, by its text and side, and the seconds the first tab at the size had, from its load to
    reading what may be pressed. `hear` is told the size and what is happening, for each script
    error and dialog the browser reports meanwhile."""

    browser: Browser
    size: rep.Size
    address: str
    pictures: Path
    report: rep.Report
    hear: Callable[[str, str], None]
    off_found: set[tuple[str, str]] = field(default_factory=lambda: set())
    pressed_links: set[str] = field(default_factory=lambda: set())
    found_within: float = 0.0

    def press(self, candidate: page.Candidate) -> None:
        """Press `candidate` once, on a page opened for it alone, and report what it did."""
        size = self.size
        tab = self.browser.open_tab(size.width, size.height, mobile=size.phone)
        try:
            self.hear(size.label, ON_LOADING)
            tab.open(self.address)
            self._press_in(tab, candidate, time.monotonic() + self.found_within)
        finally:
            tab.close()

    def _press_in(self, tab: Tab, candidate: page.Candidate, deadline: float) -> None:
        aimed = self._aimed(tab, candidate, self._checked_place(tab, candidate, deadline))
        if aimed is None:
            return
        where, before, before_picture = aimed
        if candidate.link is not None:
            self.pressed_links.add(candidate.link)
        self.hear(self.size.label, f"after pressing {candidate.name!r}")
        if self.size.phone:
            tab.touch(where.x, where.y)
        else:
            tab.click(where.x, where.y)
        tab.settle(AFTER_PRESS)
        after = page.read_state(tab.ask(page.STATE))
        after_picture = tab.picture()
        outcome = _outcome(before, after, before_picture != after_picture)
        if outcome == rep.SCROLLED:
            tab.ask(page.RESTORE_SCROLL)
            tab.settle(AFTER_SCROLL)
            if tab.picture() != before_picture:
                outcome = rep.CHANGED
        picture = None
        if outcome == rep.CHANGED:
            picture = self._save(after_picture)
            self._revealed(tab, candidate)
        self.report.presses.append(rep.Press(self.size.label, candidate.name, outcome, picture))

    def _aimed(
        self, tab: Tab, candidate: page.Candidate, where: page.Place | None
    ) -> tuple[page.Place, page.State, bytes] | None:
        """Where to press `candidate`, first found at `where`, with the page and its picture
        just before the press, or None where it is listed as not pressed or fails as covered.
        The mouse rests on it first on a computer. Where the point no longer lands on it, it
        is waited for again, scrolled to again and its place read afresh, and where that misses
        too, it is listed as moving."""
        for _aim in range(AIMS_AT_MOST):
            if where is None:
                return None
            if not self.size.phone:
                tab.hover(where.x, where.y)
                _come_to_rest(tab, candidate)
            tab.ask(page.KEEP_SCROLL)
            before = page.read_state(tab.ask(page.STATE))
            before_picture = tab.picture()
            if tab.ask(page.lands(candidate, where.x, where.y)):
                return where, before, before_picture
            _come_to_rest_in_view(tab, candidate)
            where = self._judged_place(tab, candidate)
        return self._unpressed(candidate, rep.MOVING, MOVING_TEXT)

    def _checked_place(
        self, tab: Tab, candidate: page.Candidate, deadline: float
    ) -> page.Place | None:
        """Where to press `candidate`, or None where it is listed as not pressed, or fails as
        covered. It is waited for until `deadline` where it does not show at once, and then
        for it to come to rest."""
        seen = _found_again(tab, candidate, deadline)
        if seen is None:
            return self._unpressed(candidate, rep.GONE, "was not on a freshly opened page")
        if seen == page.HIDDEN:
            return self._unpressed(candidate, rep.HIDDEN, _HIDDEN_AFRESH)
        _come_to_rest_in_view(tab, candidate)
        return self._judged_place(tab, candidate)

    def _judged_place(self, tab: Tab, candidate: page.Candidate) -> page.Place | None:
        """Where `candidate` is pressed as it stands now, or None where it is listed as not
        pressed, or fails as covered."""
        where = page.read_place(tab.ask(page.place(candidate)))
        if not where.found:
            return self._unpressed(candidate, rep.GONE, "was not on a freshly opened page")
        if where.hidden:
            return self._unpressed(candidate, rep.HIDDEN, _HIDDEN_AFRESH)
        if where.clipped:
            return self._unpressed(candidate, rep.CLIPPED, CLIPPED_TEXT)
        if where.unsure is not None:
            return self._unpressed(
                candidate, rep.UNSURE, f"could not tell whether it shows: {where.unsure}"
            )
        if not where.inside:
            return self._unpressed(
                candidate,
                rep.OUTSIDE_WINDOW,
                "lies outside the window, as a link kept there until it has the focus does",
            )
        if where.covered is not None:
            covered = f"{candidate.name!r} is covered by {where.covered}"
            self.report.faults.append(rep.Fault(rep.COVERED, self.size.label, covered))
            return None
        if candidate.link in self.pressed_links:
            return self._unpressed(
                candidate,
                rep.SAME_ADDRESS,
                "leads where an earlier link leads, so it was only checked for cover",
            )
        return where

    def _unpressed(self, candidate: page.Candidate, reason: str, text: str) -> None:
        self.report.unpressed.append(rep.Unpressed(self.size.label, candidate.name, reason, text))

    def _revealed(self, tab: Tab, candidate: page.Candidate) -> None:
        """Each span of text the press revealed that runs off a side, not found before."""
        tab.ask(page.ANIMATIONS_DONE)
        layout = page.read_layout(tab.ask(page.layout(self.size.width, self.size.phone)))
        for off in layout.off:
            if (off.text, off.side) in self.off_found:
                continue
            self.off_found.add((off.text, off.side))
            self.report.faults.append(
                rep.Fault(
                    rep.TEXT_OFF_SIDE,
                    self.size.label,
                    f"after pressing {candidate.name!r}, {off_side_text(off)}",
                )
            )

    def _save(self, picture: bytes) -> str:
        prefix = f"{self.size.slug}-press-"
        taken = sum(1 for name in self.report.pictures if name.startswith(prefix))
        name = f"{prefix}{taken + 1:02d}.png"
        (self.pictures / name).write_bytes(picture)
        self.report.pictures.append(name)
        return name


def off_side_text(off: page.OffSide) -> str:
    return f"text runs {off.by} pixels off the {off.side} side: {off.text!r}"


#: Why a candidate that showed in the first tab is not pressed on a fresh page.
_HIDDEN_AFRESH = "does not show on a freshly opened page, even scrolled down it"


def _come_to_rest(tab: Tab, candidate: page.Candidate) -> None:
    """Let what the last step started take effect, then wait for `candidate` to come to rest,
    as a bar that slides in, a card that fades up or a hover that lifts a button needs."""
    tab.settle(AFTER_SCROLL)
    tab.ask(page.came_to_rest(candidate))


def _come_to_rest_in_view(tab: Tab, candidate: page.Candidate) -> None:
    """Wait for `candidate` to come to rest, then scroll it into the window's middle again, as
    a card that slides up by its own height needs, and wait once more where that moved it."""
    _come_to_rest(tab, candidate)
    if tab.ask(page.recentre(candidate)):
        _come_to_rest(tab, candidate)


def _found_again(tab: Tab, candidate: page.Candidate, deadline: float) -> str | None:
    """How `candidate` stands on the page, scrolled into the window's middle: `page.SHOWN`,
    `page.OUTSIDE`, `page.CLIPPED`, `page.HIDDEN`, or None where it is not there. It showed in
    the first tab, so where it does not show at once, lying outside the window, clipped or
    hidden, it is asked for again until `deadline`, then the page is scrolled down to find it,
    where the page adds, shows or unfolds it only once its place is scrolled to. What scrolls
    the page is chosen again at each window, and where the choice changed, the scroll starts
    again from its top. Where it never shows in the window, the answer is how it stood when
    last found."""
    seen = tab.ask(page.bring_into_view(candidate))
    while seen != page.SHOWN and time.monotonic() < deadline:
        tab.settle(AFTER_SCROLL)
        seen = tab.ask(page.bring_into_view(candidate))
    last = seen
    top = 0.0
    for _window in range(WINDOWS_AT_MOST):
        if seen == page.SHOWN:
            return seen
        reach = page.read_reach(tab.ask(page.REACH))
        if reach.changed:
            top = 0.0
        elif top + reach.window >= reach.page - 1:
            break
        else:
            top += reach.window
        tab.ask(page.scroll_to(top))
        tab.settle(AFTER_SCROLL)
        seen = tab.ask(page.bring_into_view(candidate))
        last = seen or last
    return last


def _outcome(before: page.State, after: page.State, picture_changed: bool) -> str:
    if before.content != after.content:
        return rep.CHANGED
    if before.scroll != after.scroll:
        return rep.SCROLLED
    return rep.CHANGED if picture_changed else rep.NOTHING
