"""What product-development's elements take after, as both pages a person opens show it (DEC-016
points 1 to 4): the sketch explorer tells of an element the real things it was thought up from, and
of a request and of the sketch drawn for it what its sketcher was given of them, and where that one
did not say that it read it, and tells why one needs a look item by item; and the page of a
product's field places names, beside a used thing, the elements that take after it. Each is built
by its command from what the commands wrote, and read in a real browser, down to a window 320 pixels
wide."""

from __future__ import annotations

import re
import webbrowser
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_brings import LINKS_FILE, ORDER, SKETCH, brought_file, cafe
from tests.product_development_field_place import LEVER, PLACE, lay
from tests.product_development_models import (
    FAEMA,
    GAGGIA,
    MOVED,
    PRESSING,
    PUMP,
    SHOWED,
    said_of,
    side,
)
from tests.product_development_pages import WINDOWS, amiss_in
from tests.product_development_place_review import judgeable, reviewed
from tests.product_development_viewer import PRODUCT
from tests.product_development_world import DECIDED, World, ok
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_explore import goes
from tests.test_product_development_sketch_brought import WHEEL_LEVER, saves, wheel_brings
from tests.test_product_development_sketch_page_sizes import Shown, Window
from tests.test_product_development_takes_after import (
    HALL,
    MEND,
    NOTE,
    PULL,
    WHEEL,
    WHY,
    in_part,
    links,
    written,
)
from tests.test_product_development_takes_after_looks import aside, drafts_a_gap, model_aside

BUILT = ".agent-workspace/product-development/{}/" + f"{PRODUCT}.html"
UNREAD = "Its sketcher did not say that it read what its request brings of real things."

#: The windows both pages are read in here: those every page is held to, and a phone narrower still.
NARROW = Window(320, 640, True, 0)
READ_IN = {**WINDOWS, "narrow": NARROW}

#: The lines of the part of the page under the heading that `named` begins, as a person reads them.
PART = """named => [...document.querySelectorAll('main section')]
  .find(each => each.querySelector('h2').textContent.startsWith(named))
  ?.innerText.split('\\n').map(each => each.trim()).filter(Boolean) ?? []"""

#: The same of the card of the used thing `id` on the page of field places.
CARD = """id => document.getElementById(id).innerText.split('\\n').map(each => each.trim())
  .filter(Boolean)"""

#: The lines of the page shown, likewise.
MAIN = """() => document.querySelector('main').innerText.split('\\n').map(each => each.trim())
  .filter(Boolean)"""

#: What pointing at the mark of the page's first thing that needs a look says.
POINTED = "() => document.querySelector('main .explorer-tag-look').title.split('\\n')"

#: What a press on the name of an item in that part leads to.
PRESS = """name => { [...document.querySelectorAll('main section a')]
  .find(each => each.textContent.startsWith(name)).click(); }"""


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module, since its start is slow."""
    root = tmp_path_factory.mktemp("project")
    with shared_browser_in(root, pd.LIB["browser"]) as started:
        yield started


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, shared: Any) -> World:
    """The café, whose pages open in the shared browser alone."""
    monkeypatch.setattr(webbrowser, "open", lambda _: True)
    return cafe(tmp_path, monkeypatch)


def explored(here: World, shared: Any, window: Window = WINDOWS["phone"]) -> Any:
    """The sketch explorer, as the command builds it, open in `window`."""
    ok(here, "explore", PRODUCT, "--no-open")
    return _opened(here, shared, "explorer", window)


def places(here: World, shared: Any, window: Window = WINDOWS["phone"]) -> Any:
    """The page of the café's field places, likewise."""
    ok(here, "place_show", PRODUCT, "--no-open")
    return _opened(here, shared, "places", window)


def _opened(here: World, shared: Any, name: str, window: Window) -> Any:
    text = (here.root / BUILT.format(name)).read_text(encoding="utf-8")
    return shared.open(text, (window.width, window.height))


def after(lines: list[str], line: str, many: int) -> list[str]:
    """The `many` lines that follow `line`."""
    assert line in lines, lines
    at = lines.index(line) + 1
    return lines[at : at + many]


# --- the sketch explorer --------------------------------------------------------------------------


def test_an_element_shows_each_thing_it_takes_after_with_the_persons_words(
    here: World, shared: Any
) -> None:
    links(here, WHEEL, LEVER)
    links(here, WHEEL, PRESSING, "--models", GAGGIA)
    links(here, NOTE, MEND)
    page = explored(here, shared)
    goes(page, WHEEL)
    said = page.ask(PART, "What it takes after")
    assert after(said, "Brewing lever", 2) == [
        f"To take: “{PULL}”",
        f"A field place tells of it: pkit product show {LEVER}",
    ]
    assert after(said, "Pressing the water", 2) == [f"To take: “{PULL}”", "Of Gaggia Classica"]
    goes(page, NOTE)
    assert "The mend in sight" in page.ask(PART, "What it takes after")


