"""Looking for a second source of a fact one website alone tells (product-development DEC-003 point
5, on what DEC-017 point 5 works out): `pkit product research second-sources` lists such facts where
something of the person's rests on them, be it a lever that is worked or a dance that runs, told by
the question and never by the answer; it starts and writes nothing; what a researcher is given says
nothing of the first source but which website to leave out; and what was looked for again is told so
from its report, and not offered twice."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_brings import ORDER as REQUEST
from tests.product_development_brings import cafe, requested
from tests.product_development_field_place import EVIDENCE, HANDLE, LEVER, PLACE, lay
from tests.product_development_field_place import ORDER as CALLED
from tests.product_development_models import FAEMA, GAGGIA, PRESSING, PUMP, TILL, said_of, side
from tests.product_development_place_review import reviewed
from tests.product_development_viewer import EXPLORATION, FOLDER, PRODUCT, document
from tests.product_development_world import DECIDED, World, kept, ok, snapshot, write
from tests.test_product_development_takes_after import HALL, NOTE, TURN, WHEEL, hall, links

COMMAND = "research_second_sources"
IDS = pd.LIB["ids"]

#: Where the lever's facts lie in the barista's side, and the questions of the skill they answer.
PRESSED, SPRING, BY_HAND, CHAMBER, FLEW = (
    f"/used-things/0/{at}"
    for at in ("purpose/0", "how-worked/0", "how-worked/1", "acted-on/0", "went-wrong/0")
)
LET_GO = "What happens when it is let go"
WRONG = "What goes wrong with it, or while it is used or runs?"
FOR_WHAT = "What is it for?"
RAN = "what was done with it, by whom, and in which order?"

#: The part that looks for all the lever's facts elsewhere, by the questions they answer.
LEVERS_PART = "second-source-fp-001-ut-001-part-1-worked-2-worked-1-part-2-part-4-steps-1"


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The café, each passage of its research read on a website of its own."""
    world = cafe(tmp_path, monkeypatch)
    evidence = world.read(EVIDENCE)
    for record in evidence["records"]:
        record["source_url"] = f"https://www.{record['id']}.example/old/secret-page"
    write(world.root, EVIDENCE, evidence)
    return world


@pytest.fixture
def checked(here: World) -> World:
    """The same, what is written of its lever checked, and an element that takes after that."""
    check_the_lever(here)
    links(here, WHEEL, LEVER)
    return here


def check_the_lever(here: World, **verdicts: Any) -> None:
    answers = {SPRING: ("worked-2",), BY_HAND: ("worked-1", "worked-2")}
    otherwise = {at: {"questions": questions} for at, questions in answers.items()}
    reviewed(here, PLACE, {**otherwise, **verdicts})


def told(here: World, *argv: str) -> str:
    """What the command says, which writes nothing."""
    before = snapshot(here.root)
    out = ok(here, COMMAND, PRODUCT, *argv)
    assert snapshot(here.root) == before
    return out


def given(here: World, *argv: str) -> list[str]:
    """What the researchers are given, a text for each."""
    found: list[list[str]] = []
    for line in told(here, "--words", *argv).splitlines():
        if line.startswith("  Give its researcher this"):
            found.append([])
        elif found and line.startswith("    "):
            found[-1].append(line.strip())
    return ["\n".join(each) for each in found]


def reports(here: World, part: str, *sources: str) -> str:
    """Save a report on the part `part` that cites `sources`, and return its id."""
    cites = " ".join(f"[ev:{each}]" for each in sources) or "Nothing found."
    what = {"question": "Another source", "researcher": "product-researcher", "part": part}
    name = document(here, "again.yaml", **what, findings=f"{cites}\n", records=[])
    ok(here, "research_add", EXPLORATION, "--from", name)
    [note] = [each.stem for each in (here.root / FOLDER / "notes").glob(f"*-{part}.yaml")]
    return note


# --- what is listed ------------------------------------------------------------------------------


def test_facts_on_one_website_are_listed_by_their_thing_and_question(checked: World) -> None:
    out = told(checked)
    assert out.startswith("6 facts that something of yours rests on stand on one website alone:")
    assert f"Brewing lever (`{LEVER}`): `{WHEEL}` takes after it." in out
    assert f"- {FOR_WHAT} Only on lever-manual.example." in out
    assert f"- {LET_GO}" in out
    assert f"- {WRONG} Only on repair-notes.example." in out
    assert f"To look: part `{LEVERS_PART}` of `{EXPLORATION}`." in out
    assert "takes 1 search, one for each thing" in out
    assert "Boiler pressure gauge" not in out, "nothing of the person's rests on the gauge"


