"""One look at a page file: opened at each size, taken whole, each button and such link pressed
([software-engineering:DEC-022-page-looked-at-in-browser] points 1 to 3).

At each of `look_report.SIZES`, in a tab of its own:

1. **The page loads,** and what its layout shows is read: text that runs off a side, and
   whether a phone shrinks it to fit. Each error its scripts throw on loading is a fault.
2. **The whole page is taken** while scrolling down it, a window at a time, in bands that
   overlap by `OVERLAP` of the window. Each band is the window's height, under
   `BAND_LIMIT` pixels, since a harness may shrink a longer picture past reading, and the
   scroll lets a page draw a part only when it is scrolled to.
3. **Each button, and each link that stays on the page, is pressed once,** on a freshly
   opened page: scrolled into the window's middle, checked for cover, then pressed, by a
   finger on a phone and a mouse on a computer. The page after the scroll is compared with
   the page after the press, so a press that changed nothing, or only scrolled, gets a line
   and no picture. One that changed more gets a picture of the window.

What is not pressed is listed with why: hidden until another press shows it, kept outside the
window until it has the focus, disabled, left out by name, or a further link to an address a
press already took, which is only checked for cover.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from _lib import look_page as page
from _lib import look_report as rep
from _lib.browser import Browser, BrowserStopped, Refused, Tab
from _lib.look_files import Folder

#: How much of the window each band of the whole page shares with the one before it.
OVERLAP = 1 / 8

#: The tallest picture a band may be: a harness may shrink a taller one past reading
#: (visual-communication DEC-022).
BAND_LIMIT = 1568

#: The most bands of the whole page taken at one size; the report says where a page is longer.
BANDS_AT_MOST = 40

#: Seconds a press, or a scroll, is given to take effect before the page is read again.
AFTER_PRESS = 0.3
AFTER_SCROLL = 0.15


@dataclass
class _Heard:
    """What the browser reported while one step ran: each error a script threw, and each
    dialog a page opened."""

    step: str = ""
    errors: list[tuple[str, str]] = field(default_factory=lambda: [])
    dialogs: list[tuple[str, str]] = field(default_factory=lambda: [])

    def error(self, text: str) -> None:
        if (self.step, text) not in self.errors:
            self.errors.append((self.step, text))

    def dialog(self, text: str) -> None:
        self.dialogs.append((self.step, text))


def look_at(
    page_file: Path,
    folder: Folder,
    program: Path,
    pictures: Path,
    work: Path,
    leave_out: Mapping[str, str],
    progress: Callable[[str], None],
    *,
    holds: bool = True,
) -> rep.Report:
    """Look at `page_file`, handed from `folder`, with the browser `program`. Pictures go in
    `pictures`, which holds nothing else; the browser's throwaway profile goes under `work`.
    `holds=False` is only for the test that proves the browser's holds (`_lib.browser`)."""
    started = time.monotonic()
    report = rep.Report(page=str(page_file), pictures_folder=str(pictures), browser=str(program))
    report.left_out = dict(leave_out)
    address = folder.address_of(page_file)
    heard = _Heard()
    icons: set[str] = set()
    try:
        with Browser(
            program, work, folder.answer, heard.error, heard.dialog, holds=holds
        ) as browser:
            for size in rep.SIZES:
                progress(f"looking at {size.label}")
                _one_size(browser, size, address, pictures, report, heard, icons)
    except (BrowserStopped, Refused) as stop:
        report.stop = _stop(stop)
    else:
        report.faults += _errors(heard)
        report.faults += [
            rep.Fault(rep.MISSING_FILE, None, f"{missed.url} {missed.why}")
            for missed in folder.faults(icons)
        ]
        report.elsewhere = list(folder.elsewhere)
        report.dialogs = [f"{step}: {text!r}" for step, text in heard.dialogs]
    report.seconds = time.monotonic() - started
    return report


def _one_size(
    browser: Browser,
    size: rep.Size,
    address: str,
    pictures: Path,
    report: rep.Report,
    heard: _Heard,
    icons: set[str],
) -> None:
    tab = browser.open_tab(size.width, size.height, mobile=size.phone)
    heard.step = f"{size.label}, on loading"
    tab.open(address)
    layout = page.read_layout(tab.ask(page.layout(size.width, size.phone)))
    icons.update(layout.icons)
    report.faults += _layout_faults(size, layout)
    _whole_page(tab, size, pictures, report)
    found = page.read_candidates(tab.ask(page.CANDIDATES))
    report.untried.append(rep.Untried(size.label, found.other_links, found.fields))
    pressed_links: set[str] = set()
    for candidate in found.found:
        heard.step = f"{size.label}, after pressing {candidate.name!r}"
        unpressed = _not_to_press(candidate, report.left_out)
        if unpressed is not None:
            report.unpressed.append(rep.Unpressed(size.label, candidate.name, *unpressed))
            continue
        try:
            _press(browser, tab, size, address, candidate, pressed_links, pictures, report)
        except Refused as refused:
            report.unpressed.append(
                rep.Unpressed(
                    size.label, candidate.name, rep.UNREADABLE, f"could not be read: {refused}"
                )
            )
    browser.call("Target.closeTarget", targetId=tab.target)


