"""How sure each line is that a sketch request of product-development brings of a real thing
(DEC-016 point 2, DEC-017 points 3 and 5): said beside it in the question and kept for the sketcher,
for a statement and for what was marked as not found; what the person left out of a part, beside the
lines of that part, in the guide's words and never the review's; how many of the lines no reviewer
judged, said once; and a start, refused once a statement the link keeps became contested, and not
for one that was contested as it was let through."""

from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_brings import (
    AGAIN,
    ORDER,
    SKETCH,
    asked,
    brought,
    brought_file,
    cafe,
    name_of,
    requested,
    says,
    starts,
)
from tests.product_development_field_place import LEVER, PLACE, lay
from tests.product_development_models import FAEMA, GAGGIA, MOVED, side
from tests.product_development_place_review import judgeable, reviewed
from tests.product_development_world import DECIDED, World, kept, ok, write
from tests.test_product_development_sketch_brought import saves
from tests.test_product_development_takes_after import HALL, NOTE, TURN, WHEEL, errors, links
from tests.test_product_development_takes_after import kept as links_kept
from tests.test_product_development_takes_after_looks import listed

REVIEWS = pd.LIB["field_place_reviews"]

WHEEL_LEVER = f"{WHEEL}:{LEVER}"
WHEEL_MOVED = f"{WHEEL}:{MOVED}"
PULLED = "It was pulled down, and a spring drove it back up."
HELD = "It was held down, then pushed up by hand."
FLEW = "Let go too early, it flew up."
TURNED = "A switch was turned."
LEFT_OUT = "The barista counted to four before letting go."
THEIR_WHY = "Nobody draws the barista"

#: Why the review goes against a statement, in its own words, which nobody here is shown.
AGAINST_IT = "The manual has it held for longer"


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    return cafe(tmp_path, monkeypatch)


def review(
    here: World,
    *contested: str,
    place: str = PLACE,
    found: Mapping[int | None, Mapping[str, Any]] | None = None,
) -> None:
    """Lay down a review of `place` that goes against each statement whose words are among
    `contested`, and holds every other, with what it `found` of each thing otherwise."""
    said = {at: each.words for at, each in judgeable(here, place).items()}
    assert set(contested) <= set(said.values())
    against = {
        at: {"verdict": "contradicted", "why": AGAINST_IT}
        for at, words in said.items()
        if words in contested
    }
    reviewed(here, place, against, found)


def leaves_out(here: World, part: str, *words: str, number: int = 1) -> None:
    """Have the person leave `words` out of the `part` of the thing `number` of the barista's
    side."""
    place = side()
    place["used-things"][number - 1]["left-out"] = [
        {**{"part": part, "words": each, "why": THEIR_WHY}, **_word()} for each in words
    ]
    lay(here, place)


def _word() -> dict[str, str]:
    return {"by": pd.PERSON, "at": "2027-01-02T10:00:00+01:00"}


# --- how sure each line is ------------------------------------------------------------------------


def test_each_line_says_how_sure_it_is_in_the_question_and_in_the_file(here: World) -> None:
    links(here, WHEEL, LEVER)
    # The review read two passages fewer than it was given for the lever.
    passages = len(here.read(f"{pd.LOCATION}/products/cafe/evidence.yaml")["records"])
    review(here, found={1: {"read": passages - 2}})
    said = says(here)
    pulled = name_of(said, PULLED)
    assert said[pulled].endswith("on one site; 2 passages not read)")
    lines = ("--brings", WHEEL_LEVER, pulled, "showed-effect", "worked-6")
    question = asked(here, *lines)
    assert "on one site; 2 passages not read)" in question
    assert (
        "what showed the effect: not found in what research kept (reviewed; 2 passages not read)"
        in question
    )
    assert 'asked "How fast does it answer?": not written yet' in question
    requested(here, *lines)
    first, second, third = brought(here)[0]["lines"]
    assert first["sure"] == {"state": "sites", "sites": 1, "unread": 2}
    assert second["sure"] == {"state": "held", "unread": 2}
    assert "sure" not in third, "no review judges a question nothing was written of"
    assert errors(here) == []
    told = ok(here, "show", ORDER)
    assert "on one site; 2 passages not read" in told
    assert "not found in what research kept (reviewed; 2 passages not read)" in told


def test_a_dance_says_how_sure_it_is_alike(here: World) -> None:
    links(here, NOTE, TURN)
    review(here, place=HALL)
    [name] = says(here, elements=[NOTE])
    lines = ("--brings", f"{NOTE}:{TURN}", name)
    assert "on one site)" in asked(here, *lines, elements=[NOTE])
    requested(here, *lines, elements=[NOTE])
    assert brought(here)[0]["lines"][0]["sure"] == {"state": "sites", "sites": 1}