def test_an_element_that_takes_after_nothing_any_more_has_no_such_part(
    here: World, shared: Any
) -> None:
    links(here, WHEEL, LEVER)
    ok(here, "element_takes_after_drop", WHEEL, LEVER, *WHY, DECIDED)
    page = explored(here, shared)
    for element in (WHEEL, NOTE):
        goes(page, element)
        assert page.ask(PART, "What it takes after") == []


def test_a_thing_the_field_says_otherwise_of_leads_to_what_it_said_and_says(
    here: World, shared: Any
) -> None:
    """The command its page names for all there is to read is one that tells of it."""
    links(here, WHEEL, LEVER)
    in_part(here, "purpose", {"words": "It let the steam out.", "sources": ["lever-manual"]})
    page = explored(here, shared)
    goes(page, WHEEL)
    assert "needs a look" in " ".join(page.ask(PART, "What it takes after"))
    page.ask(PRESS, "Brewing lever")
    page.wait(0.2)
    assert page.ask("() => decodeURIComponent(location.hash.slice(1))") == WHEEL_LEVER
    said = page.ask("() => document.querySelector('main').innerText")
    assert "It pressed the water through the coffee." in said and "It let the steam out." in said
    [told_by] = re.findall(r"pkit product show (\S+)", said)
    assert PULL in ok(here, "show", told_by)


def test_each_part_the_field_says_otherwise_of_is_an_item_with_both_sides(
    here: World, shared: Any
) -> None:
    links(here, WHEEL, LEVER)
    by_hand = said_of("It was pushed up by hand.", "lever-manual", GAGGIA, FAEMA)
    in_part(here, "how-worked", {**by_hand, "holds-for": "Machines of 1961"})
    in_part(here, "purpose", {"mark": "not-found", "models": [GAGGIA]})
    page = explored(here, shared)
    for at in ("looks", WHEEL_LEVER):
        goes(page, at)
        said = page.ask(MAIN)
        assert after(said, "Brewing lever, what it was for", 5) == [
            *("It said", "“It pressed the water through the coffee.”", "Model not asked yet"),
            *("It now says", "Nothing"),
        ]
        assert after(said, "Brewing lever, how it was worked or ran", 9) == [
            "It said",
            "“It was pulled down, and a spring drove it back up.”",
            "Holds for: Machines with a spring · model not asked yet",
            "“It was held down, then pushed up by hand.”",
            "Model not asked yet",
            "It now says",
            "“It was pushed up by hand.”",
            "Holds for: Machines of 1961 · of Gaggia Classica; Faema E61 · not reviewed",
            LEVER,
        ]
        assert not [each for each in said if "the field says otherwise" in each]
        assert page.ask(POINTED) == [
            "Brewing lever, what it was for",
            "Brewing lever, how it was worked or ran",
        ]


def test_a_statement_contested_since_is_an_item_with_how_sure_it_is(
    here: World, shared: Any
) -> None:
    links(here, WHEEL, LEVER)
    flew = "Let go too early, it flew up."
    [at] = [at for at, each in judgeable(here, PLACE).items() if each.words == flew]
    reviewed(here, PLACE, {at: {"verdict": "contradicted"}})
    page = explored(here, shared)
    for at in ("looks", WHEEL_LEVER):
        goes(page, at)
        assert after(page.ask(MAIN), "Brewing lever, what went wrong", 4) == [
            "A review now goes against this, and did not when you last answered.",
            *("It says", f"“{flew}”", "Model not asked yet · contested"),
        ]
    assert page.messages == []


def test_what_was_left_out_shows_beside_the_lines_of_its_part(here: World, shared: Any) -> None:
    place = side()
    counted = "The barista counted to four before letting go."
    left = {"part": "how-worked", "words": counted, "why": "Nobody draws the barista"}
    left |= {"by": pd.PERSON, "at": "2027-01-02T10:00:00+01:00"}
    place["used-things"][0]["left-out"] = [left]
    lay(here, place)
    wheel_brings(here, "a spring drove it back up")
    page = explored(here, shared)
    goes(page, ORDER)
    told = page.ask(PART, "What its elements take after")
    assert after(told, counted, 1) == ["Left out, though it would mislead"]


def test_a_piece_no_longer_one_and_a_gap_the_person_is_asked_about_say_so(
    here: World, shared: Any
) -> None:
    links(here, WHEEL, PRESSING)
    links(here, NOTE, LEVER)
    drafts_a_gap(here)
    ok(here, "place_write", "--unreviewed", PLACE, "--goes-against", f"{NOTE}:{LEVER}", DECIDED)
    written(here, PLACE, {"used-things": [{"number": 5, "pieces": [MOVED, SHOWED]}]})
    page = explored(here, shared)
    goes(page, "looks")
    said = page.ask(MAIN)
    assert "Nothing, since it is no piece of the thing any more" in said
    assert after(said, "Brewing lever, what showed the effect", 5) == [
        "This was newly written, and goes against what to take.",
        *("It said", "Nothing", "It now says", "“It went back at once, with a click.”"),
    ]