def _not_to_press(candidate: page.Candidate, left_out: Mapping[str, str]) -> tuple[str, str] | None:
    if candidate.name in left_out:
        return rep.LEFT_OUT, f"left out by name: {left_out[candidate.name]}"
    if not candidate.shown:
        return rep.HIDDEN, "is hidden, as one only another press shows"
    if candidate.disabled:
        return rep.DISABLED, "is disabled"
    return None


def _press(
    browser: Browser,
    tab: Tab,
    size: rep.Size,
    address: str,
    candidate: page.Candidate,
    pressed_links: set[str],
    pictures: Path,
    report: rep.Report,
) -> None:
    browser.close_others(tab.target)
    tab.open(address)
    tab.ask(page.bring_into_view(candidate.index))
    tab.settle(AFTER_SCROLL)
    where = page.read_place(tab.ask(page.place(candidate.index)))
    if not where.found:
        report.unpressed.append(
            rep.Unpressed(size.label, candidate.name, rep.GONE, "was not on a freshly opened page")
        )
        return
    if not where.inside:
        report.unpressed.append(
            rep.Unpressed(
                size.label,
                candidate.name,
                rep.OUTSIDE_WINDOW,
                "lies outside the window, as a link kept there until it has the focus does",
            )
        )
        return
    if where.covered is not None:
        report.faults.append(
            rep.Fault(rep.COVERED, size.label, f"{candidate.name!r} is covered by {where.covered}")
        )
        return
    if candidate.link in pressed_links:
        report.unpressed.append(
            rep.Unpressed(
                size.label,
                candidate.name,
                rep.SAME_ADDRESS,
                "leads where an earlier link leads, so it was only checked for cover",
            )
        )
        return
    if candidate.link is not None:
        pressed_links.add(candidate.link)
    before = page.read_state(tab.ask(page.STATE))
    if size.phone:
        tab.touch(where.x, where.y)
    else:
        tab.click(where.x, where.y)
    tab.settle(AFTER_PRESS)
    after = page.read_state(tab.ask(page.STATE))
    outcome = _outcome(before, after)
    picture = None
    if outcome == rep.CHANGED:
        taken = sum(1 for name in report.pictures if name.startswith(f"{size.slug}-press-"))
        picture = _save(pictures, f"{size.slug}-press-{taken + 1:02d}.png", tab.picture())
        report.pictures.append(picture)
    report.presses.append(rep.Press(size.label, candidate.name, outcome, picture))


def _outcome(before: page.State, after: page.State) -> str:
    if before.content != after.content:
        return rep.CHANGED
    return rep.SCROLLED if before.scroll != after.scroll else rep.NOTHING


def _whole_page(tab: Tab, size: rep.Size, pictures: Path, report: rep.Report) -> None:
    """Take the whole page in overlapping bands, scrolling down it."""
    assert size.height <= BAND_LIMIT
    top = 0.0
    for band in range(1, BANDS_AT_MOST + 1):
        tab.ask(page.scroll_to(top))
        tab.settle(AFTER_SCROLL)
        name = f"{size.slug}-page-{band:02d}.png"
        report.pictures.append(_save(pictures, name, tab.picture()))
        heights = tab.ask(page.HEIGHTS)
        step = float(heights["window"]) * (1 - OVERLAP)
        if top + float(heights["window"]) >= float(heights["page"]) - 1:
            return
        top += step
    report.notes.append(
        f"{size.label}: the page is longer than {BANDS_AT_MOST} bands, so its end was not taken"
    )


def _layout_faults(size: rep.Size, layout: page.Layout) -> list[rep.Fault]:
    faults: list[rep.Fault] = []
    if layout.shrunk:
        if layout.width > layout.screen + 1:
            why = (
                f"lays out {layout.width} pixels wide, so a phone {layout.screen} pixels wide"
                ' shrinks it to fit: it lacks <meta name="viewport"'
                ' content="width=device-width">'
            )
        else:
            why = (
                f"is shown at {round(layout.scale * 100)} percent, since a phone shrinks it to"
                " fit what runs off its side"
            )
        faults.append(rep.Fault(rep.SHRUNK_TO_FIT, size.label, f"the page {why}"))
    for off in layout.off:
        faults.append(
            rep.Fault(
                rep.TEXT_OFF_SIDE,
                size.label,
                f"text runs {off.by} pixels off the {off.side} side: {off.text!r}",
            )
        )
    if layout.off_count > len(layout.off):
        more = layout.off_count - len(layout.off)
        faults.append(
            rep.Fault(rep.TEXT_OFF_SIDE, size.label, f"and {more} more spans of text run off")
        )
    return faults


def _errors(heard: _Heard) -> list[rep.Fault]:
    return [
        rep.Fault(rep.SCRIPT_ERROR, step, f"a script threw an error: {text}")
        for step, text in heard.errors
    ]


def _stop(stop: BrowserStopped | Refused) -> rep.Stop:
    if isinstance(stop, BrowserStopped):
        return rep.Stop(str(stop), stop.sandboxed, stop.as_root)
    return rep.Stop(str(stop), False, False)


def _save(folder: Path, name: str, picture: bytes) -> str:
    path = folder / name
    path.write_bytes(picture)
    return name
