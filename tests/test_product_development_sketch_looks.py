"""When a sketch of product-development needs a look (DEC-007 point 6; DEC-008 point 7): each thing
it rests on that asks for one, and each thing that asks for none; that the check, `status` and
`show` say it alike, from the one place that works it out; the person's word that it still holds,
`pkit product confirm`; and setting a sketch or a behaviour note aside and taking a sketch up again
(points 1 and 4). A page is saved unopened, as where no browser is found."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_world import DECIDED, PERSON, World, kept, ok, snapshot
from tests.test_product_development_sketch_check import NOTE, PRODUCT, WHY, product
from tests.test_product_development_sketch_requests import errors
from tests.test_product_development_sketch_save import (
    CONTAINED,
    DATA,
    HOME,
    SAVED_PAGE,
    SKETCH,
    with_a_page_to_save,
    with_its_page_saved,
)

RIDER, SCREEN, PICKER, VAN = (
    f"{PRODUCT}--el-{number:03d}-{name}" for number, (name, _) in enumerate(CONTAINED, 1)
)
POINT = f"{PRODUCT}--sp-001-how-to-book"
POINT_FILE = f"{HOME}/{POINT}.yaml"
NOTE_1 = f"{SKETCH}--n1"


@pytest.fixture(autouse=True)
def no_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    """A page is read from its text alone, as where no browser is found."""
    monkeypatch.setattr(pd.LIB["browser"], "KNOWN", ())


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A saved sketch that serves a shaping point and shows a rider and a booking screen, which
    contains a slot picker; and a van it does not show."""
    world = product(tmp_path, monkeypatch, CONTAINED)
    with_a_page_to_save(world)
    with_its_page_saved(world)
    return world


def looks(here: World) -> list[str]:
    """The place in the sketch's file of each reason the check warns that it needs a look for."""
    return [
        place.removeprefix(f"{DATA}#/rests-on/")
        for label, place in pd.check_findings(here)
        if label == "look"
    ]


def changed(here: World, element: str, *words: str) -> str:
    return ok(here, "element_change", element, *words, *WHY, DECIDED)


# --- what asks for a look -------------------------------------------------------------------------


def its_question_changes(here: World) -> None:
    """By hand, since no command changes a shaping point's question."""
    pd.write(here.root, POINT_FILE, {**kept(here, POINT_FILE), "question": "Who books?"})


ASKS: dict[str, tuple[Callable[[World], Any], str, str]] = {
    "an element's purpose": (
        lambda here: changed(here, RIDER, "--purpose", "Waits by the road"),
        "elements/0/fingerprints/words",
        "el-001:words",
    ),
    "how an element inside another's view works": (
        lambda here: changed(here, PICKER, "--how-it-works", "Lists two"),
        "elements/2/fingerprints/words",
        "el-003:words",
    ),
    "an element retired": (
        lambda here: ok(here, "element_retire", PICKER, *WHY, DECIDED),
        "elements/2/fingerprints/place",
        "el-003:place",
    ),
    "an element moved": (
        lambda here: ok(here, "element_move", PICKER, "--container", VAN, *WHY, DECIDED),
        "elements/2/fingerprints/place",
        "el-003:place",
    ),
    "the point it serves set aside": (
        lambda here: ok(here, "shaping_point_set_aside", POINT, *WHY, DECIDED),
        "served",
        "served",
    ),
    "the question of the point it serves": (its_question_changes, "served", "served"),
}


@pytest.mark.parametrize("case", ASKS)
def test_what_a_sketch_rests_on_asks_for_a_look_once_it_changes(here: World, case: str) -> None:
    change, place, name = ASKS[case]
    assert looks(here) == []
    change(here)
    assert looks(here) == [place]
    listed = ok(here, "status")
    assert f"{SKETCH}  sketch: " in listed[listed.index("needs a look:") :]
    assert f"needs a look: `{name}`" in ok(here, "show", SKETCH)
    assert errors(here) == []


def test_the_change_that_makes_a_sketch_need_a_look_says_so(here: World) -> None:
    said = changed(here, RIDER, "--purpose", "Waits by the road")
    assert f"the sketch `{SKETCH}` needs a look" in said and "sketch request redraw" in said


# --- what asks for none ---------------------------------------------------------------------------


