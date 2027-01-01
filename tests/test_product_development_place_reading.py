"""product-development's reading of what research quoted for a field place (DEC-017 point 1),
through its command, `research read-passages` with `--place`: which things of the place it is made
for, what the fact reviewer is told of them, which is never what the place's draft says, what it is
asked, and that two things of one name share no reading. The place is a corner where coats were
mended. No agent reads here: a stand-in answers the looking run
(`tests/product_development_viewer.py`)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_reading import (
    FOLDER,
    PRODUCT,
    READ,
    ROOM,
    an_answer,
    decided,
    in_file,
    keep,
    limited,
    nothing_said,
    printed,
    quoted_for,
    read,
    read_on,
    said,
)
from tests.product_development_viewer import Viewer
from tests.product_development_world import DECIDED, World, check_findings, ok

asking, places = pd.LIB["fact_questions"], pd.LIB["field_places"]
judging, told_apart = pd.LIB["fact_judging"], pd.LIB["fact_things"]

PLACE = f"{PRODUCT}--fp-001-mending-corner"
OTHER = f"{PRODUCT}--fp-002-the-gate"
NAME = "The mending corner"

PASSAGES = {
    "sewing-book": "Push the needle with the thimble. A worn thimble lets the needle through.",
    "letter": "Mother mended by the window, and the coats came to her on a Monday.",
    "shop-list": "Two reels of grey thread and a card of buttons.",
}

#: What is given of two things of the place, and its account.
THIMBLE = ("--thing", "Thimble", "a small cap for the finger", "worked")
COAT = ("--thing", "Old coat", "a garment", "neither")
AT = ("--place", PLACE)


def statement(words: str) -> dict[str, Any]:
    return {"words": words, "sources": ["sewing-book"]}


def draft(**said: str) -> dict[str, Any]:
    """A draft of the corner, what it claims taken from `said`, by the part it stands in."""

    def claim(part: str) -> list[dict[str, Any]]:
        return [statement(said.get(part, f"Claimed of {part}."))]

    return {
        "name": NAME,
        "account": {
            "purpose": claim("purpose"),
            "steps": [{"statements": claim("steps"), "used-things": ["Thimble"]}],
            "received": claim("received"),
        },
        "used-things": [
            {"name": "Thimble", "purpose": claim("thimble"), "went-wrong": claim("went-wrong")},
            {"name": "Old coat", "how-worked": claim("coat")},
        ],
        "questions": [
            {"question": "Who cut the thread?", "guess": {"words": "A child", "why": "It was easy"}}
        ],
    }


@pytest.fixture
def reviewer() -> Viewer:
    return Viewer(nothing_said)


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reviewer: Viewer) -> World:
    """A product with three passages, and a draft of the corner that waits for the person's yes."""
    world = quoted_for(tmp_path / "repo", monkeypatch, reviewer)
    keep(world, PASSAGES)
    drafted(world, draft())
    return world


def drafted(here: World, document: dict[str, Any], *target: str) -> None:
    words = target or (PRODUCT, "--slug", "mending-corner")
    ok(here, "place_draft", *words, given=json.dumps(document))


def written(here: World) -> None:
    ok(here, "place_write", "--unreviewed", PLACE, DECIDED)


def readings(here: World) -> dict[str, dict[str, Any]]:
    files = (here.root / FOLDER / "readings").glob("*.yaml")
    held = [here.read(path.relative_to(here.root).as_posix()) for path in files]
    return {each["name"]: each for each in held}


# --- what is read for, and what the reviewer is told ----------------------------------------------


@pytest.mark.parametrize("is_kept", [False, True], ids=["drafted", "kept"])
def test_a_places_things_and_its_account_are_read_for(
    here: World, reviewer: Viewer, is_kept: bool
) -> None:
    if is_kept:
        written(here)
    lost = an_answer(
        "sewing-book", "A worn thimble lets the needle through", thing=2, question="part-4"
    )
    came = an_answer("letter", "the coats came to her", question="account-2")
    reviewer.answer = lambda handed: said(handed, lost, came)
    told = read(here, *AT, "--account", *THIMBLE, *COAT)
    assert "Read 3 of the 3 passages" in told and "not read for yet" not in told
    held = readings(here)
    assert {name: set(each["questions"]) for name, each in held.items()} == {
        NAME: {"runs", "account"},
        "Thimble": {"worked", "part"},
        "Old coat": {"neither", "part"},
    }
    assert held["Thimble"]["what"] == "a small cap for the finger"
    assert "purpose" not in held["Thimble"]
    assert [each["question"] for each in held["Thimble"]["answers"]] == ["part-4"]
    assert [each["question"] for each in held[NAME]["answers"]] == ["account-2"]
    assert check_findings(here) == []


