"""product-development's sketch explorer on a phone: a sketch stands on the page as a preview, too
small to work in, and opens large over the whole window, where its outline lies under the drawing
as on its own page, until the person goes back to where they were.

Read in a real browser, as `test_product_development_sketch_page_sizes` reads a sketch's own page,
and skipped where that is."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests import test_product_development_explore as cart
from tests.product_development_world import World
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_sketch_page import REFERENCE, put_together
from tests.test_product_development_sketch_page_sizes import (
    BUTTON,
    FINGER,
    LOOK,
    NEXT,
    Shown,
    Window,
    overlap,
    within,
)

SMALL = Window(360, 740, True, 1)
SIDEWAYS = Window(780, 340, True, 0.55)
COMPUTER = Window(1400, 900, False, 1)

PREVIEW, OPENS, CLOSE = ".preview .frame", ".preview button", ".large button"
IS_LARGE = "() => document.querySelector('.large').open"
FOCUSED = "() => document.activeElement.textContent"
STANDS = "() => [location.hash, scrollY]"


class Explorer(Shown):
    """The explorer's page in a window, and the pages in its frames, which it cannot reach."""

    def go(self, at: str, what: str) -> None:
        """Go to `at`, and to the middle of the first thing there that `what` selects."""
        self.ask("at => { location.hash = at; }", at)
        cart.until(self, f"() => !!document.querySelector('main {what}')")
        self.ask("what => document.querySelector(what).scrollIntoView({ block: 'center' })", what)
        cart.until(self, "() => document.querySelectorAll('main iframe').length")
        self.wait(0.5)

    def wait(self, seconds: float) -> None:
        self._page.wait(seconds)

    def in_frames(self, function: str, which: str = "true") -> list[Any]:
        """What `function` gives in each frame of the page's there now that is one of `which`. The
        browser tells of pages of its own too, which are left out."""
        asked = f"location.href === 'about:srcdoc' && ({which}) ? [({function})()] : []"
        told = [
            self._page._browser.answer(
                "Runtime.evaluate", session=each, expression=asked, returnByValue=True
            )
            for each in sorted(self._page._sessions - {self._page._session})
        ]
        there = [each["result"] for each in told if "result" in each]
        assert not [each for each in there if "exceptionDetails" in each], (function, there)
        return [found for each in there for found in each["result"]["value"]]

    def in_large(self, function: str) -> Any:
        """What `function` gives in the sketch that is open large, told by its size."""
        size = self.ask(
            "() => { const e = document.querySelector('.large iframe'); "
            "return `${e.clientWidth} ${e.clientHeight}`; }"
        )
        [found] = self.in_frames(function, f"`${{innerWidth}} ${{innerHeight}}` === '{size}'")
        return found

    def press_in_large(self, what: str) -> None:
        """Tap the middle of the first thing `what` selects in the sketch that is open large."""
        x, y = self.in_large(
            f"() => {{ const q = document.querySelector({what!r}).getBoundingClientRect(); "
            "return [q.x + q.width / 2, q.y + q.height / 2]; }"
        )
        top = self.ask("() => document.querySelector('.large iframe').getBoundingClientRect().top")
        self.tap(x, y + top)

    def tap(self, x: float, y: float) -> None:
        self._tell("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}])
        self._tell("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
        self.wait(0.3)

    def swipe_up(self) -> None:
        """Drag a finger up the middle of the window."""
        x, y = self._window.width / 2, self._window.height
        for kind, at in (("touchStart", 0.8), ("touchMove", 0.5), ("touchMove", 0.2)):
            self._tell("Input.dispatchTouchEvent", type=kind, touchPoints=[{"x": x, "y": y * at}])
            self.wait(0.1)  # Slowly, so that the page does not run on by itself.
        self._tell("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
        self.wait(0.5)

    def messages(self) -> list[Any]:
        return self._page.messages


Explores = Callable[..., Explorer]


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as started:
        yield started


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    world = pd.world(tmp_path, monkeypatch)
    cart.with_a_street_sketched(world)
    return world


@pytest.fixture
def explores(shared: Any, here: World) -> Explores:
    """Build the page of the coffee cart, open it in `window`, and go to its sketch."""

    def go(window: Window, what: str = PREVIEW) -> Explorer:
        page = shared.open(cart.page_of(here, "--no-open"), (window.width, window.height))
        explorer = Explorer(page, window)
        explorer.go(cart.SKETCH, what)
        return explorer

    return go


def as_a_storyboard(here: World) -> None:
    """The latest page of the sketch, as a save would write a storyboard."""
    saved = here.root / cart.HOME / cart.SKETCH / f"{cart.SKETCH}.html"
    saved.write_text(put_together(REFERENCE, {}, ""), encoding="utf-8")


@pytest.mark.parametrize("window", [SMALL, SIDEWAYS], ids=["upright", "sideways"])
@pytest.mark.parametrize("pressed", [PREVIEW, OPENS], ids=["the-box", "the-button"])
def test_a_sketch_on_the_page_is_a_preview_that_opens_large(
    explores: Explores, here: World, window: Window, pressed: str
) -> None:
    as_a_storyboard(here)
    explorer = explores(window)
    shown = (
        "() => [...document.querySelectorAll('[data-drawing], .sketch-outline-button, "
        ".sketch-steps')].filter(e => e.getClientRects().length).map(e => e.localName)"
    )
    previews = explorer.in_frames(shown)
    assert previews and all(each == ["svg"] for each in previews)
    assert explorer.ask("() => document.querySelector('.preview button').offsetHeight") >= FINGER

    explorer.press(pressed)
    assert explorer.ask(IS_LARGE)
    assert explorer.ask("() => document.querySelector('.large h2').textContent").startswith(
        "First coffee"
    )
    left, top, right, bottom, held = explorer.ask(
        "() => { const e = document.querySelector('.large iframe'), q = e.getBoundingClientRect(); "
        "return [q.left, q.top, q.right, q.bottom, e.getAttribute('sandbox')]; }"
    )
    assert (left, right, bottom, held) == (0, window.width, window.height, "allow-scripts")
    assert 0 < top <= 56
    assert explorer.in_large(shown) == ["svg", "button", "div"]
    assert explorer.messages() == []


@pytest.mark.parametrize("storyboard", [False, True], ids=["sketch", "storyboard"])
@pytest.mark.parametrize("window", [SMALL, SIDEWAYS], ids=["upright", "sideways"])
def test_large_the_outline_leaves_the_drawing_its_room(
    explores: Explores, here: World, window: Window, storyboard: bool
) -> None:
    if storyboard:
        as_a_storyboard(here)
    explorer = explores(window)
    explorer.press(OPENS)
    if storyboard:
        explorer.press_in_large(NEXT)
    explorer.press_in_large(BUTTON)
    seen = explorer.in_large(LOOK)
    drawing, outline, whole = seen["drawing"], seen["outline"], [0, 0, *seen["window"]]
    assert drawing[2] - drawing[0] >= window.share * window.width, seen
    assert within(drawing, whole) and within(outline, whole), seen
    assert not overlap(drawing, outline), seen
    assert window is SIDEWAYS or drawing[3] <= outline[1], seen
    assert all(within(each, whole) and not overlap(each, outline) for each in seen["bar"]), seen
    assert bool(seen["bar"]) == storyboard

    explorer.press_in_large(".sketch-outline-row")
    assert explorer.in_large(LOOK)["picked"]


def test_large_a_part_shows_the_state_picked(explores: Explores) -> None:
    explorer = explores(SMALL)
    explorer.press(OPENS)
    explorer.press_in_large(BUTTON)
    explorer.in_large(
        "() => document.querySelector('[data-part] > [data-states]').parentNode.dataset.mine = 1"
    )
    name = explorer.in_large("() => document.querySelector('[data-mine]').dataset.part")
    explorer.in_large(
        "() => { const row = [...document.querySelectorAll('.sketch-outline-row')]"
        f".find(e => e.querySelector('b').textContent === {name!r}); row.dataset.its = 1; "
        "row.scrollIntoView(); }"
    )
    explorer.press_in_large("[data-its]")
    explorer.press_in_large("[data-its] + div .sketch-outline-state:nth-of-type(2)")
    assert explorer.in_large("() => document.querySelector('[data-mine]').dataset.state") == "open"


def by_close(explorer: Explorer) -> None:
    explorer.press(CLOSE)


def by_escape(explorer: Explorer) -> None:
    explorer.key("Escape", 27)


def by_escape_in_the_sketch(explorer: Explorer) -> None:
    explorer.press_in_large(BUTTON)
    explorer.key("Escape", 27)


def by_the_phones_way_back(explorer: Explorer) -> None:
    explorer.ask("() => { history.back(); }")


WAYS = [by_close, by_escape, by_escape_in_the_sketch, by_the_phones_way_back]


@pytest.mark.parametrize("goes_back", WAYS)
def test_each_way_back_returns_to_the_same_place(
    explores: Explores, goes_back: Callable[[Explorer], None]
) -> None:
    explorer = explores(SMALL)
    before = explorer.ask(STANDS)
    assert before[1] > 0
    places = []
    for _ in range(2):
        explorer.press(OPENS)
        assert explorer.ask(IS_LARGE)
        assert explorer.ask(FOCUSED) == "Close"
        explorer.swipe_up()
        assert explorer.ask(STANDS) == before
        goes_back(explorer)
        explorer.wait(0.5)
        assert not explorer.ask(IS_LARGE)
        assert explorer.ask(STANDS) == before
        assert explorer.ask(FOCUSED) == "Open large"
        places.append(explorer.ask("() => history.length"))
        assert explorer.ask("() => document.querySelectorAll('.large iframe').length") == 0

    assert places[0] == places[1]  # Each way back leaves the place it had in the window's history.
    explorer.ask("() => { history.forward(); }")
    explorer.wait(0.5)
    assert explorer.ask(IS_LARGE)
    explorer.ask("() => { history.back(); }")
    explorer.wait(0.5)
    assert not explorer.ask(IS_LARGE) and explorer.ask(STANDS) == before
    explorer.swipe_up()  # Which moves the page once nothing lies over it.
    assert explorer.ask(STANDS)[1] > before[1]
    assert explorer.messages() == []


def test_in_a_wide_window_a_sketch_works_in_its_place(explores: Explores) -> None:
    explorer = explores(COMPUTER, ".frame")
    count = "() => document.querySelectorAll('.preview').length"
    assert explorer.ask(count) == 0
    buttons = f"() => document.querySelector('{BUTTON}').getClientRects().length"
    shown = explorer.in_frames(buttons)
    assert shown and all(shown)

    explorer._tell(
        "Emulation.setDeviceMetricsOverride",
        width=360,
        height=740,
        deviceScaleFactor=0,
        mobile=False,
    )
    cart.until(explorer, count)  # A window made narrow is as a phone's.
