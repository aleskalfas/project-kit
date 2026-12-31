"""How product-development's kept views are used again in a sketch, a new one or one drawn again
(DEC-008 points 4, 7 and 8): what a request says of each element, changed, afresh or, unsaid, as its
views show it, and each refusal; the kept views a sketcher's start offers it; what the check finds
of a view placed from the product's own; and, in a redraw, the answer to a retired view and to the
person's mark. Every page is read from its text alone, as where no browser is found."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests import product_development_drawings as pdd
from tests import product_development_world as pd
from tests.product_development_drawings import (
    DIAL,
    DIAL_A,
    DIAL_KEPT,
    FIRST,
    KNOB,
    KNOB_A,
    KNOB_KEPT,
    PANEL,
    PANEL_A,
    PANEL_KEPT,
    RIDER,
    SECOND,
    asks,
    asks_again,
    found,
    page,
    part,
    retires,
)
from tests.product_development_world import DECIDED, World, ok, set_up_once, snapshot
from tests.test_product_development_sketch_check import PRODUCT, WHY
from tests.test_product_development_sketch_requests import errors


@pytest.fixture(autouse=True)
def no_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    """A page is read from its text alone, as where no browser is found."""
    monkeypatch.setattr(pd.LIB["browser"], "KNOWN", ())


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A saved sketch of a panel, whose view holds one of its dial, which holds one of its knob, all
    three kept."""
    world = pd.world(tmp_path, monkeypatch)
    pdd.with_a_panel_drawn(world)
    pdd.keeps(world, FIRST, *pdd.ALL)
    return world


def refused(here: World, *more: str, elements: tuple[str, ...] = (DIAL,)) -> str:
    """Why a new sketch's request is refused, with nothing written."""
    before = snapshot(here.root)
    words = ("--slug", "x", "--kind", "sketch", "--serves", PRODUCT, "--question", "How?")
    given = (PRODUCT, *words, *pd.AN_IDEA, "--elements", *elements, *more, DECIDED)
    done = here.run("sketch_request_new", *given)
    assert done.code == 1, done.out
    assert snapshot(here.root) == before
    return done.err


def refused_again(here: World, *more: str, sketch: str = FIRST) -> str:
    before = snapshot(here.root)
    words = ("--version", "1", "--slug", "x", "--asks", "Again")
    done = here.run("sketch_request_redraw", sketch, *words, *more, DECIDED)
    assert done.code == 1, done.out
    assert snapshot(here.root) == before
    return done.err


def request_of(here: World, request: str) -> Any:
    return pdd.data_of(here, request)


def offered(here: World, request: str) -> dict[str, str]:
    """The kept views the latest start on `request` offers, each with its use."""
    start = request_of(here, request)["starts"][-1]
    return {each["view"]: each["use"] for each in start.get("views", [])}


# --- what a request says of an element ------------------------------------------------------------


def test_a_new_sketchs_request_says_what_changes_from_which_kept_views(here: World) -> None:
    words = ("--slug", "x", "--kind", "sketch", "--serves", PRODUCT, "--question", "How?")
    given = ("--elements", PANEL, "--change", DIAL, "A red hand", DIAL_A, "--afresh", KNOB)
    asked = here.run("sketch_request_new", PRODUCT, *words, *pd.AN_IDEA, *given)
    assert asked.code == 3
    assert f"`{DIAL}` changed from `{DIAL_A}`" in asked.out and "afresh" in asked.out

    data = request_of(here, asks(here, "second", [PANEL], *given[2:]))
    [change] = data["changed"]
    assert change == {"element": f"[element:{DIAL}]", "words": "A red hand", "from": [DIAL_A]}
    assert data["afresh"] == [f"[element:{KNOB}]"]
    shown = ok(here, "show", f"{PRODUCT}--rq-002-second")
    assert f"A red hand  (from {DIAL_A})" in shown and f"drawn afresh: {KNOB}" in shown
    assert errors(here) == []