def test_a_mark_the_review_goes_against_says_so_beside_not_found(here: World) -> None:
    links(here, WHEEL, LEVER)
    [mark] = [at for at, each in judgeable(here, PLACE).items() if at.endswith("0/showed-effect")]
    reviewed(here, PLACE, {mark: {"verdict": "contradicted"}})
    question = asked(here, "--brings", WHEEL_LEVER, "showed-effect")
    assert "what showed the effect: not found in what research kept (contested)" in question


def test_marks_of_several_models_are_as_sure_as_the_least_sure(here: World) -> None:
    """The Gaggia's has a verdict and the Faema's, where nothing says what went wrong, none."""
    place = side()
    marks = [{"mark": "not-found", "models": [each]} for each in (GAGGIA, FAEMA)]
    place["used-things"][5]["went-wrong"] = marks
    lay(here, place)
    links(here, WHEEL, MOVED, "--models", GAGGIA, FAEMA)
    at = [each for each in judgeable(here, PLACE) if each.startswith("/used-things/5/went-wrong")]
    reviewed(here, PLACE, {at[1]: {"verdict": "not-judged"}})
    question = asked(here, "--brings", WHEEL_MOVED, "went-wrong")
    assert "what went wrong: not found in what research kept (not reviewed)" in question


# --- how many no reviewer judged ------------------------------------------------------------------


def judged(question: str) -> str:
    told = re.findall(r"\w+ reviewer judged .*? judged\b", question)
    assert len(told) == 1, question
    return told[0]


def test_the_question_says_once_how_many_of_the_lines_no_reviewer_judged(here: World) -> None:
    links(here, WHEEL, LEVER)
    links(here, NOTE, TURN)
    both = [WHEEL, NOTE]
    said = says(here, elements=both)
    pulled, flew = name_of(said, PULLED), name_of(said, FLEW)
    turn = name_of(said, "which way to go")
    lever = ("--brings", WHEEL_LEVER, pulled, flew, "worked-6")
    lines = (*lever, "--brings", f"{NOTE}:{TURN}", turn)
    none = judged(asked(here, *lines, elements=both))
    assert none == "no reviewer judged any of the 3 lines that can be judged"
    review(here)
    some = judged(asked(here, *lines, elements=both))
    assert some == "no reviewer judged 1 of the 3 lines that can be judged"
    requested(here, *lines, elements=both)
    assert judged(ok(here, "show", ORDER)) == some
    review(here, place=HALL)
    every = judged(asked(here, *lines, elements=both))
    assert every == "a reviewer judged each of the 3 lines that can be judged"


def test_the_persons_line_alone_has_nothing_to_judge(here: World) -> None:
    links(here, WHEEL, LEVER)
    assert "reviewer judged" not in asked(here, "--brings", WHEEL_LEVER)


def test_a_request_of_before_any_review_still_says_that_none_judged_it(here: World) -> None:
    """Its file says nothing of how sure a line is."""
    links(here, WHEEL, LEVER)
    requested(here, "--brings", WHEEL_LEVER, name_of(says(here), PULLED))
    file = kept(here, brought_file())
    file["takes-after"][0]["lines"][0].pop("sure", None)
    write(here.root, brought_file(), file)
    review(here)
    told = ok(here, "show", ORDER)
    assert judged(told) == "no reviewer judged the one line that can be judged"
    assert errors(here) == []
    assert starts(here).code == 0


# --- what was left out ----------------------------------------------------------------------------


def test_what_was_left_out_of_a_part_stands_beside_it_in_the_guides_words(here: World) -> None:
    leaves_out(here, "how-worked", LEFT_OUT)
    claims = "A count of four is never told of"
    missing = REVIEWS.FoundLeftOut(1, "how-worked", None, claims, True, claims, (1,))
    review(here, HELD, found={1: {"left_out": (missing,)}})
    links(here, WHEEL, LEVER)
    said = says(here)
    pulled, held, flew = (name_of(said, each) for each in (PULLED, HELD, FLEW))
    lines = ("--brings", WHEEL_LEVER, pulled, held, flew)
    question = asked(here, *lines)
    left = f'; how it was worked or ran, left out, though it would mislead: "{LEFT_OUT}"; '
    assert question.count(LEFT_OUT) == question.count(left) == 1
    in_order = [question.index(each) for each in (PULLED, HELD, LEFT_OUT, FLEW)]
    assert in_order == sorted(in_order), "after the last line of its part"
    requested(here, *lines)
    assert brought(here)[0]["lines"][2] == {"part": "how-worked", "left-out": LEFT_OUT}
    assert errors(here) == []
    whole = (here.root / brought_file()).read_text(encoding="utf-8")
    for never in (THEIR_WHY, claims, AGAINST_IT):
        assert never not in question and never not in whole
    shown = f'how it was worked or ran, "{LEFT_OUT}" (left out, though it would mislead)'
    assert f"- {shown}\n" in ok(here, "show", ORDER)


