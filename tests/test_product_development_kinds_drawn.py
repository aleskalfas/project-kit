"""Drawings of product-development that show an element that is a kind of another (DEC-021 point 3;
DEC-008 points 1, 5, 7 and 8): which parts a view of it may show, its own and those it takes over;
when a sketch and a kept view need a look, for the general one's words that it takes over, and for a
part it takes over no longer; what a redraw may say still holds; and that an element that is a kind
of nothing keeps the fingerprints it had. The product's panel holds a dial that holds a knob, and a
small panel is a kind of it. Every page is saved unopened, as where no browser is found."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests import product_development_drawings as pdd
from tests import product_development_world as pd
from tests.product_development_drawings import (
    DIAL,
    FIRST,
    KNOB,
    PANEL,
    SECOND,
    data_of,
    looks,
    part,
    plain,
    rewords,
)
from tests.product_development_world import DECIDED, World, ok
from tests.test_product_development_sketch_check import PRODUCT, WHY

SMALL = f"{PRODUCT}--el-005-small-panel"
SMALL_A, DIAL_IN_SMALL = "vw-002-el-005-a", "vw-002-el-002-a"
SMALL_KEPT = f"{SMALL}--vw-002-a-front"
NEW, DROP = "element_kind_of_new", "element_kind_of_drop"
WORDS, PLACE = "el-005:words", "el-002:place"

#: The small panel, its dial, which it takes over, drawn in its view, and the knob in that.
WITH_ITS_DIAL = part("small-panel", SMALL_A, part("dial", DIAL_IN_SMALL, plain("knob", 3)))
TOLD = {SMALL_A: {"shows": "From the front"}, DIAL_IN_SMALL: {"shows": "At rest"}}


@pytest.fixture(autouse=True)
def no_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    """A page is read from its text alone, as where no browser is found."""
    monkeypatch.setattr(pd.LIB["browser"], "KNOWN", ())


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The panel drawn, and a second sketch, of the small one with the dial it takes over, whose
    view is kept, as is that of the dial in it."""
    world = pd.world(tmp_path, monkeypatch)
    with_a_small_panel_drawn(world)
    return world


@pd.set_up_once
def with_a_small_panel(here: World) -> None:
    pdd.with_a_panel_drawn(here)
    ok(
        here,
        *("element_new_together", PRODUCT, "--element", "small-panel", "product", ""),
        *("--kind-of", "small-panel", PANEL, DECIDED),
    )


@pd.set_up_once
def with_a_small_panel_drawn(here: World) -> None:
    with_a_small_panel(here)
    pdd.saves(here, pdd.asks(here, "second", [SMALL, DIAL]), pdd.page(WITH_ITS_DIAL), TOLD)
    pdd.keeps(here, SECOND, (SMALL_A, "front"), (DIAL_IN_SMALL, "at-rest"))


def leaves_out(here: World, *parts: str) -> None:
    given = [word for each in parts for word in ("--leaves-out", SMALL, each)]
    ok(here, NEW, PRODUCT, *given, *WHY, DECIDED)


def takes_back(here: World, *parts: str) -> None:
    given = [word for each in parts for word in ("--leaves-out", SMALL, each)]
    ok(here, DROP, PRODUCT, *given, *WHY, DECIDED)


def errors(here: World) -> list[tuple[str, str]]:
    found = pd.LIB["checks"].check(here.root).findings
    return [(each.label, each.message) for each in found if each.severity == "error"]


# --- what a view of a kind may show ---------------------------------------------------------------


def test_a_view_of_a_kind_shows_what_it_takes_over(here: World) -> None:
    assert errors(here) == []
    assert looks(here) == {}
    [started] = data_of(here, f"{PRODUCT}--rq-002-second")["starts"]
    small = next(each for each in started["brought"] if each["number"] == 5)
    general = data_of(here, PANEL)["purpose"]
    assert small["purpose"] == general, "the outline shows the words it takes over"


@pytest.mark.parametrize("left", [DIAL, KNOB], ids=["the dial", "the knob in the dial"])
def test_a_view_of_a_kind_shows_nothing_it_leaves_out_at_any_depth(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, left: str
) -> None:
    world = pd.world(tmp_path, monkeypatch)
    with_a_small_panel(world)
    leaves_out(world, left)
    request = pdd.asks(world, "second", [SMALL, DIAL])
    found = pdd.found(world, request, pdd.page(WITH_ITS_DIAL), TOLD)
    shown = left.partition("--")[2]
    assert any(f"shows `{shown}`, which `el-005-small-panel`" in why for _, why in found), found
    assert any("does not take over" in why for _, why in found)