def test_it_never_says_what_the_first_source_says(checked: World) -> None:
    everything = told(checked, "--words")
    for passage in checked.read(EVIDENCE)["records"]:
        assert passage["excerpt"].split(".")[0] not in everything
        assert passage["title"] not in everything
    for statement in ("It pressed the water", "a spring drove it", "it flew up", "with a spring"):
        assert statement not in everything
    assert "secret-page" not in everything


def test_a_fact_on_two_websites_is_not_listed(checked: World) -> None:
    place = side()
    place["used-things"][0]["purpose"][0]["sources"].append("repair-notes")
    lay(checked, place)
    check_the_lever(checked)
    assert FOR_WHAT not in told(checked)


def test_two_websites_with_the_same_words_are_both_left_out(checked: World) -> None:
    evidence = checked.read(EVIDENCE)
    words = {each["id"]: each for each in evidence["records"]}
    words["repair-notes"]["excerpt"] = words["lever-manual"]["excerpt"]
    write(checked.root, EVIDENCE, evidence)
    place = side()
    place["used-things"][0]["purpose"][0]["sources"].append("repair-notes")
    lay(checked, place)
    check_the_lever(checked)
    both = "lever-manual.example and repair-notes.example"
    assert f"{FOR_WHAT} Only on {both}, which say it in the same words." in told(checked)
    assert f"{FOR_WHAT} Leave out {both}." in given(checked)[0]


def test_a_sketch_of_how_it_was_rests_on_what_it_shows(here: World) -> None:
    check_the_lever(here)
    requested(here)
    rel = f"{FOLDER}/{REQUEST}.yaml"
    real = [{"element": f"[element:{WHEEL}]", "used-thing": LEVER, "models": "not-said"}]
    write(here.root, rel, {**kept(here, rel), "shows": "how-it-was", "real": real})
    assert f"the sketch asked for in `{REQUEST}` shows it" in told(here)
    ok(here, "sketch_request_withdraw", REQUEST, "--why", "No need", DECIDED)
    assert "Nothing of `cafe` rests on a thing of its field places yet" in told(here)


def test_a_thing_the_person_names_comes_first(checked: World) -> None:
    out = told(checked, "--for", CALLED)
    assert "The called order" in out
    assert out.index("The called order") < out.index("Brewing lever")
    assert f"(`{CALLED}`): you named it." in out


def test_a_thing_set_aside_cannot_be_named(checked: World) -> None:
    done = checked.run(COMMAND, PRODUCT, "--for", HANDLE)
    assert (done.code, done.out) == (1, "")
    assert f"`{LEVER}` takes its place" in done.err


def test_what_nobody_checked_is_counted_and_not_offered(here: World) -> None:
    links(here, WHEEL, LEVER)
    out = told(here)
    assert "No fact that something of yours rests on is left" in out
    assert f"6 facts of these things at `{PLACE}` nobody has checked" in out


# --- how the work ran ----------------------------------------------------------------------------


def test_a_step_of_how_the_work_ran_counts_where_it_names_such_a_thing(here: World) -> None:
    """A dance has no control: what is known of it is how it ran."""
    place = hall()
    steps = [
        ("The eldest couple opened it.", [TURN]),
        ("The fiddler was paid.", []),
    ]
    place["account"] = {
        "steps": [
            {"statements": [said_of(words, "barista-memoir")], "used-things": things}
            for words, things in steps
        ]
    }
    lay(here, place)
    reviewed(here, HALL)
    links(here, NOTE, TURN)
    out = told(here, "--words")
    assert out.startswith("2 facts")
    assert f"- As the work ran at “The village hall”, {RAN} Only on barista-memoir.example." in out
    assert "part `second-source-fp-003-ut-002-part-1-steps-3`" in out
    assert "eldest" not in out and "fiddler" not in out


def test_the_nearest_come_first_ten_at_the_most(here: World) -> None:
    """The lever holds six facts, one of them a step, and the control's pieces come after it."""
    for place in (PLACE, TILL):
        reviewed(here, place)
    links(here, WHEEL, PRESSING)
    links(here, NOTE, LEVER)
    out = told(here, "--for", CALLED)
    first = [line for line in out.splitlines() if line.endswith(".") and "(`cafe--fp" in line]
    assert [line.split(" (")[0] for line in first][:3] == [
        "The called order",
        "Pressing the water",
        "Brewing lever",
    ]
    assert out.startswith("10 facts")
    assert "more facts stand so" in out


