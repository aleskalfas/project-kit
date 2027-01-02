"""What a sketch of how something was brings of a real thing when it is drawn again, and when
several statements say the same (product-development DEC-020 point 5): no line the person named, and
none they were given, goes without a word; and of statements with the same words each counts by
itself. The real thing is the oil lamp of `product_development_real_words`."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests import product_development_lamp as lamp
from tests.product_development_brings import reads
from tests.product_development_field_place import lay
from tests.product_development_lamp import FLAME, OWN, SMALL, TALL, said
from tests.product_development_layers import page_of, shown, thing
from tests.product_development_place_review import judgeable
from tests.product_development_place_review import reviewed as reviewed_place
from tests.product_development_real_words import (
    AGAIN,
    HAND,
    KNOB,
    RAISED,
    REQUEST,
    SET_THE_LIGHT,
    SKETCH,
    STUCK,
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
)
from tests.product_development_review import reviewed
from tests.product_development_viewer import FOLDER
from tests.product_development_world import World, ok
from tests.test_product_development_sketch_requests import refused

REDRAW = "sketch_request_redraw"
AGAINST = {"verdict": "contradicted", "why": "It was pressed."}


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    return a_lamp_to_draw(tmp_path / "repo", monkeypatch)


def anew(*more: str) -> tuple[str, ...]:
    """A request to draw the sketch again."""
    return (SKETCH, "--version", "1", "--slug", "again", "--asks", "Make it wider", *more)


def brought_again(here: World, *more: str) -> Any:
    """What the request to draw it again keeps of the knob."""
    reviewed(here, REDRAW, *anew(*more))
    return of_file(here, f"{FOLDER}/{AGAIN}.takes-after.yaml")[1]


def not_again(told: str) -> str:
    """What the question says was given before and does not come again."""
    lines = [each for each in told.splitlines() if "given before, and not again" in each]
    return "\n".join(lines)


# --- drawn again ----------------------------------------------------------------------------------


def test_a_line_the_person_named_comes_again_though_the_other_thing_is_not_drawn(
    here: World,
) -> None:
    raised = name_of(question(here, *asking()), RAISED["words"])
    first = requested(here, *asking("--real-also", KNOB, raised))[1]
    assert RAISED["words"] in says(first)
    drawn(here)

    told = question(here, *anew(), command=REDRAW)

    assert not_again(told) == ""
    assert says(brought_again(here)) == says(first)


def test_a_line_that_came_with_the_other_thing_goes_with_it_and_the_question_says_why(
    here: World,
) -> None:
    both = asking(*real(), *real(WICK, TRUE_WICK), elements=(KNOB, WICK, HAND))
    assert RAISED["words"] in says(requested(here, *both)[1])
    drawn(here, numbers=(1, 2, 4))
    without = ("--drop-real", WICK)

    told = not_again(question(here, *anew(*without), command=REDRAW))

    assert RAISED["words"] in told and "The wick" in told and "no longer" in told
    assert RAISED["words"] not in says(brought_again(here, *without))


def test_a_dropped_line_reworded_since_is_told_as_that(here: World) -> None:
    turned = name_of(question(here, *asking()), TURNED["words"])
    requested(here, *asking("--real-without", KNOB, turned))
    drawn(here)
    assert "dropped by you before" not in question(here, *anew(), command=REDRAW)
    fingertips = said("It was turned between two fingertips.", TALL)
    lay(here, place(how_worked=[fingertips]))

    told = question(here, *anew(), command=REDRAW)

    [line] = [each for each in told.splitlines() if "dropped by you before" in each]
    assert TURNED["words"] in line and "said there no longer" in line
    assert fingertips["words"] in told


@pytest.mark.parametrize(
    ("meant", "why"),
    [(SMALL, "none of the models meant now"), (OWN, "reads there now “Tall lamp in general: ")],
    ids=["another", "one-of-it"],
)
def test_a_line_drawn_again_for_another_model_is_not_told_as_gone(
    here: World, meant: str, why: str
) -> None:
    """Research still says both lines, of the Tall lamp: one was given, and one dropped."""
    lay(here, place(purpose=[SET_THE_LIGHT, said("It set the glow.", SMALL, OWN)]))
    named = question(here, *asking())
    stuck, turned = (name_of(named, each["words"]) for each in (STUCK, TURNED))
    requested(here, *asking("--real-also", KNOB, stuck, "--real-without", KNOB, turned))
    drawn(here)

    told = question(here, *anew(*real(KNOB, TRUE_KNOB, meant)), command=REDRAW)

    assert "said there no longer" not in told
    [given] = [each for each in not_again(told).splitlines() if STUCK["words"] in each]
    assert why in given
    if meant == SMALL:
        [dropped] = [each for each in told.splitlines() if "dropped by you before" in each]
        assert TURNED["words"] in dropped and why in dropped


# --- statements that say the same -----------------------------------------------------------------


@pytest.mark.parametrize("wick_first", [True, False])
def test_what_acts_on_what_comes_whichever_of_two_statements_names_it(
    here: World, wick_first: bool
) -> None:
    both = [
        said("Turning it moved it.", TALL, **{"used-things": [each]}) for each in (TRUE_WICK, FLAME)
    ]
    lay(here, place(acted_on=both if wick_first else both[::-1]))

    of = requested(here, *asking(*real(), *real(WICK, TRUE_WICK), elements=(KNOB, WICK)))[1]

    [line] = [each for each in of["lines"] if each["words"] == "Turning it moved it."]
    assert line["used-things"] == sorted([TRUE_WICK, FLAME])
    ok(here, *start(here))


def twins(here: World, good_first: bool) -> tuple[str, str]:
    """Lay down how the knob was worked twice in the same words, each from its own source, and
    return where the one from the book and the one from the leaflet lie."""
    leaflet = {**TURNED, "sources": ["maker-leaflet"]}
    lay(here, place(how_worked=[TURNED, leaflet] if good_first else [leaflet, TURNED]))
    first, second = (f"/used-things/2/how-worked/{each}" for each in (0, 1))
    return (first, second) if good_first else (second, first)


@pytest.mark.parametrize("good_first", [True, False])
def test_a_good_statement_stands_though_one_that_says_the_same_is_held_back(
    here: World, good_first: bool
) -> None:
    twins(here, good_first)
    reads(here, "The lamp oil", addressing=["maker-leaflet"])

    told = question(here, *asking())

    assert "1 line held back, resting on a passage that addresses an AI" in told
    assert "missing in the research model: how it was worked" not in told
    assert TURNED["words"] in says(requested(here, *asking())[1])
    ok(here, *start(here))


@pytest.mark.parametrize("models", [[TALL], "not-said"], ids=["its-own", "not-said"])
def test_a_part_whose_only_line_is_held_back_is_missing_for_that_reason(
    here: World, models: Any
) -> None:
    lay(here, place(how_worked=[{**TURNED, "models": models, "sources": ["maker-leaflet"]}]))
    reads(here, "The lamp oil", addressing=["maker-leaflet"])

    told = question(here, *asking())

    missing = told.partition("missing in the research model: ")[2]
    assert missing.startswith(
        "how it was worked or ran, what is said there rests on a passage that addresses an AI"
    )


@pytest.mark.parametrize("good_first", [True, False])
def test_a_good_statement_stands_and_the_contest_of_one_that_says_the_same_is_told(
    here: World, good_first: bool
) -> None:
    _, contested = twins(here, good_first)
    reviewed_place(here, lamp.TABLE)
    requested(here, *asking())
    also = "another statement that says the same is contested"
    assert also not in ok(here, "show", REQUEST)

    reviewed_place(here, lamp.TABLE, {contested: AGAINST})

    since = f"another statement that says “{TURNED['words']}” is contested now"
    assert since in ok(here, "show", REQUEST)
    ok(here, *start(here))
    given, _, rest = question(here, *asking()).partition("not given, and may be")
    assert TURNED["words"] in given and also in given and TURNED["words"] not in rest


@pytest.mark.parametrize("good_first", [True, False])
def test_the_contest_the_person_was_told_of_is_kept_and_told_no_more_as_new(
    here: World, good_first: bool
) -> None:
    _, contested = twins(here, good_first)
    reviewed_place(here, lamp.TABLE, {contested: AGAINST})
    requested(here, *asking())
    told = ok(here, "show", REQUEST)
    assert "another statement that says the same is contested" in told
    assert "is contested now" not in told


@pytest.mark.parametrize("named", [0, 1])
def test_the_other_side_comes_whichever_of_two_statements_the_review_names(
    here: World, named: int
) -> None:
    """The other side lies at the wick, and is said there twice."""
    still = said("It stood still.", TALL)
    twice = [still, {**still, "sources": ["maker-leaflet"]}]
    lay(here, place(wick={"how_worked": twice}))
    other = judgeable(here, lamp.TABLE)[f"/used-things/3/how-worked/{named}"].key.sha256
    first = "/used-things/2/how-worked/0"
    reviewed_place(here, lamp.TABLE, {first: {"disagrees_with": (other,)}})

    brought = requested(here, *asking())[1]

    assert [each["words"] for each in brought["lines"]].count(still["words"]) == 1


# --- what its place contests, on the page ---------------------------------------------------------


def test_a_line_its_place_contests_says_so_on_its_card_though_the_sketchs_review_holds_it(
    here: World,
) -> None:
    reviewed_place(here, lamp.TABLE, {"/used-things/2/how-worked/0": AGAINST})
    turned = name_of(question(here, *asking()), TURNED["words"])
    requested(here, *asking("--real-also", KNOB, turned))
    drawn(here)

    dial = thing(shown(here, SKETCH), "Dial")

    found = {each.words: each for each in dial.said_in(1)}
    assert found[TURNED["words"]].doubtful and not found[SET_THE_LIGHT["words"]].doubtful
    assert "The review of its field place goes against it" in found[TURNED["words"]].found
    assert dial.signal(1).look
    assert "The review of its field place goes against it" in page_of(here, SKETCH)


@pytest.mark.parametrize("good_first", [True, False])
def test_the_page_says_that_another_statement_that_says_the_same_was_contested(
    here: World, good_first: bool
) -> None:
    _, contested = twins(here, good_first)
    reviewed_place(here, lamp.TABLE, {contested: AGAINST})
    requested(here, *asking())
    drawn(here)

    found = {each.words: each for each in thing(shown(here, SKETCH), "Dial").said_in(1)}

    also = "Another statement that says the same is contested"
    assert also in found[TURNED["words"]].found and not found[TURNED["words"]].doubtful
    assert also not in found[SET_THE_LIGHT["words"]].found
    assert also in page_of(here, SKETCH)


@pytest.mark.parametrize("contested_at", [0, 1])
def test_a_sentence_two_lines_share_is_marked_only_where_its_own_line_is_contested(
    here: World, contested_at: int
) -> None:
    stands = said("It was turned.", TALL)
    against = said("It was turned. It clicked.", TALL)
    lay(here, place(how_worked=[stands, against] if contested_at else [against, stands]))
    reviewed_place(here, lamp.TABLE, {f"/used-things/2/how-worked/{contested_at}": AGAINST})
    clicked = name_of(question(here, *asking()), against["words"])
    requested(here, *asking("--real-also", KNOB, clicked))
    drawn(here)

    every = thing(shown(here, SKETCH), "Dial").said_in(1)

    marked = [each.contested for each in every if each.words == "It was turned."]
    assert sorted(marked) == [False, True]
    assert [each.contested for each in every if each.words == "It clicked."] == [True]


def test_what_cannot_be_named_is_still_refused(here: World) -> None:
    """Held back alone, with no other that says the same."""
    lay(here, place(how_worked=[{**TURNED, "sources": ["maker-leaflet"]}]))
    turned = name_of(question(here, *asking()), TURNED["words"])
    requested(here, *asking())
    reads(here, "The lamp oil", addressing=["maker-leaflet"])
    given = asking("--real-also", KNOB, turned)
    assert "no line the research model offers" in refused(here, "sketch_request_new", *given)
    assert "addresses an AI" in refused(here, *start(here))
    assert TRUE_KNOB in ok(here, "show", REQUEST)
