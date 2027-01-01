"""product-development's used things whose pieces have pieces of their own (DEC-020 point 1), held
to each walk over them: the check, which refuses a circle; a draft; the table, with a line for each
thing that has pieces; what an explanation rests on; what an element takes after; and the page."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_field_place import LEVER, PLACE_FILE, data, lay
from tests.product_development_lamp import (
    FLAME,
    KNOB,
    LAMP,
    SETTING,
    TABLE,
    TABLE_FILE,
    TALL,
    WICK,
    said,
    table,
    thing,
    with_a_lamp,
)
from tests.product_development_place_review import judgeable
from tests.product_development_viewer import PRODUCT, Viewer
from tests.product_development_world import World, ok
from tests.test_product_development_field_places import errors
from tests.test_product_development_place_models import drafted


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    here = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_a_lamp(here)
    return here


def control(here: World, thing_id: str) -> Any:
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    found = pd.LIB["field_comparison"].of_product(here.root, held, PRODUCT)
    return next((each for each in found.controls if each.whole.thing.id == thing_id), None)


# --- held to the check ---------------------------------------------------------------------------


def test_a_piece_with_pieces_of_its_own_and_one_of_several_things_break_nothing(
    here: World,
) -> None:
    lay(here, table(thing(1, "The oil lamp", pieces=[SETTING, FLAME, WICK])))
    assert errors(here) == []


def test_a_used_thing_that_is_a_piece_of_itself_two_steps_down_is_an_error(here: World) -> None:
    lay(here, table(thing(4, "The wick", pieces=[LAMP])))
    assert errors(here) == [
        ("made-of", f"{TABLE_FILE}#/used-things/{at}")
        for at in ("0/pieces/0", "1/pieces/1", "3/pieces/0")
    ]
    way = f"has `{LAMP}` made of `{SETTING}`, which is made of `{WICK}`, which is made of `{LAMP}`"
    assert any(way in each.message for each in pd.LIB["checks"].check(here.root).findings)


def test_a_circle_through_another_place_is_an_error_at_both(here: World) -> None:
    place = data()
    place["used-things"][0]["pieces"] = [LAMP]
    lay(here, place)
    lay(here, table(thing(4, "The wick", pieces=[LEVER])))
    found = errors(here)
    assert ("made-of", f"{PLACE_FILE}#/used-things/0/pieces/0") in found
    assert ("made-of", f"{TABLE_FILE}#/used-things/3/pieces/0") in found


def test_a_thing_set_aside_closes_no_circle(here: World) -> None:
    aside = {"state": "set-aside", "why": "Double.", "by": pd.PERSON, "at": "2027-01-01T10:00:00Z"}
    wick = thing(4, "The wick", pieces=[LAMP])
    wick["states"] = [*wick["states"], aside]
    lay(here, table(wick))
    assert "made-of" not in {label for label, _ in errors(here)}


@pytest.mark.parametrize("command", ["show", "status", "place_show"])
def test_a_circle_a_hand_edit_made_hangs_no_command(here: World, command: str) -> None:
    lay(here, table(thing(4, "The wick", pieces=[LAMP])))
    asked = {"show": (LAMP,), "status": (), "place_show": (PRODUCT, "--no-open")}[command]
    assert here.run(command, *asked).code == 0


# --- drafted -------------------------------------------------------------------------------------


def test_a_draft_may_give_a_piece_pieces_and_names_each_after_the_thing_it_is_of(
    here: World,
) -> None:
    lamp = {"name": "The lamp", "pieces": ["Setting it"]}
    setting = {"name": "Setting it", "pieces": ["Its knob"]}
    draft = {
        "name": "The hall",
        "used-things": [{"name": "Its knob"}, {"name": "A coat"}, lamp, setting],
    }
    done = drafted(here, draft, PRODUCT, "--slug", "hall")
    assert done.code == 0, done.err
    hall = f"{PRODUCT}--fp-003-hall--ut-00"
    heads = [line.strip() for line in done.out.splitlines() if line.startswith(f"    {hall}")]
    assert heads == [
        f"{hall}2  A coat",
        f"{hall}3  The lamp",
        f"{hall}4  Setting it  (a piece of: The lamp)",
        f"{hall}1  Its knob  (a piece of: Setting it)",
    ]


# --- the table -----------------------------------------------------------------------------------


def test_each_thing_that_has_pieces_or_is_no_piece_has_a_line_and_no_other(here: World) -> None:
    assert control(here, LAMP) is not None
    assert control(here, SETTING) is not None
    assert [control(here, each) for each in (KNOB, WICK, FLAME)] == [None] * 3


def test_a_line_counts_a_row_for_each_piece_directly_its_own(here: World) -> None:
    assert str(control(here, LAMP).counted(TALL)) == "1 of 3", "known by what is said beneath it"
    assert str(control(here, SETTING).counted(TALL)) == "1 of 3"


def test_a_piece_with_pieces_lacks_at_the_whole_only_what_went_wrong_with_it(here: World) -> None:
    missing = control(here, LAMP).missing(TALL)
    lacks = [each.part for each in missing if each.piece and each.piece.id == SETTING]
    assert lacks == ["went-wrong"]


def test_show_tells_what_a_thing_is_a_piece_of_and_its_own_line(here: World) -> None:
    told = [line.strip() for line in ok(here, "show", SETTING).splitlines()]
    assert f"a piece of: {LAMP} The oil lamp" in told
    assert "Tall lamp: 1 of 3" in told


# --- what rests on what is said beneath ----------------------------------------------------------


def _explained(*more: dict[str, Any]) -> dict[str, Any]:
    steps = {"worked-together": ["The knob was turned, and the flame grew."]}
    return table(thing(1, "The oil lamp", pieces=[SETTING, FLAME], **steps), *more)


def _key(here: World) -> str:
    [step] = [each for each in judgeable(here, TABLE).values() if each.kind == "worked-together"]
    return step.key.sha256


def test_how_pieces_worked_together_is_judged_again_once_something_two_steps_down_changes(
    here: World,
) -> None:
    lay(here, _explained())
    before = _key(here)
    lay(here, _explained(thing(4, "The wick", how_worked=[said("It was trimmed.", TALL)])))
    assert _key(here) != before


def test_what_was_written_anew_two_steps_down_is_named_beside_the_explanation(here: World) -> None:
    later = {"changed": ["how-worked"], "by": pd.PERSON, "at": "2027-01-01T10:00:00+01:00"}
    wick = thing(4, "The wick", how_worked=[said("It was trimmed.", TALL)], history=[later])
    lay(here, _explained(wick))
    [since] = control(here, LAMP).written_since
    assert (since.of.id, since.parts) == (WICK, ("how-worked",))


def test_what_an_element_takes_after_says_what_is_said_at_each_depth(here: World) -> None:
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    field = pd.LIB["field_said"].of_product(here.root, held, PRODUCT)
    assert [each.thing.id for each in field.says(LAMP)] == [LAMP, SETTING, KNOB, WICK, FLAME]


# --- the page ------------------------------------------------------------------------------------


def test_the_page_leads_from_a_piece_to_its_own_pieces(here: World) -> None:
    ok(here, "place_show", PRODUCT, "--no-open")
    page = (
        here.root / ".agent-workspace/product-development/places" / f"{PRODUCT}.html"
    ).read_text(encoding="utf-8")
    assert f'id="compared-{SETTING}"' in page
    assert page.count(f'href="#compared-{SETTING}"') >= 2
