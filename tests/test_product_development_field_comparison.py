"""product-development's one reader of what is known of each control in each compared model (DEC-014
points 1 to 4): what is the model's own, what comes across a tie and whose it is, one tie and never
two, each in the directions it may; the rows counted, those that do not apply left out; the marks;
what is missing, down to each part of each piece; what is of no named model, of nobody asked and of
models not compared; the pictures likewise; a model set aside read as the one in its place; pieces
that are set aside or not held; and what an explanation draws on that was written anew since."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_field_place import (
    BAR,
    BOILER,
    GAUGE,
    LEVER,
    ORDER,
    lay,
    with_a_place,
)
from tests.product_development_models import (
    FAEMA,
    GAGGIA,
    LEVERS,
    LIST_FILE,
    MOVED,
    MUSEUM,
    PRESSING,
    PUMP,
    PUMP_PICTURE,
    SHOWED,
    SWITCH,
    TILL,
    marked,
    models,
    said_of,
    side,
    till,
    with_models,
)
from tests.product_development_viewer import PRODUCT, Viewer
from tests.product_development_world import World, write

COMPARED = (GAGGIA, FAEMA, MUSEUM)
LATER = "2026-12-13T10:00:00+01:00"


@pytest.fixture
def bare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    return World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))


@pytest.fixture
def here(bare: World) -> World:
    with_models(bare)
    return bare


def comparison(here: World) -> Any:
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    return pd.LIB["field_comparison"].of_product(here.root, held, PRODUCT)


def control(here: World, thing_id: str = PRESSING) -> Any:
    [found] = [each for each in comparison(here).controls if each.whole.thing.id == thing_id]
    return found


def piece(here: World, thing_id: str) -> Any:
    """What is known of the piece `thing_id` of the control."""
    [found] = [each.found for each in control(here).pieces if each.named.id == thing_id]
    return found


def said(at: Any) -> tuple[list[str], list[tuple[str, list[str]]]]:
    """The words of a model's own statements, and of those across a tie, each with whose it is."""
    through = [(one.what.words, [each.model.id for each in one.whose]) for one in at.said.through]
    return [each.words for each in at.said.own], through


def relist(here: World, **changes: dict[str, Any]) -> None:
    """Write the list of models anew, each model of `changes`, by its number, with what it gives."""
    kept = models()
    for number, change in changes.items():
        kept["models"][int(number.removeprefix("mo")) - 1] |= change
    write(here.root, LIST_FILE, kept)


def aside(**more: str) -> dict[str, str]:
    return {"state": "set-aside", "why": "Wrong.", **more, "by": pd.PERSON, "at": LATER}


# --- the controls -------------------------------------------------------------------------------


def test_each_used_thing_in_use_that_is_no_piece_of_another_is_a_control(here: World) -> None:
    found = comparison(here)
    assert [each.whole.thing.id for each in found.controls] == [LEVER, GAUGE, ORDER, PRESSING]
    assert [each.id for each in found.models.compared] == list(COMPARED)
    assert [each.named.id for each in control(here).pieces] == [MOVED, PUMP, SHOWED]


def test_a_product_without_models_compares_nothing(bare: World) -> None:
    with_a_place(bare)
    assert comparison(bare).controls == ()


def test_a_thing_of_no_pieces_counts_a_row_for_each_part_but_what_it_was_for(here: World) -> None:
    place = side()
    place["used-things"][0]["purpose"] = [said_of("It pressed.", "gaggia-page", GAGGIA)]
    place["used-things"][0]["how-worked"] = [said_of("It was pulled.", "gaggia-page", GAGGIA)]
    lay(here, place)
    assert str(control(here, LEVER).counted(GAGGIA)) == "1 of 4"


def test_a_control_counts_a_row_for_each_piece_and_one_for_what_went_wrong_with_the_whole(
    here: World,
) -> None:
    counted = {each: str(control(here).counted(each)) for each in COMPARED}
    assert counted == {
        GAGGIA: "1 of 3",
        FAEMA: "2 of 4, and 1 through a tie",
        MUSEUM: "1 of 4, and 2 through a tie",
    }