def test_the_brief_holds_each_things_kind_and_no_word_of_the_draft(
    here: World, reviewer: Viewer
) -> None:
    """Two drafts that say otherwise in every statement are told to the reviewer alike."""
    claims = {
        part: f"Zanzibar {part} quickly."
        for part in ("purpose", "steps", "received", "thimble", "went-wrong", "coat")
    }
    read(here, *AT, "--account", *THIMBLE, *COAT)
    [first] = reviewer.handed
    for path in (here.root / FOLDER / "readings").glob("*.yaml"):
        path.unlink()
    drafted(here, draft(**claims))
    read(here, *AT, "--account", *THIMBLE, *COAT)
    second = reviewer.handed[-1]
    assert second.brief == first.brief
    assert "2. Thimble. What it is: a small cap for the finger\n" in first.brief
    assert "3. Old coat. What it is: a garment\n" in first.brief
    assert f"1. {NAME}. What it is: {told_apart.A_PLACE}\n" in first.brief
    assert "What it is for:" not in first.brief
    given = first.brief + first.files["passages.txt"].decode("utf-8")
    assert not any(word in given for word in ("Claimed of", "Who cut the thread", "A child"))


def test_a_place_is_asked_its_own_parts_and_only_what_was_asked_is_named_as_open(
    here: World, reviewer: Viewer
) -> None:
    told = read(here, *AT, "--account", *COAT)
    brief = reviewer.handed[0].brief
    skill = asking.by_kind()
    asked = {
        NAME: (*skill["runs"], *asking.OF_PLACE["account"].values()),
        "Old coat": (*skill["neither"], *asking.OF_PLACE["part"].values()),
    }
    assert all(words in brief for of_one in asked.values() for words in of_one)
    for name, questions in asked.items():
        [line] = [each for each in told.splitlines() if each.startswith(f"`{name}`:")]
        assert line.endswith(f"No answer yet to: {' '.join(questions)}")
    assert not any(words in brief + told for words in skill["worked"])


def test_an_answer_to_a_part_nobody_asked_about_is_dropped(here: World, reviewer: Viewer) -> None:
    quote = "A worn thimble lets the needle through"
    reviewer.answer = lambda handed: said(
        handed, an_answer("sewing-book", quote, question="part-4")
    )
    told = read(here, "--thing", "needle", "draws the thread", "worked")
    assert "Dropped 1 answer" in told and readings(here)["needle"]["answers"] == []


def test_the_places_own_parts_are_those_the_skills_questions_leave_out() -> None:
    account = (places.PURPOSE, places.STEPS, places.RECEIVED, places.PASSED_ON)
    asked = {own: tuple(parts) for own, parts in asking.OF_PLACE.items()}
    assert asked == {
        "part": tuple(each for each in places.THING_PARTS if each != places.HOW_WORKED),
        "account": tuple(each for each in account if each != places.STEPS),
    }


def test_a_thing_read_for_a_sketch_is_read_once_more_for_the_places_parts_alone(
    here: World, reviewer: Viewer
) -> None:
    read(here, "--thing", "Thimble", "pushes the needle", "worked")
    asked = here.run(READ, PRODUCT, *AT, *THIMBLE)
    # Nothing tells whether the two are one thing, so that is said before the yes.
    assert asked.code == 3 and "`Thimble` was read for before, told another way" in asked.out
    read(here, *AT, *THIMBLE)
    brief = reviewer.handed[-1].brief
    assert "`part-1`" in brief and "`worked-1`" not in brief and "pushes the needle" not in brief
    held = readings(here)["Thimble"]
    assert (held["purpose"], held["what"]) == ("pushes the needle", "a small cap for the finger")
    assert ok(here, READ, PRODUCT).startswith("`Thimble`, pushes the needle: part, worked; ")


def test_a_sketch_of_a_thing_read_for_a_place_alone_is_judged_by_what_the_thing_is() -> None:
    meant = judging.Meant("Thimble", None, "a small cap for the finger", ("el-001",), None)
    file = "\n".join(judging.answered([meant], [], "Drawn as"))
    assert "    What it is: a small cap for the finger\n" in file and "for: " not in file


# --- two things of one name -----------------------------------------------------------------------


def at_the_gate(here: World) -> None:
    """A second place, drafted, which holds another thing named as one of the first."""
    written(here)
    gate = {"name": "The gate", "used-things": [{"name": "Thimble"}]}
    drafted(here, gate, PRODUCT, "--slug", "the-gate")


def test_two_things_of_one_name_at_two_places_share_no_reading(
    here: World, reviewer: Viewer
) -> None:
    at_the_gate(here)
    read(here, *AT, *THIMBLE)
    before = readings(here)
    runs = len(reviewer.handed)
    gate = ("--place", OTHER)
    done = decided(here, *gate, "--thing", "Thimble", "an iron ring on a rope's end", "neither")
    assert done.code == 1
    assert '"a small cap for the finger"' in done.err and "a name of its own" in done.err
    assert len(reviewer.handed) == runs and readings(here) == before

    # Said to be the same thing, it shares the one there is.
    same = ("--thing", "thimble", "A small cap  for the finger", "worked")
    assert "Nothing is left to read" in read(here, *gate, *same)