@pytest.mark.parametrize(
    ("given", "named"),
    [
        (("--change", DIAL, "Red", "vw-009-el-002-a"), "is none of them"),
        (("--change", DIAL, "Red"), "give one at least"),
        (("--change", RIDER, "Red", "vw-001-el-004-a"), "is not among the elements"),
        (("--change", DIAL, "Red", DIAL_A, "--afresh", DIAL), "do one"),
    ],
)
def test_what_a_new_request_cannot_say_is_refused(
    here: World, given: tuple[str, ...], named: str
) -> None:
    assert named in refused(here, *given)


def test_an_element_no_kept_view_shows_cannot_be_changed(here: World) -> None:
    said = refused(here, "--change", RIDER, "Red", "x", elements=(RIDER,))
    assert "no kept view shows" in said and "--afresh" in said


def test_an_element_each_view_of_which_is_retired_must_be_said_changed_or_afresh(
    here: World,
) -> None:
    retires(here, DIAL_KEPT)
    said = refused(here)
    assert DIAL_A in said and "--change" in said and "--afresh" in said
    # A retired view may still be one to start from.
    assert offered(here, asks(here, "second", [DIAL], "--change", DIAL, "Red", DIAL_A)) == {
        DIAL_A: "draw-from",
        KNOB_A: "place",
        PANEL_A: "draw-from",
    }


def test_a_view_a_change_starts_from_that_is_nowhere_is_found_by_the_check(here: World) -> None:
    request = asks(here, "second", [DIAL], "--change", DIAL, "Red", DIAL_A)
    data = request_of(here, request)
    data["changed"][0]["from"] = ["vw-009-el-002-a"]
    pd.write(here.root, pdd.file_of(request), data)
    at = f"{pdd.file_of(request)}#/changed/0/from/0"
    assert ("refers", at) in errors(here)


# --- the views a sketcher is offered --------------------------------------------------------------


def test_a_start_offers_the_views_that_show_what_is_brought(here: World) -> None:
    assert offered(here, asks(here, "all", [PANEL])) == dict.fromkeys(
        (PANEL_A, DIAL_A, KNOB_A), "place"
    )
    # The panel shows the dial, and is not asked for: the dial may follow what it shows of it.
    assert offered(here, asks(here, "dial", [DIAL])) == {
        PANEL_A: "draw-from",
        DIAL_A: "place",
        KNOB_A: "place",
    }
    assert offered(here, asks(here, "rider", [RIDER])) == {}


def test_a_start_leaves_out_the_own_views_of_one_drawn_afresh_and_those_retired(
    here: World,
) -> None:
    assert offered(here, asks(here, "afresh", [PANEL], "--afresh", DIAL)) == {
        PANEL_A: "draw-from",
        KNOB_A: "place",
    }
    retires(here, KNOB_KEPT)
    request = asks(here, "retired", [PANEL])
    assert offered(here, request) == {PANEL_A: "draw-from", DIAL_A: "draw-from"}
    assert "only to draw from" in ok(here, "show", request)


# --- the check of a page that places them ---------------------------------------------------------


def test_a_kept_view_is_placed_unchanged_twice_and_inside_another(here: World) -> None:
    request = asks(here, "second", [PANEL])
    twice = part("knob", KNOB_A) + part("knob", KNOB_A).replace('"knob"', '"knob-2"')
    outer = part("panel", "vw-002-el-001-a", part("dial", DIAL_A, part("knob", KNOB_A)))
    told = {"vw-002-el-001-a": {"shows": "Tall", "follows": f"[{PANEL_A}]"}}
    assert found(here, request, page(outer, twice), told) == []

    pdd.saves(here, request, page(outer, twice), told)

    data = pdd.data_of(here, SECOND)
    assert set(data["versions"][0]["views"]) == {"vw-002-el-001-a"}
    assert {each["view"] for each in data["rests-on"]["views"]} == {PANEL_A, DIAL_A, KNOB_A}
    assert f"{DIAL_A}  kept as {DIAL_KEPT}: At rest" in ok(here, "show", SECOND)
    assert errors(here) == [] and pdd.looks(here) == {}


def test_a_kept_view_changed_on_a_page_is_found_at_any_depth(here: World) -> None:
    request = asks(here, "second", [PANEL])
    knob = part("knob", KNOB_A, line="M0 9H41")
    said = found(here, request, page(part("panel", PANEL_A, part("dial", DIAL_A, knob))), {})
    assert [label for label, _ in said] == ["kept"] * 3
    assert all("is not drawn as it was kept" in each for _, each in said)