def test_what_was_left_out_comes_with_a_question_its_part_would_answer_and_no_other(
    here: World,
) -> None:
    leaves_out(here, "how-worked", LEFT_OUT)
    links(here, WHEEL, LEVER)
    flew = name_of(says(here), FLEW)
    assert LEFT_OUT not in asked(here, "--brings", WHEEL_LEVER, flew)
    assert LEFT_OUT in asked(here, "--brings", WHEEL_LEVER, flew, "worked-6")


def test_what_was_left_out_at_a_piece_names_the_piece(here: World) -> None:
    leaves_out(here, "how-worked", LEFT_OUT, number=6)
    pressing = f"{PLACE}--ut-005"
    links(here, WHEEL, pressing)
    lines = ("--brings", f"{WHEEL}:{pressing}", name_of(says(here), "A long lever was pulled"))
    assert (
        "how it was worked or ran, of What the barista moved, left out, though it would mislead"
        in asked(here, *lines)
    )
    requested(here, *lines)
    left = brought(here)[0]["lines"][1]
    assert (left["used-thing"], left["name"]) == (MOVED, "What the barista moved")
    assert errors(here) == []


def test_a_sketch_drawn_again_brings_what_is_left_out_by_then(here: World) -> None:
    leaves_out(here, "how-worked", LEFT_OUT)
    links(here, WHEEL, LEVER)
    requested(here, "--brings", WHEEL_LEVER, name_of(says(here), PULLED))
    assert starts(here).code == 0
    saves(here, "read-takes-after: true")
    other = "The spring was wound each morning."
    leaves_out(here, "how-worked", other)
    again = ("--version", "1", "--slug", "again", "--asks", "Make it larger", DECIDED)
    ok(here, "sketch_request_redraw", SKETCH, *again)
    lines = brought(here, AGAIN)[0]["lines"]
    assert [each.get("words") or each.get("left-out") for each in lines] == [PULLED, other]


# --- a start --------------------------------------------------------------------------------------


@pytest.mark.parametrize("became", [PULLED, FLEW], ids=["a line it brings", "one it leaves out"])
def test_a_start_is_refused_once_a_statement_the_link_keeps_became_contested(
    here: World, became: str
) -> None:
    links(here, WHEEL, LEVER)
    requested(here, "--brings", WHEEL_LEVER, name_of(says(here), PULLED))
    review(here, became)
    done = starts(here)
    assert done.code == 1
    assert f"`{WHEEL_LEVER}` needs a look: what the field says of `{LEVER}` is contested" in (
        done.err
    )
    assert f'"{became}"' in done.err
    assert "Withdraw it, `pkit product sketch request withdraw" in done.err


def test_a_start_goes_on_with_a_line_that_was_contested_as_it_was_let_through(here: World) -> None:
    review(here, PULLED)
    links(here, WHEEL, LEVER)
    lines = ("--brings", WHEEL_LEVER, name_of(says(here), PULLED))
    assert "contested)" in asked(here, *lines)
    requested(here, *lines)
    assert brought(here)[0]["lines"][0]["sure"] == {"state": "contested"}
    assert starts(here).code == 0


def test_a_contested_statement_of_another_model_is_known_once_it_was_let_through(
    here: World,
) -> None:
    """The link is compared by it only from then on, and the person read then that it is
    contested."""
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    review(here, TURNED)
    assert listed(here) == {}
    lines = ("--brings", WHEEL_MOVED, f"worked-2={name_of(says(here), TURNED)}")
    assert "(Faema E61, another model; contested)" in asked(here, *lines)
    requested(here, *lines)
    assert [each["words"] for each in links_kept(here)[0]["contested"]] == [TURNED]
    assert starts(here).code == 0
    assert listed(here) == {}


def test_a_statement_of_another_model_that_became_contested_since_refuses_the_start(
    here: World,
) -> None:
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    requested(here, "--brings", WHEEL_MOVED, f"worked-2={name_of(says(here), TURNED)}")
    review(here, TURNED)
    assert f'"{TURNED}" (of: Faema E61) (contested)' in starts(here).err
    assert list(listed(here)) == [WHEEL_MOVED]


def test_neither_a_link_nor_a_request_asks_where_a_place_has_no_review(here: World) -> None:
    links(here, WHEEL, LEVER)
    requested(here, "--brings", WHEEL_LEVER, name_of(says(here), PULLED))
    assert listed(here) == {}
    assert starts(here).code == 0