def of_the_van(here: World) -> None:
    changed(here, VAN, "--purpose", "Brings the mechanic")
    ok(here, "element_retire", VAN, *WHY, DECIDED)


def a_new_child(here: World) -> None:
    words = ("--name", "price-tag", "--mark", "product", "--purpose", "Says the price")
    ok(here, "element_new", PRODUCT, *words, "--container", SCREEN, DECIDED)


def its_point_is_settled(here: World) -> None:
    ok(here, "shaping_point_settle", POINT, "--answer", "By phone", *WHY, DECIDED)


ASKS_NONE: dict[str, Callable[[World], Any]] = {
    "a rename": lambda here: ok(
        here, "element_rename", PICKER, "--name", "time-picker", *WHY, DECIDED
    ),
    "a rename of a container": lambda here: ok(
        here, "element_rename", SCREEN, "--name", "slot-screen", *WHY, DECIDED
    ),
    "a move of the mark": lambda here: ok(here, "element_mark", PICKER, "scene", *WHY, DECIDED),
    "what a scene element stands for": lambda here: ok(
        here, "element_mark", RIDER, "scene", "--stands-for-people", "riders", *WHY, DECIDED
    ),
    "a new child": a_new_child,
    "a move of the container it does not show": lambda here: (
        ok(here, "element_move", SCREEN, "--container", VAN, *WHY, DECIDED)
        and ok(here, "confirm", SKETCH, "--because", "It fits", DECIDED)
        and ok(here, "element_move", VAN, "--container", RIDER, *WHY, DECIDED)
    ),
    "an element it does not show": of_the_van,
    "the point it serves settled": its_point_is_settled,
    "the drawing style": lambda here: ok(
        here,
        "sketch_style_change",
        PRODUCT,
        *("--section", "Lines", "--words", "Main shapes are 3 units thick."),
        DECIDED,
    ),
}


@pytest.mark.parametrize("case", ASKS_NONE)
def test_what_a_drawing_does_not_show_asks_for_no_look(here: World, case: str) -> None:
    ASKS_NONE[case](here)
    assert looks(here) == []
    assert "needs a look" not in ok(here, "show", SKETCH)


def test_words_put_back_ask_for_no_look_any_more(here: World) -> None:
    purpose = kept(here, f"{HOME}/{RIDER}.yaml")["purpose"]
    changed(here, RIDER, "--purpose", "Waits by the road")
    changed(here, RIDER, "--purpose", purpose)
    assert looks(here) == []


# --- the person's word that it still holds --------------------------------------------------------


def test_a_confirmation_ends_the_look_and_keeps_why_until_something_changes_again(
    here: World,
) -> None:
    changed(here, RIDER, "--purpose", "Waits by the road")
    ok(here, "element_retire", PICKER, *WHY, DECIDED)
    before = kept(here, DATA)
    page = (here.root / SAVED_PAGE).read_bytes()
    asked = here.run("confirm", SKETCH, "--because", "Neither shows")
    assert asked.code == 3 and RIDER in asked.out and PICKER in asked.out

    ok(here, "confirm", SKETCH, "--because", "Neither shows", DECIDED)

    after = kept(here, DATA)
    assert looks(here) == []
    [confirmed] = after["confirmations"]
    assert (confirmed["because"], confirmed["by"]) == ("Neither shows", PERSON)
    assert after["versions"] == before["versions"]
    assert (here.root / SAVED_PAGE).read_bytes() == page
    assert "still holds, confirmed by" in ok(here, "show", SKETCH)
    assert "needs no look" in ok(here, "confirm", SKETCH, "--because", "Again", DECIDED)

    changed(here, RIDER, "--purpose", "Waits at home")
    assert looks(here) == ["elements/0/fingerprints/words"]
    ok(here, "confirm", SKETCH, "--because", "Still", DECIDED)
    assert [each["because"] for each in kept(here, DATA)["confirmations"]] == [
        "Neither shows",
        "Still",
    ]
    assert errors(here) == []


def test_what_is_gone_cannot_be_confirmed_away(here: World) -> None:
    (here.root / POINT_FILE).unlink()
    assert looks(here) == ["served"]
    before = snapshot(here.root)
    done = here.run("confirm", SKETCH, "--because", "Fine", DECIDED)
    assert done.code == 1 and "held no longer" in done.err
    assert snapshot(here.root) == before