def test_a_picture_makes_no_row_known(here: World) -> None:
    place = side()
    for key in ("how-worked", "acted-on", "showed-effect", "went-wrong"):
        del place["used-things"][5][key]
    lay(here, place)
    assert piece(here, MOVED).pictures.at[GAGGIA].own
    assert control(here).counted(GAGGIA).known == 0


# --- one tie, never two -------------------------------------------------------------------------


def test_a_fact_crosses_from_a_single_thing_to_its_type_and_back_always_with_whose_it_is(
    here: World,
) -> None:
    wrong = control(here).whole.parts["went-wrong"]
    assert said(wrong.at[MUSEUM]) == (["Its seal leaked."], [])
    assert said(wrong.at[FAEMA]) == ([], [("Its seal leaked.", [MUSEUM])])
    worked = piece(here, MOVED).parts["how-worked"]
    assert said(worked.at[MUSEUM]) == ([], [("A switch was turned.", [FAEMA])])


def test_a_fact_of_a_group_is_shown_at_its_type_and_at_no_other(here: World) -> None:
    wrong = piece(here, MOVED).parts["went-wrong"]
    assert said(wrong.at[GAGGIA]) == ([], [("Let go too early, a lever flew up.", [LEVERS])])
    assert said(wrong.at[FAEMA]) == ([], [])


def test_a_devices_fact_is_shown_where_it_was_built_in_and_never_across_a_second_tie(
    here: World,
) -> None:
    acted = piece(here, MOVED).parts["acted-on"]
    assert said(acted.at[FAEMA]) == ([], [("The switch acted on the pump.", [SWITCH])])
    assert said(acted.at[MUSEUM]) == ([], [])


def test_what_a_device_was_built_into_is_never_shown_at_the_device(here: World) -> None:
    relist(here, mo5={"compared": True})
    worked = piece(here, MOVED).parts["how-worked"]
    assert said(worked.at[SWITCH]) == ([], [])


def test_two_types_of_one_group_never_share_a_fact(here: World) -> None:
    tie = {**models()["models"][1]["ties"][0], "model": LEVERS}
    relist(here, mo3={"ties": [tie]})
    worked = piece(here, MOVED).parts["how-worked"]
    assert said(worked.at[FAEMA]) == (["A switch was turned."], [])


def test_a_statement_of_both_ends_of_a_tie_is_each_ones_own_and_comes_through_none(
    here: World,
) -> None:
    lay(here, _with_went_wrong(said_of("The seal leaked.", "museum-page", MUSEUM, FAEMA)))
    wrong = control(here).whole.parts["went-wrong"]
    assert {each: said(wrong.at[each]) for each in (FAEMA, MUSEUM)} == dict.fromkeys(
        (FAEMA, MUSEUM), (["The seal leaked."], [])
    )


def _with_went_wrong(*entries: dict[str, Any]) -> dict[str, Any]:
    place = side()
    place["used-things"][4]["went-wrong"] = list(entries)
    return place


def test_nothing_is_shown_across_a_tie_set_aside(here: World) -> None:
    tie = models()["models"][3]["ties"][0]
    tie["states"].append(aside())
    relist(here, mo4={"ties": [tie]})
    assert said(control(here).whole.parts["went-wrong"].at[FAEMA]) == ([], [])


# --- set aside models ---------------------------------------------------------------------------


def test_a_model_set_aside_is_read_as_the_one_in_its_place_with_its_ties(here: World) -> None:
    states = [*models()["models"][3]["states"], aside(**{"replaced-by": GAGGIA})]
    relist(here, mo4={"states": states})
    wrong = control(here).whole.parts["went-wrong"]
    assert said(wrong.at[GAGGIA]) == (["Its seal leaked."], [])
    assert said(wrong.at[FAEMA]) == ([], [("Its seal leaked.", [GAGGIA])])


