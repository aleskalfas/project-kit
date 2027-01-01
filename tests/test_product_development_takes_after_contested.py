"""When what an element takes after needs a look since a review goes against a statement it keeps
(product-development DEC-016 point 4, DEC-017 point 3): told alike by the status, the check and
`show`, with the statement and how sure it is; never for one that was contested as the person left
the link, which the link records; nor for one of a model it does not mean, nor one that only moved
to a piece; until they answer, and only on what they were shown."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_brings import cafe
from tests.product_development_field_place import LEVER, PLACE, PLACE_FILE, lay
from tests.product_development_models import (
    FAEMA,
    GAGGIA,
    MOVED,
    MUSEUM,
    PRESSING,
    TILL,
    marked,
    said_of,
    side,
)
from tests.product_development_place_review import judgeable, reviewed
from tests.product_development_world import DECIDED, World, ok, write
from tests.test_product_development_takes_after import (
    FILE,
    FILE_ID,
    HALL,
    MEND,
    NOTE,
    POCKET,
    PULL,
    TURN,
    WHEEL,
    WHY,
    errors,
    in_part,
    kept,
    links,
    written,
)
from tests.test_product_development_takes_after_looks import confirms, listed, why_listed
from tests.test_product_development_takes_after_reworded import STAYS

WHEEL_LEVER = f"{WHEEL}:{LEVER}"
WHEEL_MOVED = f"{WHEEL}:{MOVED}"
WHEEL_PRESSING = f"{WHEEL}:{PRESSING}"

PULLED = "It was pulled down, and a spring drove it back up."
HELD = "It was held down, then pushed up by hand."
FLEW = "Let go too early, it flew up."


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The café with its models and its places, a hall, and two elements."""
    return cafe(tmp_path, monkeypatch)


def review(here: World, *contested: str, place: str = PLACE) -> None:
    """Lay down a review of `place` that goes against each statement whose words are among
    `contested`, and holds every other."""
    said = {at: each.words for at, each in judgeable(here, place).items()}
    assert set(contested) <= set(said.values())
    against = {at: {"verdict": "contradicted"} for at, words in said.items() if words in contested}
    reviewed(here, place, against)


def recorded(here: World, link: int = 0) -> list[dict[str, Any]]:
    """What the link records as contested, as its file holds it."""
    return kept(here)[link].get("contested", [])


# --- contested since ------------------------------------------------------------------------------


def test_a_statement_that_became_contested_lists_the_link(here: World) -> None:
    links(here, WHEEL, LEVER)
    review(here)
    assert listed(here) == {}, "a review that holds all asks for nothing"
    review(here, PULLED)
    why = why_listed(here, WHEEL_LEVER)
    assert why == (
        f"what the field says of `{LEVER}` is contested, and was not when you last answered, on "
        f'how it was worked or ran, of Brewing lever: it says "{PULLED}" (holds for: Machines with '
        f"a spring) (which model: not asked yet) (contested)"
    )
    for shown in (WHEEL, FILE_ID):
        assert f"needs a look: {why}" in ok(here, "show", shown)


@pytest.mark.parametrize("number", [1, 2, 3], ids=["a-repair", "a-dance", "a-garment"])
def test_a_thing_of_any_kind_asks_alike(here: World, number: int) -> None:
    thing = (MEND, TURN, POCKET)[number - 1]
    links(here, NOTE, thing)
    [words] = [each.words for each in judgeable(here, HALL).values() if each.thing == number]
    review(here, words, place=HALL)
    assert f'"{words}"' in why_listed(here, f"{NOTE}:{thing}")


def test_a_link_kept_before_the_field_was_reviewed_asks_for_nothing_by_itself(here: World) -> None:
    """One written before a link recorded any of this reads the same: it holds no such key."""
    links(here, WHEEL, LEVER)
    assert "contested" not in kept(here)[0]
    assert listed(here) == {}
    review(here)
    assert listed(here) == {}


