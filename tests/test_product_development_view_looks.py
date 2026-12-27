"""When a sketch and a kept view of product-development need a look for a kept view (DEC-008 point
7): each reason, told of the drawing it is asked at and of no other; what asks for none; the order
`status` lists them in; the person's word that several still hold; a mark that a change broke a
drawing; and which views no new sketch may place. Every page is saved unopened, as where no browser
is found."""

from __future__ import annotations

from collections.abc import Callable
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
    LAST_DIAL_KEPT,
    PANEL,
    PANEL_KEPT,
    RIDER,
    SECOND,
    looks,
    part,
    retires,
    rewords,
    takes_up,
)
from tests.product_development_world import DECIDED, World, ok, set_up_once, snapshot
from tests.test_product_development_sketch_check import PRODUCT, WHY
from tests.test_product_development_sketch_requests import errors


@pytest.fixture(autouse=True)
def no_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    """A page is read from its text alone, as where no browser is found."""
    monkeypatch.setattr(pd.LIB["browser"], "KNOWN", ())


@pytest.fixture
def drawn(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A saved sketch of a panel, whose view holds one of its dial, which holds one of its knob."""
    world = pd.world(tmp_path, monkeypatch)
    pdd.with_a_panel_drawn(world)
    return world


@pytest.fixture
def here(drawn: World) -> World:
    """The same, with its three views kept."""
    pdd.keeps(drawn, FIRST, *pdd.ALL)
    return drawn


def moves(here: World, element: str, *to: str) -> str:
    return ok(here, "element_move", element, *(to or ("--no-container",)), *WHY, DECIDED)


# --- an element's words, asked about where it is drawn --------------------------------------------


def test_changed_words_ask_at_each_kept_view_that_draws_the_element_and_nowhere_else(
    here: World,
) -> None:
    rewords(here, KNOB)
    assert looks(here) == {KNOB_KEPT: ["el-003:words"]}
    rewords(here, DIAL)
    assert looks(here) == {KNOB_KEPT: ["el-003:words"], DIAL_KEPT: ["el-002:words"]}


@set_up_once
def with_a_dial_in_plain_parts(here: World) -> None:
    """A second sketch, of a dial whose view, kept, draws the knob as a plain part."""
    drawing = part("dial", "vw-002-el-002-a", pdd.plain("knob", 3))
    request = pdd.asks(here, "second", [DIAL])
    pdd.saves(here, request, pdd.page(drawing), {"vw-002-el-002-a": {"shows": "Small"}})
    pdd.keeps(here, SECOND, ("vw-002-el-002-a", "small"))


def test_a_changed_knob_asks_at_the_view_that_draws_it_in_plain_parts_too(here: World) -> None:
    with_a_dial_in_plain_parts(here)
    rewords(here, KNOB)
    small = f"{DIAL}--vw-002-a-small"
    assert looks(here) == {KNOB_KEPT: ["el-003:words"], small: ["el-003:words"]}


def test_a_sketch_is_asked_of_words_it_shows_in_a_view_nobody_kept(drawn: World) -> None:
    pdd.keeps(drawn, FIRST, (KNOB_A, "large"))
    rewords(drawn, DIAL)
    assert looks(drawn) == {FIRST: ["el-002:words"]}
    rewords(drawn, KNOB)
    assert looks(drawn) == {KNOB_KEPT: ["el-003:words"], FIRST: ["el-002:words"]}


#: A second sketch that shows a kept view of an element, and the element beside it in some other
#: way: the element asked for, the page, the words for its new views, and the element that changes.
ALSO: dict[str, tuple[str, str, dict[str, Any], str]] = {
    "marks beside a view": (
        KNOB,
        part("knob", KNOB_A, beside='<path class="shadow" d="M0 9H20"/>'),
        {},
        KNOB,
    ),
    "a view nobody kept": (
        KNOB,
        part("knob", KNOB_A) + part("knob", "vw-002-el-003-a").replace('"knob"', '"knob-2"'),
        {"vw-002-el-003-a": {"shows": "Small"}},
        KNOB,
    ),
    "a part that only groups others": (
        PANEL,
        pdd.WHOLE_PANEL + pdd.plain("dial", 2, part("knob", KNOB_A)),
        {},
        DIAL,
    ),
}


@pytest.mark.parametrize("how", ALSO)
def test_a_sketch_that_also_shows_a_kept_view_is_asked_where_it_shows_the_element_otherwise(
    here: World, how: str
) -> None:
    asked_for, drawing, told, changed = ALSO[how]
    pdd.saves(here, pdd.asks(here, "second", [asked_for]), pdd.page(drawing), told)
    assert looks(here) == {}
    rewords(here, changed)
    number = changed.partition("--")[2][:6]
    assert looks(here)[SECOND] == [f"{number}:words"]
    assert FIRST not in looks(here)


def test_words_shown_through_a_retired_view_ask_at_what_shows_it(here: World) -> None:
    retires(here, KNOB_KEPT)
    ok(here, "confirm", DIAL_KEPT, PANEL_KEPT, FIRST, "--because", "It fits", DECIDED)
    assert looks(here) == {}
    rewords(here, KNOB)
    assert looks(here) == {DIAL_KEPT: ["el-003:words"]}


# --- its place, asked about wherever it is shown --------------------------------------------------


@pytest.mark.parametrize("how", ["retired", "moved"])
def test_an_element_retired_or_moved_asks_at_all_that_shows_it_at_any_depth(
    here: World, how: str
) -> None:
    if how == "retired":
        ok(here, "element_retire", KNOB, *WHY, DECIDED)
    else:
        moves(here, KNOB)
    everything = (KNOB_KEPT, DIAL_KEPT, PANEL_KEPT, FIRST)
    assert looks(here) == {each: ["el-003:place"] for each in everything}


def test_a_move_higher_up_bars_a_view_and_lists_none(here: World) -> None:
    ok(here, "confirm", FIRST, "--because", "x", DECIDED)
    assert "no new sketch" not in ok(here, "show", PANEL)
    moves(here, DIAL)
    assert set(looks(here)) == {DIAL_KEPT, PANEL_KEPT, FIRST}
    assert "no new sketch may place it" in ok(here, "show", PANEL)
    assert "no new sketch may place it" not in ok(here, "show", DIAL)
    ok(here, "confirm", DIAL_KEPT, PANEL_KEPT, FIRST, "--because", "It fits", DECIDED)
    assert looks(here) == {} and "may place it: it shows `el-002-dial`" in ok(here, "show", PANEL)


def test_a_view_that_draws_a_grandchild_is_barred_by_a_move_it_is_not_listed_for(
    drawn: World,
) -> None:
    """The panel draws the knob as a plain part and no dial, so the dial's move out of the panel
    asks nothing of it, though the knob is in the panel no more."""
    told = {"vw-002-el-001-a": {"shows": "With its knob"}}
    drawing = pdd.page(part("panel", "vw-002-el-001-a", pdd.plain("knob", 3)))
    pdd.saves(drawn, pdd.asks(drawn, "second", [PANEL]), drawing, told)
    pdd.keeps(drawn, SECOND, ("vw-002-el-001-a", "knob-only"))
    moves(drawn, DIAL)
    assert f"{PANEL}--vw-002-a-knob-only" not in looks(drawn)
    assert "it shows `el-003-knob`, which `el-001-panel` contains no longer" in ok(
        drawn, "show", PANEL
    )


# --- a view retired -------------------------------------------------------------------------------


def test_a_retired_view_asks_at_everything_that_rests_on_it_inner_views_first(here: World) -> None:
    said = retires(here, KNOB_KEPT, "--why", "It turns the other way")
    named = f"{KNOB_A}:retired"
    assert list(looks(here).items()) == [
        (DIAL_KEPT, [named]),
        (PANEL_KEPT, [named]),
        (FIRST, [named]),
    ]
    assert f"the kept view `{PANEL_KEPT}` needs a look" in said and FIRST in said
    assert "It turns the other way" in ok(here, "status") and errors(here) == []


def test_a_view_taken_up_asks_for_nothing_and_one_retired_again_asks_again(here: World) -> None:
    retires(here, KNOB_KEPT)
    ok(here, "confirm", DIAL_KEPT, "--because", "It fits", DECIDED)
    takes_up(here, KNOB_KEPT)
    assert looks(here) == {}
    retires(here, KNOB_KEPT)
    assert set(looks(here)) == {DIAL_KEPT, PANEL_KEPT, FIRST}


def test_what_changed_while_a_view_was_retired_is_asked_about_once_it_is_taken_up(
    here: World,
) -> None:
    retires(here, KNOB_KEPT)
    rewords(here, KNOB)
    assert KNOB_KEPT not in looks(here)
    ok(here, "confirm", DIAL_KEPT, PANEL_KEPT, FIRST, "--because", "It fits", DECIDED)
    takes_up(here, KNOB_KEPT)
    assert looks(here) == {KNOB_KEPT: ["el-003:words"]}


def test_a_retired_view_is_asked_of_through_two_views_nobody_kept(drawn: World) -> None:
    pdd.with_a_line_of_dials(drawn)
    assert looks(drawn) == {}
    retires(drawn, DIAL_KEPT)
    named = [f"{DIAL_A}:retired"]
    assert looks(drawn) == {LAST_DIAL_KEPT: named, FIRST: named, SECOND: named}
    ok(drawn, "confirm", LAST_DIAL_KEPT, FIRST, SECOND, "--because", "Fine", DECIDED)
    assert looks(drawn) == {}


def test_a_line_ends_at_a_kept_view_until_that_is_retired_too(drawn: World) -> None:
    pdd.keeps(drawn, FIRST, *pdd.ALL[1:])
    told = {"vw-002-el-002-a": {"shows": "Small", "follows": f"[{DIAL_A}]"}}
    drawing = pdd.page(part("dial", "vw-002-el-002-a"))
    pdd.saves(drawn, pdd.asks(drawn, "second", [DIAL]), drawing, told)
    pdd.keeps(drawn, SECOND, ("vw-002-el-002-a", "small"))
    small = f"{DIAL}--vw-002-a-small"
    retires(drawn, DIAL_KEPT)
    assert set(looks(drawn)) == {small, FIRST}
    ok(drawn, "confirm", FIRST, small, "--because", "Fine", DECIDED)
    retires(drawn, small)
    named = ["vw-002-el-002-a:retired", f"{DIAL_A}:retired"]
    assert sorted(looks(drawn)[SECOND]) == sorted(named)


def test_a_view_kept_later_counts_as_not_retired_when_the_sketch_was_saved(drawn: World) -> None:
    pdd.keeps(drawn, FIRST, (KNOB_A, "large"))
    assert "views" not in pdd.data_of(drawn, FIRST)["rests-on"]
    retires(drawn, KNOB_KEPT)
    assert looks(drawn) == {FIRST: [f"{KNOB_A}:retired"]}
    ok(drawn, "confirm", FIRST, "--because", "Fine", DECIDED)
    assert looks(drawn) == {} and errors(drawn) == []


def test_what_was_changed_from_a_retired_view_is_named_and_asked_nothing(here: World) -> None:
    more = ("--change", DIAL, "Red", DIAL_A)
    told = {"vw-002-el-002-a": {"shows": "Red", "changed-from": f"[{DIAL_A}]"}}
    drawing = pdd.page(part("dial", "vw-002-el-002-a"))
    pdd.saves(here, pdd.asks(here, "second", [DIAL], *more), drawing, told)
    assert f"`vw-002-el-002-a` of `{SECOND}`" in retires(here, DIAL_KEPT)
    assert SECOND not in looks(here)
    takes_up(here, DIAL_KEPT)
    pdd.keeps(here, SECOND, ("vw-002-el-002-a", "red"))
    assert f"the kept view `{DIAL}--vw-002-a-red`" in retires(here, DIAL_KEPT)


# --- what asks for none ---------------------------------------------------------------------------


def a_new_view(here: World) -> None:
    told = {"vw-002-el-002-a": {"shows": "Small", "follows": f"[{DIAL_A}]"}}
    drawing = pdd.page(part("dial", "vw-002-el-002-a"))
    pdd.saves(here, pdd.asks(here, "second", [DIAL]), drawing, told)
    pdd.keeps(here, SECOND, ("vw-002-el-002-a", "small"))


ASKS_NONE: dict[str, Callable[[World], Any]] = {
    "a new view": a_new_view,
    "the drawing style": lambda here: ok(
        here,
        "sketch_style_change",
        PRODUCT,
        *("--section", "Lines", "--words", "Main shapes are 3 units thick."),
        DECIDED,
    ),
    "a rename": lambda here: ok(here, "element_rename", KNOB, "--name", "grip", *WHY, DECIDED),
    "a move of the mark": lambda here: ok(here, "element_mark", KNOB, "scene", *WHY, DECIDED),
    "an element none shows": lambda here: rewords(here, RIDER),
}


@pytest.mark.parametrize("case", ASKS_NONE)
def test_what_changes_no_drawing_asks_for_no_look(here: World, case: str) -> None:
    ASKS_NONE[case](here)
    assert looks(here) == {}


# --- the person's word ----------------------------------------------------------------------------


def test_several_are_confirmed_with_one_reason_on_one_yes(here: World) -> None:
    retires(here, KNOB_KEPT)
    before = snapshot(here.root)
    three = (DIAL_KEPT, PANEL_KEPT, FIRST)
    asked = here.run("confirm", *three, "--because", "Neither turns", terminal=True, answers=[True])
    assert asked.code == 0, asked.err
    [question] = asked.asked
    assert all(each in question for each in three)
    for each in three:
        [confirmed] = pdd.data_of(here, each)["confirmations"]
        assert confirmed["because"] == "Neither turns"
    assert looks(here) == {} and errors(here) == []
    again = ok(here, "confirm", KNOB_KEPT, DIAL_KEPT, "--because", "x", DECIDED)
    assert "is retired, so it needs no look" in again and "needs no look: each record" in again
    for rel, data in before.items():
        (here.root / rel).write_bytes(data)
    one = here.run("confirm", DIAL_KEPT, "no-such-record", "--because", "x", DECIDED)
    assert one.code == 1 and snapshot(here.root) == before


def test_one_given_by_two_names_is_confirmed_once(here: World) -> None:
    retires(here, KNOB_KEPT)
    by_another = f"{DIAL}--vw-001-a-as-it-was-called"
    given = ("confirm", DIAL_KEPT, by_another, "--because", "It fits")
    asked = here.run(*given, terminal=True, answers=[True])
    assert asked.code == 0, asked.err
    assert asked.asked[0].count(DIAL_KEPT) == 1
    assert len(pdd.data_of(here, DIAL_KEPT)["confirmations"]) == 1


def test_a_confirmation_ends_only_what_was_asked_about(here: World) -> None:
    """The knob's words are asked about at its own view, so confirming the panel for its own leaves
    them open, and they are asked about at the panel once that view is retired."""
    rewords(here, KNOB)
    rewords(here, PANEL)
    ok(here, "confirm", PANEL_KEPT, "--because", "It fits", DECIDED)
    assert looks(here) == {KNOB_KEPT: ["el-003:words"]}
    retires(here, KNOB_KEPT)
    retires(here, DIAL_KEPT)
    assert "el-003:words" in looks(here)[PANEL_KEPT]


@pytest.mark.parametrize("which", [FIRST, KNOB_KEPT])
def test_a_drawing_marked_as_broken_is_listed_until_it_is_answered(here: World, which: str) -> None:
    asked = here.run("mark_broken", which, "--why", "The rider reaches past it")
    assert asked.code == 3 and "The rider reaches past it" in asked.out
    ok(here, "mark_broken", which, "--why", "The rider reaches past it", DECIDED)
    assert looks(here) == {which: ["mark-1:broken"]}
    assert "The rider reaches past it" in ok(here, "status")
    ok(here, "confirm", which, "--because", "It is fine", DECIDED)
    assert looks(here) == {}
    ok(here, "mark_broken", which, "--why", "It is not", DECIDED)
    assert looks(here) == {which: ["mark-2:broken"]} and errors(here) == []


def test_what_needs_no_look_is_not_marked(here: World) -> None:
    ok(here, "sketch_set_aside", FIRST, *WHY, DECIDED)
    retires(here, KNOB_KEPT)
    for each, said in ((FIRST, "set aside"), (KNOB_KEPT, "retired")):
        done = here.run("mark_broken", each, *WHY, DECIDED)
        assert done.code == 1 and said in done.err
