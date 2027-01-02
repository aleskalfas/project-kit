"""The product model in product-development's sketch explorer (DEC-020 points 3 and 6; DEC-021
point 5), built by its command and read in a real browser, down to a small phone: of each element
what it acts on and what acts on it, where it comes from, and what it is a kind of, with whose each
of its words and parts is, each a tap from the other; what the product leaves out on purpose; what
of this changed; and that a sketch of how something was says that it is the drawing alone. Its
products are a bicycle with a children's one, and the café with what it takes after."""

from __future__ import annotations

import json
import re
import webbrowser
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests import test_product_development_explore as cart
from tests.in_process import route_pkit
from tests.product_development_field_place import LEVER
from tests.product_development_models import PUMP
from tests.product_development_pages import WINDOWS, amiss_in
from tests.product_development_viewer import PRODUCT, Viewer
from tests.product_development_world import DECIDED, World, ok
from tests.test_product_development_browser import shared_browser_in
from tests.test_product_development_explore import goes
from tests.test_product_development_kinds import (
    BELL,
    BIKE,
    BIKES,
    CHILDRENS,
    FLAG,
    HAND_BRAKE,
    PEDAL_BRAKE,
    with_a_bike,
    with_a_childrens_bike,
    with_shared_parts,
)
from tests.test_product_development_kinds import (
    LEVER as BRAKE_LEVER,
)
from tests.test_product_development_kinds import (
    WHEEL as BIKE_WHEEL,
)
from tests.test_product_development_sketch_page_sizes import Shown
from tests.test_product_development_takes_after import (
    MEND,
    NOTE,
    PULL,
    WHEEL,
    WHY,
    links,
    with_two_elements,
)

BUILT = ".agent-workspace/product-development/explorer/{}.html"
DOCUMENT = re.compile(r'<script type="application/json" data-document>(.*?)</script>', re.DOTALL)
NEW = "It can be felt with a finger"

#: The lines a person reads under the fact that `name` names on the page shown, none without it.
FACT = """name => [...document.querySelectorAll('main dl > div')]
  .find(each => each.querySelector('dt').textContent === name)
  ?.querySelector('dd').innerText.split('\\n').map(each => each.trim()).filter(Boolean) ?? []"""

#: The lines of the part of the page under the heading `named`, without that, none without it.
PART = """named => [...document.querySelectorAll('main section')]
  .find(each => each.querySelector('h2').textContent === named)
  ?.innerText.split('\\n').map(each => each.trim()).filter(Boolean).slice(1) ?? []"""

#: Press the link called `called` in the fact or the part of the page that `named` names.
PRESS = """(named, called) => {
  const held = [...document.querySelectorAll('main dl > div, main section')]
    .find(each => each.querySelector('dt, h2').textContent === named);
  [...held.querySelectorAll('a')].find(each => each.textContent === called).click(); }"""

AT = "() => decodeURIComponent(location.hash.slice(1))"
#: How the sign of where the element shown comes from looks, and that only the eye meets it.
SIGN = """() => { const sign = document.querySelector('main dl .explorer-origin');
  const look = sign.className.split(' ').at(-1);
  return [look, sign.textContent, sign.getAttribute('aria-hidden')]; }"""


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module, since its start is slow."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), pd.LIB["browser"]) as started:
        yield started


@pytest.fixture(autouse=True)
def opens_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(webbrowser, "open", lambda _: True)