def test_a_statement_contested_as_the_link_was_written_asks_for_nothing(here: World) -> None:
    review(here, PULLED)
    links(here, WHEEL, LEVER)
    assert listed(here) == {}
    assert recorded(here) == [
        {
            "used-thing": LEVER,
            "part": "how-worked",
            "words": PULLED,
            "holds-for": "Machines with a spring",
        }
    ]
    assert errors(here) == []
    review(here, PULLED, FLEW)
    why = why_listed(here, WHEEL_LEVER)
    assert f'"{FLEW}"' in why and PULLED not in why


def test_of_two_models_said_alike_only_the_one_contested_then_is_known(here: World) -> None:
    """A part may say the same of two models, each on a source of its own."""
    words = "It was turned by hand."
    gaggia, faema = (
        said_of(words, source, model)
        for source, model in (("gaggia-page", GAGGIA), ("e61-manual", FAEMA))
    )
    in_part(here, "how-worked", gaggia, faema)
    first, second = (at for at, each in judgeable(here, PLACE).items() if each.words == words)
    against = {"verdict": "contradicted"}
    reviewed(here, PLACE, {first: against})
    links(here, WHEEL, LEVER)
    assert listed(here) == {}
    reviewed(here, PLACE, {first: against, second: against})
    assert why_listed(here, WHEEL_LEVER).endswith(f'"{words}" (of: Faema E61) (contested)')


def test_a_statement_of_a_model_not_meant_asks_only_a_link_in_general(here: World) -> None:
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    links(here, NOTE, MOVED)
    review(here, "A switch was turned.")
    assert '"A switch was turned."' in why_listed(here, f"{NOTE}:{MOVED}")


def test_how_the_pieces_worked_together_is_told_by_its_part_alone(here: World) -> None:
    review(here)
    review(here, place=TILL)
    links(here, WHEEL, PRESSING)
    step = "The barista moved a lever or a switch."
    review(here, step)
    why = why_listed(here, WHEEL_PRESSING)
    assert f'on how its pieces worked together, of Pressing the water: it says "{step}"' in why
    assert "The water was pressed" not in why
    confirms(here, WHEEL_PRESSING)
    assert recorded(here) == [{"used-thing": PRESSING, "part": "worked-together"}]
    assert listed(here) == {}
    assert errors(here) == []


def test_a_dropped_link_and_a_retired_element_are_not_listed(here: World) -> None:
    links(here, WHEEL, LEVER)
    links(here, NOTE, LEVER)
    review(here, PULLED)
    assert len(listed(here)) == 2
    ok(here, "element_takes_after_drop", WHEEL, LEVER, *WHY, DECIDED)
    ok(here, "element_retire", NOTE, *WHY, DECIDED)
    assert listed(here) == {}


# --- what moved, and what filled a gap ------------------------------------------------------------


def test_a_contested_statement_that_moved_to_a_piece_asks_for_nothing_there(here: World) -> None:
    flew, leaked = "Let go too early, a lever flew up.", "Its seal leaked."
    review(here, leaked)
    links(here, WHEEL, PRESSING, "--models", MUSEUM)
    went = [
        said_of(flew, "repair-notes", MUSEUM),
        said_of(leaked, "museum-page", MUSEUM),
        marked("not-found", FAEMA),
    ]
    written(here, PLACE, {"used-things": [{"number": 6, "went-wrong": went[:1]}]})
    confirms(here, WHEEL_PRESSING)
    things = [{"number": 5, "went-wrong": "not-found"}, {"number": 6, "went-wrong": went}]
    written(here, PLACE, {"used-things": things})
    review(here, leaked)
    assert listed(here) == {}
    review(here, leaked, flew)
    why = why_listed(here, WHEEL_PRESSING)
    assert f'"{flew}"' in why and leaked not in why


def test_a_statement_that_moved_to_a_piece_and_then_became_contested_asks(here: World) -> None:
    links(here, WHEEL, PRESSING)
    words = said_of("It pressed the water through the coffee.", "lever-manual")
    things = [{"number": 5, "purpose": "not-found"}, {"number": 6, "purpose": [words]}]
    written(here, PLACE, {"used-things": things})
    review(here, words["words"])
    assert f"says of `{MOVED}` is contested" in why_listed(here, WHEEL_PRESSING)