def test_a_view_that_shows_what_is_changed_or_afresh_does_not_stand(here: World) -> None:
    more = ("--change", KNOB, "Red", KNOB_A)
    request = asks(here, "second", [PANEL], *more)
    said = found(here, request, page(pdd.WHOLE_PANEL), {})
    assert len(said) == 3 and all("asks to be drawn anew" in each for _, each in said)
    codes = ("vw-002-el-001-a", "vw-002-el-002-a", "vw-002-el-003-a")
    old = (PANEL_A, DIAL_A, KNOB_A)
    drawing = part("panel", codes[0], part("dial", codes[1], part("knob", codes[2])))
    told = {
        code: {"shows": "Red", "changed-from": f"[{was}]"}
        for code, was in zip(codes, old, strict=True)
    }
    assert found(here, request, page(drawing), told) == []
    follows = {**told, codes[0]: {"shows": "Red", "follows": f"[{PANEL_A}]"}}
    [(label, said_of)] = found(here, request, page(drawing), follows)
    assert label == "hand-back" and "`changed-from`" in said_of


def test_an_element_asked_afresh_that_nothing_shows_is_missing(here: World) -> None:
    request = asks(here, "second", [PANEL], "--afresh", KNOB)
    told = {"vw-002-el-001-a": {"shows": "Bare"}}
    [(label, said)] = found(here, request, page(part("panel", "vw-002-el-001-a")), told)
    assert label == "missing" and "el-003-knob" in said


def moves_the_dial_out(here: World) -> None:
    ok(here, "element_move", DIAL, "--no-container", *WHY, DECIDED)


BARRED = {
    "retired": (
        lambda here: retires(here, KNOB_KEPT),
        f"`{KNOB_A}`, is kept, and it is retired",
    ),
    "holding a retired one": (
        lambda here: retires(here, KNOB_KEPT),
        f"`{PANEL_A}`, is kept, and it holds the view `{KNOB_A}`, which is retired",
    ),
    "showing one moved out": (
        moves_the_dial_out,
        f"`{PANEL_A}`, is kept, and it shows `el-002-dial`, which `el-001-panel` contains no "
        "longer",
    ),
}


@pytest.mark.parametrize("how", BARRED)
def test_a_view_no_new_sketch_may_place_is_found_though_confirmed(here: World, how: str) -> None:
    change, named = BARRED[how]
    change(here)
    ok(here, "confirm", PANEL_KEPT, "--because", "Fine", DECIDED)
    said = found(here, asks(here, "second", [PANEL]), page(pdd.WHOLE_PANEL), {})
    assert [each for label, each in said if label == "kept" and named in each], said


def test_the_hand_back_tells_nothing_of_a_kept_view(here: World) -> None:
    request = asks(here, "second", [KNOB])
    told = {KNOB_A: {"shows": "Large"}}
    [(label, said)] = found(here, request, page(part("knob", KNOB_A)), told)
    assert label == "hand-back" and "the words the person gave it" in said


def test_a_kept_view_keeps_the_names_it_was_drawn_with(here: World) -> None:
    ok(here, "element_rename", KNOB, "--name", "grip", *WHY, DECIDED)
    grip = f"{PRODUCT}--el-003-grip"
    request = asks(here, "second", [DIAL, grip])
    kept_dial = part("dial", DIAL_A, part("knob", KNOB_A))
    alone = part("grip", KNOB_A)
    assert found(here, request, page(kept_dial, alone), {}) == []
    pdd.saves(here, request, page(kept_dial, alone), {})
    assert errors(here) == []


# --- a sketch drawn again -------------------------------------------------------------------------


