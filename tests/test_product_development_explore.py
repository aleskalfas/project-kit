"""product-development's sketch explorer, `pkit product explore` (DEC-007 points 3 to 6; DEC-008
points 1, 3 and 7): the page it builds from a product's files alone and opens; that everything of
the product, its kept and retired views among it, is on it, each link leading to what it names, and
a view plays and changes state there; that it says what `show` and `status` say; and that no word of
the product's, and no script of a sketch's, reaches the page around it. What only an open page shows
is looked for in a real browser, one for the module, where `test_product_development_browser` has
one."""

from __future__ import annotations

import json
import re
import webbrowser
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_drawings as pdd
from tests import product_development_world as pd
from tests.product_development_world import DECIDED, World, ok, set_up_once, snapshot
from tests.test_product_development_browser import let_run, shared_browser_in
from tests.test_product_development_kept_views import split
from tests.test_product_development_sketch_check import FOLDER, with_elements

browser = pd.LIB["browser"]

CART = "coffee-cart"
HOME = f"{pd.LOCATION}/products/{CART}"
BUILT = f".agent-workspace/product-development/explorer/{CART}.html"
STREET = Path(__file__).parent / "fixtures/product-development/coffee-cart-street.html"

FACTOR = f"{CART}--fa-001"
EXPERIENCE = f"{CART}--experience"
POINT = f"{CART}--sp-001-where-to-stop"
HOUSES, STAND, BARISTA, CUSTOMER, BOARD, BIKE = (
    f"{CART}--el-{number:03d}-{name}"
    for number, name in enumerate(
        (
            "street-houses",
            "coffee-stand",
            "barista",
            "early-customer",
            "price-board",
            "delivery-bike",
        ),
        1,
    )
)
FIRST, AGAIN, OPEN, NOON = (
    f"{CART}--rq-001-first-coffee",
    f"{CART}--rq-002-in-the-evening",
    f"{CART}--rq-003-in-the-rain",
    f"{CART}--rq-004-at-noon",
)
SKETCH = f"{CART}--sk-001-first-coffee"
V1, V2 = f"{SKETCH}--v1", f"{SKETCH}--v2"
STAND_VIEW, EVENING_VIEW = "vw-001-el-002-a", "vw-002-el-002-a"
ASKS = "Sell coffee in the evening"
RENAMED_BECAUSE = "It has no wheels in any sketch"
#: A purpose that would end the page's own script, and then run one of its own.
UNSAFE = "Waits </script><script>document.title = 'reached'</script> & <b>pays</b>"

#: The stand's view once it can serve: it then closes by itself, and announces that.
STAYS = "take();\n})();]]></script>"
SERVES = """const view = root.dataset.view;
const served = { element: 'el-002', view, what: 'served', state: 'closed' };
const serve = () => {
  if (part.dataset.state !== 'serving') return;
  const told = new CustomEvent('view-announces', { bubbles: true, detail: served });
  setTimeout(() => root.dispatchEvent(told), 50);
};
new MutationObserver(serve).observe(part, { attributes: true, attributeFilter: ['data-state'] });
"""


