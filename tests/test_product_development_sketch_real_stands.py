"""What a sketch of how something was brings of the research model beyond what comes by itself, and
whether that still stands later (product-development DEC-020 point 5; DEC-021 points 3 and 4): the
other side of each line sources disagree on, wherever it stands; what is said of a more general
level where it is contested, or where a whole had none; what a review finds after the person's yes;
what a redraw brings again; the thing a kind has from its general one; and what the check finds in
the file a request keeps. The real thing is an oil lamp whose knob raises its wick."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_lamp as lamp
from tests import product_development_world as pd
from tests.product_development_field_place import lay
from tests.product_development_lamp import LAMPS, SETTING, TALL, WICKED, said
from tests.product_development_layers import page_of, shown, thing
from tests.product_development_place_review import judgeable
from tests.product_development_place_review import reviewed as reviewed_place
from tests.product_development_real_words import (
    AGAIN,
    BROUGHT,
    HAND,
    KNOB,
    RAISED,
    REQUEST,
    SET_THE_LIGHT,
    SKETCH,
    TRUE_KNOB,
    TRUE_WICK,
    TURNED,
    WICK,
    a_lamp_to_draw,
    asking,
    drawn,
    name_of,
    of_file,
    place,
    question,
    real,
    requested,
    says,
    start,
    taken,
)
from tests.product_development_review import reviewed
from tests.product_development_viewer import FOLDER, PRODUCT
from tests.product_development_world import DECIDED, World, kept, ok, write
from tests.test_product_development_sketch_requests import errors, refused

REDRAW = "sketch_request_redraw"
REDRAWN = (SKETCH, "--version", "1", "--slug", "again", "--asks", "Make it wider")
OF_AGAIN = f"{FOLDER}/{AGAIN}.takes-after.yaml"

#: Where the knob's and the wick's statements lie.
OF_THE_KNOB, OF_THE_WICK = "/used-things/2", "/used-things/3"
JAMMED = said("It never stuck.", TALL)
SANK = said("It sank as it was turned.", TALL)
BOTH = asking(*real(), *real(WICK, TRUE_WICK), elements=(KNOB, WICK))


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    return a_lamp_to_draw(tmp_path / "repo", monkeypatch)


def disagree(here: World, *pairs: tuple[str, str]) -> None:
    """Lay down a review by which the two statements of each of `pairs` disagree, told at the
    first."""
    keys = judgeable(here, lamp.TABLE)
    against = {first: {"disagrees_with": (keys[second].key.sha256,)} for first, second in pairs}
    reviewed_place(here, lamp.TABLE, against)


# --- both sides, wherever they stand --------------------------------------------------------------


def test_the_other_side_comes_from_another_part_and_no_other_dispute_does(here: World) -> None:
    others = [said("It squeaked.", TALL), said("It was silent.", TALL)]
    lay(here, place(went_wrong=[JAMMED, *others]))
    disagree(
        here,
        (f"{OF_THE_KNOB}/how-worked/0", f"{OF_THE_KNOB}/went-wrong/0"),
        (f"{OF_THE_KNOB}/went-wrong/1", f"{OF_THE_KNOB}/went-wrong/2"),
    )
    brought = says(requested(here, *asking())[1])
    assert brought == [SET_THE_LIGHT["words"], TURNED["words"], JAMMED["words"]]


def test_the_other_side_comes_from_a_piece_of_the_thing(here: World) -> None:
    whole = lamp.thing(
        2,
        "Setting the light",
        pieces=[TRUE_KNOB, TRUE_WICK],
        purpose=[said("It set the light.", TALL)],
        how_worked=[said("It was done with the foot.", TALL)],
    )
    knob = lamp.thing(3, "The knob", how_worked=[TURNED])
    lay(here, lamp.table(whole, knob))
    disagree(here, ("/used-things/1/how-worked/0", f"{OF_THE_KNOB}/how-worked/0"))
    of = requested(here, *asking(*real(KNOB, SETTING)))[1]
    assert f"The knob: {TURNED['words']}" in says(of)
    assert of["lines"][-1]["used-thing"] == TRUE_KNOB and "other-side" not in of["lines"][-1]


def with_the_wick_against_the_knob(here: World) -> None:
    lay(here, place(wick={"purpose": [said("It drew the oil up.", TALL)], "went_wrong": [SANK]}))
    disagree(here, (f"{OF_THE_KNOB}/how-worked/0", f"{OF_THE_WICK}/went-wrong/0"))


def test_the_other_side_of_a_thing_not_drawn_comes_under_that_things_name(here: World) -> None:
    with_the_wick_against_the_knob(here)
    sank = f"The wick: {SANK['words']}"
    assert sank in question(here, *asking())
    of = requested(here, *asking())[1]
    assert says(of) == [SET_THE_LIGHT["words"], TURNED["words"], sank]
    assert of["lines"][-1]["other-side"] is True
    ok(here, *start(here))

    # It stands though nothing is said against it any longer.
    reviewed_place(here, lamp.TABLE)
    assert "changed since" not in ok(here, "show", REQUEST)


def test_the_other_side_of_a_thing_drawn_comes_at_that_one(here: World) -> None:
    with_the_wick_against_the_knob(here)
    brought = requested(here, *BOTH)
    assert SANK["words"] in says(brought[2])
    assert not any(SANK["words"] in each for each in says(brought[1]))


def test_an_other_side_the_person_drops_stays_dropped_when_drawn_again(here: World) -> None:
    with_the_wick_against_the_knob(here)
    sank = f"The wick: {SANK['words']}"
    name = name_of(question(here, *asking()), sank)
    assert says(requested(here, *asking("--real-without", KNOB, name))[1], "dropped") == [sank]
    drawn(here)
    reviewed(here, REDRAW, *REDRAWN)
    again = of_file(here, OF_AGAIN)[1]
    assert says(again, "dropped") == [sank] and sank not in says(again)


# --- what a review finds after the yes ------------------------------------------------------------


def naming_contested(here: World) -> None:
    """The raised wick is not the one the passage means."""
    judged = pd.LIB["field_place_reviews"].NamedJudged(
        TRUE_WICK, "The wick", "says-more", "It means another."
    )
    reviewed_place(here, lamp.TABLE, {f"{OF_THE_KNOB}/acted-on/0": {"named": (judged,)}})


def naming_taken_off(here: World) -> None:
    lay(here, place(acted_on=[said(RAISED["words"], TALL)]))


@pytest.mark.parametrize(
    ("change", "told"),
    [(naming_contested, "is contested now"), (naming_taken_off, "names The wick no longer")],
)
def test_a_line_that_says_so_no_longer_of_what_it_acted_on_starts_nobody(
    here: World, change: Any, told: str
) -> None:
    brought = requested(here, *BOTH)
    assert RAISED["words"] in says(brought[1])
    change(here)
    refusal = refused(here, *start(here))
    assert RAISED["words"] in refusal and told in refusal
    assert told in ok(here, "show", REQUEST)


def ties_contested(here: World) -> None:
    """Lay down a review that goes against every tie of the product's list of models."""
    reviews, writes = pd.LIB["tie_reviews"], pd.LIB["writes"]
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    claims = pd.LIB["field_models"].of_product(here.root, held, PRODUCT).claims
    against = reviews.Found("contradicted", why="The page names another.")
    at = "2027-01-02T10:00:00+01:00"
    files = writes.Files(here.root, writes.for_writing(here.root))
    ties = [
        reviews.TieReviewed(each.model, each.number, at, each.key, each.words, against)
        for each in claims
    ]
    reviews.put(files, lamp.LIST, lamp.LIST_FILE, ties)
    for rel, text in files.texts.items():
        (here.root / rel).write_text(text, encoding="utf-8")


