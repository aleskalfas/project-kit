"""An open sketch gone through state by state (DEC-009 point 4): the page as it loads, then each
state it declares, then each that a view on it declares, at any depth, each from a load of its own
and never two together. A state its part names already as the page loads is the page as it loads, so
it is gone through there and not once more. In each, movement the browser lists is set to its end or
held at its start, the check waits until the page is still, and takes a reading and a picture of one
moment."""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from _lib.sketches.opening import sketch_reading
from _lib.sketches.opening.browser import AskFailed, Browser, Message, Page, PageGone, Tried
from _lib.sketches.opening.sketch_reading import Reading, State

#: How far apart the two pictures of a still page are taken, and for how long the check waits for
#: two alike, in seconds.
APART_SECONDS = 1.0
STILL_SECONDS = 10.0


@dataclass(frozen=True)
class Visit:
    """What came of putting the page in `state`: its `reading`, None where it shows no drawing or
    could not be read, with why in `unread`; a `picture` of the same moment; whether the page came
    to stand `still`, or was read as the state began; and what it `tried` and its `messages`."""

    state: State
    reading: Reading | None
    picture: bytes | None
    still: bool
    unread: str
    tried: tuple[Tried, ...]
    messages: tuple[Message, ...]


@dataclass
class Visits:
    """The states of the page `text`, opened in a window of the size `window`: those `to_reach`, as
    far as the page has told them, and what came of each reached, in the same order."""

    text: str
    window: tuple[int, int]
    to_reach: list[State] = field(default_factory=lambda: [State()])
    done: list[Visit] = field(default_factory=list)

    @property
    def not_reached(self) -> list[State]:
        return self.to_reach[len(self.done) :]


def go_through(browser: Browser, visits: Visits) -> None:
    """Reach each state of `visits` in turn, each kept as it is done, so that what stops the browser
    leaves those before it."""
    while visits.not_reached:
        state = visits.not_reached[0]
        page = browser.open(visits.text, visits.window)
        visits.done.append(_visit(page, state, visits))


def _visit(page: Page, state: State, visits: Visits) -> Visit:
    reading, picture, still, unread = None, None, True, ""
    try:
        sketch_reading.begin(page)
        if state.name is None:
            visits.to_reach += sketch_reading.states(page)
            shown = True
        else:
            shown = sketch_reading.show(page, state)
            sketch_reading.painted(page)
        reading, picture, still = settled(page)
        if not shown:
            reading, unread = None, "what is to show it is not in the page"
        elif reading is None:
            unread = "the page shows no drawing"
        elif state.name is None:
            visits.to_reach = [each for each in visits.to_reach if not _stands(reading, each)]
    except PageGone:
        unread = "the page left"
    except AskFailed as exc:
        unread = f"the page could not be read: {exc}"
    return Visit(state, reading, picture, still, unread, tuple(page.tried), tuple(page.messages))


def _stands(reading: Reading, state: State) -> bool:
    """Whether `reading`, the page as it loaded, shows the view of `state` in that state."""
    at = state.view
    return at is not None and at < len(reading.views) and reading.views[at].state == state.name


def settled(
    page: Page, clip: tuple[float, float, float, float] | None = None
) -> tuple[Reading | None, bytes, bool]:
    """A reading of `page` and a picture, of `clip` alone where given, of the same moment, and
    whether the page had come to stand still: where two pictures, a moment apart, are alike. Where
    they never are, both are those taken first, where the state starts."""
    sketch_reading.hold(page)
    first = sketch_reading.read(page), page.picture(clip)
    before = first[1]
    deadline = time.monotonic() + STILL_SECONDS
    while time.monotonic() < deadline:
        page.wait(APART_SECONDS)
        goes_on = sketch_reading.hold(page)
        picture = page.picture(clip)
        if picture == before and not goes_on:
            return sketch_reading.read(page), picture, True
        before = picture
    return *first, False
