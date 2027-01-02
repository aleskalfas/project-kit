"""The page that shows a sketch with its layers, pictured to be sent to a phone by itself
(product-development DEC-018 point 6): each frame of a storyboard, or a drawing with none whole,
with the layer the page opens with, its title and its key, and without what is there to be pressed.
The page is built elsewhere, and is opened here as the check opens one (DEC-009). It writes
nothing."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path

from _lib.common.plain_text import plain
from _lib.sketches.checks.sketch_faults import STOPS, OpenFault
from _lib.sketches.opening import browser, sketch_opening, sketch_pictures, sketch_planted
from _lib.sketches.opening.browser import AskFailed, Browser, Page, PageGone
from _lib.sketches.opening.sketch_framed import PHONE_WIDE
from _lib.sketches.opening.sketch_opening import Opened
from _lib.sketches.opening.sketch_pictures import Picture

#: A phone's window, and how many pixels of a picture stand for one of its, so that it stays sharp.
WINDOW = (PHONE_WIDE, 1200)
SHARP = 2

#: How long the drawing may take to tell where its things stand, and how often that is asked.
WAIT_SECONDS = 10.0
ASK_SECONDS = 0.2

#: Leaves out what is pressed, and goes to the frame at a place, from 1.
_STEP = """(place) => {
  document.documentElement.classList.add('sketch-layers-alone');
  const on = document.querySelector('[data-step="1"]');
  for (let step = 1; on && step < place; step++) on.click();
}"""

#: Whether the boxes stand where they belong in what is shown.
_PLACED = "() => 'placed' in document.querySelector('.sketch-layers-stage').dataset"

#: The page from its top to its end.
_WHOLE = """() => {
  scrollTo(0, 0);
  return [0, 0, innerWidth, Math.ceil(document.body.getBoundingClientRect().height)];
}"""


def pictured(root: Path, text: str, frames: int) -> Opened:
    """The pictures of the page `text`, which shows a sketch of `frames` frames with its layers, in
    the project at `root`."""
    try:
        with browser.working(root, sketch_planted.misread) as started:
            return _Run(text, frames).through(started)
    except browser.NoBrowser as none:
        return sketch_opening.not_opened(none, root)


@dataclass
class _Run:
    """The pictures of the page `text`, one of each of its `frames` or, with none, one of all."""

    text: str
    frames: int
    pictures: list[Picture] = field(default_factory=list)
    faults: list[OpenFault] = field(default_factory=list)

    def through(self, started: Browser) -> Opened:
        asked = range(1, self.frames + 1) if self.frames else (None,)
        try:
            for place in asked:
                self._picture(started.open(self.text, WINDOW), place)
        except browser.OutOfTime:
            most = f"{browser.WHOLE_SECONDS:g} seconds"
            self._stopped(f"the page was not pictured whole in the {most} the command has")
        except browser.Stopped as stop:
            if stop.sandbox or stop.as_root:
                raise browser.NoBrowser("no browser found here works", tried=[stop]) from stop
            self._stopped(f"the browser {stop.became} on the page: {stop.what}")
        return Opened(
            by=plain(f"{started.program.name}, {started.version}"),
            faults=tuple(self.faults),
            states=len(asked),
            pictures=tuple(self.pictures),
        )

    def _picture(self, page: Page, place: int | None) -> None:
        called = f"of frame {place}" if place is not None else "of the sketch"
        try:
            page.ask(_STEP, place or 1)
            end = time.monotonic() + WAIT_SECONDS
            while not page.ask(_PLACED):
                if time.monotonic() > end:
                    self._stopped(f"no picture {called}: its drawing did not say where things are")
                    return
                page.wait(ASK_SECONDS)
            # Whatever moved as the frame was shown comes to rest meanwhile.
            page.wait(1)
            left, top, width, height = page.ask(_WHOLE)
            png = page.picture((left, top, width, height), sharp=SHARP)
        except (PageGone, AskFailed) as exc:
            self._stopped(f"no picture {called}: {exc}")
            return
        self.pictures.append(sketch_pictures.of_frame(place, png))

    def _stopped(self, why: str) -> None:
        self.faults.append(OpenFault(plain(why), STOPS))