@pytest.fixture
def both(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A bicycle, and the children's one, a kind of it."""
    world = pd.world(tmp_path, monkeypatch)
    with_a_bike(world)
    with_a_childrens_bike(world)
    return world


@pytest.fixture
def cafe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The café with its field places and two elements."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    world = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_two_elements(world)
    return world


def page_of(here: World, product: str) -> str:
    ok(here, "explore", product, "--no-open")
    return (here.root / BUILT.format(product)).read_text(encoding="utf-8")


def elements_of(here: World, product: str) -> dict[str, Any]:
    """What the page holds of each element, as its own script reads it."""
    found = DOCUMENT.search(page_of(here, product))
    assert found is not None
    return json.loads(found[1])["elements"]


def opened(here: World, shared: Any, product: str, at: str, window: str = "phone") -> Any:
    size = WINDOWS[window]
    page = shared.open(page_of(here, product), (size.width, size.height))
    goes(page, at)
    return page


def acts(here: World, *each: str) -> None:
    given = (each[at : at + 3] for at in range(0, len(each), 3))
    named = [word for one in given for word in ("--acts-on", *one)]
    ok(here, "element_acts_on_new", BIKES, *named, *WHY, DECIDED)


# --- what acts on what ----------------------------------------------------------------------------


def test_each_end_of_an_act_leads_to_the_other(both: World, shared: Any) -> None:
    acts(both, HAND_BRAKE, BIKE_WHEEL, "slows")
    page = opened(both, shared, BIKES, HAND_BRAKE)
    assert page.ask(FACT, "Acts on") == ["Wheel", "Slows", "el-005"]
    assert page.ask(FACT, "Acted on by") == []
    page.ask(PRESS, "Acts on", "Wheel")
    page.wait(0.2)
    assert page.ask(AT) == BIKE_WHEEL
    assert page.ask(FACT, "Acted on by") == ["Hand brake", "Slows", "el-002"]
    page.ask(PRESS, "Acted on by", "Hand brake")
    page.wait(0.2)
    assert page.ask(AT) == HAND_BRAKE
    assert page.messages == []


def test_an_act_taken_over_stands_at_both_ends_with_whose_it_is(both: World) -> None:
    acts(both, BIKE, BELL, "shakes")
    held = elements_of(both, BIKES)
    assert held[CHILDRENS]["acts_on"] == [{"element": BELL, "how": "shakes", "from": BIKE}]
    assert held[BELL]["acted_on_by"] == [
        {"element": BIKE, "how": "shakes", "from": None},
        {"element": CHILDRENS, "how": "shakes", "from": BIKE},
    ]


# --- where an element comes from, and what was left out -------------------------------------------


def test_where_each_element_comes_from_is_told_by_a_sign_and_in_words(
    cafe: World, shared: Any
) -> None:
    for name, mark in (("lamp", "product"), ("cup", "product"), ("guest", "scene")):
        ok(cafe, "element_new", PRODUCT, "--name", name, "--mark", mark, "--purpose", "-", DECIDED)
    lamp, cup, guest = (
        f"{PRODUCT}--el-00{at}-{name}" for at, name in enumerate(("lamp", "cup", "guest"), 3)
    )
    links(cafe, WHEEL, LEVER)
    links(cafe, WHEEL, PUMP)
    links(cafe, NOTE, MEND)
    invented = ("--invented", NOTE, NEW, "--invented", lamp)
    ok(cafe, "element_invented_new", PRODUCT, *invented, DECIDED)
    page = opened(cafe, shared, PRODUCT, WHEEL)
    told = {}
    for each in (WHEEL, NOTE, lamp, cup):
        goes(page, each)
        told[each] = (page.ask(SIGN), page.ask(FACT, "Where it comes from"))
    after = "Takes after: The mend in sight, and partly new"
    several = ["Takes after 2 real things", "Brewing lever", "The pump"]
    assert told == {
        WHEEL: (["explorer-origin-full", "", "true"], several),
        NOTE: (["explorer-origin-partly", "", "true"], [after, f"New in it: {NEW}"]),
        lamp: (["explorer-origin-invented", "", "true"], ["Invented"]),
        cup: (["explorer-origin-not-said", "?", "true"], ["? Not said yet"]),
    }
    goes(page, guest)
    assert page.ask(FACT, "Where it comes from") == []
    goes(page, WHEEL)
    assert f"To take: “{PULL}”" in page.ask(PART, "What it takes after")
    goes(page, "")
    assert after in page.ask(PART, "Elements") and page.messages == []


def test_what_the_product_leaves_out_on_purpose_stands_with_why(cafe: World, shared: Any) -> None:
    page = opened(cafe, shared, PRODUCT, "")
    assert page.ask(PART, "Left out on purpose") == []
    left = ("--left-out", LEVER, "Nobody should need strength", "--left-out", PUMP)
    ok(cafe, "left_out_new", PRODUCT, *left, DECIDED)
    page = opened(cafe, shared, PRODUCT, "")
    assert page.ask(PART, "Left out on purpose") == [
        "Brewing lever",
        "Why: Nobody should need strength",
        f"A field place tells of it: pkit product show {LEVER}",
        "The pump",
        "No reason was given.",
        f"A field place tells of it: pkit product show {PUMP}",
    ]


# --- what is a kind of what -----------------------------------------------------------------------


def test_a_kind_says_whose_its_words_are_and_how_each_part_stands_in_it(
    both: World, shared: Any
) -> None:
    page = opened(both, shared, BIKES, CHILDRENS)
    whose = "Taken over from bike el-001"
    assert page.ask(FACT, "What it is for") == ["Takes its rider somewhere", whose]
    assert page.ask(FACT, "How it works") == ["The rider pedals", whose]
    assert page.ask(FACT, "A kind of") == ["Bike", "el-001"]
    assert page.ask(PART, "Its parts") == [
        *("Pedal brake", "In place of hand brake el-002", "el-007"),
        *("Flag", "Added here", "el-008"),
        *("Wheel", "As it is in bike el-001", "el-005"),
        *("Left out here", "Bell", "el-004"),
    ]
    page.ask(PRESS, "Its parts", "hand brake")
    page.wait(0.2)
    assert page.ask(AT) == HAND_BRAKE
    assert page.ask(FACT, "Replaced in a kind by") == ["Pedal brake", "el-007"]
    goes(page, BELL)
    assert page.ask(FACT, "Left out of") == ["Childrens bike", "el-006"]
    goes(page, BIKE)
    assert page.ask(FACT, "Its kinds") == ["Childrens bike", "el-006"]
    assert page.ask(PART, "Its parts") == [] != page.ask(FACT, "Contains")
    goes(page, "")
    listed = page.ask(PART, "Elements")
    assert "Taken over from bike: Takes its rider somewhere" in listed
    assert "A kind of bike el-001" in listed
    assert page.messages == []


def test_a_request_says_whose_words_a_kind_is_drawn_from(both: World, shared: Any) -> None:
    asked = (
        *("sketch_request_new", BIKES, "--slug", "ride", "--kind", "sketch"),
        *("--serves", BIKES, *pd.AN_IDEA),
        *("--question", "How does a child ride?", "--elements", CHILDRENS, BIKE, DECIDED),
    )
    request = re.findall(rf"{BIKES}--rq-\d+-ride", ok(both, *asked))[0]
    page = opened(both, shared, BIKES, request)
    drawn = page.ask(PART, "What to draw")
    assert "Taken over from bike: Takes its rider somewhere" in drawn
    assert "Takes its rider somewhere" in drawn, "the bike's words are its own"
    assert page.messages == []


def test_a_part_inside_one_taken_over_stands_as_that_does(both: World) -> None:
    """A retired part stands in place of nothing, so the hand brake is there again with its
    lever."""
    ok(both, "element_retire", PEDAL_BRAKE, *WHY, DECIDED)
    held = elements_of(both, BIKES)
    as_there = {"in_place_of": None, "added": False, "parts": [], "not_repeated": 0}
    lever = {"id": BRAKE_LEVER, "from": None, **as_there}
    assert held[CHILDRENS]["parts"] == [
        {"id": PEDAL_BRAKE, "from": None, **as_there},
        {"id": FLAG, "from": None, **as_there, "added": True},
        {"id": HAND_BRAKE, "from": BIKE, **as_there, "parts": [lever]},
        {"id": BIKE_WHEEL, "from": BIKE, **as_there},
    ]
    assert held[HAND_BRAKE]["replaced_by"] == []
    assert held[BIKE]["parts"] is None


def test_parts_that_several_ways_share_are_listed_once_and_then_counted(
    both: World, shared: Any
) -> None:
    top, _ = with_shared_parts(both)
    page = opened(both, shared, BIKES, top)
    listed = page.ask(PART, "Its parts")
    named = [at for at, each in enumerate(listed) if each == "Layer b l"]
    assert len(named) == 2
    told = "Its 2 parts are listed above, where it first stands"
    assert told not in listed[named[0] : named[0] + 3]
    assert told in listed[named[1] : named[1] + 3]
    assert page.messages == []


def test_a_kind_with_nothing_of_its_own_shows_the_general_ones_origin_by_its_name(
    both: World, shared: Any
) -> None:
    ok(both, "element_invented_new", BIKES, "--invented", BIKE, DECIDED)
    page = opened(both, shared, BIKES, CHILDRENS)
    assert page.ask(FACT, "Where it comes from") == [
        "Invented",
        "As it is said of bike el-001, which it is a kind of",
    ]


def test_the_history_names_what_changed_with_a_way_to_each_element(
    both: World, shared: Any
) -> None:
    dropped = ("--leaves-out", CHILDRENS, BELL, *WHY, DECIDED)
    ok(both, "element_kind_of_drop", BIKES, *dropped)
    page = opened(both, shared, BIKES, CHILDRENS)
    said = page.ask(PART, "History")
    assert "What it leaves out changed: Childrens bike" in said and "Bell el-004" not in said
    page.ask(PRESS, "History", "bell")
    page.wait(0.2)
    assert page.ask(AT) == BELL


# --- a sketch of how something was ----------------------------------------------------------------


def test_only_a_sketch_of_how_it_was_says_that_it_is_the_drawing_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, shared: Any
) -> None:
    here = pd.world(tmp_path, monkeypatch)
    cart.with_a_street_sketched(here)
    said = "() => document.querySelector('main').innerText"
    way = f"pkit product sketch show {cart.SKETCH}"
    page = opened(here, shared, cart.CART, cart.SKETCH)
    assert way not in page.ask(said)
    for each in (cart.FIRST, cart.AGAIN):
        file = f"{cart.HOME}/{each}.yaml"
        pd.write(here.root, file, {**here.read(file), "shows": "how-it-was"})
    page = opened(here, shared, cart.CART, cart.SKETCH)
    told = page.ask(said)
    assert "This is the drawing alone." in told and way in told
    goes(page, "")
    assert "The drawing alone" in page.ask(said)


# --- on a small screen ----------------------------------------------------------------------------


@pytest.mark.parametrize("window", WINDOWS)
def test_the_product_model_fits_a_small_screen_and_a_finger(
    both: World, shared: Any, window: str
) -> None:
    acts(both, BIKE, BIKE_WHEEL, "unbroken" * 5, HAND_BRAKE, BIKE_WHEEL, "slows")
    ok(both, "element_invented_new", BIKES, "--invented", BELL, "unbroken" * 20, DECIDED)
    page = opened(both, shared, BIKES, "", window)
    shown = Shown(page, WINDOWS[window])
    for at in ("", CHILDRENS, BIKE, BELL, BIKE_WHEEL, HAND_BRAKE, "history"):
        goes(page, at)
        assert amiss_in(shown, WINDOWS[window]) == [], at