def test_a_gap_filled_by_what_is_contested_asks_for_nothing(here: World) -> None:
    """The person just let it stand. The review judged the place as the write leaves it."""
    links(here, WHEEL, LEVER)
    click = said_of("It went back at once, with a click.", "lever-manual")
    stood = (here.root / PLACE_FILE).read_text(encoding="utf-8")
    place = side()
    place["used-things"][0]["showed-effect"] = [click]
    lay(here, place)
    review(here, click["words"])
    (here.root / PLACE_FILE).write_text(stood, encoding="utf-8")
    in_part(here, "showed-effect", click)
    assert [each["words"] for each in recorded(here)] == [click["words"]]
    assert listed(here) == {}


# --- the person's answer --------------------------------------------------------------------------


def _confirms(here: World) -> str:
    asked = here.run("confirm", WHEEL_LEVER, "--because", "It still goes back")
    confirms(here, WHEEL_LEVER)
    return asked.out


def _changes_the_link(here: World) -> str:
    change = ("element_takes_after_change", WHEEL, LEVER, "--take", "One push", *WHY)
    asked = here.run(*change)
    told = ok(here, *change, DECIDED)
    assert f"- {PULLED}" in told, "told once more where the yes came with the command"
    return asked.out


def _changes_the_element(here: World) -> str:
    change = ("element_change", WHEEL, *STAYS, "--answers", WHEEL_LEVER, *WHY)
    asked = here.run(*change)
    ok(here, *change, DECIDED)
    return asked.out


@pytest.mark.parametrize("answers", [_confirms, _changes_the_link, _changes_the_element])
def test_an_answer_shows_what_is_contested_and_quiets_it(
    here: World, answers: Callable[[World], str]
) -> None:
    links(here, WHEEL, LEVER)
    review(here, PULLED)
    asked = answers(here)
    assert PULLED in asked and "(contested)" in asked
    assert listed(here) == {}
    assert [each["words"] for each in recorded(here)] == [PULLED]
    review(here)
    assert listed(here) == {}, "one no longer contested asks for nothing either"
    ok(here, "element_takes_after_change", WHEEL, LEVER, "--take", PULL + ".", *WHY, DECIDED)
    assert "contested" not in kept(here)[0]


def test_what_the_field_says_otherwise_now_says_how_sure_it_is(here: World) -> None:
    links(here, WHEEL, LEVER)
    pushed = said_of("It was pushed up by hand.", "lever-manual")
    in_part(here, "how-worked", pushed)
    review(here, pushed["words"])
    why = why_listed(here, WHEEL_LEVER)
    assert why.startswith("the field says otherwise")
    assert why.endswith('and now says "It was pushed up by hand." (model not said) (contested)')
    assert "; what the field says" not in why, "what replaced a statement is not one it keeps"
    confirms(here, WHEEL_LEVER)
    assert listed(here) == {}


def test_the_question_for_a_new_link_says_how_sure_each_statement_is(here: World) -> None:
    review(here, PULLED)
    done = here.run("element_takes_after_new", WHEEL, LEVER, "--take", PULL)
    assert done.code == 3
    [pulled] = [line for line in done.out.splitlines() if PULLED in line]
    [held] = [line for line in done.out.splitlines() if HELD in line]
    assert pulled.endswith("(contested)")
    assert held.endswith("(on one site)")


@pytest.mark.parametrize(
    "entry",
    [
        {"used-thing": LEVER, "part": "how-worked"},
        {"used-thing": LEVER, "part": "worked-together", "words": "x"},
        {"used-thing": LEVER, "part": "other-names", "words": "x"},
    ],
)
def test_the_schema_refuses_what_no_answer_records_and_the_file_still_reads(
    here: World, entry: dict[str, str]
) -> None:
    links(here, WHEEL, LEVER)
    data = json.loads(json.dumps(pd.kept(here, FILE)))
    data["links"][0]["contested"] = [entry]
    write(here.root, FILE, data)
    assert ("data", FILE) in [(label, at.partition("#")[0]) for label, at in errors(here)]
    ok(here, "status")