# --- the words it takes over ----------------------------------------------------------------------


def test_changed_general_words_ask_at_the_kinds_drawings_too(here: World) -> None:
    rewords(here, PANEL)
    assert looks(here) == {SMALL_KEPT: [WORDS], FIRST: ["el-001:words"]}
    ok(here, "confirm", SMALL_KEPT, "--because", "It fits", DECIDED)
    assert looks(here) == {FIRST: ["el-001:words"]}


def test_changed_general_words_ask_nothing_where_the_kind_has_its_own(here: World) -> None:
    rewords(here, SMALL, "Fits in a pocket")
    ok(here, "confirm", SMALL_KEPT, "--because", "It fits", DECIDED)
    rewords(here, PANEL)
    assert looks(here) == {FIRST: ["el-001:words"]}


# --- a part taken over no longer ------------------------------------------------------------------


def _in_its_place(here: World) -> None:
    """A slider of the small panel's own, in place of the dial."""
    given = ("--element", "slider", "product", "Sets it", "--container", "slider", SMALL)
    ok(here, "element_new_together", PRODUCT, *given, "--in-place-of", "slider", DIAL, DECIDED)


def _no_kind(here: World) -> None:
    """The small panel, a kind of nothing any longer."""
    rewords(here, SMALL, data_of(here, PANEL)["purpose"])
    ok(here, DROP, PRODUCT, "--kind-of", SMALL, *WHY, DECIDED)


@pytest.mark.parametrize(
    "gives_up",
    [lambda here: leaves_out(here, DIAL), _in_its_place, _no_kind],
    ids=["left out", "replaced", "no kind any longer"],
)
def test_a_part_taken_over_no_longer_asks_wherever_it_is_drawn_as_the_kinds(
    here: World, gives_up: Any
) -> None:
    gives_up(here)
    found = looks(here)
    assert set(found) == {SMALL_KEPT, SECOND}, "and not the panel's own sketch"
    assert PLACE in found[SMALL_KEPT] and PLACE in found[SECOND]
    assert f"not taken over now by `{SMALL}`" in ok(here, "show", SECOND)
    assert "no new sketch may place it: it shows `el-002-dial`" in ok(here, "show", SMALL)
    assert errors(here) == [], "a saved page is held to what stood when it was saved"


def test_a_part_in_one_left_out_asks_too_and_a_confirmation_ends_it(here: World) -> None:
    leaves_out(here, KNOB)
    assert looks(here) == {SMALL_KEPT: ["el-003:place"], SECOND: ["el-003:place"]}
    ok(here, "confirm", SMALL_KEPT, SECOND, "--because", "It fits", DECIDED)
    assert looks(here) == {}
    takes_back(here, KNOB)
    found = ok(here, "show", SECOND)
    assert looks(here) == {SMALL_KEPT: ["el-003:place"], SECOND: ["el-003:place"]}
    assert "moved to another place" not in found


def test_a_redraw_cannot_say_that_a_part_given_up_still_holds(here: World) -> None:
    leaves_out(here, DIAL)
    asked = ("--version", "1", "--slug", "again", "--asks", "Without the dial", *pd.AN_IDEA)
    done = here.run(
        "sketch_request_redraw", SECOND, *asked, "--still-holds", *looks(here)[SECOND], DECIDED
    )
    assert done.code not in (0, 3)
    assert "no new version may show it as it stands" in done.err, done.err


# --- a kind that another element holds ------------------------------------------------------------

DESK = f"{PRODUCT}--el-006-desk"
DESK_A, DIAL_ON_DESK = "vw-002-el-006-a", "vw-002-el-002-a"
DESK_KEPT = f"{DESK}--vw-002-a-front"
ON_THE_DESK = {DESK_A: {"shows": "From the front"}, DIAL_ON_DESK: {"shows": "At rest"}}
_DIAL_ON_DESK = part("dial", DIAL_ON_DESK, plain("knob", 3))

#: The desk, the small panel drawn in it with no view of its own, and the dial in that.
WITH_A_SMALL_PANEL = part("desk", DESK_A, plain("small-panel", 5, _DIAL_ON_DESK))