@pytest.fixture(autouse=True)
def opened(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Each address the command opened, in place of the person's own browser."""
    addresses: list[str] = []

    def take(address: str) -> bool:
        addresses.append(address)
        return True

    monkeypatch.setattr(webbrowser, "open", take)
    monkeypatch.setenv("BROWSER", "the-persons-own")
    return addresses


# --- a coffee cart, with one sketch drawn twice ---------------------------------------------------


NOTE_WORDS = "the hatch opens at seven"
OLD_STAND = f"{CART}--el-002-coffee-cart"
NOTE_DRAWN = (
    '<g data-note="1" data-elements="el-002-coffee-cart el-003-barista">'
    f'<text class="words" x="28" y="120">{NOTE_WORDS}</text></g>\n'
)


@set_up_once
def with_a_first_version(here: World) -> str:
    """A coffee cart with a price board in it, and a street sketched in its first version, whose
    page this returns."""
    names = ("street-houses", "coffee-cart", "barista", "early-customer", "price-board")
    within = {"price-board": 2}
    with_elements(here, [(each, within.get(each, 0)) for each in names], CART)
    ok(here, "new_factor", CART, *pd.FACTOR_WORDS, DECIDED)
    answers = (*pd.EXPERIENCE_WORDS, "--answers", FACTOR)
    ok(here, "state_experience", CART, *answers, DECIDED)
    delivers = ("--name", "delivery-bike", "--mark", "scene", "--purpose", "Brings the milk.")
    ok(here, "element_new", CART, *delivers, DECIDED)
    where = ("--slug", "where-to-stop", "--question", "Where does the cart stop?")
    ok(here, "shaping_point_new", CART, *where, "--elements", OLD_STAND, DECIDED)

    note = ("--note", NOTE_WORDS, OLD_STAND, BARISTA)
    words = ("--slug", "first-coffee", "--kind", "sketch", "--question", "Who comes first?")
    drawn = [f"{CART}--el-{number:03d}-{each}" for number, each in enumerate(names[:4], 1)]
    ok(
        here,
        "sketch_request_new",
        CART,
        *words,
        "--serves",
        CART,
        "--elements",
        *drawn,
        *note,
        *pd.AN_IDEA,
        DECIDED,
    )
    ok(here, "sketch_request_record_start", FIRST, "--sketcher", "product-sketcher", DECIDED)
    page = STREET.read_text(encoding="utf-8")
    assert page.count(STAYS) == page.count('data-states="closed open"') == 1
    page = page.replace(STAYS, SERVES + STAYS)
    page = page.replace('data-states="closed open"', 'data-states="closed open serving"')
    page = page.replace("</svg>\n</body>", f"{NOTE_DRAWN}</svg>\n</body>")
    told = "".join(f"  vw-001-el-00{at}-a: {{shows: As drawn {at}}}\n" for at in range(1, 5))
    _saved(here, FIRST, page, told)
    return page


@set_up_once
def with_a_street_sketched(here: World) -> None:
    """The coffee cart with its street sketched in two versions, its elements then renamed and moved
    about, a request still open, and an intended experience that needs a look."""
    _drawn_again(here, with_a_first_version(here))

    why = ("--why", RENAMED_BECAUSE, DECIDED)
    ok(here, "element_rename", OLD_STAND, "--name", "coffee-stand", *why)
    ok(here, "element_change", STAND, "--purpose", "Sells coffee where people wait.", *why)
    ok(here, "element_move", BARISTA, "--container", STAND, *why)
    ok(here, "element_change", CUSTOMER, "--purpose", UNSAFE, *why)
    ok(here, "element_retire", BIKE, *why)
    rain = (
        "--slug",
        "in-the-rain",
        "--kind",
        "sketch",
        "--serves",
        POINT,
        "--question",
        "And wet?",
    )
    ok(here, "sketch_request_new", CART, *rain, *pd.AN_IDEA, "--elements", STAND, DECIDED)
    ok(here, "edit_factor", FACTOR, "--statement", "People silence all of them.", DECIDED)


def _saved(here: World, request: str, page: str, told: str) -> None:
    """Save `page` for the request `request`, its hand-back telling of the new views as `told`
    does. It is read from its text alone, since no test here is of what the check opens."""
    folder = here.root / FOLDER
    folder.mkdir(parents=True)
    (folder / "page.html").write_text(page, encoding="utf-8")
    head = "pkit_schema: product-development:sketch-hand-back\nschema_version: 1\n"
    hand_back = f"{head}request: {request}\nviews:\n{told}"
    (folder / "hand-back.yaml").write_text(hand_back, encoding="utf-8")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(browser, "KNOWN", ())
        ok(here, "sketch_add", request, "--from", str(folder))


def _drawn_again(here: World, page: str) -> None:
    """The sketch's second version, its cart changed from the one on the first version's `page`."""
    words = ("--version", "1", "--slug", "in-the-evening", "--asks", ASKS)
    change = ("--change", OLD_STAND, "Its sign names the evening", STAND_VIEW)
    ok(here, "sketch_request_redraw", SKETCH, *words, *change, DECIDED)
    ok(here, "sketch_request_record_start", AGAIN, "--sketcher", "product-sketcher", DECIDED)
    again = page.replace("MORNING CUP", "EVENING CUP").replace(STAND_VIEW, EVENING_VIEW)
    told = f"  {EVENING_VIEW}: {{shows: In the evening, changed-from: [{STAND_VIEW}]}}\n"
    _saved(here, AGAIN, again, told)


HOUSES_VIEW, BARISTA_VIEW = "vw-001-el-001-a", "vw-001-el-003-a"
STAND_KEPT = f"{STAND}--vw-002-a-evening"
HOUSES_KEPT = f"{HOUSES}--vw-001-a-row"
BARISTA_KEPT = f"{BARISTA}--vw-001-a-behind"
TOO_LOW = "The houses are too low"


@set_up_once
def with_views_kept(here: World) -> None:
    """Three views of the street kept: the stand's, the houses', since retired, and the barista's,
    retired, taken up again, said otherwise, and marked as broken. The stand's and the barista's
    need a look, for what changed since they were drawn."""
    for code, name in ((EVENING_VIEW, "evening"), (HOUSES_VIEW, "row"), (BARISTA_VIEW, "behind")):
        ok(here, "view_keep", SKETCH, "--view", code, name, DECIDED)
    ok(here, "view_retire", HOUSES_KEPT, "--why", TOO_LOW, DECIDED)
    ok(here, "view_retire", BARISTA_KEPT, "--why", "They sit now", DECIDED)
    ok(here, "view_take_up", BARISTA_KEPT, "--why", "They stand after all", DECIDED)
    ok(here, "view_correct", BARISTA_KEPT, "--shows", "Behind the counter", DECIDED)
    ok(here, "mark_broken", BARISTA_KEPT, "--why", "The counter hides them", DECIDED)


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    world = pd.world(tmp_path, monkeypatch)
    with_a_street_sketched(world)
    return world


def page_of(here: World, *argv: str) -> str:
    """The page the command builds."""
    ok(here, "explore", *argv)
    return built(here)


def built(here: World) -> str:
    """The page last built, which the command must have written."""
    assert (here.root / BUILT).is_file(), f"`{BUILT}` was not written"
    return (here.root / BUILT).read_text(encoding="utf-8")


def document_of(here: World) -> dict[str, Any]:
    """What the page the command builds holds, as its own script reads it."""
    holds = r'<script type="application/json" data-document>(.*?)</script>'
    found = re.search(holds, page_of(here), re.DOTALL)
    assert found is not None
    return json.loads(found[1])


# --- the command ----------------------------------------------------------------------------------


def test_one_command_builds_the_page_and_opens_it_and_changes_nothing_else(
    here: World, opened: list[str]
) -> None:
    before = snapshot(here.root)

    done = here.run("explore")

    assert done.code == 0, done.err
    after = snapshot(here.root)
    assert after.keys() - before.keys() == {BUILT}
    assert {rel: data for rel, data in after.items() if rel != BUILT} == before
    assert BUILT in done.out
    assert opened == [(here.root / BUILT).resolve().as_uri()]


def test_where_no_browser_opens_it_says_where_the_page_lies(
    here: World, monkeypatch: pytest.MonkeyPatch, opened: list[str]
) -> None:
    lies = (here.root / BUILT).resolve().as_uri()
    assert lies in here.run("explore", "--no-open").out and opened == []

    monkeypatch.setattr(webbrowser, "open", lambda _: False)
    done = here.run("explore", CART)
    assert done.code == 0 and lies in done.out

    monkeypatch.setattr(webbrowser, "open", opened.append)
    monkeypatch.setattr("sys.platform", "linux")
    for name in ("BROWSER", "DISPLAY", "WAYLAND_DISPLAY"):
        monkeypatch.delenv(name, raising=False)
    assert lies in here.run("explore").out and opened == []


def test_a_product_is_named_where_there_are_several_and_must_be_held(
    here: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ok(here, "new_product", "bike-repair")
    for argv, named in (((), "`bike-repair`, `coffee-cart`"), (("habit-app",), "habit-app")):
        refused = here.run("explore", *argv)
        assert refused.code == 1 and named in refused.err
    assert not (here.root / BUILT).exists()
    assert here.run("explore", CART).code == 0
    (tmp_path / "empty").mkdir()
    empty = pd.world(tmp_path / "empty", monkeypatch).run("explore")
    assert empty.code == 1 and "holds no product" in empty.err


def test_a_page_that_would_be_written_through_a_link_is_refused(
    here: World, tmp_path: Path
) -> None:
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    folder = (here.root / BUILT).parent
    folder.parent.mkdir(parents=True, exist_ok=True)
    folder.symlink_to(elsewhere)
    refused = here.run("explore")
    assert refused.code == 1 and "link" in refused.err
    assert list(elsewhere.iterdir()) == []


def test_a_version_whose_page_is_gone_has_no_drawing_and_its_views_have_theirs(here: World) -> None:
    (here.root / HOME / SKETCH / f"{SKETCH}.html").unlink()
    held = document_of(here)
    assert [each["id"] for each in held["sketches"][SKETCH]["versions"]] == [V1, V2]
    assert V2 not in held["frames"] and V1 in held["frames"]
    assert STAND_VIEW in held["frames"] and held["views"][STAND_VIEW]["states"]


# --- a view that stands in several sketches -------------------------------------------------------


@set_up_once
def with_a_knob_in_two_sketches(here: World) -> None:
    """A knob drawn in a panel, kept, and placed in a second sketch at another size."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(browser, "KNOWN", ())
        pdd.with_a_panel_drawn(here)
        pdd.keeps(here, pdd.FIRST, (pdd.KNOB_A, "large"))
        smaller = pdd.part("knob", pdd.KNOB_A).replace(
            'width="200" height="100"', 'width="180" height="90"'
        )
        pdd.saves(here, pdd.asks(here, "second", [pdd.KNOB]), pdd.page(smaller), {})
    pdd.retires(here, pdd.KNOB_KEPT)


def of_the_panel(here: World, product: str = pdd.PRODUCT) -> dict[str, Any]:
    """What the page of the product with the panel, or of one split off from it, would hold."""
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    return pd.LIB["explorer_document"].of(here.root, held, product, None)


def test_a_kept_view_has_its_own_drawing_and_else_that_of_the_latest_sketch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    here = pd.world(tmp_path, monkeypatch)
    with_a_knob_in_two_sketches(here)

    found = of_the_panel(here)

    knob = found["views"][pdd.KNOB_A]
    # Its frame is its size with 20 units around it: 200 by 100 as it was kept.
    assert knob["ratio"] == round(240 / 140, 4)
    assert {each["version"] for each in knob["places"]} == {
        f"{pdd.FIRST}--v1",
        f"{pdd.SECOND}--v1",
    }
    assert found["looks"][0]["reasons"][0].startswith(f"`{pdd.KNOB_KEPT}` was retired")
    assert found["others"] == {}

    (here.root / f"{pdd.HOME}/{pdd.KNOB_KEPT}.html").unlink()
    # And 180 by 90 in the second sketch.
    assert of_the_panel(here)["views"][pdd.KNOB_A]["ratio"] == round(220 / 130, 4)


def test_a_view_leads_to_those_it_was_drawn_from_and_those_drawn_from_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    here = pd.world(tmp_path, monkeypatch)
    monkeypatch.setattr(browser, "KNOWN", ())
    pdd.with_a_panel_drawn(here)
    pdd.with_a_line_of_dials(here)
    views = of_the_panel(here)["views"]
    assert views[pdd.DIAL_A].get("followed_by") == [pdd.FIRST_DIAL]
    assert views[pdd.LAST_DIAL]["follows"] == [pdd.SECOND_DIAL]
    assert views[pdd.SECOND_DIAL].get("followed_by") == [pdd.LAST_DIAL]
    kept = {code for code, view in views.items() if view.get("kept")}
    assert kept == {pdd.DIAL_A, pdd.KNOB_A, pdd.LAST_DIAL}


def test_the_kept_views_of_a_product_split_off_are_shown_with_no_sketch_there(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    here = pd.world(tmp_path, monkeypatch)
    monkeypatch.setattr(browser, "KNOWN", ())
    pdd.with_a_panel_drawn(here)
    pdd.keeps(here, pdd.FIRST, *pdd.ALL)
    split(here)
    found = of_the_panel(here, "cargo")
    assert found["sketches"] == {}
    assert list(found["views"]) == [pdd.PANEL_A, pdd.DIAL_A, pdd.KNOB_A]
    assert found["frames"].keys() == found["views"].keys()
    knob = found["views"][pdd.KNOB_A]
    assert (knob["places"], knob["held_in"]) == (
        [],
        [
            {"view": pdd.PANEL_A, "part": "panel--dial--knob"},
            {"view": pdd.DIAL_A, "part": "dial--knob"},
        ],
    )


# --- what the page holds, beside what the other commands say --------------------------------------


def test_everything_the_product_holds_is_on_the_page(here: World) -> None:
    held = document_of(here)
    assert list(held["elements"]) == [HOUSES, STAND, BARISTA, CUSTOMER, BOARD, BIKE]
    assert [each["id"] for each in held["tree"]] == [HOUSES, STAND, CUSTOMER, BIKE]
    assert [each["id"] for each in held["tree"][1]["inside"]] == [BARISTA, BOARD]
    assert held["elements"][STAND]["contains"] == [BARISTA, BOARD]
    assert list(held["requests"]) == [FIRST, AGAIN, OPEN]
    first_views = [f"vw-001-el-00{at}-a" for at in range(1, 5)]
    assert list(held["views"]) == [*first_views, EVENING_VIEW]
    versions = {V1: f"{SKETCH}--v1.html", V2: f"{SKETCH}.html"}
    for version, name in versions.items():
        saved = (here.root / HOME / SKETCH / name).read_bytes().decode("utf-8")
        assert held["shipped"].join(held["frames"][version]) == saved
    assert held["frames"].keys() == held["views"].keys() | versions.keys()


def test_elements_that_a_file_has_contain_each_other_stand_in_the_tree_once(here: World) -> None:
    """The check names such a loop, which no command writes."""
    in_a_loop(here)
    held = document_of(here)
    # Those in the loop come last, from the first by its id.
    assert listed(held.get("tree", [])) == [CUSTOMER, BIKE, HOUSES, STAND, BARISTA, BOARD]


def in_a_loop(here: World) -> None:
    """Have the houses and the stand contain each other, as a file changed by hand might."""
    for element, container in ((HOUSES, STAND), (STAND, HOUSES)):
        data = pd.kept(here, f"{HOME}/{element}.yaml")
        pd.write(
            here.root, f"{HOME}/{element}.yaml", {**data, "container": f"[element:{container}]"}
        )


def listed(tree: list[dict[str, Any]]) -> list[str]:
    """Every element that stands in `tree`, as often as it does."""
    return [each for node in tree for each in (node["id"], *listed(node["inside"]))]


def test_the_page_says_of_an_element_what_show_says(here: World) -> None:
    held = document_of(here)
    for element_id, element in held["elements"].items():
        said = ok(here, "show", element_id)
        latest = [each for each in element["shown_in"] if each["latest"]]
        shown = [f"{SKETCH}--{part}" for each in latest for part in each["parts"]]
        assert re.findall(rf"^ +({SKETCH}--\S+)$", said, re.MULTILINE) == shown
        naming = [f"{request}  " for request in element["asked_in"]] + element["named_by"]
        assert all(each in said for each in naming), said
        for note in element["notes"]:
            assert held["requests"][note["request"]]["notes"][note["at"]]["words"] in said
        contains = said.partition("  contains:")[2].partition("  states")[0]
        assert re.findall(rf"{CART}--el-\S+", contains) == element["contains"]
    assert held["elements"][STAND]["named_by"] == [POINT]
    assert held["elements"][BOARD]["shown_in"][0]["parts"] == ["coffee-cart--price-board"]


def test_every_kept_view_is_on_the_page_as_show_says_it(here: World) -> None:
    ok(here, "element_retire", BOARD, "--why", "No prices", DECIDED)
    with_views_kept(here)
    held = document_of(here)
    kept = {code: view for code, view in held["views"].items() if view.get("kept")}
    ids = {view["kept"]["id"]: code for code, view in kept.items()}
    assert ids == {
        STAND_KEPT: EVENING_VIEW,
        HOUSES_KEPT: HOUSES_VIEW,
        BARISTA_KEPT: BARISTA_VIEW,
    }
    for view_id, code in ids.items():
        view, said = kept[code], ok(here, "show", view_id)
        assert f"shows: {view['shows']}\n" in said and view["element"] in said
        assert f"kept from: {view['kept']['came_from']}\n" in said
        assert ("a kept view, retired" in said) == (view["kept"]["retired"] is not None)
        barred = re.findall(r"no new sketch may place it: (.*)", said)
        assert barred == ([view["kept"]["barred"]] if view["kept"]["barred"] else [])
        assert code in held["elements"][view["element"]]["views"]
        assert view["states"] or code != EVENING_VIEW
    assert kept[BARISTA_VIEW]["shows"] == "Behind the counter"
    assert kept[EVENING_VIEW]["changed_from"] == [STAND_VIEW]
    assert held["views"][STAND_VIEW]["changed_into"] == [EVENING_VIEW]
    assert "el-005-price-board" in kept[EVENING_VIEW]["kept"]["barred"]
    assert kept[HOUSES_VIEW]["kept"]["retired"]["why"] == TOO_LOW
    assert held["frames"].keys() >= kept.keys()


@pytest.mark.parametrize(
    ("shows", "name"),
    [
        ("The coffee stand from the front, its hatch open", "from the front, its hatch open"),
        ("The coffee stand, from the front", "from the front"),
        ("Coffee stand: the hatch open, the board lit", "the hatch open, the board lit"),
        ("A coffee stand – closed for the night", "closed for the night"),
        (
            "The coffee stand, seen from the far end of the street at dawn",
            "seen from the far end of the street at dawn",
        ),
        ("From the side, low; the hatch up and the price board lit", "From the side, low"),
        ("The coffee stands of the whole street", "The coffee stands of the whole street"),
        (
            "Seen from the far end of the street in the first light of morning",
            "Seen from the far end of the street in the…",
        ),
        ("Small things, e.g. a lamp on a post which nobody ever lights", "Small things"),
        ("x" * 60, "x" * 44 + "…"),
        (None, None),
    ],
)
def test_a_view_nobody_kept_is_named_by_the_first_of_what_it_shows(
    here: World, shows: str | None, name: str | None
) -> None:
    file = f"{HOME}/{SKETCH}/{SKETCH}.yaml"
    data = pd.kept(here, file)
    for version in data["versions"]:
        version.get("views", {}).pop(STAND_VIEW, None)
    data["versions"][0].setdefault("views", {})[STAND_VIEW] = {"shows": shows} if shows else {}
    pd.write(here.root, file, data)
    view = document_of(here)["views"][STAND_VIEW]
    assert (view["shows"], view.get("name", "no name")) == (shows, name)


def test_the_history_tells_what_was_decided_of_each_kept_view(here: World) -> None:
    with_views_kept(here)
    ok(here, "confirm", BARISTA_KEPT, "--because", "They show enough", DECIDED)
    events = document_of(here)["events"]
    assert [each["at"] for each in events] == sorted(each["at"] for each in events)
    told = [(each["what"], each["why"]) for each in events if each["about"] == BARISTA_VIEW]
    assert told == [
        ("kept", None),
        ("retired", "They sit now"),
        ("taken-up", "They stand after all"),
        ("corrected", None),
        ("broken", "The counter hides them"),
        ("confirmed", "They show enough"),
    ]
    [corrected] = [each for each in events if each["what"] == "corrected"]
    assert corrected["changes"] == [
        {"field": "shows", "was": "As drawn 3", "now": "Behind the counter"}
    ]
    [houses] = [each for each in events if (each["about"], each["what"]) == (HOUSES_VIEW, "kept")]
    assert (houses["by"], set(houses["concerns"])) == (pd.PERSON, {HOUSES_VIEW, HOUSES, SKETCH})


@pytest.mark.parametrize("kept", [False, True])
def test_what_needs_a_look_is_what_status_lists(here: World, kept: bool) -> None:
    if kept:
        with_views_kept(here)
    listed = ok(here, "status").partition("needs a look:\n")[2]
    held = document_of(here)
    lines = [
        f"{each['id']}  {each['kind']}: {'; '.join(each['reasons'])}" for each in held["looks"]
    ]
    assert lines == [each.strip() for each in listed.splitlines()]
    views = [STAND_KEPT, BARISTA_KEPT] if kept else []
    assert sorted(each["id"] for each in held["looks"]) == sorted([EXPERIENCE, *views, SKETCH])
    assert held["others"].keys() == {EXPERIENCE, FACTOR, POINT}


def test_the_history_is_in_order_with_who_when_and_why(here: World) -> None:
    events = document_of(here)["events"]
    assert [each["at"] for each in events] == sorted(each["at"] for each in events)
    assert all(each["by"] and each["at"] for each in events)
    told = [(each["what"], each["about"]) for each in events if STAND in each["concerns"]]
    assert told == [
        ("written", STAND),
        ("asked", FIRST),
        ("started", FIRST),
        ("drawn", SKETCH),
        ("asked-again", AGAIN),
        ("started", AGAIN),
        ("drawn", SKETCH),
        ("changed", STAND),
        ("changed", STAND),
        ("changed", BARISTA),
        ("asked", OPEN),
    ]
    changed = [each for each in events if each["what"] in ("changed", "retired")]
    assert {(each["by"], each["why"]) for each in changed} == {(pd.PERSON, RENAMED_BECAUSE)}
    assert [each["changes"] for each in changed[:3]] == [
        [{"field": "name", "was": "coffee-cart", "now": "coffee-stand"}],
        [
            {
                "field": "purpose",
                "was": "Is the coffee-cart.",
                "now": "Sells coffee where people wait.",
            }
        ],
        [{"field": "container", "was": None, "now": STAND}],
    ]
    drawn = [each["version"] for each in events if each["what"] == "drawn"]
    assert drawn == [V1, V2]


def test_a_sketch_set_aside_says_why_and_needs_no_look(here: World) -> None:
    ok(here, "sketch_set_aside", SKETCH, "--why", "The cart is sold", DECIDED)
    held = document_of(here)
    sketch = held["sketches"][SKETCH]
    assert (sketch["set_aside"]["by"], sketch["set_aside"]["why"]) == (
        pd.PERSON,
        "The cart is sold",
    )
    assert [each["id"] for each in held["looks"]] == [EXPERIENCE]

    ok(here, "sketch_take_up", SKETCH, "--why", "It is bought back", DECIDED)
    held = document_of(here)
    assert held["sketches"][SKETCH]["set_aside"] is None
    assert [each["id"] for each in held["looks"]] == [EXPERIENCE, SKETCH]
    assert decided_of(held) == [
        ("set-aside", "The cart is sold"),
        ("taken-up", "It is bought back"),
    ]


def test_a_sketch_that_needs_a_look_says_why_until_it_is_confirmed(here: World) -> None:
    held = document_of(here)
    [look] = [each for each in held["looks"] if each["id"] == SKETCH]
    assert set(look["grounds"]) == {STAND, BARISTA, CUSTOMER} and look["kind"] == "sketch"
    for ground, why in zip(look["grounds"], look["reasons"], strict=True):
        assert f"`{ground}`" in why

    ok(here, "confirm", SKETCH, "--because", "None of it shows", DECIDED)
    held = document_of(here)
    assert SKETCH not in {each["id"] for each in held["looks"]}
    assert decided_of(held) == [("confirmed", "None of it shows")]


def test_a_note_set_aside_stays_with_the_versions_that_drew_it(here: World) -> None:
    ok(here, "sketch_note_set_aside", f"{SKETCH}--n1", "--why", "It opens at six", DECIDED)
    held = document_of(here)
    sketch = held["sketches"][SKETCH]
    assert sketch["notes_set_aside"]["1"]["why"] == "It opens at six"
    assert [each["notes"] for each in sketch["versions"]] == [[{"request": FIRST, "at": 0}]] * 2
    [event] = [each for each in held["events"] if each["what"] == "note-set-aside"]
    assert (event["note"], event["words"], event["why"]) == (
        *(1, NOTE_WORDS),
        "It opens at six",
    )
    assert {SKETCH, FIRST, STAND, BARISTA} <= set(event["concerns"])


def test_a_note_set_aside_is_none_of_a_later_versions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    here = pd.world(tmp_path, monkeypatch)
    page = with_a_first_version(here)
    ok(here, "sketch_note_set_aside", f"{SKETCH}--n1", "--why", "It opens at six", DECIDED)
    _drawn_again(here, page.replace(NOTE_DRAWN, ""))
    first, second = document_of(here)["sketches"][SKETCH]["versions"]
    assert (first["notes"], second["notes"]) == ([{"request": FIRST, "at": 0}], [])


def test_a_redraw_shows_what_it_asks_of_which_version(here: World) -> None:
    asked = document_of(here)["requests"][AGAIN]
    assert asked["question"] == "Who comes first?" and asked["serves"] == CART
    assert asked["made"] == [V2]
    assert asked["again"] == {
        "version": V1,
        "asks": ASKS,
        "changed": [
            {"element": STAND, "words": "Its sign names the evening", "from": [STAND_VIEW]}
        ],
        "afresh": [],
        "answers": [],
        "new_style": False,
    }

    held = asked_at_noon(here)
    answers = held["requests"][NOON]["again"]["answers"]
    assert {(each["of"], each["element"]): each["holds"] for each in answers} == {
        ("words", STAND): True,
        ("words", CUSTOMER): True,
        ("place", BARISTA): False,
    }
    [event] = [each for each in held["events"] if each["about"] == NOON]
    assert (event["what"], event["why"]) == ("asked-again", "Sell at noon")
    assert SKETCH in event["concerns"]


def decided_of(held: dict[str, Any]) -> list[tuple[str, str]]:
    """What was decided of the sketch since it was drawn, each with why, in order."""
    others = ("drawn", "note-set-aside")
    return [
        (each["what"], each["why"])
        for each in held["events"]
        if each["about"] == SKETCH and each["what"] not in others
    ]


def asked_at_noon(here: World) -> dict[str, Any]:
    """Ask for a third version that answers each reason the sketch needs a look, and build the
    page."""
    words = ("--version", "2", "--slug", "at-noon", "--asks", "Sell at noon")
    holds = ("--still-holds", "el-002:words", "el-004:words", "--changes-for", "el-003:place")
    ok(here, "sketch_request_redraw", SKETCH, *words, *holds, DECIDED)
    return document_of(here)


def test_no_word_of_the_products_becomes_a_tag_of_the_page(here: World) -> None:
    page = page_of(here)
    assert "</script><script>document.title" not in page
    assert document_of(here)["elements"][CUSTOMER]["purpose"] == UNSAFE


# --- the page, opened -----------------------------------------------------------------------------

HEADING = "() => document.querySelector('main h1').textContent"
WORDS = "() => document.querySelector('main').innerText"
PRESSED = "() => document.querySelector('.explorer-states [aria-pressed=true]')?.textContent"
FRAMES = "() => document.querySelectorAll('iframe').length"
PRESS = """name => [...document.querySelectorAll('.explorer-states button')]
  .find(each => each.textContent === name).click()"""

Opens = Callable[..., Any]


@pytest.fixture(scope="module")
def shared(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, for the whole module, since its start is slow."""
    with shared_browser_in(tmp_path_factory.mktemp("project"), browser) as started:
        yield started


@pytest.fixture
def opens(shared: Any, here: World) -> Opens:
    """Build the page of the coffee cart as its files stand, open it, and go to `at`."""

    def go(at: str = "", window: tuple[int, int] = (1400, 900)) -> Any:
        page = shared.open(page_of(here, "--no-open"), window)
        page.ask("at => { location.hash = at; }", at)
        return page

    return go


def until(page: Any, function: str, *arguments: Any) -> Any:
    """What `function` gives of `page` once that is anything, as the page runs."""
    let_run(page, lambda: bool(page.ask(function, *arguments)))
    found = page.ask(function, *arguments)
    assert found, function
    return found


def left(page: Any) -> list[Any]:
    """What the page, or a frame in it, tried to reach, its own links left out."""
    return [each for each in page.tried if not each.address.startswith("page.html#")]


#: Goes to every page a link leads to, and gives the heading and the code each has.
WALK = """async () => {
  const seen = new Map(), waiting = [''];
  while (waiting.length) {
    const at = waiting.pop();
    if (seen.has(at)) continue;
    const moved = new Promise(done => addEventListener('hashchange', () => setTimeout(done, 0), { once: true }));
    if (decodeURIComponent(location.hash.slice(1)) !== at) { location.hash = at; await moved; }
    const heading = document.querySelector('main h1');
    seen.set(at, [heading.textContent, heading.querySelector('.explorer-id')?.textContent]);
    for (const a of document.querySelectorAll('a[href^="#"]:not([data-skip])')) waiting.push(a.getAttribute('href').slice(1));
  }
  return Object.fromEntries(seen);
}"""  # noqa: E501 - a script, a step to a line


def test_every_link_leads_to_what_it_names_and_everything_is_reached(
    opens: Opens, here: World
) -> None:
    with_views_kept(here)
    held = document_of(here)
    page = opens()
    pages = page.ask(WALK)
    everything = [
        *("", "history", "looks"),
        *(each for kind in ("elements", "requests", "sketches", "views") for each in held[kind]),
        *(each["id"] for sketch in held["sketches"].values() for each in sketch["versions"]),
        *held["others"],
    ]
    assert pages.keys() == set(everything)
    assert "Nothing is here" not in {heading for heading, _ in pages.values()}
    assert [pages[each][1] for each in (STAND, SKETCH, V1, OPEN, STAND_VIEW, POINT)] == [
        *("el-002", "sk-001", "sk-001 v1", "rq-003", STAND_VIEW, "sp-001"),
    ]
    assert page.messages == [] and left(page) == []


def test_a_sketch_whose_first_request_is_gone_is_shown_without_its_question(
    opens: Opens, here: World
) -> None:
    (here.root / HOME / f"{FIRST}.yaml").unlink()
    assert document_of(here)["sketches"][SKETCH]["question"] is None
    page = opens()
    cards = (
        "() => [...document.querySelectorAll('main .explorer-card .explorer-name b')]"
        ".map(b => b.textContent)"
    )
    assert page.ask(cards) == ["First coffee"]
    assert {SKETCH, V1, V2, STAND, AGAIN} <= page.ask(WALK).keys()
    assert page.messages == []


def test_a_view_plays_and_changes_state_from_the_page_and_by_itself(opens: Opens) -> None:
    page = opens(STAND_VIEW, (1400, 1000))
    until(page, FRAMES)
    page.wait(0.5)
    assert page.ask(PRESSED) == "closed"
    closed = page.picture((330, 100, 1000, 700))

    page.ask(PRESS, "open")
    page.wait(1.2)  # The hatch moves for .7 of a second.
    assert page.ask(PRESSED) == "open"
    assert page.picture((330, 100, 1000, 700)) != closed

    page.ask(PRESS, "serving")
    until(page, f"() => ({PRESSED})() === 'closed'")
    assert page.messages == [] and left(page) == []


def test_an_elements_page_shows_its_kept_views_playing_then_the_retired_ones_and_why(
    opens: Opens, here: World
) -> None:
    with_views_kept(here)
    page = opens(STAND, (1400, 3000))
    until(page, f"() => ({FRAMES})() >= 2")
    page.wait(0.5)
    cards = """() => [...document.querySelectorAll('main section')].filter(each => each.querySelector('.explorer-card'))
      .map(each => [each.querySelector('h2').textContent, ...[...each.querySelectorAll('.explorer-card > .explorer-item .explorer-name a')].map(a => a.hash.slice(1))])"""  # noqa: E501 - a script, a step to a line
    assert page.ask(cards) == [
        ["Its kept views", EVENING_VIEW],
        ["Its views nobody kept", STAND_VIEW],
    ]
    page.ask(PRESS, "serving")
    until(page, f"() => ({PRESSED})() === 'serving'")
    until(page, f"() => ({PRESSED})() === 'closed'")  # It closes by itself, and says so.

    page.ask("at => { location.hash = at; }", HOUSES)
    until(page, f"() => location.hash === '#{HOUSES}'")
    assert page.ask(cards) == [["Its retired views", HOUSES_VIEW]]
    retired = page.ask("() => document.querySelector('.explorer-card').innerText")
    assert f"by {pd.PERSON}\n\nWhy: {TOO_LOW}" in retired
    assert page.messages == [] and left(page) == []


def test_a_kept_view_leads_to_its_sketches_and_the_views_it_came_from_and_led_to(
    opens: Opens, here: World
) -> None:
    with_views_kept(here)
    page = opens(STAND_KEPT)  # Its own id leads there too, as its code does.
    until(page, f"() => ({HEADING})().includes('{EVENING_VIEW}')")
    leads = """() => [...document.querySelectorAll('main dl a, main section a')]
      .map(a => a.hash.slice(1))"""
    assert {V2, STAND, AGAIN, STAND_VIEW} <= set(page.ask(leads))
    assert STAND_KEPT in page.ask(WORDS)
    page.ask("at => { location.hash = at; }", STAND_VIEW)
    until(page, f"() => location.hash === '#{STAND_VIEW}'")
    assert {V1, EVENING_VIEW} <= set(page.ask(leads))


def test_a_kept_view_that_needs_a_look_is_marked_with_why_wherever_it_appears(
    opens: Opens, here: World
) -> None:
    with_views_kept(here)
    page = opens(BARISTA)
    marked = """at => [...document.querySelectorAll('main .explorer-tag-look')]
      .filter(each => each.closest(`a[href="#${at}"]`) || each.parentElement.querySelector(`a[href="#${at}"]`) || each.closest('h1')).map(each => each.title)"""  # noqa: E501 - a script, a step to a line
    why = "The counter hides them"
    for at in (BARISTA, SKETCH, "history", "looks", ""):
        page.ask("at => { location.hash = at; }", at)
        until(page, "at => location.hash.slice(1) === at", at)
        page.wait(0.1)
        assert any(why in each for each in page.ask(marked, BARISTA_VIEW)), at
    way = f'.explorer-list a[href="#{BARISTA_VIEW}"]'
    dot = f"() => document.querySelector('{way} .explorer-dot').title"
    assert why in page.ask(dot)
    for at in (BARISTA, BARISTA_VIEW, "looks"):
        page.ask("at => { location.hash = at; }", at)
        until(page, "at => location.hash.slice(1) === at", at)
        page.wait(0.1)
        assert why in page.ask("() => document.querySelector('main .explorer-page').innerText")
    assert page.messages == []


def test_the_history_shows_a_view_kept_retired_and_taken_up_again(
    opens: Opens, here: World
) -> None:
    with_views_kept(here)
    page = opens("history", (1400, 3000))
    until(page, f"() => ({HEADING})() === 'History'")
    said = page.ask(WORDS)
    for each in (
        "View kept: Street houses: Row",
        "View retired: Street houses: Row",
        "View taken up again: Barista: Behind",
        "View corrected, what it shows: Barista",
        "View marked as broken by a change: Barista",
    ):
        assert each in said
    assert f"Why: {TOO_LOW}" in said and page.messages == []


def test_a_state_picked_before_its_drawing_is_there_is_shown_once_it_is(opens: Opens) -> None:
    page = opens(STAND_VIEW)
    page.ask(PRESS, "open")
    until(page, FRAMES)
    page.wait(0.5)
    assert page.ask(PRESSED) == "open"


def test_a_sketch_is_shown_as_its_file_holds_it_beside_the_version_before(
    opens: Opens, here: World
) -> None:
    page = opens(V2, (1400, 2400))
    until(page, f"() => ({FRAMES})() === 3")
    shown = page.ask("() => [...document.querySelectorAll('iframe')].map(each => each.srcdoc)")
    folder = here.root / HOME / SKETCH
    first, second = (
        (folder / name).read_bytes().decode("utf-8")
        for name in (f"{SKETCH}--v1.html", f"{SKETCH}.html")
    )
    for given, saved in zip(shown, [second, first, second], strict=True):
        assert given.startswith(saved)  # What the explorer adds stands after all of it.
    held = (
        "() => [...document.querySelectorAll('iframe')].map(each => each.getAttribute('sandbox'))"
    )
    assert page.ask(held) == ["allow-scripts"] * 3
    assert page.messages == [] and left(page) == []


def test_a_script_of_a_sketchs_reaches_nothing_outside_its_frame(opens: Opens, here: World) -> None:
    """A page changed by hand after it was saved, so that no check has read it."""
    saved = here.root / HOME / SKETCH / f"{SKETCH}.html"
    saved.write_text(
        """<!DOCTYPE html><title>x</title><body><script>
        for (const reach of [() => { parent.document.title = 'reached'; }, () => { top.location = 'https://example.org/top'; },
          () => { open('https://example.org/window'); }, () => { fetch('https://example.org/fetched').catch(() => 0); },
          () => { parent.postMessage({ state: 'open' }, '*'); }]) { try { reach(); } catch { /* it is refused */ } }
        setTimeout(() => { location = 'https://example.org/moved'; }, 100);
        </script>""",  # noqa: E501 - a script, a step to a line
        encoding="utf-8",
    )
    page = opens(V2)
    until(page, FRAMES)
    page.wait(1)
    assert page.ask("() => document.title") == "First coffee, version 2 · Sketch explorer"
    assert page.ask(HEADING).startswith("First coffee")


def test_the_history_shows_the_words_before_beside_the_words_after(opens: Opens) -> None:
    page = opens(STAND, (1400, 4500))
    sides = (
        "() => [...document.querySelectorAll('.explorer-event .explorer-before-now p')]"
        ".map(p => p.textContent)"
    )
    assert until(page, sides) == [
        *("coffee cart", "coffee stand"),
        *("Is the coffee-cart.", "Sells coffee where people wait."),
        *("nothing", "coffee stand el-002"),
    ]
    assert f"by {pd.PERSON}\n\nWhy: {RENAMED_BECAUSE}" in page.ask(WORDS)
    page.ask("() => { document.querySelector('.explorer-event details').open = true; }")
    beside = "() => document.querySelectorAll('.explorer-event .explorer-pair iframe').length"
    assert until(page, beside) == 2


def test_what_needs_a_look_is_marked_wherever_it_appears(opens: Opens) -> None:
    page = opens()
    marks = "() => document.querySelectorAll('main .explorer-tag-look').length"
    assert until(page, marks) == 3  # Each in the box, and the sketch beside its picture.
    page.ask("() => document.querySelector('main li a').click()")
    until(page, f"() => location.hash === '#{EXPERIENCE}'")
    assert "changed since this was last written or confirmed" in page.ask(WORDS)
    assert page.ask(marks) == 1


def test_a_redraw_and_what_was_set_aside_are_told_with_why(opens: Opens, here: World) -> None:
    ok(here, "sketch_note_set_aside", f"{SKETCH}--n1", "--why", "It opens at six", DECIDED)
    asked_at_noon(here)
    ok(here, "sketch_set_aside", SKETCH, "--why", "The cart is sold", DECIDED)
    page = opens(SKETCH, (1400, 3000))
    sketch = until(page, WORDS)
    for said in ("Why: The cart is sold", "Why: It opens at six", ASKS, "To change: Sell at noon"):
        assert said in sketch
    page.ask("at => { location.hash = at; }", NOON)
    until(page, f"() => location.hash === '#{NOON}'")
    asked = page.ask(WORDS)
    for said in ("Sell at noon", "The drawing still holds", "The drawing changes", "Stays as it"):
        assert said in asked
    page.ask("at => { location.hash = at; }", V1)
    until(page, f"() => location.hash === '#{V1}'")
    assert "An earlier version, as it was saved then." in page.ask(WORDS)
    assert page.messages == [] and left(page) == []


def test_an_address_that_cannot_be_read_says_that_nothing_is_there(opens: Opens) -> None:
    page = opens("100%")
    until(page, f"() => ({HEADING})() === 'Nothing is here'")
    assert "100%" in page.ask(WORDS) and page.messages == []


def test_elements_in_a_loop_are_in_the_list_and_on_the_first_page(
    opens: Opens, here: World
) -> None:
    in_a_loop(here)
    page = opens()
    links = "within => document.querySelectorAll(`${within} a[href*='--el-']`).length"
    until(page, WORDS)
    assert [page.ask(links, each) for each in (".explorer-list", "main .explorer-section")] == [
        6,
        6,
    ]
    assert page.messages == []


@pytest.mark.parametrize("of", ["repainted", "constructor"])
def test_an_answer_of_a_kind_the_page_does_not_know_is_shown_by_its_name(
    opens: Opens, here: World, of: str
) -> None:
    """As a later version might write one."""
    asked_at_noon(here)
    file = f"{HOME}/{NOON}.yaml"
    data = pd.kept(here, file)
    data["looks"][0]["of"] = of
    pd.write(here.root, file, data)
    page = opens(NOON)
    until(page, f"() => location.hash === '#{NOON}'")
    said = page.ask(WORDS)
    assert f"{of}\n\nThe drawing still holds" in said and page.messages == []


def test_the_products_words_are_text_on_the_page(opens: Opens) -> None:
    page = opens(CUSTOMER)
    assert UNSAFE in until(page, WORDS)
    assert page.ask("() => document.querySelectorAll('main dl b').length") == 0
    assert page.ask("() => document.title") == "Early customer · Sketch explorer"


def test_a_name_is_found_by_an_earlier_one_and_by_the_keyboard(opens: Opens) -> None:
    page = opens()
    finds = """wanted => {
      const find = document.querySelector('.explorer-find-words');
      find.value = wanted;
      find.dispatchEvent(new Event('input'));
      const found = document.querySelectorAll('.explorer-item-found b');
      return [...found].map(each => each.textContent);
    }"""
    assert page.ask(finds, "coffee cart") == ["Coffee stand"]
    enter = "new KeyboardEvent('keydown', { key: 'Enter' })"
    page.ask(f"() => {{ document.querySelector('.explorer-find-words').dispatchEvent({enter}); }}")
    until(page, f"() => location.hash === '#{STAND}'")
    assert page.ask(finds, "umbrella") == []
    assert (
        page.ask("() => document.querySelector('.explorer-found').textContent")
        == "Nothing has that name"
    )


def test_a_drawing_is_there_only_near_the_window_and_going_back_returns_to_it(opens: Opens) -> None:
    page = opens(STAND, (1000, 500))
    page.wait(0.5)
    page.ask("() => scrollTo(0, 700)")
    page.wait(0.5)
    loaded = page.ask(FRAMES)
    page.ask("at => { location.hash = at; }", CUSTOMER)
    until(page, f"() => location.hash === '#{CUSTOMER}' && scrollY === 0")
    page.ask("() => history.back()")
    until(page, f"() => location.hash === '#{STAND}' && scrollY === 700")
    # A page long enough to leave its first drawing far behind.
    page.ask("() => { document.querySelector('main').style.paddingTop = '9000px'; }")
    let_run(page, lambda: page.ask(FRAMES) == 0)
    assert (loaded, page.ask(FRAMES)) == (2, 0)  # The drawings of the two versions, then none.


# --- its lists: where one thing ends and the next begins ------------------------------------------

LONG = (
    "Behind the counter, turned to the window with one hand on the lever of the machine and the "
    "other on a cup, the board above them and the street behind, as the first light comes in and "
    "the early customer waits with a hand raised, before the bell of the church rings seven"
)
GAPS = ["The hinge of the hatch, which folds twice", "A lamp; it is never lit"]


def with_a_view_of_many_words(here: World) -> None:
    """The kept view of the barista, its words long and two things in it that nobody described."""
    with_views_kept(here)
    file = f"{HOME}/{BARISTA_KEPT}.yaml"
    pd.write(here.root, file, {**pd.kept(here, file), "shows": LONG, "undescribed": GAPS})


def goes(page: Any, at: str) -> None:
    """Go to `at`, once the page has turned."""
    page.ask("at => { location.hash = at; }", at)
    until(page, "at => location.hash.slice(1) === at", at)
    page.wait(0.1)


def test_a_view_stands_under_the_element_it_shows_by_a_short_name(
    opens: Opens, here: World
) -> None:
    with_a_view_of_many_words(here)
    page = opens()
    groups = """() => [...document.querySelectorAll('.explorer-list .explorer-group')].map(group => [
      group.querySelector('h3').textContent, ...[...group.querySelectorAll('.explorer-name b')].map(b => b.textContent)])"""  # noqa: E501 - a script, a step to a line
    assert page.ask(groups) == [
        ["Street houses", "Row"],
        ["Coffee stand", "As drawn 2", "Evening"],
        ["Barista", "Behind"],
        ["Early customer", "As drawn 4"],
    ]


def test_long_words_are_cut_to_two_lines_in_a_list_and_whole_on_their_own_page(
    opens: Opens, here: World
) -> None:
    with_a_view_of_many_words(here)
    page = opens()
    lines = """at => { const words = document.querySelector(`.explorer-list .explorer-item:has(a[href="#${at}"]) .explorer-cut`);
      return words && [words.textContent, Math.round(words.clientHeight / parseFloat(getComputedStyle(words).lineHeight)), words.scrollHeight > words.clientHeight]; }"""  # noqa: E501 - a script, a step to a line
    assert page.ask(lines, BARISTA_VIEW) == [LONG, 2, True]
    found = """wanted => { const find = document.querySelector('.explorer-find-words'); find.value = wanted;
      find.dispatchEvent(new Event('input')); return document.querySelector('.explorer-found').textContent; }"""  # noqa: E501 - a script, a step to a line
    assert page.ask(found, "rings seven") == "1 found"  # By words the list does not show.
    goes(page, BARISTA_VIEW)
    assert LONG in page.ask(WORDS) and LONG not in page.ask(HEADING)


def test_things_named_together_each_stand_apart(opens: Opens, here: World) -> None:
    with_a_view_of_many_words(here)
    page = opens(BARISTA_VIEW)
    fact = """name => [...[...document.querySelectorAll('main dl > div')].find(each => each.querySelector('dt').textContent === name)
      .querySelectorAll('dd li')].map(each => (each.querySelector('b') || each).textContent)"""  # noqa: E501 - a script, a step to a line
    assert page.ask(fact, "What nobody described") == GAPS
    why = "() => document.querySelector('h1 .explorer-tag-look').title.split('\\n').length"
    assert page.ask(why) == 2  # Its place moved, and the person marked a break.
    goes(page, STAND)
    assert page.ask(fact, "Contains") == ["Barista", "Price board"]
    assert page.ask(fact, "Was called") == ["Coffee cart"]


def test_on_a_phone_each_item_is_parted_from_the_next_and_leads_to_its_page_from_anywhere(
    opens: Opens, here: World
) -> None:
    asked_at_noon(here)
    with_a_view_of_many_words(here)
    page = opens("", (360, 740))
    beyond = """() => [...document.querySelectorAll('body *')].filter(each => !each.closest('.explorer-skip')
      && each.getBoundingClientRect().right > innerWidth + 1).map(each => each.outerHTML.slice(0, 90))"""  # noqa: E501 - a script, a step to a line
    joined = """() => [...document.querySelectorAll('main ul > li + li')].filter(each => {
      const line = parseFloat(getComputedStyle(each).borderTopWidth), before = each.previousElementSibling;
      return !line && each.getBoundingClientRect().top - before.lastElementChild.getBoundingClientRect().bottom < 8;
    }).map(each => each.textContent)"""  # noqa: E501 - a script, a step to a line
    corners = """() => [...document.querySelectorAll('main .explorer-item')].filter(each => each.querySelector('.explorer-name a')).map(each => {
      each.scrollIntoView({ block: 'center' });
      const { right, bottom } = each.getBoundingClientRect(), hit = document.elementFromPoint(right - 4, bottom - 4);
      return [each.querySelector('.explorer-name a').hash, hit?.closest('a')?.hash]; })"""  # noqa: E501 - a script, a step to a line
    for at in (
        *("history", "looks", STAND, BARISTA, SKETCH, V1, BARISTA_VIEW, HOUSES_VIEW),
        *(FIRST, AGAIN, NOON, POINT, ""),
    ):
        goes(page, at)
        assert page.ask(beyond) == [], at
        assert page.ask(joined) == [], at
        items = page.ask(corners)
        assert items and all(leads == tapped for leads, tapped in items), (at, items)
    assert page.messages == []
