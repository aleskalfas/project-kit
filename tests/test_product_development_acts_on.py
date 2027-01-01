"""What an element of product-development acts on (DEC-020 point 3): said of several elements on one
yes, changed and dropped with why, kept in the file of the element that acts, with the other end
worked out; what is refused, with nothing written; what the fingerprint of an element's words covers
of it, by number; what `show`, `status` and the explorer tell; and what the check finds of a hand
edit. Its product is a table lamp, whose knob brightens its light."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_world import DECIDED, World, kept, ok, snapshot, write

LAMP = "lamp"
KNOB, LIGHT, PLUG = (
    f"{LAMP}--el-00{number}-{name}"
    for number, name in enumerate(("knob", "light", "charging-plug"), 1)
)
TABLE = f"{LAMP}--el-004-table"
WHY = ("--why", "One turn of the knob is all it takes")
NEW = "element_acts_on_new"


@pytest.fixture
def lamp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A lamp with a knob, a light and a charging plug, on a table that sets the scene."""
    world = pd.world(tmp_path, monkeypatch)
    with_a_lamp(world)
    return world


@pd.set_up_once
def with_a_lamp(here: World) -> None:
    pd.started(here, LAMP)
    ok(
        here,
        *("element_new_together", LAMP, DECIDED),
        *("--element", "knob", "product", "Sets how bright it is"),
        *("--element", "light", "product", "Lights the page"),
        *("--element", "charging-plug", "product", "Fills it again"),
        *("--element", "table", "scene", "Holds the lamp"),
    )


def rel(element_id: str) -> str:
    return f"{pd.LOCATION}/products/{LAMP}/{element_id}.yaml"


def pair(element: str, other: str, how: str) -> tuple[str, ...]:
    return ("--acts-on", element, other, how)


def acting(here: World) -> str:
    """The knob brightens the light, and the plug feeds it; what the command printed."""
    given = (*pair(KNOB, LIGHT, "brightens"), *pair(PLUG, LIGHT, "feeds"))
    return ok(here, NEW, LAMP, *given, *WHY, DECIDED)


def words(here: World, element_id: str) -> str:
    """The fingerprint of an element's words, as the location holds it."""
    record = pd.LIB["model"].read(here.root, pd.LOCATION).element(element_id)
    assert record is not None
    return pd.LIB["fingerprint"].of_record("element-words", record.data)


def errors(here: World) -> list[tuple[str, str]]:
    """What the check and the backbone's data validation find wrong."""
    found = [
        *pd.LIB["checks"].check(here.root).findings,
        *pd.LIB["holding"].data_validation(here.root, here.root, pd.LOCATION),
    ]
    return [(each.label, each.location) for each in found if each.severity == "error"]


# --- written, changed and dropped -----------------------------------------------------------------


def test_what_several_elements_act_on_is_written_on_one_yes_with_why(lamp: World) -> None:
    out = acting(lamp)
    assert f"`{KNOB}` brightens `{LIGHT}`; `{PLUG}` feeds `{LIGHT}`" in out
    knob = kept(lamp, rel(KNOB))
    assert knob["acts-on"] == [{"element": f"[element:{LIGHT}]", "how": "brightens"}]
    [change] = knob["history"]
    assert (change["changed"], change["why"], change["by"]) == (["acts-on"], WHY[1], pd.PERSON)
    assert "before" not in change, "it acted on nothing before"
    assert "acts-on" not in kept(lamp, rel(LIGHT)), "the other end is worked out"
    assert errors(lamp) == []


def test_new_elements_say_what_they_act_on_as_they_are_written(lamp: World) -> None:
    ok(
        lamp,
        *("element_new_together", LAMP, DECIDED),
        *("--element", "shade", "product", "Keeps it off the eyes"),
        *("--element", "hinge", "product", "Turns the shade"),
        *pair("hinge", "shade", "tilts"),
        *pair("shade", LIGHT, "softens"),
    )
    shade, hinge = f"{LAMP}--el-005-shade", f"{LAMP}--el-006-hinge"
    written = kept(lamp, rel(hinge))
    assert written["acts-on"] == [{"element": f"[element:{shade}]", "how": "tilts"}]
    assert "history" not in written, "a new element starts with it"
    assert kept(lamp, rel(shade))["acts-on"] == [
        {"element": f"[element:{LIGHT}]", "how": "softens"}
    ]
    assert errors(lamp) == []


def test_how_it_acts_is_changed_and_dropped_with_what_stood_before(lamp: World) -> None:
    acting(lamp)
    ok(lamp, "element_acts_on_change", KNOB, LIGHT, "--how", "dims", *WHY, DECIDED)
    assert kept(lamp, rel(KNOB))["acts-on"][0]["how"] == "dims"
    ok(lamp, "element_acts_on_drop", KNOB, LIGHT, "--why", "It follows the daylight", DECIDED)
    knob = kept(lamp, rel(KNOB))
    assert "acts-on" not in knob
    before = [each.get("before", {}).get("acts-on") for each in knob["history"]]
    target = f"[element:{LIGHT}]"
    assert before == [
        None,
        [{"element": target, "how": "brightens"}],
        [{"element": target, "how": "dims"}],
    ]
    assert errors(lamp) == []


def test_a_question_shows_each_and_writes_nothing(lamp: World) -> None:
    before = snapshot(lamp.root)
    done = lamp.run(NEW, LAMP, *pair(KNOB, LIGHT, "brightens"), *WHY)
    assert done.code == 3
    assert f"`{KNOB}` brightens `{LIGHT}`" in done.out
    assert snapshot(lamp.root) == before


# --- what is refused ------------------------------------------------------------------------------