def test_a_line_whose_tie_to_its_level_is_contested_since_starts_nobody_and_is_told(
    here: World,
) -> None:
    lay(here, place(purpose=[said("It set the light.", WICKED)]))
    requested(here, *asking())
    drawn(here)
    ties_contested(here)
    assert "the tie to that is contested now" in ok(here, "show", REQUEST)
    assert f"{SKETCH}  The knob" in ok(here, "status")
    assert "the tie to that is contested now" in page_of(here, SKETCH)
    # And one asked for anew is told of it, and may be started.
    reviewed(here, REDRAW, *REDRAWN)
    assert "changed since" not in ok(here, "show", AGAIN)
    ok(here, *start(here, AGAIN))


def test_no_sketcher_starts_on_a_line_whose_tie_to_its_level_is_contested_since(
    here: World,
) -> None:
    lay(here, place(purpose=[said("It set the light.", WICKED)]))
    requested(here, *asking())
    ties_contested(here)
    assert "the tie to that is contested now" in refused(here, *start(here))


def test_a_new_disagreement_refuses_nothing_and_is_told_with_the_other_sides_words(
    here: World,
) -> None:
    lay(here, place(went_wrong=[JAMMED]))
    requested(here, *asking())
    disagree(here, (f"{OF_THE_KNOB}/how-worked/0", f"{OF_THE_KNOB}/went-wrong/0"))
    drawn(here)
    told = f"sources disagree now on “{TURNED['words']}”: “{JAMMED['words']}”"
    assert told in ok(here, "show", REQUEST)
    assert f"{SKETCH}  The knob" in ok(here, "status")
    assert told in thing(shown(here, SKETCH), "Dial").since

    # One the person was told of is none: the redraw brings both.
    reviewed(here, REDRAW, *REDRAWN)
    assert JAMMED["words"] in says(of_file(here, OF_AGAIN)[1])
    assert "sources disagree now" not in ok(here, "show", AGAIN)


