"""product-development's sketch explorer on a phone: a sketch stands on the page as a preview, too
small to work in, and opens large over the whole window, where its outline lies under the drawing
as on its own page, until the person goes back to where they were. There, and in its place in a wide
window, a part picked in the outline leads to the page of its element, and the way back to the
sketch.

Read in a real browser, as `test_product_development_sketch_page_sizes` reads a sketch's own page,
and skipped where that is."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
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

PREVIEW, OPENS, CLOSE = (
    ".explorer-preview .explorer-frame",
    ".explorer-preview button",
    ".explorer-large button",
)
LARGE, IN_PLACE = ".explorer-large iframe", "main > div > .explorer-frame iframe"
IS_LARGE = "() => document.querySelector('.explorer-large').open"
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
        """What `function` gives in the sketch that is open large."""
        return self.in_frame(LARGE, function)

    def in_frame(self, frame: str, function: str) -> Any:
        """What `function` gives in the first frame `frame` selects, told by its size."""
        size = self.ask(
            "what => { const e = document.querySelector(what); "
            "return `${e.clientWidth} ${e.clientHeight}`; }",
            frame,
        )
        [found] = self.in_frames(function, f"`${{innerWidth}} ${{innerHeight}}` === '{size}'")
        return found

    def press_in_large(self, what: str) -> None:
        """Tap the middle of the first thing `what` selects in the sketch that is open large."""
        self.press_in(LARGE, what)

    def press(self, what: str) -> None:
        """Tap, or click with a mouse, the middle of the first thing `what` selects."""
        middle = (
            "what => { const q = document.querySelector(what).getBoundingClientRect(); "
            "return [q.x + q.width / 2, q.y + q.height / 2]; }"
        )
        self._press_once_still(lambda: self.ask(middle, what))

    def press_in(self, frame: str, what: str) -> None:
        """Tap, or click with a mouse, the middle of the first thing `what` selects in `frame`."""
        self._press_once_still(lambda: self._middle(frame, what))

    def _press_once_still(self, where: Callable[[], Sequence[float]]) -> None:
        """Press where `where` says, once that stands still: a slow computer may still be opening
        or scrolling to it."""
        at = where()
        for _ in range(20):
            self.wait(0.1)
            before, at = at, where()
            if at == before:
                break
        (self.tap if self._window.touched else self.click)(*at)

    def _middle(self, frame: str, what: str) -> tuple[float, float]:
        """Where in the window the middle of the first thing `what` selects in `frame` stands."""
        x, y = self.in_frame(
            frame,
            f"() => {{ const q = document.querySelector({what!r}).getBoundingClientRect(); "
            "return [q.x + q.width / 2, q.y + q.height / 2]; }",
        )
        left, top = self.ask(
            "what => { const q = document.querySelector(what).getBoundingClientRect(); "
            "return [q.left, q.top]; }",
            frame,
        )
        return x + left, y + top

    def click(self, x: float, y: float) -> None:
        for kind in ("mousePressed", "mouseReleased"):
            self._tell("Input.dispatchMouseEvent", type=kind, x=x, y=y, button="left", clickCount=1)
        self.wait(0.3)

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
    assert (
        explorer.ask("() => document.querySelector('.explorer-preview button').offsetHeight")
        >= FINGER
    )

    explorer.press(pressed)
    assert explorer.ask(IS_LARGE)
    assert explorer.ask(
        "() => document.querySelector('.explorer-large h2').textContent"
    ).startswith("First coffee")
    left, top, right, bottom, held = explorer.ask(
        "() => { const e = document.querySelector('.explorer-large iframe'); "
        "const q = e.getBoundingClientRect(); "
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
        assert explorer.ask("() => document.querySelectorAll('.explorer-large iframe').length") == 0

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
    explorer = explores(COMPUTER, ".explorer-frame")
    count = "() => document.querySelectorAll('.explorer-preview').length"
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


# --- a part picked in the outline leads to the page of its element --------------------------------

FOLD = "main details"
NOW = f"{FOLD} figure:last-child .explorer-frame"
#: Whether the fold is open, and where in the window the frame in it stands.
STANDS_IN_FOLD = (
    "what => { const e = document.querySelector(what); "
    "return [location.hash, e.closest('details').open, e.getBoundingClientRect().top]; }"
)
PAGE_BUTTON = "[data-its] + div .sketch-outline-page"
#: The buttons that show in the outline, each by its words and its height.
PAGE_BUTTONS = (
    "() => [...document.querySelectorAll('.sketch-outline-page')]"
    ".filter(e => e.offsetHeight).map(e => [e.textContent, e.offsetHeight])"
)
#: Picks nothing yet: marks the row of the part that shows the element of a number, and shows it.
FIND = """() => {
  document.querySelector('[data-its]')?.removeAttribute('data-its');
  const row = [...document.querySelectorAll('.sketch-outline-row')].find(e => e.querySelector('small').textContent.startsWith('NUMBER'));
  row.dataset.its = 1;
  row.scrollIntoView({ block: 'center' });
}"""  # noqa: E501 - a script, a step to a line


def picks(explorer: Explorer, frame: str, number: str) -> None:
    """Pick the part that shows the element `number` in the outline shown in `frame`."""
    explorer.in_frame(frame, FIND.replace("NUMBER", number))
    explorer.press_in(frame, "[data-its]")
    explorer.in_frame(
        frame,
        "() => { document.querySelector('[data-its] + div').lastElementChild?"
        ".scrollIntoView({ block: 'nearest' }); }",
    )


def opens_its_page(explorer: Explorer, frame: str) -> None:
    """Press the one button the picked part shows, which a finger can hit, once a slow computer
    has shown it."""
    shown = explorer.in_frame(frame, PAGE_BUTTONS)
    for _ in range(20):
        if shown:
            break
        explorer.wait(0.25)
        shown = explorer.in_frame(frame, PAGE_BUTTONS)
    assert [words for words, _ in shown] == ["Open its page"]
    assert shown[0][1] >= FINGER
    explorer.press_in(frame, PAGE_BUTTON)
    explorer.wait(0.5)


def goes_back(explorer: Explorer) -> None:
    explorer.ask("() => { history.back(); }")
    explorer.wait(0.5)


def test_large_a_picked_part_leads_to_its_page_and_the_way_back_to_the_sketch(
    explores: Explores,
) -> None:
    explorer = explores(SMALL)
    before = explorer.ask(STANDS)
    explorer.press(OPENS)
    for _ in range(3):  # Shown, hidden and shown again, which lists the parts anew.
        explorer.press_in_large(BUTTON)
    assert explorer.in_large(PAGE_BUTTONS) == []
    picks(explorer, LARGE, "el-002")
    opens_its_page(explorer, LARGE)
    assert not explorer.ask(IS_LARGE)
    assert explorer.ask(STANDS) == [f"#{cart.STAND}", 0]
    assert explorer.ask(cart.HEADING).startswith("Coffee stand")
    assert explorer.ask("() => document.activeElement.localName") == "main"

    for _ in range(2):  # As often as the person goes there and back.
        goes_back(explorer)
        assert explorer.ask(IS_LARGE)
        assert explorer.ask(STANDS)[0] == before[0]
        goes_back(explorer)
        assert not explorer.ask(IS_LARGE) and explorer.ask(STANDS) == before
        explorer.ask("() => { history.go(2); }")
        explorer.wait(0.5)
        assert not explorer.ask(IS_LARGE)
        assert explorer.ask(STANDS)[0] == f"#{cart.STAND}"
    goes_back(explorer)
    explorer.press(CLOSE)
    explorer.wait(0.5)
    assert not explorer.ask(IS_LARGE) and explorer.ask(STANDS) == before
    assert explorer.messages() == []


def test_in_a_wide_window_a_picked_part_leads_to_its_page_and_back(explores: Explores) -> None:
    explorer = explores(COMPUTER, ".explorer-frame")
    explorer.press_in(IN_PLACE, BUTTON)
    picks(explorer, IN_PLACE, "el-003")
    before = explorer.ask(STANDS)
    opens_its_page(explorer, IN_PLACE)
    assert explorer.ask(STANDS) == [f"#{cart.BARISTA}", 0]
    goes_back(explorer)
    assert explorer.ask(STANDS) == before
    assert explorer.messages() == []


@pytest.mark.parametrize("number", ["el-003", "el-002"], ids=["another-page", "the-page-shown"])
def test_the_way_back_leads_to_a_sketch_in_an_opened_fold(explores: Explores, number: str) -> None:
    explorer = explores(COMPUTER, ".explorer-frame")
    explorer.ask("at => { location.hash = at; }", cart.STAND)
    explorer.wait(0.5)
    explorer.ask("what => document.querySelector(what).scrollIntoView({ block: 'center' })", FOLD)
    explorer.press(f"{FOLD} summary")
    explorer.wait(0.5)
    # The two sides are one size, and `in_frame` tells a frame by its size.
    explorer.ask("what => { document.querySelector(what).style.width = '440px'; }", NOW)
    explorer.ask("what => document.querySelector(what).scrollIntoView({ block: 'center' })", NOW)
    explorer.wait(0.5)
    explorer.press_in(f"{NOW} iframe", BUTTON)
    picks(explorer, f"{NOW} iframe", number)
    before = explorer.ask(STANDS_IN_FOLD, NOW)
    opens_its_page(explorer, f"{NOW} iframe")
    assert explorer.ask("() => scrollY") == 0
    if number == "el-002":  # Its page is the one shown, whose fold the person may close there.
        explorer.ask("what => { document.querySelector(what).open = false; }", FOLD)
        explorer.wait(0.5)
    goes_back(explorer)
    assert explorer.ask(STANDS_IN_FOLD, NOW) == before

    explorer.ask("what => { document.querySelector(what).open = false; }", FOLD)
    explorer.wait(0.5)
    explorer.ask("() => { history.forward(); }")
    explorer.wait(0.5)
    goes_back(explorer)
    assert not explorer.ask("what => document.querySelector(what).open", FOLD)  # As it was left.
    assert explorer.messages() == []


def test_a_part_of_the_element_whose_page_is_shown_leads_to_its_top_and_back(
    explores: Explores,
) -> None:
    explorer = explores(SMALL)
    explorer.ask("at => { location.hash = at; }", cart.STAND)
    explorer.wait(0.5)
    explorer.ask("() => { document.querySelector('main details').open = true; }")
    explorer.ask(
        "() => document.querySelector('main details .explorer-preview')"
        ".scrollIntoView({ block: 'center' })"
    )
    before = explorer.ask(STANDS)
    assert before[1] > 0
    explorer.press("main details .explorer-preview button")
    explorer.press_in_large(BUTTON)
    picks(explorer, LARGE, "el-002")
    opens_its_page(explorer, LARGE)
    assert not explorer.ask(IS_LARGE) and explorer.ask(STANDS) == [before[0], 0]
    goes_back(explorer)
    assert explorer.ask(IS_LARGE)
    goes_back(explorer)
    assert not explorer.ask(IS_LARGE) and explorer.ask(STANDS) == before


def test_a_part_of_the_element_whose_page_is_shown_closes_the_list_over_it(
    explores: Explores,
) -> None:
    explorer = explores(SMALL)
    explorer.ask("at => { location.hash = at; }", cart.STAND)
    explorer.wait(0.5)
    explorer.press(".explorer-list summary")
    list_is_open = "() => document.querySelector('.explorer-list details').open"
    assert explorer.ask(list_is_open)
    explorer.ask("() => { document.querySelector('main details').open = true; }")
    explorer.ask(
        "() => document.querySelector('main details .explorer-preview')"
        ".scrollIntoView({ block: 'center' })"
    )
    explorer.press("main details .explorer-preview button")
    explorer.press_in_large(BUTTON)
    picks(explorer, LARGE, "el-002")
    opens_its_page(explorer, LARGE)
    assert not explorer.ask(IS_LARGE) and explorer.ask(STANDS) == [f"#{cart.STAND}", 0]
    assert not explorer.ask(list_is_open)


def test_a_part_with_no_page_of_its_own_shows_no_button(explores: Explores, here: World) -> None:
    saved = here.root / cart.HOME / cart.SKETCH / f"{cart.SKETCH}.html"
    page = saved.read_text(encoding="utf-8")
    assert 'data-element="el-004-early-customer"' in page
    saved.write_text(page.replace('data-element="el-004-', 'data-element="el-099-'), "utf-8")
    explorer = explores(SMALL)
    explorer.press(OPENS)
    explorer.press_in_large(BUTTON)
    picks(explorer, LARGE, "el-099")
    assert explorer.in_large(LOOK)["picked"]
    assert explorer.in_large(PAGE_BUTTONS) == []
    picks(explorer, LARGE, "el-003")
    assert len(explorer.in_large(PAGE_BUTTONS)) == 1


@pytest.mark.parametrize("window", [SMALL, COMPUTER], ids=["large", "in-place"])
def test_a_word_from_a_sketch_leads_only_to_an_element_the_page_holds(
    explores: Explores, window: Window
) -> None:
    explorer = explores(window, PREVIEW if window is SMALL else ".explorer-frame")
    if window is SMALL:
        explorer.press(OPENS)
    frame = LARGE if window is SMALL else IN_PLACE
    before = explorer.ask(STANDS)
    # After the frame has answered, since what it tells may close it.
    tells = "() => {{ setTimeout(() => parent.postMessage({}, '*'), 50); }}"
    for told in (
        "{ opens: 'el-099' }",
        "{ opens: 'https://example.org/' }",
        "{ opens: '#looks' }",
        "{ opens: 'looks' }",
        "{ opens: '__proto__' }",
        f"{{ opens: '{cart.STAND}' }}",
        "{ opens: ['el-002'] }",
        "'el-002'",
        "null",
    ):
        explorer.in_frame(frame, tells.format(told))
        explorer.wait(0.2)
        assert explorer.ask(STANDS) == before, told
        assert explorer.ask(IS_LARGE) == (window is SMALL), told
    explorer.in_frame(frame, tells.format("{ opens: 'el-002' }"))
    explorer.wait(0.5)
    assert explorer.ask(STANDS) == [f"#{cart.STAND}", 0]
    assert explorer.messages() == []


def test_a_sketch_opened_from_its_own_file_shows_no_button(shared: Any, here: World) -> None:
    saved = here.root / cart.HOME / cart.SKETCH / f"{cart.SKETCH}.html"
    shown = Shown(shared.open(saved.read_text(encoding="utf-8"), (360, 740)), SMALL)
    shown.press(BUTTON)
    shown.press(".sketch-outline-row")
    assert shown.look()["picked"]
    assert shown.ask(PAGE_BUTTONS) == []
