"""product-development's levels of a real thing (DEC-021 points 1 and 2): what stands at one model
of a used thing, its own first, and what is said of more general ones under it, through any number
of ties; what comes down by itself and what nobody knows; limits; examples one tie up; that a model
had none; ties nobody judged; and a circle of ties, refused with words that say how to mend it."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_field_place import lay
from tests.product_development_lamp import (
    BURNER,
    KNOB,
    LAMPS,
    LIST_FILE,
    OWN,
    SETTING,
    SMALL,
    TABLE,
    TABLE_FILE,
    TALL,
    WICK,
    WICKED,
    knob,
    levels,
    model,
    said,
    table,
    thing,
    tie,
    with_a_lamp,
)
from tests.product_development_place_review import reviewed
from tests.product_development_viewer import PRODUCT, Viewer
from tests.product_development_world import World, ok, write
from tests.test_product_development_field_places import errors
from tests.test_product_development_place_models import drafted

OF_LAMPS = said("It set how bright the lamp burned.", LAMPS)
OF_WICKED = said("It raised and lowered the wick.", WICKED)
TURNED = said("It was turned to the right.", LAMPS)


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    here = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_a_lamp(here)
    return here


def knob_at(here: World, model_id: str, **parts: Any) -> Any:
    """What stands of the knob at the model, once its place says `parts` of it, where any is
    given."""
    if parts:
        lay(here, knob(**parts))
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    models = pd.LIB["field_models"].of_product(here.root, held, PRODUCT)
    sureness = pd.LIB["field_place_sureness"].of_product(here.root, held, PRODUCT)
    places = pd.LIB["field_places"].of_product(here.root, held, PRODUCT)
    [place] = [each for each in places if each.id == TABLE]
    [found] = [each for each in place.used_things if each.id == KNOB]
    at = pd.LIB["thing_at_level"].of
    return at(held, models, sureness, place, found, models.by_id[model_id])


def stands(part: Any) -> list[tuple[str, str, list[str]]]:
    """What stands in the part, in order: its words, how, and the ids of those it is of."""
    return [
        (each.what.words, each.standing, [one.id for one in each.whose])
        for each in part.said.stands
    ]


def counted(here: World, model_id: str) -> str:
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    found = pd.LIB["field_comparison"].of_product(here.root, held, PRODUCT)
    [control] = [each for each in found.controls if each.whole.thing.id == SETTING]
    return str(control.counted(model_id))


def told(here: World) -> str:
    """What the check says of all it finds."""
    found = pd.LIB["checks"].check(here.root).findings
    return "\n".join(each.message for each in found)


# --- down, through any number of ties ------------------------------------------------------------


def test_what_is_said_in_general_stands_under_its_own_the_nearest_first(here: World) -> None:
    wicked = said("It was turned a little at a time.", WICKED)
    own = said("It was turned with two fingers.", OWN)
    at = knob_at(here, OWN, how_worked=[TURNED, wicked, own])
    assert stands(at.parts["how-worked"]) == [
        ("It was turned with two fingers.", "own", []),
        ("It was turned a little at a time.", "in-general", [WICKED]),
        ("It was turned to the right.", "in-general", [LAMPS]),
    ]
    [_, wick, lamps] = at.parts["how-worked"].said.stands
    assert (wick.whose[0].away, lamps.whose[0].away) == (2, 3)


def test_what_is_general_is_never_counted_as_the_models_own(here: World) -> None:
    lay(here, knob(how_worked=[TURNED]))
    assert counted(here, OWN) == "0 of 3, 1 in general"


def test_what_is_said_in_general_of_a_part_that_does_not_apply_is_not_counted(here: World) -> None:
    not_here = {"mark": "does-not-apply", "models": [TALL]}
    lay(here, knob(how_worked=[TURNED, not_here]))
    assert counted(here, TALL) == "0 of 3"


def test_a_device_built_in_is_counted_apart_and_no_further(here: World) -> None:
    lay(here, knob(how_worked=[said("It clicked as it turned.", BURNER)]))
    assert counted(here, TALL) == "0 of 3, 1 from a device built in"
    assert counted(here, OWN) == counted(here, SMALL) == "0 of 3"


def test_it_says_that_nobody_knows_whether_this_one_had_it(here: World) -> None:
    lay(here, knob(how_worked=[TURNED]))
    told = ok(here, "show", OWN)
    assert (
        "It was turned to the right.  (known of Oil lamps in general; not known whether this one "
        "had it; the tie between them is not judged)" in told
    )


def test_two_equally_near_levels_are_both_shown(here: World) -> None:
    brass = f"{PRODUCT}--mo-007-brass-lamps"
    write(
        here.root,
        LIST_FILE,
        levels(
            model(brass, "Brass lamps", "group"),
            model(TALL, "Tall lamp", "type", tie(WICKED), tie(brass, number=2)),
        ),
    )
    polished = said("It was there to be polished.", brass)
    at = knob_at(here, TALL, purpose=[OF_WICKED, polished, OF_LAMPS])
    assert stands(at.parts["purpose"]) == [
        ("It raised and lowered the wick.", "comes-down", [WICKED]),
        ("It was there to be polished.", "comes-down", [brass]),
        ("It set how bright the lamp burned.", "stands-aside", [LAMPS]),
    ]


# --- what comes down by itself -------------------------------------------------------------------


def test_only_what_it_was_for_comes_down_by_itself(here: World) -> None:
    at = knob_at(here, OWN, purpose=[OF_LAMPS], how_worked=[TURNED])
    assert stands(at.parts["purpose"])[0][1] == "comes-down"
    assert stands(at.parts["how-worked"])[0][1] == "in-general"
    told = ok(here, "show", OWN)
    assert "It set how bright the lamp burned.  (known of Oil lamps in general; the tie" in told


def test_a_level_that_says_its_own_purpose_takes_over_none(here: World) -> None:
    own = said("It was for show.", OWN)
    at = knob_at(here, OWN, purpose=[OF_LAMPS, own])
    assert [each[1] for each in stands(at.parts["purpose"])] == ["own", "stands-aside"]


def test_a_contested_purpose_neither_comes_down_nor_hides_the_one_above(here: World) -> None:
    lay(here, knob(purpose=[OF_WICKED, OF_LAMPS]))
    against = {"verdict": "contradicted", "why": "It did not."}
    reviewed(here, TABLE, {"/used-things/2/purpose/0": against})
    assert stands(knob_at(here, OWN).parts["purpose"]) == [
        ("It set how bright the lamp burned.", "comes-down", [LAMPS]),
        ("It raised and lowered the wick.", "stands-aside", [WICKED]),
    ]


def test_a_contested_statement_never_stands_above_one_that_holds(here: World) -> None:
    lay(here, knob(how_worked=[said("It was pulled.", OWN), TURNED]))
    against = {"verdict": "contradicted", "why": "It did not."}
    reviewed(here, TABLE, {"/used-things/2/how-worked/0": against})
    found = knob_at(here, OWN).parts["how-worked"].said.stands
    assert [(each.what.words, each.contested) for each in found] == [
        ("It was turned to the right.", False),
        ("It was pulled.", True),
    ]


# --- limits --------------------------------------------------------------------------------------


def test_a_limit_travels_and_says_that_nobody_can_tell_whether_this_one_lies_within(
    here: World,
) -> None:
    lay(here, knob(how_worked=[{**TURNED, "holds-for": "Lamps before 1905"}]))
    told = ok(here, "show", TALL)
    assert "It was turned to the right.  (holds for: Lamps before 1905)" in told
    assert "nobody can tell whether this one is among those it holds for" in told


# --- up, one tie, as an example ------------------------------------------------------------------


def test_what_was_seen_in_one_goes_up_one_tie_uncounted_and_no_further(here: World) -> None:
    lay(here, knob(how_worked=[said("It was stiff.", OWN)]))
    assert stands(knob_at(here, TALL).parts["how-worked"]) == [
        ("It was stiff.", "seen-in-one", [OWN])
    ]
    assert [stands(knob_at(here, each).parts["how-worked"]) for each in (WICKED, LAMPS, SMALL)] == [
        [],
        [],
        [],
    ]
    assert counted(here, TALL) == "0 of 3"
    assert "It was stiff.  (seen in one of them, The lamp in the museum)" in ok(here, "show", TALL)


# --- had none ------------------------------------------------------------------------------------

NONE = said("The museum's lamp never had a knob.", OWN)


def test_that_it_had_none_is_told_first_beside_one_that_had_it(here: World) -> None:
    lay(here, knob(had_none=[NONE], how_worked=[TURNED, said("It was turned.", TALL)]))
    assert errors(here) == []
    at = knob_at(here, OWN)
    assert next(iter(at.parts)) == "had-none"
    assert at.had_none and not knob_at(here, TALL).had_none
    assert [each[1] for each in stands(at.parts["how-worked"])] == ["stands-aside", "stands-aside"]
    lines = [line.strip() for line in ok(here, "show", OWN).splitlines()]
    assert lines.index("where there was none:") < lines.index("how it was worked or ran:")


def test_had_none_makes_its_row_known_and_leaves_nothing_missing(here: World) -> None:
    lay(here, knob(had_none=[NONE]))
    assert counted(here, OWN) == "1 of 3"
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    found = pd.LIB["field_comparison"].of_product(here.root, held, PRODUCT)
    [control] = [each for each in found.controls if each.whole.thing.id == SETTING]
    assert KNOB not in {each.piece.id for each in control.missing(OWN) if each.piece}
    assert KNOB in {each.piece.id for each in control.missing(TALL) if each.piece}


def test_of_a_thing_it_had_none_of_no_piece_is_missing(here: World) -> None:
    none = said("The museum's lamp could not be set.", OWN)
    lay(here, table(thing(2, "Setting the light", pieces=[KNOB, WICK], had_none=[none])))
    assert counted(here, OWN) == "1 of 1"
    assert _setting(here).missing(OWN) == ()
    assert {each.piece.id for each in _setting(here).missing(TALL) if each.piece} == {KNOB, WICK}


def test_what_is_contested_at_a_piece_is_missing_though_it_had_none_of_the_whole(
    here: World,
) -> None:
    none = said("The museum's lamp could not be set.", OWN)
    setting = thing(2, "Setting the light", pieces=[KNOB, WICK], had_none=[none])
    lay(here, table(setting, thing(3, "The knob", how_worked=[said("It was pulled.", OWN)])))
    against = {"verdict": "contradicted", "why": "It did not."}
    reviewed(here, TABLE, {"/used-things/2/how-worked/0": against})
    [left] = _setting(here).missing(OWN)
    assert (left.piece.id, left.part, left.why) == (KNOB, "how-worked", "contested")


def test_that_one_of_them_had_none_adds_no_row_to_the_count(here: World) -> None:
    parts = pd.LIB["field_places"].THING_PARTS
    not_here = {each: [{"mark": "does-not-apply", "models": [TALL]}] for each in parts}
    lay(here, table({**thing(3, "The knob"), **not_here}))
    before = counted(here, TALL)
    lay(here, table({**thing(3, "The knob", had_none=[NONE]), **not_here}))
    assert counted(here, TALL) == before == "0 of 2"


def _setting(here: World) -> Any:
    """Setting the light, compared."""
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    found = pd.LIB["field_comparison"].of_product(here.root, held, PRODUCT)
    [control] = [each for each in found.controls if each.whole.thing.id == SETTING]
    return control


def test_where_nobody_says_that_it_had_none_nothing_is_missing(here: World) -> None:
    assert "there was none" not in ok(here, "show", KNOB)
    assert knob_at(here, TALL).parts["had-none"].missing is None


@pytest.mark.parametrize("change", [{"models": "not-said"}, {"models": []}, {"sources": []}])
def test_had_none_names_its_models_and_its_sources(here: World, change: dict[str, Any]) -> None:
    lay(here, knob(had_none=[{**NONE, **change}]))
    assert ("data", TABLE_FILE) in [(label, at.partition("#")[0]) for label, at in errors(here)]


def test_a_draft_says_that_a_model_had_none_and_takes_it_away(here: World) -> None:
    given = {"used-things": [{"number": 3, "had-none": [NONE]}]}
    done = drafted(here, given, TABLE)
    assert done.code == 0, done.err
    assert "where there was none:" in done.out
    assert "before: nobody says so" in done.out
    unnamed = {"words": "It had none.", "sources": ["lamp-book"]}
    done = drafted(here, {"used-things": [{"number": 3, "had-none": [unnamed]}]}, TABLE)
    assert done.code == 1
    assert "names no `models` that had none" in done.err
    lay(here, knob(had_none=[NONE]))
    done = drafted(here, {"used-things": [{"number": 3, "had-none": []}]}, TABLE)
    assert "where there was none: nobody says so" in done.out


# --- ties ----------------------------------------------------------------------------------------


@pytest.mark.parametrize("verdict", ["holds", "contradicted"])
def test_what_comes_down_says_what_its_ties_review_found(here: World, verdict: str) -> None:
    lay(here, knob(how_worked=[TURNED]))
    [found] = knob_at(here, OWN).parts["how-worked"].said.stands
    words = pd.LIB["field_level_words"]
    assert found.whose[0].judged == "not-judged"
    at = pd.LIB["levels"]
    judged = at.Related(LAMPS, "Oil lamps", "general", 3, verdict)
    said_so = words.whose(
        at.Stands(found.what, (judged,), "in-general", False), lambda each: each.name
    )
    against = "; the review goes against the tie between them"
    plain = "known of Oil lamps in general; not known whether this one had it"
    assert said_so == (plain if verdict == "holds" else f"{plain}{against}")


def test_a_circle_of_ties_is_one_error_that_says_how_to_mend_it(here: World) -> None:
    write(here.root, LIST_FILE, levels(model(LAMPS, "Oil lamps", "group", tie(WICKED))))
    assert errors(here) == [("one-of", f"{LIST_FILE}#/models/0/ties/0/model")]
    message = (
        "has Oil lamps be one of Lamps with a wick, which is one of Oil lamps, so each would be "
        f"more general than itself: set one of these ties aside with `pkit product models draft "
        f"{PRODUCT}`, such as the tie 1 of `{LAMPS}`"
    )
    assert message in told(here)


def test_a_model_tied_to_itself_is_an_error(here: World) -> None:
    write(here.root, LIST_FILE, levels(model(LAMPS, "Oil lamps", "group", tie(LAMPS))))
    assert ("one-of", f"{LIST_FILE}#/models/0/ties/0/model") in errors(here)


def test_a_circle_through_a_model_set_aside_names_the_tie_that_closes_it(here: World) -> None:
    old = f"{PRODUCT}--mo-007-old-lamps"
    aside = _aside(model(old, "Old lamps", "group", tie(WICKED)), LAMPS)
    write(here.root, LIST_FILE, levels(aside))
    assert errors(here) == [("one-of", f"{LIST_FILE}#/models/6/ties/0/model")]
    message = (
        "has Old lamps (set aside, read as Oil lamps) be one of Lamps with a wick, which is one of "
        "Oil lamps, so each would be more general than itself"
    )
    assert message in told(here)
    # A draft writes nothing of a model set aside, so the tie it may set aside is the one named.
    assert f"such as the tie 1 of `{WICKED}`" in told(here)
    mend = {"id": WICKED, "ties": [{"number": 1, "set-aside": {"why": "The other way round."}}]}
    done = here.run("models_draft", PRODUCT, given=json.dumps({"models": [mend]}))
    assert done.code == 0, done.err


def test_a_circle_only_models_set_aside_hold_is_mended_in_the_file(here: World) -> None:
    old, worn = f"{PRODUCT}--mo-007-old-lamps", f"{PRODUCT}--mo-008-worn-wicks"
    of_lamps = _aside(model(old, "Old lamps", "group", tie(WICKED)), LAMPS)
    of_wicked = _aside(model(worn, "Worn wicks", "group", tie(LAMPS)), WICKED)
    untied = model(WICKED, "Lamps with a wick", "group")
    write(here.root, LIST_FILE, levels(untied, of_lamps, of_wicked))
    assert [label for label, _ in errors(here)] == ["one-of"]
    assert f"take one out of the file, such as the tie 1 of `{old}`" in told(here)


def test_a_model_tied_to_its_own_double_is_told_by_the_double_its_tie_names(here: World) -> None:
    double = f"{PRODUCT}--mo-007-high-lamp"
    aside = _aside(model(double, "High lamp", "type"), TALL)
    tied = model(TALL, "Tall lamp", "type", tie(WICKED), tie(double, number=2))
    write(here.root, LIST_FILE, levels(tied, aside))
    assert errors(here) == [("one-of", f"{LIST_FILE}#/models/2/ties/1/model")]
    assert (
        "has Tall lamp be one of High lamp (set aside, read as Tall lamp), so each would be more "
        "general than itself" in told(here)
    )


def _aside(entry: dict[str, Any], instead: str) -> dict[str, Any]:
    """The model `entry`, set aside for the model `instead`."""
    by = {"by": pd.PERSON, "at": "2026-12-13T10:00:00+01:00"}
    last = {"state": "set-aside", "why": "double", "replaced-by": instead, **by}
    return {**entry, "compared": False, "states": [*entry["states"], last]}


def test_a_draft_that_sets_one_tie_aside_mends_the_circle(here: World) -> None:
    write(here.root, LIST_FILE, levels(model(LAMPS, "Oil lamps", "group", tie(WICKED))))
    mend = {"id": LAMPS, "ties": [{"number": 1, "set-aside": {"why": "The other way round."}}]}
    done = here.run("models_draft", PRODUCT, given=json.dumps({"models": [mend]}))
    assert done.code == 0, done.err


def test_a_circle_of_ties_hangs_nothing_and_tells_each_level_once(here: World) -> None:
    write(here.root, LIST_FILE, levels(model(LAMPS, "Oil lamps", "group", tie(WICKED))))
    at = knob_at(here, TALL, how_worked=[TURNED, said("It was turned.", WICKED)])
    assert [each[2] for each in stands(at.parts["how-worked"])] == [[WICKED], [LAMPS]]
    for command in (("show", TALL), ("status",), ("place_show", PRODUCT, "--no-open")):
        assert here.run(*command).code == 0


# --- an older product ----------------------------------------------------------------------------


def test_a_place_and_a_list_of_before_read_as_they_did(here: World) -> None:
    lay(here, table(thing(1, "The oil lamp"), thing(2, "Setting the light"), *_before()))
    assert errors(here) == []


def _before() -> list[dict[str, Any]]:
    return [thing(3, "The knob", how_worked=[said("It was turned.", TALL)], acted_on="not-found")]