def test_what_was_left_out_stays_at_its_thing_once_the_used_thing_is_renamed(here: World) -> None:
    requested(here, *asking())
    drawn(here)
    rel = f"{FOLDER}/{REQUEST}.fact-review.yaml"
    file = kept(here, rel)
    latest = file["reviews"][-1]
    latest["answers"] = [
        {
            **{"number": 1, "about": "The knob", "says": "It had a stop.", "passage": "lamp-book"},
            **{"source": "https://lamp.example/lamp-book", "quote": "Set by its knob."},
        }
    ]
    latest["left-out"] = [
        {
            **{"number": 1, "says": "It had a stop.", "misleads": True, "answers": [1]},
            "how": "They would turn it on and on.",
        }
    ]
    write(here.root, rel, file)
    assert thing(shown(here, SKETCH), "Dial").signal(None).look

    renamed = place()
    renamed["used-things"][2]["name"] = "The brass wheel"
    lay(here, renamed)
    dial = thing(shown(here, SKETCH), "Dial")
    assert dial.signal(None).look and "It had a stop." in {each.words for each in dial.everything}


# --- what is said of a more general level ---------------------------------------------------------


def test_a_contested_general_purpose_is_named_as_a_contested_line_of_its_own_may(
    here: World,
) -> None:
    lay(here, place(purpose=[said("It set the light.", WICKED)]))
    against = {"verdict": "contradicted", "why": "It set the draught."}
    reviewed_place(here, lamp.TABLE, {f"{OF_THE_KNOB}/purpose/0": against})
    general = "Lamps with a wick in general: It set the light."
    told = question(here, *asking())
    assert "what it was for, contested" in told and "not offered" not in told
    given = asking("--real-also", KNOB, name_of(told, general))
    assert general in says(requested(here, *given)[1])


def test_a_contested_general_purpose_is_barred_where_a_nearer_level_says_its_own(
    here: World,
) -> None:
    both = [said("It set the light.", LAMPS), said("It raised the wick.", WICKED)]
    lay(here, place(purpose=both))
    against = {"verdict": "contradicted", "why": "It set the draught."}
    reviewed_place(here, lamp.TABLE, {f"{OF_THE_KNOB}/purpose/0": against})
    assert "a nearer level says its own in its place" in question(here, *asking())


def test_no_general_line_comes_by_itself_where_a_whole_of_the_thing_had_none(here: World) -> None:
    purpose = [said("It set the light.", WICKED)]
    whole = lamp.thing(
        2,
        "Setting the light",
        pieces=[TRUE_KNOB, TRUE_WICK],
        had_none=[said("It burned as it was lit.", TALL)],
    )
    lay(here, lamp.table(whole, lamp.thing(3, "The knob", purpose=purpose, how_worked=[TURNED])))
    general = "Lamps with a wick in general: It set the light."
    told = question(here, *asking())
    assert general in told.partition("not given, and may be")[2]
    assert "the models meant had none of Setting the light" in told
    assert says(requested(here, *asking())[1]) == [TURNED["words"]]


# --- a sketch drawn again -------------------------------------------------------------------------


def test_a_redraw_does_not_bring_a_line_contested_since_and_says_so(here: World) -> None:
    requested(here, *asking())
    drawn(here)
    against = {"verdict": "contradicted", "why": "It was pressed."}
    reviewed_place(here, lamp.TABLE, {f"{OF_THE_KNOB}/how-worked/0": against})
    told = question(here, *REDRAWN, command=REDRAW)
    assert f"given before, and not again: “{TURNED['words']}” is contested now" in told
    named = (*REDRAWN, "--real-also", KNOB, name_of(told, TURNED["words"]))
    assert "given before, and not again" not in question(here, *named, command=REDRAW)
    reviewed(here, REDRAW, *REDRAWN)
    assert says(of_file(here, OF_AGAIN)[1]) == [SET_THE_LIGHT["words"]]