def test_the_pieces_of_a_thing_are_told_as_such(here: World) -> None:
    reviewed(here, TILL)
    links(here, WHEEL, PRESSING)
    out = told(here)
    assert f"The pump (`{PUMP}`): a piece of Pressing the water (`{PRESSING}`)" in out


# --- of which model ------------------------------------------------------------------------------


def test_what_is_known_of_one_model_is_looked_for_of_that_one(checked: World) -> None:
    place = side()
    place["used-things"][0]["purpose"] = [
        said_of("It pressed the water.", "lever-manual", GAGGIA),
        said_of("It pressed the milk.", "repair-notes", FAEMA),
    ]
    lay(checked, place)
    check_the_lever(checked)
    [words] = given(checked)
    assert f"Of Gaggia Classica: {FOR_WHAT} Leave out lever-manual.example." in words
    assert f"Of Faema E61: {FOR_WHAT} Leave out repair-notes.example." in words
    ok(checked, "element_takes_after_drop", WHEEL, LEVER, "--why", "No more", DECIDED)
    links(checked, WHEEL, LEVER, "--models", GAGGIA)
    [words] = given(checked)
    assert "Faema" not in words, "the link means the other model"


# --- what a researcher is given ------------------------------------------------------------------


def test_a_researcher_is_given_its_questions_what_to_leave_out_and_an_end(checked: World) -> None:
    [words] = given(checked)
    lines = words.splitlines()
    assert "Brewing lever" in lines[0]
    assert [line[:2] for line in lines[1:7]] == ["1.", "2.", "3.", "4.", "5.", "6."]
    assert f"5. {WRONG} Leave out repair-notes.example." in lines
    assert "quote that line too" in words and "it is a copy" in words
    assert "at most 6 searches and open at most 10 pages" in words


def test_a_source_that_is_no_website_names_none_to_leave_out(checked: World) -> None:
    evidence = checked.read(EVIDENCE)
    for record in evidence["records"]:
        record["source_url"] = "A letter in the attic"
    write(checked.root, EVIDENCE, evidence)
    assert "Only in a source that is no website." in told(checked)
    assert "Leave out" not in given(checked)[0] and "attic" not in told(checked, "--words")


# --- what was looked for again -------------------------------------------------------------------


def test_what_was_looked_for_and_not_found_is_told_so_and_not_offered_again(checked: World) -> None:
    report = reports(checked, LEVERS_PART)
    out = told(checked)
    assert "No fact that something of yours rests on is left" in out
    assert "Looked for again already, and not offered again:" in out
    assert f"`{report}` found nothing else." in out
    assert "To look" not in out


def test_only_the_question_that_was_asked_is_held_back(checked: World) -> None:
    reports(checked, "second-source-fp-001-ut-001-part-4")
    offered, held_back = told(checked).split("Looked for again already")
    assert offered.startswith("5 facts") and WRONG not in offered
    assert WRONG in held_back


def test_what_was_found_waits_to_be_read_first(checked: World) -> None:
    report = reports(checked, LEVERS_PART, "bar-history")
    assert f"`{report}` says what came of it, and waits for you to read it." in told(checked)
    ok(checked, "research_set_aside", report, DECIDED)
    assert f"Still on one website alone, after `{report}`." in told(checked)


def test_a_part_of_another_name_looked_for_nothing_again(checked: World) -> None:
    reports(checked, "second-source-of-the-lever")
    assert told(checked).startswith("6 facts")


def test_a_step_looked_for_under_one_thing_is_not_offered_under_another(here: World) -> None:
    place = hall()
    step = {"statements": [said_of("They turned.", "bar-history")], "used-things": [TURN, CALLED]}
    lay(here, {**place, "account": {"steps": [step]}})
    reviewed(here, HALL)
    links(here, NOTE, TURN)
    reports(here, "second-source-fp-003-ut-002-steps-3")
    offered, _, _ = told(here, "--for", CALLED).partition("Looked for again already")
    assert RAN not in offered


def test_the_part_it_names_is_one_an_exploration_takes(checked: World) -> None:
    assert IDS.is_segment(LEVERS_PART)


def test_without_an_exploration_it_says_to_agree_one(checked: World) -> None:
    for note in (checked.root / FOLDER / "notes").glob("*.yaml"):
        note.unlink()
    assert "No exploration brought its source, so agree one first" in told(checked)