def test_a_model_set_aside_for_none_stands_with_the_models_not_compared(here: World) -> None:
    states = [*models()["models"][3]["states"], aside()]
    relist(here, mo4={"states": states})
    wrong = control(here).whole.parts["went-wrong"]
    assert said(wrong.at[FAEMA]) == ([], [])
    [rest] = wrong.said.not_compared
    assert (rest.what.words, rest.shown_at) == ("Its seal leaked.", ())


def test_models_set_aside_for_one_another_in_a_ring_are_read_as_none(here: World) -> None:
    kept = models()["models"]
    relist(
        here,
        mo3={"states": [*kept[2]["states"], aside(**{"replaced-by": kept[5]["id"]})]},
    )
    assert comparison(here).models.read_as(FAEMA) is None


# --- marks, and what is missing -----------------------------------------------------------------


def test_a_row_every_part_of_which_does_not_apply_is_left_out_with_all_it_misses(
    here: World,
) -> None:
    assert control(here).counted(GAGGIA).rows == 3
    assert PUMP not in {each.piece.id for each in control(here).missing(GAGGIA) if each.piece}


def test_a_mark_is_the_models_it_names_and_crosses_no_tie(here: World) -> None:
    lay(here, _with_went_wrong(marked("does-not-apply", FAEMA)))
    wrong = control(here).whole.parts["went-wrong"]
    assert (wrong.at[FAEMA].mark, wrong.at[MUSEUM].mark) == ("does-not-apply", None)
    assert control(here).counted(FAEMA).rows == 3
    assert control(here).counted(MUSEUM).rows == 4


def test_a_mark_that_names_no_model_holds_for_every_one_and_a_not_found_waits_to_be_asked(
    here: World,
) -> None:
    parts = piece(here, SHOWED).parts
    assert {each.applies for each in parts["how-worked"].at.values()} == {False}
    assert {each.missing for each in parts["showed-effect"].at.values()} == {"not asked yet"}


def test_of_two_marks_that_disagree_the_gap_stays_open(here: World) -> None:
    both = (marked("does-not-apply", FAEMA), marked("not-found", FAEMA))
    lay(here, _with_went_wrong(*both))
    assert control(here).whole.parts["went-wrong"].at[FAEMA].missing == "not found"


def test_what_is_missing_is_named_down_to_each_part_of_each_piece(here: World) -> None:
    missing = [
        (each.piece.id if each.piece else None, each.part, each.why, each.through)
        for each in control(here).missing(FAEMA)
    ]
    assert missing == [
        (MOVED, "acted-on", "not written yet", True),
        (MOVED, "showed-effect", "not written yet", True),
        (MOVED, "went-wrong", "not found", False),
        (PUMP, "acted-on", "not written yet", False),
        (PUMP, "showed-effect", "not written yet", False),
        (PUMP, "went-wrong", "not written yet", False),
        (SHOWED, "showed-effect", "not asked yet", False),
        (SHOWED, "went-wrong", "not written yet", False),
        (None, "went-wrong", "not written yet", True),
    ]


def test_a_piece_of_which_only_its_purpose_can_be_said_misses_that(here: World) -> None:
    place = side()
    place["used-things"][6] |= {"showed-effect": "does-not-apply", "went-wrong": "does-not-apply"}
    lay(here, place)
    shown = [each for each in control(here).missing(FAEMA) if each.piece]
    [missing] = [each for each in shown if each.piece.id == SHOWED]
    assert (missing.part, missing.why) == ("purpose", "not written yet")


@pytest.mark.parametrize("whole_place", [True, False])
def test_a_piece_set_aside_stays_a_row_nobody_knows_until_the_control_is_written_anew(
    here: World, whole_place: bool
) -> None:
    place = till()
    (place if whole_place else place["used-things"][0])["states"].append(aside())
    lay(here, place)
    found = control(here)
    assert str(found.counted(FAEMA)) == "1 of 4, and 1 through a tie"
    [missing] = [each for each in found.missing(FAEMA) if each.piece and each.piece.id == PUMP]
    assert (missing.part, missing.why) == (None, "set aside")


