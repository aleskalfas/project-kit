"""One look at a page file: opened at each size, taken whole, each button and such link pressed
([software-engineering:DEC-022-page-looked-at-in-browser] points 1 to 3).

At each of `look_report.SIZES`, in a tab whose browser context starts empty:

1. **The page loads,** and what its layout shows is read: text that runs off a side, and
   whether a phone shrinks it to fit. Each error its scripts throw on loading is a fault.
2. **The whole page is taken** while scrolling down it, a window at a time, in bands that
   overlap by `OVERLAP` of the window. What scrolls is the largest box that does, the
   document included (`look_page`), chosen again after each band; where the choice changes,
   the bands start again from the top of the box now chosen. Once the page is taken, each
   other box that scrolls and fills much of the window gets a note. Each band is the window's
   height, under `BAND_LIMIT` pixels, since a harness may shrink a longer picture past
   reading, and the scroll lets a page draw a part only when it is scrolled to. The layout is
   then read again, for what the scroll drew.
3. **Each button, and each link that stays on the page, is pressed once,** each on a page
   opened afresh for it (`look_press`). What may be pressed is read as the page loads and once
   it is taken, and one is pressed where it shows in either reading, so a button a scroll
   hides, or one a scroll shows, is pressed.

What is not pressed is listed with why: hidden until another press shows it, kept outside the
window or clipped to a pixel until it has the focus, disabled, left out by name, a further link
to an address a press already took, which is only checked for cover, or where the look could
not tell whether it shows.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from _lib import look_page as page
from _lib import look_report as rep
from _lib.browser import Browser, BrowserStopped, Refused, Tab
from _lib.look_files import Folder
from _lib.look_press import AFTER_SCROLL, CLIPPED_TEXT, ON_LOADING, Presser, off_side_text

#: How much of the window each band of the whole page shares with the one before it.
OVERLAP = 1 / 8

#: The tallest picture a band may be: a harness may shrink a taller one past reading
#: (visual-communication DEC-022).
BAND_LIMIT = 1568

#: The most bands of the whole page taken at one size; the report says where a page is longer.
BANDS_AT_MOST = 40


@dataclass
class _Heard:
    """What the browser reported while the look ran: each error a script threw, and each
    dialog a page opened, once each, under the size and what was happening then."""

    size: str = ""
    moment: str = ""
    errors: list[tuple[str, str, str]] = field(default_factory=lambda: [])
    dialogs: list[tuple[str, str, str]] = field(default_factory=lambda: [])

    def at(self, size: str, moment: str) -> None:
        self.size, self.moment = size, moment

    def error(self, text: str) -> None:
        heard = (self.size, self.moment, text)
        if heard not in self.errors:
            self.errors.append(heard)

    def dialog(self, text: str) -> None:
        heard = (self.size, self.moment, text)
        if heard not in self.dialogs:
            self.dialogs.append(heard)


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
                presser = Presser(browser, size, address, pictures, report, heard.at)
                _one_size(presser, icons)
    except BrowserStopped as stop:
        report.stop = rep.Stop(str(stop), stop.sandboxed, stop.as_root)
    except Refused as refused:
        report.stop = rep.Stop(
            f"the browser ran, but the look could not go on: {refused}", False, False
        )
    else:
        report.faults += _errors(heard)
        report.faults += [
            rep.Fault(rep.MISSING_FILE, None, f"{missed.url} {missed.why}")
            for missed in folder.faults(icons)
        ]
        report.elsewhere = list(folder.elsewhere)
        report.dialogs = [f"{size}, {moment}: {text!r}" for size, moment, text in heard.dialogs]
    report.seconds = time.monotonic() - started
    return report


def _one_size(presser: Presser, icons: set[str]) -> None:
    size, report = presser.size, presser.report
    tab = presser.browser.open_tab(size.width, size.height, mobile=size.phone)
    try:
        presser.hear(size.label, ON_LOADING)
        tab.open(presser.address)
        opened = time.monotonic()
        loaded = _read_layout(tab, size)
        on_loading = page.read_candidates(tab.ask(page.CANDIDATES))
        _whole_page(tab, size, presser.pictures, report)
        drawn = _read_layout(tab, size)
        found = _either(on_loading, page.read_candidates(tab.ask(page.CANDIDATES)))
        presser.found_within = time.monotonic() - opened
    finally:
        tab.close()
    icons.update(loaded.icons | drawn.icons)
    faults, presser.off_found = _layout_faults(size, (loaded, drawn))
    report.faults += faults
    report.untried.append(rep.Untried(size.label, found.other_links, found.fields, found.frames))
    for candidate in found.found:
        unpressed = _not_to_press(candidate, report.left_out)
        if unpressed is not None:
            report.unpressed.append(rep.Unpressed(size.label, candidate.name, *unpressed))
            continue
        try:
            presser.press(candidate)
        except Refused as refused:
            report.unpressed.append(
                rep.Unpressed(
                    size.label, candidate.name, rep.UNREADABLE, f"could not be read: {refused}"
                )
            )


def _read_layout(tab: Tab, size: rep.Size) -> page.Layout:
    return page.read_layout(tab.ask(page.layout(size.width, size.phone)))


#: How well a candidate stands, for `_either`: one that shows before one clipped, before one
#: hidden.
_STANDING_RANK = {page.SHOWN: 2, page.CLIPPED: 1, page.HIDDEN: 0}


def _either(first: page.Candidates, then: page.Candidates) -> page.Candidates:
    """The candidates of two readings of one page, each once, by its name, its link and its
    place among those that share both: in the later reading's order, then those only the first
    holds, each as it stands best in either, the later reading winning a tie. The other links,
    fields and frames are the later reading's."""
    best = {(c.name, c.link, c.nth): c for c in first.found}
    for candidate in then.found:
        key = (candidate.name, candidate.link, candidate.nth)
        earlier = best.pop(key, None)
        if earlier is None or (
            _STANDING_RANK[candidate.standing] >= _STANDING_RANK[earlier.standing]
        ):
            best[key] = candidate
        else:
            best[key] = earlier
    later = [(c.name, c.link, c.nth) for c in then.found]
    ordered = later + [key for key in best if key not in later]
    found = tuple(best[key] for key in ordered)
    return page.Candidates(found, then.other_links, then.fields, then.frames)