@pytest.mark.parametrize("kept", [True, False], ids=["kept", "drafted"])
def test_that_two_places_of_one_name_share_the_reading_of_their_accounts_is_said(
    here: World, kept: bool
) -> None:
    if kept:
        written(here)
    gate = {"name": NAME.upper(), "used-things": [{"name": "Oil can"}]}
    drafted(here, gate, PRODUCT, "--slug", "the-gate")
    second = OTHER if kept else OTHER.replace("fp-002", "fp-001")
    shared = "their accounts share one reading"
    first = read(here, *AT, "--account")
    assert f"too: `{second}`." in first and shared in first
    # Whoever asks for the other's alone hears it as well, and pays for no second reading.
    told = read(here, "--place", second, "--account")
    assert "Nothing is left to read" in told and f"too: `{PLACE}`." in told and shared in told


# --- what is left ---------------------------------------------------------------------------------


def test_a_run_that_gave_as_many_answers_as_one_may_is_read_again_in_smaller_shares(
    here: World, reviewer: Viewer, monkeypatch: pytest.MonkeyPatch
) -> None:
    limited(monkeypatch, answers=1, share_again=ROOM)
    many = {f"page-{at:02d}": f"Of the {at}. coat. " + "Words of it. " * 20 for at in range(12)}
    keep(here, {**PASSAGES, **many})
    filled = an_answer("sewing-book", "Push the needle with the thimble", question="part-1")
    whole = {*PASSAGES, *many}
    reviewer.answer = lambda handed: (
        said(handed, filled) if set(in_file(handed)) == whole else said(handed)
    )
    first, last = read_on(here, *AT, *THIMBLE)
    assert "To read in smaller files, 15 passages" in first
    assert printed(first)[1:-1] == [*THIMBLE, *AT]
    shares = [set(in_file(each)) for each in reviewer.handed[1:]]
    assert len(shares) >= 3 and all(share < whole for share in shares)
    assert sorted(slug for share in shares for slug in share) == sorted(whole)
    assert "Read 15 of the 15 passages." in last
    # What the full run did answer stands.
    assert [each["question"] for each in readings(here)["Thimble"]["answers"]] == ["part-1"]


def test_it_says_which_of_the_place_was_not_read_for_yet(here: World) -> None:
    told = read(here, *AT, *THIMBLE)
    assert f"Of `{PLACE}`, not read for yet: `Old coat`, its account, `--account`." in told
    assert "`Old coat`, its account" in ok(here, READ, PRODUCT, *AT)
    # Of a kept place, a draft has only what it writes read for.
    written(here)
    drafted(
        here,
        {"used-things": [{"number": 2, "went-wrong": [statement("It tore.")]}, {"name": "Chalk"}]},
        PLACE,
    )
    assert "not read for yet: `Old coat`, `Chalk`." in ok(here, READ, PRODUCT, *AT)
    assert "not read for yet" not in read(
        here, *AT, *COAT, "--thing", "Chalk", "a stick that leaves a mark", "worked"
    )


@pytest.mark.parametrize(
    ("given", "why"),
    [
        ((*AT, "--thing", "Ladle", "a tool", "worked"), "`Ladle` is no used thing"),
        (("--account", *COAT), "name the place with `--place`"),
        (("--place", f"{PRODUCT}--fp-009-nowhere", *COAT), "fp-009-nowhere"),
        (("--place", "fair--fp-001-mending-corner", *COAT), "no field place of `cafe`"),
        ((*AT, "--thing", "Old coat", "a garment " * 9, "neither"), "80 is the most"),
        ((*AT, *COAT, "--thing", "old COAT", "a garment", "worked"), "given twice"),
        ((*AT, "--account", *COAT * 6), "6 real things at the most"),
    ],
    ids=["no-thing", "no-place", "unknown", "other-product", "too-long", "twice", "too-many"],
)
def test_what_is_no_question_of_the_place_is_refused_before_any_run(
    here: World, reviewer: Viewer, given: tuple[str, ...], why: str
) -> None:
    done = decided(here, *given)
    assert done.code == 1 and why in done.err
    assert reviewer.handed == []


def test_nothing_is_read_for_a_place_set_aside(here: World, reviewer: Viewer) -> None:
    written(here)
    ok(here, "place_set_aside", "--unreviewed", PLACE, "--why", "It was a shop.", DECIDED)
    done = decided(here, *AT, *COAT)
    assert done.code == 1 and "is set aside" in done.err and reviewer.handed == []