def _with_a_desk(here: World, *on_it: str) -> str:
    """A desk that contains the small panel and each of `on_it`; the request for a sketch of it."""
    with_a_small_panel(here)
    words = ("--name", "desk", "--mark", "product", "--purpose", "Holds the panels")
    ok(here, "element_new", PRODUCT, *words, DECIDED)
    for each in (SMALL, *on_it):
        ok(here, "element_move", each, "--container", DESK, *WHY, DECIDED)
    return pdd.asks(here, "second", [DESK, DIAL])


@pytest.fixture(params=[(), (PANEL,)], ids=["the small panel alone", "both panels"])
def desk(request: pytest.FixtureRequest, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The desk drawn, with the small panel in it, which has no view of its own, and kept."""
    world = pd.world(tmp_path, monkeypatch)
    asked = _with_a_desk(world, *request.param)
    pdd.saves(world, asked, pdd.page(WITH_A_SMALL_PANEL), ON_THE_DESK)
    pdd.keeps(world, SECOND, (DESK_A, "front"), (DIAL_ON_DESK, "at-rest"))
    if request.param:
        ok(world, "confirm", FIRST, "--because", "It fits", DECIDED)
    assert looks(world) == {}
    return world


@pytest.mark.parametrize(
    "gives_up", [lambda here: leaves_out(here, DIAL), _in_its_place], ids=["left out", "replaced"]
)
def test_a_part_a_held_kind_gives_up_asks_where_that_kind_has_no_view(
    desk: World, gives_up: Any
) -> None:
    gives_up(desk)
    found = looks(desk)
    assert set(found) == {DESK_KEPT, SECOND}
    assert all(PLACE in each for each in found.values()), found
    assert f"not taken over now by `{SMALL}`" in ok(desk, "show", SECOND)
    assert "no new sketch may place it" in ok(desk, "show", DESK)
    assert errors(desk) == []


def test_it_asks_once_and_again_once_the_kind_takes_the_part_back(desk: World) -> None:
    leaves_out(desk, DIAL)
    ok(desk, "confirm", DESK_KEPT, SECOND, "--because", "It fits", DECIDED)
    assert looks(desk) == {}
    takes_back(desk, DIAL)
    assert PLACE in looks(desk)[SECOND]
    assert "moved to another place" not in ok(desk, "show", SECOND)


def test_a_new_drawing_shows_nothing_in_a_held_kind_that_it_leaves_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = pd.world(tmp_path, monkeypatch)
    asked = _with_a_desk(world, PANEL)
    leaves_out(world, DIAL)
    [*_, (_, why)] = pdd.found(world, asked, pdd.page(WITH_A_SMALL_PANEL), ON_THE_DESK)
    assert "`el-005-small-panel`, which it is drawn in, does not take over" in why
    beside = part("desk", DESK_A, plain("small-panel", 5), plain("panel", 1, _DIAL_ON_DESK))
    assert pdd.found(world, asked, pdd.page(beside), ON_THE_DESK) == []


def test_a_sketch_saved_before_it_kept_what_groups_a_part_stays_valid(desk: World) -> None:
    """Of what such a file says, a desk that holds the small panel alone is still told."""
    for record in (SECOND, DESK_KEPT):
        data = data_of(desk, record)
        drawn = [*data.get("versions", [data])][-1]["parts"]
        assert any(each.pop("grouped-in", None) == "small-panel" for each in drawn)
        pd.write(desk.root, pdd.file_of(record), data)
    assert errors(desk) == []
    assert looks(desk) == {}


# --- an element that is a kind of nothing ---------------------------------------------------------


def test_an_element_that_is_a_kind_of_nothing_keeps_its_fingerprints(here: World) -> None:
    """The dial's, as they were taken before elements had kinds, though a kind takes it over."""
    take = pd.LIB["fingerprint"].take
    dial = data_of(here, DIAL)
    words = take({"of": "element-words", "content": {"purpose": dial["purpose"]}}).as_data()
    place = take({"of": "element-place", "content": {"container": 1, "retired": False}}).as_data()
    for drawing in (FIRST, SECOND):
        rests = {each["number"]: each for each in data_of(here, drawing)["rests-on"]["elements"]}
        assert rests[2]["fingerprints"] == {"words": words, "place": place}
