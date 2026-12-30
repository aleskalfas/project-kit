"""A saved sketch pictured to be read on a phone (product-development DEC-007 point 7, "Stepped
through"): each frame of a storyboard by itself, once, as the shipped script shows it when a person
steps to it, from a load of its own; and a drawing with no frames whole, as it loads. Each comes
with how small its lettering then stands on a phone's screen. It opens the page as the check does
(DEC-009), and judges and writes nothing."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from _lib.common import markup
from _lib.common.plain_text import plain
from _lib.sketches import sketch_marks
from _lib.sketches.checks.sketch_faults import STOPS, OpenFault
from _lib.sketches.opening import (
    browser,
    sketch_opening,
    sketch_pictures,
    sketch_planted,
    sketch_reading,
    sketch_states,
)
from _lib.sketches.opening.browser import AskFailed, Browser, Page, PageGone
from _lib.sketches.opening.sketch_opening import Opened
from _lib.sketches.opening.sketch_pictures import Picture
from _lib.sketches.opening.sketch_reading import Reading

#: How wide a phone's screen is held upright, in px, and the smallest lettering that reads there.
PHONE_WIDE = 390
READS_FROM = 9

#: The window a frame is opened in: twice a phone's width, so that its picture stays sharp there,
#: and high enough that a frame up to about three times as high as wide fills that width.
WINDOW = (2 * PHONE_WIDE, 2400)

#: Steps to the frame at a place, from 1, by the button a person presses, and gives whether that
#: frame alone is then shown.
_STEP = """(place) => {
  const next = [...document.querySelectorAll('.sketch-steps button')].at(-1);
  for (let step = 0; next && step < place; step++) next.click();
  const frames = [...document.querySelectorAll('[data-drawing] [data-frame]')]
    .filter(each => !each.closest('[data-view]'));
  const away = each => each.classList.contains('sketch-steps-away');
  return !!next && frames.every((each, at) => away(each) === (at !== place - 1));
}"""

#: The room the drawing takes in the window, which the bar and the button stand beside.
_ROOM = """() => {
  const { x, y, width, height } = document.body.getBoundingClientRect();
  return [x, y, width, height];
}"""

#: How many of its units the drawing shows from side to side.
_ACROSS = "() => document.querySelector('[data-drawing]')?.viewBox.baseVal.width || 0"


@dataclass
class Framed:
    """What came of picturing a sketch: how it was `opened`, and, by the name of its picture, how
    high the smallest lettering stands on a phone, in px, where that is too small to read."""

    opened: Opened
    too_small: dict[str, float] = field(default_factory=dict)


def framed(root: Path, text: str) -> Framed:
    """Picture each frame of the saved page `text`, in the project at `root`, or the page whole
    where it has no frames."""
    page = markup.read(text)
    drawings = sketch_marks.drawings(page)
    marked = sketch_marks.read(page, drawings[0]) if drawings else None
    places = len(marked.frames) if marked is not None else 0
    window = WINDOW if places else sketch_opening.window(marked)
    try:
        with browser.working(root, sketch_planted.misread) as started:
            return _Run(text, places, window).through(started)
    except browser.NoBrowser as none:
        return Framed(sketch_opening.not_opened(none, root))


@dataclass
class _Run:
    """The pictures of the page `text`, of its frames, as many as `places`, or, with none, of the
    whole, each taken in a `window` of one size; and what came of each so far."""

    text: str
    places: int
    window: tuple[int, int]
    pictures: list[Picture] = field(default_factory=list)
    faults: list[OpenFault] = field(default_factory=list)
    moving: list[str] = field(default_factory=list)
    said: dict[str, None] = field(default_factory=dict)
    too_small: dict[str, float] = field(default_factory=dict)

    def through(self, started: Browser) -> Framed:
        """Picture each in turn in `started`. Raises NoBrowser where a sandbox stops the browser on
        the way."""
        asked = range(1, self.places + 1) if self.places else (None,)
        try:
            for place in asked:
                self._picture(started.open(self.text, self.window), place)
        except browser.OutOfTime:
            most = f"{browser.WHOLE_SECONDS:g} seconds"
            self._stopped(f"the page was not pictured whole in the {most} the command has")
        except browser.Stopped as stop:
            if stop.sandbox or stop.as_root:
                raise browser.NoBrowser("no browser found here works", tried=[stop]) from stop
            self._stopped(f"the browser {stop.became} on the page: {stop.what}")
        opened = Opened(
            by=plain(f"{started.program.name}, {started.version}"),
            faults=tuple(self.faults),
            states=len(asked),
            moving=tuple(self.moving),
            said=tuple(self.said)[: sketch_opening.MOST_SAID],
            pictures=tuple(self.pictures),
        )
        return Framed(opened, self.too_small)

    def _picture(self, page: Page, place: int | None) -> None:
        """Take the picture of the frame at `place`, or of the whole page, from the load `page`."""
        called = f"in frame {place}" if place is not None else "as the page loads"
        try:
            sketch_reading.begin(page)
            if place is not None and not page.ask(_STEP, place):
                self._stopped(f"frame {place} cannot be shown by itself")
                return
            sketch_reading.painted(page)
            left, top, width, height = page.ask(_ROOM)
            reading, png, still = sketch_states.settled(page, (left, top, width, height))
            across = page.ask(_ACROSS)
        except PageGone:
            self._stopped(f"the page left {called}")
            return
        except AskFailed as exc:
            self._stopped(f"the page could not be read {called}: {exc}")
            return
        finally:
            self.said |= dict.fromkeys(self._written(page))
        taken = sketch_pictures.of_frame(place, png)
        self.pictures.append(taken)
        self.moving += [] if still else [called]
        smallest = _smallest(reading, across)
        if smallest is not None and smallest < READS_FROM:
            self.too_small[taken.name] = smallest

    def _stopped(self, why: str) -> None:
        self.faults.append(OpenFault(plain(why), STOPS))

    @staticmethod
    def _written(page: Page) -> Iterator[str]:
        """What `page` wrote as it ran, an error its scripts raised among it."""
        yield from (plain(message.text) for message in page.messages)


def _smallest(reading: Reading | None, across: float) -> float | None:
    """How high the smallest lettering of `reading` stands on a phone, in px, where the drawing
    shows `across` of its units from side to side; None where it has none that can be measured."""
    sizes = [each.size for each in reading.lettering if each.size] if reading is not None else []
    return min(sizes) * PHONE_WIDE / across if sizes and across else None
