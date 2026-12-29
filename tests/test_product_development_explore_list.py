"""product-development's sketch explorer and its list of everything: in a wide window it stands open
beside the page, and in a narrow one it is folded away under one line above it, until the person
opens it to find a thing or to pick one.

Read in a real browser, as `test_product_development_explore_phone` reads its sketches, and skipped
where that is."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

import pytest

from tests import product_development_world as pd
from tests import test_product_development_explore as cart
from tests.product_development_pages import WINDOWS, explorer
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_explore_phone import Explorer
from tests.test_product_development_sketch_page_sizes import FINGER, Window

UPRIGHT, SIDEWAYS, WIDE = WINDOWS["phone"], WINDOWS["phone-sideways"], WINDOWS["wide"]
#: As narrow as a phone's, with a mouse.
NARROW = Window(600, 800, False, 0)

SAYS = "Find by name, or pick from the list"
LINE, FIND = ".explorer-list summary", ".explorer-find-words"
TO_THE_STAND = f'.explorer-list a[href="#{cart.STAND}"]'

#: What of the list shows, and where it, the page and what stands over both are.
LIST = """() => {
  const box = what => document.querySelector(what).getBoundingClientRect();
  const shows = what => Boolean(document.querySelector(what)?.checkVisibility({ contentVisibilityAuto: true }));
  const list = box('.explorer-list'), page = box('main');
  return { line: shows('.explorer-list summary'), finds: shows('.explorer-find-words'),
    names: shows('.explorer-groups'), under: box('.explorer-top').bottom, top: list.top,
    bottom: list.bottom, right: list.right, page: [page.left, page.top] };
}"""  # noqa: E501 - each line is one step
FOCUSED = """() => { const e = document.activeElement;
  return e.localName === 'main' ? 'the page' : e.textContent || e.type; }"""
STANDS = "() => [location.hash.slice(1), scrollY]"

Opens = Callable[..., Explorer]


@pytest.fixture(scope="module")
def explored(tmp_path_factory: pytest.TempPathFactory) -> str:
    return explorer(tmp_path_factory.mktemp("explorer"), "The lever, and where the hand sits")


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as started:
        yield started


@pytest.fixture
def opens(shared: Any, explored: str) -> Opens:
    """Open the explorer in `window`, as the command does, on its first page."""

    def go(window: Window) -> Explorer:
        return Explorer(shared.open(explored, (window.width, window.height)), window)

    return go


def is_open(shown: Explorer) -> bool:
    """Whether the list can be used, all of it or nothing of it."""
    seen = shown.ask(LIST)
    assert seen["finds"] == seen["names"], seen
    return seen["finds"]


def typed(shown: Explorer, words: str) -> None:
    shown._tell("Input.insertText", text=words)
    shown.wait(0.2)


def entered(shown: Explorer) -> None:
    """Press Enter, as a keyboard does, which types a line's end too."""
    key = {"key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13}
    shown._tell("Input.dispatchKeyEvent", type="keyDown", text="\r", **key)
    shown._tell("Input.dispatchKeyEvent", type="keyUp", **key)
    shown.wait(0.5)


def turned(shown: Explorer, width: int, height: int) -> None:
    """Give the window another size, as a phone turned or a window drawn wider has."""
    shown._tell(
        "Emulation.setDeviceMetricsOverride",
        width=width,
        height=height,
        deviceScaleFactor=0,
        mobile=False,
    )
    cart.until(shown, "width => innerWidth === width", width)
    shown.wait(0.3)


@pytest.mark.parametrize(
    "window", [UPRIGHT, SIDEWAYS, NARROW], ids=["upright", "sideways", "mouse"]
)
def test_in_a_narrow_window_the_list_is_one_line_until_it_is_pressed(
    opens: Opens, window: Window
) -> None:
    shown = opens(window)
    folded = shown.ask(LIST)
    assert folded["line"] and not is_open(shown)
    assert shown.ask("what => document.querySelector(what).textContent", LINE) == SAYS
    assert (folded["top"], folded["page"]) == (folded["under"], [0, folded["bottom"]])
    high = shown.ask("what => document.querySelector(what).offsetHeight", LINE)
    assert high >= (FINGER if window.touched else 0) and folded["bottom"] - folded["top"] < 2 * high

    shown.press(LINE)
    opened = shown.ask(LIST)
    assert opened["line"] and is_open(shown)  # The line stays, to close it by.
    assert opened["bottom"] - folded["bottom"] == pytest.approx(0.42 * window.height, abs=1)
    assert opened["page"][1] == opened["bottom"] < window.height

    shown.press(LINE)
    assert shown.ask(LIST) == folded
    assert shown.messages() == []


def test_in_a_wide_window_the_list_stands_open_beside_the_page(opens: Opens) -> None:
    shown = opens(WIDE)
    seen = shown.ask(LIST)
    assert is_open(shown) and not seen["line"]
    assert (seen["top"], seen["bottom"]) == (seen["under"], WIDE.height)
    assert seen["page"] == [seen["right"], seen["under"]]
    shown.press(TO_THE_STAND)
    cart.until(shown, "at => location.hash.slice(1) === at", cart.STAND)
    assert is_open(shown)


@pytest.mark.parametrize("window", [UPRIGHT, SIDEWAYS], ids=["upright", "sideways"])
def test_a_thing_picked_from_the_list_closes_it_and_shows_its_page(
    opens: Opens, window: Window
) -> None:
    shown = opens(window)
    for _ in range(2):  # The second time, it is the page shown already.
        shown.press(LINE)
        shown.ask(
            "what => document.querySelector(what).scrollIntoView({ block: 'center' })", TO_THE_STAND
        )
        shown.press(TO_THE_STAND)
        cart.until(shown, f"() => ({cart.HEADING})().startsWith('Coffee stand')")
        assert not is_open(shown)
        assert shown.ask(STANDS) == [cart.STAND, 0]
        assert shown.ask(FOCUSED) == "the page"

    shown.press(LINE)
    shown.press(FIND)
    typed(shown, "barista")
    entered(shown)
    assert shown.ask(cart.HEADING).startswith("Barista")
    assert not is_open(shown)
    assert shown.ask(FOCUSED) == "the page"


def test_the_list_opens_at_its_search_box_whatever_page_is_shown(opens: Opens) -> None:
    shown = opens(SIDEWAYS)
    cart.goes(shown, cart.OPEN)  # A request, far down the list.
    shown.press(LINE)
    in_sight = """() => { const q = document.querySelector('.explorer-find-words').getBoundingClientRect(),
      held = document.querySelector('.explorer-list-held').getBoundingClientRect();
      return q.top >= held.top - 1 && q.bottom <= held.bottom + 1; }"""  # noqa: E501 - a script, a step to a line
    assert shown.ask(in_sight)


def test_going_back_shows_the_same_place_though_the_list_was_open_there(opens: Opens) -> None:
    shown = opens(UPRIGHT)
    shown.press(LINE)
    shown.ask("() => scrollTo(0, 350)")
    shown.wait(0.5)
    where = "() => document.querySelector('main').getBoundingClientRect().top"
    before = shown.ask(where)
    cart.goes(shown, cart.STAND)
    assert not is_open(shown)
    shown.ask("() => history.back()")
    cart.until(shown, "() => !location.hash")
    shown.wait(0.3)
    assert not is_open(shown)
    assert shown.ask(where) == pytest.approx(before, abs=1)


def test_a_window_made_wide_shows_the_list_and_keeps_what_was_typed(opens: Opens) -> None:
    shown = opens(UPRIGHT)
    found = "() => [document.querySelector('.explorer-find-words').value, document.querySelector('.explorer-found').textContent]"  # noqa: E501 - a script
    shown.press(LINE)
    shown.press(FIND)
    typed(shown, "barista")
    says = shown.ask(found)
    assert says[0] == "barista" and says[1].endswith("found")

    turned(shown, 932, 430)
    assert is_open(shown) and not shown.ask(LIST)["line"]
    assert shown.ask(found) == says and shown.ask(FOCUSED) == "search"
    turned(shown, 360, 740)
    assert is_open(shown) and shown.ask(LIST)["line"]  # Whoever types there goes on typing.
    assert shown.ask(found) == says and shown.ask(FOCUSED) == "search"

    shown.press(LINE)
    assert not is_open(shown)
    turned(shown, 932, 430)
    assert is_open(shown) and shown.ask(found) == says
    turned(shown, 360, 740)
    assert not is_open(shown) and shown.ask(LIST)["line"]
    shown.press(LINE)
    assert shown.ask(found) == says
    assert shown.messages() == []


@pytest.mark.parametrize("opened", [False, True], ids=["list-folded", "list-open"])
def test_the_page_stays_at_its_place_as_the_window_narrows_and_widens(
    opens: Opens, opened: bool
) -> None:
    """Asked without the browser's own hold on what is in sight, which not every browser has."""
    shown = opens(NARROW)
    shown.ask("() => { document.documentElement.style.overflowAnchor = 'none'; }")
    if opened:
        shown.press(LINE)
    shown.ask("() => scrollTo(0, 500)")
    shown.wait(0.5)
    where = "() => document.querySelector('main').getBoundingClientRect().top"
    before = shown.ask(where)
    assert before < 0
    for window in (WIDE, NARROW):
        turned(shown, window.width, window.height)
        assert shown.ask(where) == pytest.approx(before, abs=1), window


def test_whoever_types_in_the_list_still_sees_it_as_the_window_narrows(opens: Opens) -> None:
    shown = opens(WIDE)
    shown.ask("() => scrollTo(0, 500)")
    shown.wait(0.5)
    shown.press(FIND)
    typed(shown, "barista")
    turned(shown, NARROW.width, NARROW.height)
    assert is_open(shown) and shown.ask(FOCUSED) == "search"
    top, bottom = shown.ask(
        "what => { const q = document.querySelector(what).getBoundingClientRect(); "
        "return [q.top, q.bottom]; }",
        FIND,
    )
    assert top >= 0 and bottom <= NARROW.height


def test_the_keyboard_and_a_screen_reader_open_and_close_the_list(opens: Opens) -> None:
    shown = opens(NARROW)

    def told() -> list[bool]:
        """Whether a screen reader is told that the line is open, for each such line."""
        page = shown._page
        tree = page._browser.answer("Accessibility.getFullAXTree", session=page._session)
        lines = [
            each
            for each in tree["result"]["nodes"]
            if each.get("name", {}).get("value") == SAYS and each["role"]["value"] != "StaticText"
        ]
        return [
            what["value"]["value"]
            for each in lines
            for what in each["properties"]
            if what["name"] == "expanded"
        ]

    for _ in range(20):
        shown.key("Tab", 9)
        if shown.ask(FOCUSED) == SAYS:
            break
    assert shown.ask(FOCUSED) == SAYS
    assert told() == [False]
    entered(shown)
    assert is_open(shown) and told() == [True]
    shown.key("Tab", 9)
    assert shown.ask(FOCUSED) == "search"  # What it opened comes next.
    shown.ask("what => document.querySelector(what).focus()", LINE)
    entered(shown)
    assert not is_open(shown) and told() == [False]
    shown.key("Tab", 9)
    assert shown.ask("() => !!document.activeElement.closest('main')")  # Nothing folded is met.


@pytest.mark.parametrize("window", [UPRIGHT, WIDE], ids=["upright", "wide"])
@pytest.mark.parametrize("opened", [False, True], ids=["as-it-opens", "list-pressed"])
def test_the_skip_link_leads_past_the_list(opens: Opens, window: Window, opened: bool) -> None:
    shown = opens(window)
    if opened and window is not WIDE:
        shown.press(LINE)
    shown.ask("() => document.querySelector('[data-skip]').focus()")
    entered(shown)
    assert shown.ask(FOCUSED) == "the page"
    assert is_open(shown) == (opened or window is WIDE)
    shown.key("Tab", 9)
    assert shown.ask("() => !!document.activeElement.closest('main')")