def test_a_piece_the_product_does_not_hold_is_a_row_nobody_knows(here: World) -> None:
    place = side()
    place["used-things"][4]["pieces"][1] = f"{TILL}--ut-009"
    lay(here, place)
    found = control(here)
    assert found.counted(GAGGIA).rows == 4
    assert "not held" in {each.why for each in found.missing(GAGGIA)}


# --- what is of no compared model ---------------------------------------------------------------


def test_what_no_source_names_a_model_for_stands_apart_from_what_nobody_was_asked(
    here: World,
) -> None:
    purpose = control(here).whole.parts["purpose"].said
    assert [each.words for each in purpose.not_said] == ["It pressed the water through the coffee."]
    assert purpose.not_asked == () and not any(each.own for each in purpose.at.values())
    old = control(here, LEVER).whole.parts["acted-on"].said
    assert [each.words for each in old.not_asked] == ["The water in the chamber."]
    assert old.not_said == ()


def test_what_is_of_models_not_compared_says_where_it_is_shown_too(here: World) -> None:
    moved = piece(here, MOVED).parts
    [old_bar] = moved["how-worked"].said.not_compared
    assert (old_bar.what.words, old_bar.shown_at) == ("It was worked with one hand.", ())
    [lever] = moved["went-wrong"].said.not_compared
    assert [each.id for each in lever.shown_at] == [GAGGIA]


def test_a_mark_of_a_model_not_compared_stands_apart(here: World) -> None:
    lay(here, _with_went_wrong(marked("not-found", LEVERS)))
    wrong = control(here).whole.parts["went-wrong"]
    assert [each.mark for each in wrong.marks_not_compared] == ["not-found"]
    assert {each.mark for each in wrong.at.values()} == {None}


# --- the pictures -------------------------------------------------------------------------------


def test_a_picture_stands_at_its_piece_under_each_model_it_shows(here: World) -> None:
    shown = piece(here, MOVED).pictures
    assert [each.picture for each in shown.at[GAGGIA].own] == [BAR]
    assert [each.picture for each in shown.at[FAEMA].own] == [BAR]
    [museum] = shown.at[MUSEUM].through
    assert (museum.what.picture, [each.model.id for each in museum.whose]) == (BAR, [FAEMA])


def test_a_picture_not_said_and_one_nobody_was_asked_about_stand_apart(here: World) -> None:
    assert [each.picture for each in piece(here, SHOWED).pictures.not_said] == [BOILER]
    assert [each.picture for each in piece(here, PUMP).pictures.not_asked] == [PUMP_PICTURE]


# --- the explanation ----------------------------------------------------------------------------


def test_an_explanation_written_with_all_it_draws_on_rests_on_it(here: World) -> None:
    assert control(here).written_since == ()


def _yes(*changed: str) -> dict[str, Any]:
    return {"changed": list(changed), "by": pd.PERSON, "at": LATER}


@pytest.mark.parametrize(
    ("thing", "history", "since"),
    [
        (4, [_yes("went-wrong")], [(PRESSING, ("went-wrong",))]),
        (4, [_yes("pieces")], [(PRESSING, ("pieces",))]),
        (4, [_yes("name")], []),
        (4, [_yes("went-wrong", "worked-together")], []),
        (4, [_yes("went-wrong"), _yes("worked-together")], []),
        (5, [_yes("how-worked", "field-pictures")], [(MOVED, ("how-worked",))]),
        (5, [_yes("name", "field-pictures")], []),
    ],
)
def test_what_an_explanation_draws_on_that_was_written_anew_since_is_named(
    here: World, thing: int, history: list[dict[str, Any]], since: list[tuple[str, tuple[str, ...]]]
) -> None:
    place = side()
    place["used-things"][thing]["history"] = history
    lay(here, place)
    assert [(each.of.id, each.parts) for each in control(here).written_since] == since


def test_a_piece_first_written_after_the_explanation_counts_by_all_it_says(here: World) -> None:
    place = till()
    place["used-things"][0]["states"][0]["at"] = LATER
    lay(here, place)
    [since] = control(here).written_since
    assert (since.of.id, since.parts) == (PUMP, ("purpose", "how-worked"))