def _not_to_press(candidate: page.Candidate, left_out: Mapping[str, str]) -> tuple[str, str] | None:
    if candidate.name in left_out:
        return rep.LEFT_OUT, f"left out by name: {left_out[candidate.name]}"
    if candidate.standing == page.HIDDEN:
        return rep.HIDDEN, "is hidden, as one only another press shows"
    if candidate.standing == page.CLIPPED:
        return rep.CLIPPED, CLIPPED_TEXT
    if candidate.disabled:
        return rep.DISABLED, "is disabled"
    return None


def _whole_page(tab: Tab, size: rep.Size, pictures: Path, report: rep.Report) -> None:
    """Take the whole page in overlapping bands, scrolling down what scrolls it, then note
    each other box that scrolls, as the page stands once taken."""
    assert size.height <= BAND_LIMIT
    ended = _bands(tab, size, pictures, report)
    scroller = page.read_scroller(tab.ask(page.SCROLLER))
    report.notes += [
        f"{size.label}: the content of {other} scrolls inside it, and only what it showed was taken"
        for other in scroller.others
    ]
    if not ended:
        report.notes.append(
            f"{size.label}: the page is longer than {BANDS_AT_MOST} bands, so its end was not taken"
        )


def _bands(tab: Tab, size: rep.Size, pictures: Path, report: rep.Report) -> bool:
    """Take the bands, and say whether they reached the page's end. What scrolls the page is
    chosen again after each band, the last among them; where the choice changed, the bands
    start again from the top of the box now chosen, so content that arrives after loading,
    or a box shown or hidden, is reached."""
    top = 0.0
    for band in range(1, BANDS_AT_MOST + 1):
        tab.ask(page.scroll_to(top))
        tab.settle(AFTER_SCROLL)
        name = f"{size.slug}-page-{band:02d}.png"
        (pictures / name).write_bytes(tab.picture())
        report.pictures.append(name)
        reach = page.read_reach(tab.ask(page.REACH))
        if reach.changed:
            top = 0.0
        elif top + reach.window >= reach.page - 1:
            return True
        else:
            top += reach.window * (1 - OVERLAP)
    return False


def _layout_faults(
    size: rep.Size, layouts: Sequence[page.Layout]
) -> tuple[list[rep.Fault], set[tuple[str, str]]]:
    """The faults the layouts read at one size show, each once, and each span of text found
    running off a side, by its text and side."""
    faults: list[rep.Fault] = []
    shrunk = next((layout for layout in layouts if layout.shrunk), None)
    if shrunk is not None:
        if shrunk.width > shrunk.screen + 1:
            why = (
                f"lays out {shrunk.width} pixels wide, so a phone {shrunk.screen} pixels wide"
                ' shrinks it to fit: it lacks <meta name="viewport"'
                ' content="width=device-width">'
            )
        else:
            why = (
                f"is shown at {round(shrunk.scale * 100)} percent, since a phone shrinks it to"
                " fit what runs off its side"
            )
        faults.append(rep.Fault(rep.SHRUNK_TO_FIT, size.label, f"the page {why}"))
    named: dict[tuple[str, str], page.OffSide] = {}
    for layout in layouts:
        for off in layout.off:
            named.setdefault((off.text, off.side), off)
    for off in list(named.values())[: page.OFF_SIDE_NAMED]:
        faults.append(rep.Fault(rep.TEXT_OFF_SIDE, size.label, off_side_text(off)))
    count = max([len(named), *(layout.off_count for layout in layouts)])
    if count > min(len(named), page.OFF_SIDE_NAMED):
        more = count - min(len(named), page.OFF_SIDE_NAMED)
        faults.append(
            rep.Fault(rep.TEXT_OFF_SIDE, size.label, f"and {more} more spans of text run off")
        )
    return faults, set(named)


def _errors(heard: _Heard) -> list[rep.Fault]:
    return [
        rep.Fault(rep.SCRIPT_ERROR, size, f"{moment}, a script threw an error: {text}")
        for size, moment, text in heard.errors
    ]