def _as_it_is(here: World) -> None:
    """The lamp as it is."""


def _acting(here: World) -> None:
    acting(here)


def _dark(here: World) -> None:
    ok(here, "element_retire", LIGHT, *WHY, DECIDED)


REFUSED: dict[str, tuple[Callable[[World], None], tuple[str, ...], str]] = {
    "itself": (_as_it_is, (NEW, LAMP, *pair(KNOB, KNOB, "turns")), "cannot act on itself"),
    "a pair written already": (_acting, (NEW, LAMP, *pair(KNOB, LIGHT, "dims")), "already"),
    "a pair given twice": (
        _as_it_is,
        (NEW, LAMP, *pair(KNOB, LIGHT, "dims"), *pair(KNOB, LIGHT, "feeds")),
        "already",
    ),
    "a retired element": (_dark, (NEW, LAMP, *pair(KNOB, LIGHT, "dims")), "is retired"),
    "an element the product lacks": (
        _as_it_is,
        (NEW, LAMP, *pair(KNOB, f"{LAMP}--el-009-wick", "moves")),
        "holds no element",
    ),
    "a whole sentence": (
        _as_it_is,
        (NEW, LAMP, *pair(KNOB, LIGHT, "makes it brighter the further it is turned round")),
        "more than a word or two",
    ),
    "no words": (_as_it_is, (NEW, LAMP, *pair(KNOB, LIGHT, " ")), "in a word or two"),
    "a change of none": (
        _as_it_is,
        ("element_acts_on_change", KNOB, LIGHT, "--how", "dims"),
        "does not act on",
    ),
    "a drop of none": (_as_it_is, ("element_acts_on_drop", KNOB, LIGHT), "does not act on"),
}


@pytest.mark.parametrize(("first", "argv", "says"), REFUSED.values(), ids=REFUSED.keys())
def test_what_is_refused_writes_nothing(
    lamp: World, first: Callable[[World], None], argv: tuple[str, ...], says: str
) -> None:
    first(lamp)
    before = snapshot(lamp.root)
    done = lamp.run(*argv, *WHY, DECIDED)
    assert done.code not in (0, 3)
    assert says in done.err
    assert snapshot(lamp.root) == before


# --- the fingerprint ------------------------------------------------------------------------------


def test_an_element_that_acts_on_nothing_keeps_the_fingerprint_it_had(lamp: World) -> None:
    as_before = {"of": "element-words", "content": {"purpose": "Lights the page"}}
    digest = pd.LIB["fingerprint"].take(as_before)
    assert words(lamp, LIGHT) == digest
    acting(lamp)
    assert words(lamp, LIGHT) == digest, "what acts on it is no word of its own"


def test_the_fingerprint_covers_what_it_acts_on_and_how_and_no_rename(lamp: World) -> None:
    bare = words(lamp, KNOB)
    acting(lamp)
    brightens = words(lamp, KNOB)
    assert brightens != bare
    ok(lamp, "element_rename", LIGHT, "--name", "glow", *WHY, DECIDED)
    assert kept(lamp, rel(KNOB))["acts-on"][0]["element"] == f"[element:{LAMP}--el-002-glow]"
    assert words(lamp, KNOB) == brightens, "the other end is covered by its number"
    ok(lamp, "element_acts_on_change", KNOB, LIGHT, "--how", "dims", *WHY, DECIDED)
    assert words(lamp, KNOB) not in (bare, brightens)
    ok(lamp, "element_acts_on_drop", KNOB, LIGHT, *WHY, DECIDED)
    assert words(lamp, KNOB) == bare
    assert errors(lamp) == [], "the history's names follow the rename too"


# --- what is told ---------------------------------------------------------------------------------


def test_show_and_status_tell_both_ends(lamp: World) -> None:
    acting(lamp)
    knob = ok(lamp, "show", KNOB)
    assert f"  acts on:\n    {LIGHT}: brightens\n" in knob
    assert "  acted on by: nothing\n" in knob
    light = ok(lamp, "show", LIGHT)
    assert f"  acted on by:\n    {KNOB}: brightens\n    {PLUG}: feeds\n" in light
    for told in (ok(lamp, "show", LAMP), ok(lamp, "status")):
        assert "what acts on what:" in told
        assert f"{KNOB} brightens {LIGHT}" in told


def test_a_retired_end_is_told_as_retired(lamp: World) -> None:
    acting(lamp)
    _dark(lamp)
    assert f"    {LIGHT}, retired: brightens\n" in ok(lamp, "show", KNOB)
    assert "what acts on what:" not in ok(lamp, "status")


def test_a_lamp_of_before_reads_as_it_did(lamp: World) -> None:
    assert "what acts on what:" not in ok(lamp, "status")
    assert errors(lamp) == []


# --- the check ------------------------------------------------------------------------------------


def _act(element_id: str, how: str = "dims") -> dict[str, Any]:
    return {"element": f"[element:{element_id}]", "how": how}


@pytest.mark.parametrize(
    ("acts", "label"),
    [
        ([_act(KNOB)], "acts-on"),
        ([_act(LIGHT), _act(LIGHT, "feeds")], "acts-on"),
        ([_act(f"{LAMP}--el-009-wick")], "data"),
        ([_act(LIGHT, "x" * 41)], "data"),
        ([], "data"),
    ],
    ids=["itself", "one-twice", "no-element", "a-sentence", "none"],
)
def test_the_check_finds_what_a_hand_edit_broke(
    lamp: World, acts: list[dict[str, Any]], label: str
) -> None:
    write(lamp.root, rel(KNOB), {**kept(lamp, rel(KNOB)), "acts-on": acts})
    assert label in {each for each, _ in errors(lamp)}