def test_a_redraw_whose_used_thing_was_set_aside_names_both_ways_on(here: World) -> None:
    requested(here, *asking())
    drawn(here)
    aside = place()
    last = {**aside["used-things"][2]["states"][0], "state": "set-aside", "why": "Two in one."}
    aside["used-things"][2]["states"].append(last)
    lay(here, aside)
    told = refused(here, REDRAW, *REDRAWN, "--judge")
    assert "the request before this one" in told and "is set aside" in told
    assert f"`--drop-real {KNOB}`" in told and f"`--real {KNOB} <thing>`" in told


# --- a kind of another ----------------------------------------------------------------------------


def test_a_kind_given_alone_shows_what_its_general_one_takes_after(here: World) -> None:
    taken(here, KNOB, TRUE_KNOB, TALL)
    ok(
        here,
        *("element_new_together", PRODUCT, "--element", "small-dial", "product", ""),
        *("--kind-of", "small-dial", KNOB, DECIDED),
    )
    small = f"{PRODUCT}--el-005-small-dial"
    argv = asking("--real", small, elements=(small, HAND))
    told = question(here, *argv)
    assert f"`{small}` real: The knob (`{TRUE_KNOB}`), of Tall lamp, which `{KNOB}` takes" in told
    assert TURNED["words"] in says(requested(here, *argv)[5])


# --- what a hand edit leaves ----------------------------------------------------------------------


def test_a_start_edited_by_hand_crashes_nothing(here: World) -> None:
    requested(here, *asking())
    drawn(here)
    rel = f"{FOLDER}/{REQUEST}.yaml"
    file = kept(here, rel)
    wrong: list[Any] = [
        {"part": ["purpose"], "words": "x"},
        {"part": {"a": 1}, "words": "x"},
        {"part": "purpose", "words": ["x"]},
        {"part": "purpose", "words": "It lit.", "source": ["x"], "whose": [1], "level": {"a": 1}},
        "x",
    ]
    for brought in file["starts"][0]["brought"]:
        brought["said"] = wrong
    write(here.root, rel, file)
    for command in (("show", REQUEST), ("show", SKETCH), ("status",), ("sketch_show", SKETCH)):
        ok(here, *command)
    assert thing(shown(here, SKETCH), "Dial").purpose == "It lit."


def edited(here: World, change: Mapping[str, Any], line: Mapping[str, Any], key: str) -> None:
    """Lay the file of what was brought with the dial's entry `change`d, and the first of its lines
    under `key`."""
    file = kept(here, BROUGHT)
    [entry] = file["real"]
    entry |= change
    entry[key][0] |= line
    write(here.root, BROUGHT, file)


LOST = f"{PRODUCT}--mo-009-lost"


@pytest.mark.parametrize(
    ("change", "line", "key", "found"),
    [
        ({}, {"models": [LOST]}, "lines", ("refers", "models")),
        (
            {},
            {"used-thing": f"{lamp.TABLE}--ut-077", "name": "The cap"},
            "dropped",
            ("refers", "used-thing"),
        ),
        ({"used-thing": TRUE_WICK}, {}, "lines", ("takes-after", "used-thing")),
        ({"element": 4}, {}, "lines", ("takes-after", "element")),
    ],
    ids=["a-lines-model", "a-dropped-lines-thing", "another-thing", "another-element"],
)
def test_the_check_finds_what_the_file_says_otherwise_than_its_product_and_request(
    here: World,
    change: dict[str, Any],
    line: dict[str, Any],
    key: str,
    found: tuple[str, str],
) -> None:
    turned = name_of(question(here, *asking()), TURNED["words"])
    requested(here, *asking("--real-without", KNOB, turned))
    edited(here, change, line, key)
    label, where = found
    assert (label, f"{BROUGHT}#/real/0/{where}") in errors(here)


def test_a_missing_file_is_named_as_the_cause_at_the_saved_sketch(here: World) -> None:
    requested(here, *asking())
    drawn(here)
    (here.root / BROUGHT).rename(here.root / "elsewhere.yaml")
    told = ok(here, "show", SKETCH)
    assert f"the file that holds what `{KNOB}` was drawn from is missing" in told
    assert f"restore `{REQUEST}.takes-after.yaml` from version control" in told
    assert "no fingerprint" not in told
