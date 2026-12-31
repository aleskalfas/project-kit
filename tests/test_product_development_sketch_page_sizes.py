"""A sketch's page in windows of several sizes (product-development DEC-007 points 2 and 7): on a
phone held either way, a tablet and a computer, its drawing, its outline and the bar that steps
through its frames each keep a room of their own, and a finger reaches all of it.

Read in a real browser, whose window is sized by the browser's own emulation, since one that shows
no window takes none as narrow as a phone's. The tests skip where `test_product_development_browser`
skips its own."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any, NamedTuple

import pytest

from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_sketch_page import REFERENCE, SKETCH, put_together

#: The least a finger needs to hit a thing, in px.
FINGER = 44


class Window(NamedTuple):
    """A window's size in px, whether a finger is what points in it, and the least share of its
    width the drawing takes, with the outline open too."""

    width: int
    height: int
    touched: bool
    share: float


PHONE = Window(412, 730, True, 1)
COMPUTER = Window(1600, 900, False, 0.75)
WINDOWS = {
    "phone": PHONE,
    "phone-sideways": Window(780, 340, True, 0.55),
    "small-phone-sideways": Window(568, 320, True, 0.55),
    "tablet": Window(820, 1180, True, 1),
    "computer": COMPUTER,
}

#: Where things stand in the window, each as its left, top, right and bottom, and which names of
#: parts show. `frame` is all that belongs to the frames shown, their captions and notes too.
LOOK = """() => {
  const shown = what => [...document.querySelectorAll(what)].filter(e => e.getClientRects().length);
  const box = e => { const { left, top, right, bottom } = e.getBoundingClientRect(); return [left, top, right, bottom]; };
  const boxes = shown('[data-frame-edge], [data-caption], [data-note], [data-annotation]').map(box);
  const least = i => Math.min(...boxes.map(b => b[i])), most = i => Math.max(...boxes.map(b => b[i]));
  const lit = document.querySelector('.sketch-outline-box.is-on text');
  return {
    window: [innerWidth, innerHeight],
    button: box(shown('.sketch-outline-button')[0]),
    outline: shown('.sketch-outline').map(box)[0] ?? null,
    bar: shown('.sketch-steps, .sketch-steps *').map(box),
    drawing: box(document.querySelector('[data-drawing]')),
    frame: boxes.length ? [least(0), least(1), most(2), most(3)] : null,
    names: shown('.sketch-outline-box text').map(e => e.textContent),
    picked: lit?.textContent ?? null,
    words: shown('.sketch-outline-about').map(box),
  };
}"""  # noqa: E501 - each line is one step

BUTTON = ".sketch-outline-button"
NEXT = ".sketch-steps button:last-of-type"
ALL = ".sketch-steps button:nth-of-type(2)"

Box = list[float]


class Shown:
    """A page in a window, pointed at as a person does there."""

    def __init__(self, page: Any, window: Window) -> None:
        self._page = page
        self._window = window
        self._tell(
            "Emulation.setDeviceMetricsOverride",
            width=window.width,
            height=window.height,
            deviceScaleFactor=0,
            mobile=window.touched,
        )
        self._tell("Emulation.setTouchEmulationEnabled", enabled=window.touched)
        page.wait(0.2)

    def _tell(self, method: str, **params: Any) -> None:
        # The driver gives a page no size, no finger and no key of its own.
        self._page._browser.call(method, session=self._page._session, **params)

    def ask(self, function: str, *arguments: Any) -> Any:
        return self._page.ask(function, *arguments)

    def look(self) -> dict[str, Any]:
        return self.ask(LOOK)

    def press(self, what: str) -> None:
        """Tap, or click with a mouse, the middle of the first thing `what` selects."""
        x, y = self.ask(
            "what => { const q = document.querySelector(what).getBoundingClientRect(); "
            "return [q.x + q.width / 2, q.y + q.height / 2]; }",
            what,
        )
        self.press_at(x, y)

    def press_at(self, x: float, y: float) -> None:
        """Tap, or click with a mouse, the point that lies so far across and down the window."""
        if self._window.touched:
            self._tell(
                "Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}]
            )
            self._tell("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
        else:
            for kind in ("mousePressed", "mouseReleased"):
                self._tell(
                    "Input.dispatchMouseEvent", type=kind, x=x, y=y, button="left", clickCount=1
                )
        self._page.wait(0.2)

    def key(self, name: str, code: int) -> None:
        for kind in ("keyDown", "keyUp"):
            self._tell(
                "Input.dispatchKeyEvent",
                type=kind,
                key=name,
                code=name,
                windowsVirtualKeyCode=code,
            )
        self._page.wait(0.5)


Shows = Callable[[str, Window], Shown]


@pytest.fixture(scope="module")
def shows(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Shows]:
    """Shows a page, as the save would write it, in a window."""
    with shared_browser_in(tmp_path_factory.mktemp("project")) as browser:
        yield lambda page, window: Shown(browser.open(put_together(page, {}, "")), window)


def within(inner: Box, outer: Box) -> bool:
    """Whether `inner` lies in `outer`, but for a rounding."""
    return (
        inner[0] >= outer[0] - 1
        and inner[1] >= outer[1] - 1
        and inner[2] <= outer[2] + 1
        and inner[3] <= outer[3] + 1
    )


def overlap(one: Box, other: Box) -> bool:
    """Whether the two lie over one another by more than a rounding."""
    across = min(one[2], other[2]) - max(one[0], other[0])
    return across > 1 and min(one[3], other[3]) - max(one[1], other[1]) > 1


def filled(inner: Box, outer: Box) -> float:
    """How much of `outer` `inner` takes, in the direction in which it takes more."""
    return max(
        (inner[2] - inner[0]) / (outer[2] - outer[0]), (inner[3] - inner[1]) / (outer[3] - outer[1])
    )


@pytest.mark.parametrize("window", WINDOWS.values(), ids=WINDOWS)
def test_the_drawing_the_outline_and_the_bar_each_keep_their_room(
    shows: Shows, window: Window
) -> None:
    shown = shows(REFERENCE, window)
    whole: Box = [0, 0, window.width, window.height]
    for opened in (False, True):
        if opened:
            shown.press(BUTTON)
        for alone in (False, True):
            shown.press(NEXT if alone else ALL)
            seen = shown.look()
            case = f"outline {opened}, one frame {alone}: {seen}"
            assert seen["window"] == [window.width, window.height], case
            assert (seen["outline"] is not None) == opened, case
            assert all(within(each, whole) for each in (seen["button"], *seen["bar"])), case
            rooms = [seen["bar"][0], seen["drawing"], *([seen["outline"]] if opened else [])]
            for index, room in enumerate(rooms):
                assert within(room, whole), case
                assert not any(overlap(room, other) for other in rooms[:index]), case
            assert not opened or not overlap(seen["button"], seen["outline"]), case
            left, _, right, _ = seen["drawing"]
            assert right - left >= window.share * window.width, case
            assert within(seen["frame"], seen["drawing"]), case
            assert not alone or filled(seen["frame"], seen["drawing"]) > 0.9, case


def test_on_a_phone_the_drawing_stands_under_the_button_and_the_outline_under_it(
    shows: Shows,
) -> None:
    shown = shows(REFERENCE, PHONE)
    shown.press(BUTTON)
    seen = shown.look()
    assert seen["button"][3] <= seen["drawing"][1] <= seen["button"][3] + 12
    assert seen["drawing"][3] <= seen["outline"][1] <= seen["drawing"][3] + 20
    before = shown.ask(
        "() => { const o = document.querySelector('.sketch-outline'); o.scrollTop = 200; "
        "return [o.scrollTop, scrollY, document.body.scrollTop]; }"
    )
    assert before == [200, 0, 0]
    assert shown.look()["drawing"] == seen["drawing"]


def test_where_names_would_hide_the_drawing_only_the_picked_parts_shows(shows: Shows) -> None:
    drawer, rider = "spares-drawer", ".sketch-outline > ul > li:nth-child(4) > button"
    shown = shows(REFERENCE, PHONE)
    shown.press(NEXT)
    shown.press(BUTTON)
    assert shown.look()["names"] == []
    shown.press(f'[data-part="{drawer}"]')
    seen = shown.look()
    assert (seen["picked"], seen["names"]) == (drawer, [drawer])
    assert within(seen["words"][0], seen["outline"])
    shown.ask("what => document.querySelector(what).scrollIntoView()", rider)
    shown.press(rider)
    seen = shown.look()
    assert (seen["picked"], seen["names"]) == ("rider", ["rider"])

    on_a_computer = shows(REFERENCE, COMPUTER)
    on_a_computer.press(BUTTON)
    rows = "() => [...document.querySelectorAll('.sketch-outline-row b')].map(e => e.textContent)"
    assert sorted(on_a_computer.look()["names"]) == sorted(on_a_computer.ask(rows))


def test_all_a_finger_presses_is_large_enough_for_it(shows: Shows) -> None:
    shown = shows(REFERENCE, PHONE)
    shown.press(BUTTON)
    shown.press('[data-part="spares-drawer"]')
    small = shown.ask(
        "least => [...document.querySelectorAll('button')].filter(e => e.offsetHeight)"
        ".filter(e => e.offsetHeight < least || e.offsetWidth < least).map(e => e.textContent)",
        FINGER,
    )
    assert small == []


def test_a_frame_shown_alone_keeps_what_the_page_defines_and_leaves_the_rest(shows: Shows) -> None:
    """The counter still hides the mechanic's legs, by a clip that stands outside the frame."""
    shown = shows(REFERENCE, COMPUTER)
    shown.press(NEXT)
    shown.press(BUTTON)
    seen = shown.ask(
        "() => [document.querySelector('[data-title]').getClientRects().length, "
        "[...document.querySelectorAll('.sketch-outline-row')].map(e => e.textContent)"
        ".filter(e => e.endsWith('not drawn yet'))]"
    )
    assert seen == [0, []]


@pytest.mark.parametrize("asks", ["", '<meta name="viewport" content="width=1600">'])
def test_a_page_is_laid_out_as_wide_as_the_phone_whatever_its_writer_put_in(
    shows: Shows, asks: str
) -> None:
    shown = shows(SKETCH.replace("<head>", f"<head>{asks}"), PHONE)
    assert shown.look()["window"] == [PHONE.width, PHONE.height]


@pytest.mark.parametrize("window", [PHONE, COMPUTER], ids=["phone", "computer"])
def test_a_high_drawing_scrolls_in_its_room_by_a_key_too(shows: Shows, window: Window) -> None:
    shown = shows(REFERENCE.replace("0 0 1600 860", "0 0 1600 4000"), window)
    shown.press(BUTTON)
    room, top = shown.ask(
        "() => [document.body, document.querySelector('[data-drawing]')]"
        ".map(e => e.getBoundingClientRect()).map((q, i) => i ? q.top : [q.left, q.top, q.right, q.bottom])"  # noqa: E501
    )
    seen = shown.look()
    assert not overlap(room, seen["outline"]) and not overlap(room, seen["bar"][0])
    shown.key("PageDown", 34)
    assert shown.look()["drawing"][1] < top - 50