def test_what_was_set_aside_names_what_takes_its_place(here: World, shared: Any) -> None:
    links(here, WHEEL, PUMP, "--models", FAEMA)
    links(here, NOTE, MEND)
    aside(here, PUMP, "--replaced-by", LEVER)
    aside(here, HALL)
    model_aside(here, FAEMA)
    page = explored(here, shared)
    goes(page, "looks")
    said = page.ask(MAIN)
    why = ("Why", "The hand tells it so")
    assert after(said, "The pump, set aside", 5) == [*why, "In its place", "Brewing lever", PUMP]
    assert after(said, "Faema E61, set aside", 5) == [
        *("Why", "It was found double", "In its place", "Nothing", FAEMA)
    ]
    assert after(said, "The village hall, set aside", 7) == [
        *(*why, "In its place", "Nothing", "What stood there", "The mend in sight", HALL)
    ]


def test_a_request_and_its_sketch_show_each_line_the_sketcher_was_given(
    here: World, shared: Any
) -> None:
    wheel_brings(here, "a spring drove it back up", "showed-effect")
    saves(here, "read-takes-after: true")
    page = explored(here, shared)
    for at in (ORDER, SKETCH):
        goes(page, at)
        said = page.ask(PART, "What its elements take after")
        assert after(said, "What its elements take after", 1) == [
            "What the sketcher was given. No reviewer judged any of the 2 lines that can be judged."
        ]
        assert after(said, "Takes after: Brewing lever", 1) == [f"To take: “{PULL}”"]
        assert after(said, "How it was worked or ran", 2) == [
            "It was pulled down, and a spring drove it back up.",
            "Holds for: Machines with a spring · model not asked yet · not reviewed",
        ]
        assert after(said, "What showed the effect", 2) == [
            *("Not found in what research kept", "Not reviewed")
        ]
        assert UNREAD not in said


def test_a_sketch_says_where_its_sketcher_did_not_say_that_it_read_it(
    here: World, shared: Any
) -> None:
    wheel_brings(here, "a spring drove it back up")
    saves(here)
    page = explored(here, shared)
    goes(page, SKETCH)
    assert after(page.ask(PART, "What its"), "What its elements take after", 1) == [UNREAD]
    goes(page, "")
    assert UNREAD in page.ask(PART, "Sketches")
    goes(page, ORDER)
    assert UNREAD not in page.ask(PART, "What its")


def test_a_request_that_brings_nothing_says_nothing_and_one_whose_file_is_gone_says_that(
    here: World, shared: Any
) -> None:
    wheel_brings(here, "a spring drove it back up")
    (here.root / brought_file()).unlink()
    page = explored(here, shared)
    goes(page, ORDER)
    assert page.ask(PART, "What its") == [
        "What its elements take after",
        "The file that holds it is missing.",
    ]


# --- the page of field places ---------------------------------------------------------------------


def test_a_used_thing_names_the_elements_that_take_after_it(here: World, shared: Any) -> None:
    links(here, WHEEL, LEVER)
    links(here, NOTE, LEVER, "--models", GAGGIA)
    links(here, NOTE, MEND)
    ok(here, "element_takes_after_drop", NOTE, MEND, *WHY, DECIDED)
    ok(here, "element_retire", WHEEL, *WHY, DECIDED)
    page = places(here, shared)
    card = page.ask(CARD, LEVER)
    assert after(card, "What in your product takes after it", 6) == [
        *("Order wheel", f"To take: “{PULL}”", "Retired"),
        *("Repair note", f"To take: “{PULL}”", "Of Gaggia Classica"),
    ]
    assert "What in your product takes after it" not in page.ask(CARD, MEND)


# --- both, in each window -------------------------------------------------------------------------


@pytest.mark.parametrize("window", READ_IN.values(), ids=READ_IN)
def test_both_pages_fit_each_window_and_a_finger(here: World, shared: Any, window: Window) -> None:
    links(here, NOTE, LEVER, "--models", GAGGIA)
    wheel_brings(here, "a spring drove it back up", "showed-effect", "worked-6")
    saves(here)
    in_part(here, "purpose", {"words": "It let the steam out.", "sources": ["lever-manual"]})
    assert (here.root / LINKS_FILE).is_file()
    page = explored(here, shared, window)
    shown = Shown(page, window)
    for at in (WHEEL, NOTE, ORDER, SKETCH, WHEEL_LEVER, "looks"):
        goes(page, at)
        assert amiss_in(shown, window) == [], at
    assert page.messages == []
    page = places(here, shared, window)
    assert amiss_in(Shown(page, window), window) == []
    assert page.messages == []