def test_a_redraw_answers_a_retired_view_it_shows_by_saying_how_the_element_is_drawn(
    here: World,
) -> None:
    retires(here, KNOB_KEPT)
    named = f"{KNOB_A}:retired"
    assert f"`{named}`" in refused_again(here)
    assert "no new version may show it" in refused_again(here, "--still-holds", named)
    assert "each view kept of" in refused_again(here, "--changes-for", named)

    more = ("--changes-for", named, "--change", KNOB, "Turned", KNOB_A)
    request = asks_again(here, FIRST, 1, *more)
    [look] = request_of(here, request)["looks"]
    assert (look["of"], look["view"], look["answer"]) == ("retired", KNOB_A, "changes")
    codes = ("vw-002-el-001-a", "vw-002-el-002-a", "vw-002-el-003-a")
    drawing = part("panel", codes[0], part("dial", codes[1], part("knob", codes[2])))
    told = {
        code: {"shows": "Turned", "changed-from": f"[{was}]"}
        for code, was in zip(codes, (PANEL_A, DIAL_A, KNOB_A), strict=True)
    }
    assert found(here, request, page(pdd.WHOLE_PANEL), {}) != []
    pdd.saves(here, request, page(drawing), told)
    assert FIRST not in pdd.looks(here) and errors(here) == []


@set_up_once
def with_one_that_followed(here: World) -> None:
    """A second sketch, of a dial that followed the kept one and that nobody kept."""
    told = {"vw-002-el-002-a": {"shows": "Small", "follows": f"[{DIAL_A}]"}}
    pdd.saves(here, asks(here, "second", [DIAL]), page(part("dial", "vw-002-el-002-a")), told)


def test_a_retired_view_that_was_only_followed_may_be_said_to_hold(here: World) -> None:
    with_one_that_followed(here)
    retires(here, DIAL_KEPT)
    named = f"{DIAL_A}:retired"
    said = refused_again(here, "--changes-for", named, sketch=SECOND)
    assert "`vw-002-el-002-a` followed" in said

    request = asks_again(here, SECOND, 1, "--still-holds", named)
    pdd.saves(here, request, page(part("dial", "vw-002-el-002-a")), {})
    assert SECOND not in pdd.looks(here)


def test_a_start_is_refused_where_a_view_was_retired_or_a_mark_made_since(here: World) -> None:
    with_one_that_followed(here)
    asks_again(here, SECOND, 1)
    again = f"{PRODUCT}--rq-003-again"
    before = snapshot(here.root)
    start = ("sketch_request_record_start", again, "--sketcher", "product-sketcher", DECIDED)
    for change in (
        ("view_retire", DIAL_KEPT, *WHY, DECIDED),
        ("mark_broken", SECOND, "--why", "It stands alone", DECIDED),
    ):
        ok(here, *change)
        done = here.run(*start)
        assert done.code == 1 and "needs a look for more" in done.err
        for rel, data in before.items():
            (here.root / rel).write_bytes(data)


def test_a_view_retired_while_a_sketcher_draws_asks_for_a_look_once_it_is_saved(
    here: World,
) -> None:
    request = asks(here, "second", [DIAL])
    retires(here, DIAL_KEPT)
    told = {"vw-002-el-002-a": {"shows": "Small", "follows": f"[{DIAL_A}]"}}
    pdd.saves(here, request, page(part("dial", "vw-002-el-002-a")), told)
    assert pdd.looks(here)[SECOND] == [f"{DIAL_A}:retired"]


def test_a_mark_answered_by_the_request_that_draws_it_again_is_ended(here: World) -> None:
    ok(here, "mark_broken", FIRST, "--why", "It stands alone", DECIDED)
    assert "`mark-1:broken`" in refused_again(here)
    request = asks_again(here, FIRST, 1, "--changes-for", "mark-1:broken")
    ok(here, "mark_broken", FIRST, "--why", "And upside down", DECIDED)
    pdd.saves(here, request, page(pdd.WHOLE_PANEL), {})
    assert pdd.looks(here) == {FIRST: ["mark-2:broken"]}
    request = asks_again(here, FIRST, 2, "--still-holds", "mark-2:broken")
    pdd.saves(here, request, page(pdd.WHOLE_PANEL), {})
    assert pdd.looks(here) == {} and errors(here) == []


def test_a_view_kept_from_the_version_redrawn_stands_in_the_next_as_it_did(here: World) -> None:
    request = asks_again(here, FIRST, 1)
    assert found(here, request, page(pdd.WHOLE_PANEL), {}) == []
    changed = pdd.WHOLE_PANEL.replace("M0 9H40", "M0 9H41", 1)
    [(label, said)] = found(here, request, page(changed), {})
    assert label == "redrawn" and "version 1" in said