# --- set aside, and taken up again ----------------------------------------------------------------


def test_a_sketch_set_aside_stays_and_needs_no_look_until_it_is_taken_up(here: World) -> None:
    files = set(snapshot(here.root))
    asked = here.run("sketch_set_aside", SKETCH, *WHY)
    assert asked.code == 3 and "states" not in kept(here, DATA)
    ok(here, "sketch_set_aside", SKETCH, *WHY, DECIDED)
    changed(here, RIDER, "--purpose", "Waits by the road")

    assert looks(here) == [] and set(snapshot(here.root)) == files
    assert "set aside, so it needs no look" in ok(
        here, "confirm", SKETCH, "--because", "Fine", DECIDED
    )
    assert "(set aside; serves" in ok(here, "status")
    assert "set aside, because It changed." in ok(here, "show", SKETCH)
    assert "aside already" in here.run("sketch_set_aside", SKETCH, *WHY, DECIDED).err

    taken = ok(here, "sketch_take_up", SKETCH, "--why", "Riders asked", DECIDED)
    assert "needs a look" in taken
    assert looks(here) == ["elements/0/fingerprints/words"]
    assert "not set aside" in here.run("sketch_take_up", SKETCH, *WHY, DECIDED).err
    states = kept(here, DATA)["states"]
    assert [(each["state"], each["why"], each["by"]) for each in states] == [
        ("set-aside", "It changed.", PERSON),
        ("taken-up", "Riders asked", PERSON),
    ]
    assert errors(here) == []


def test_a_note_set_aside_stays_with_its_words_and_who_and_why(here: World) -> None:
    before = kept(here, DATA)
    asked = here.run("sketch_note_set_aside", NOTE_1, *WHY)
    assert asked.code == 3 and NOTE in asked.out

    ok(here, "sketch_note_set_aside", NOTE_1, *WHY, DECIDED)

    [entry] = kept(here, DATA)["notes-set-aside"]
    assert (entry["note"], entry["why"], entry["by"]) == (1, "It changed.", PERSON)
    assert json.dumps(kept(here, DATA)["versions"]) == json.dumps(before["versions"])
    shown = ok(here, "show", SKETCH)
    assert f"{NOTE_1}  {NOTE}" in shown and "set aside, because It changed." in shown
    assert "behaviour note 1, set aside" in ok(here, "show", PICKER)
    assert errors(here) == [] and looks(here) == []


@pytest.mark.parametrize(
    ("note", "named"),
    [
        (f"{SKETCH}--n2", "it has"),
        (SKETCH, "cites no behaviour note"),
        (f"{SKETCH}--n01", "cites no behaviour note"),
        (f"{PRODUCT}--sk-009-none--n1", "holds no sketch"),
    ],
)
def test_a_note_the_sketch_does_not_have_is_refused(here: World, note: str, named: str) -> None:
    before = snapshot(here.root)
    done = here.run("sketch_note_set_aside", note, *WHY, DECIDED)
    assert done.code == 1 and named in done.err
    assert snapshot(here.root) == before


def test_a_note_is_set_aside_once(here: World) -> None:
    ok(here, "sketch_note_set_aside", NOTE_1, *WHY, DECIDED)
    assert "aside already" in here.run("sketch_note_set_aside", NOTE_1, *WHY, DECIDED).err


# --- a sketch that serves the product as a whole --------------------------------------------------


def test_a_sketch_that_serves_the_product_rests_on_no_shaping_point(here: World) -> None:
    """As one does whose request serves the product: its file keeps no fingerprint of it."""
    request = f"{HOME}/{PRODUCT}--rq-001-booking.yaml"
    data = kept(here, request)
    starts = [{key: each[key] for key in each if key != "served"} for each in data["starts"]]
    pd.write(here.root, request, {**data, "serves": {"product": PRODUCT}, "starts": starts})
    sketch = kept(here, DATA)
    del sketch["rests-on"]["served"]
    pd.write(here.root, DATA, sketch)
    ok(here, "shaping_point_set_aside", POINT, *WHY, DECIDED)
    assert looks(here) == [] and errors(here) == []
