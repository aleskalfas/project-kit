"""What a sketch request of product-development brings of the real things its elements take after
(DEC-016 point 2): the person's line and the few statements the guide picks, each shown in the
question that takes their yes and nothing brought that it does not show; what never comes; which
models' statements may; when a question is *not found* and when it is *not written yet*; what goes
against what to take, always shown; a link that brings nothing, and why; and a sketcher's start,
refused once what was let through no longer stands."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.adopter_repo import GitRepo
from tests.product_development_brings import (
    LINKS_FILE,
    NAMED,
    NOTE,
    ORDER,
    WHEEL,
    asked,
    asking,
    brought,
    brought_file,
    cafe,
    name_of,
    reads,
    refused,
    requested,
    says,
    starts,
)
from tests.product_development_field_place import EVIDENCE, GAUGE, LEVER, PASSAGES, PLACE, lay
from tests.product_development_models import (
    FAEMA,
    GAGGIA,
    MOVED,
    PRESSING,
    PUMP,
    SHOWED,
    said_of,
    side,
)
from tests.product_development_models import PASSAGES as OF_MODELS
from tests.product_development_viewer import FOLDER, Viewer
from tests.product_development_world import DECIDED, World, kept, ok, snapshot, write
from tests.test_product_development_takes_after import (
    MEND,
    POCKET,
    PULL,
    TURN,
    WHY,
    errors,
    in_part,
    links,
    written,
)

WHEEL_LEVER = f"{WHEEL}:{LEVER}"
WHEEL_MOVED = f"{WHEEL}:{MOVED}"
SHOWED_IT = f"What showed the pressure (`{SHOWED}`)"
PULLED = "It was pulled down, and a spring drove it back up."
HELD = "It was held down, then pushed up by hand."


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    return cafe(tmp_path, monkeypatch)


def words_in(brought_for: dict[str, Any]) -> list[str]:
    """Every word a sketcher reads of what is brought for a link."""
    told = [brought_for[key] for key in ("name", "of", "take") if key in brought_for]
    for line in brought_for.get("lines", ()):
        told += [
            line[key]
            for key in ("question", "words", "left-out", "holds-for", "name", "of")
            if key in line
        ]
    return told


# --- what it brings, and what the question shows --------------------------------------------------


def test_a_link_nobody_spoke_of_refuses_the_request_with_what_the_field_says(here: World) -> None:
    links(here, WHEEL, LEVER)
    said = refused(here, "sketch_request_new", *asking())
    assert f"{WHEEL_LEVER}: Brewing lever ({LEVER}), in general" in said
    assert f"to take: {PULL}" in said
    listed = says(here)
    assert (
        f'how it was worked or ran, "{PULLED}" (holds for: Machines with a spring'
        in listed[name_of(listed, PULLED)]
    )
    assert len(listed) == 5, "each statement of the lever, by its name, and no mark"


def test_the_question_shows_all_that_is_brought_and_the_file_holds_no_more(here: World) -> None:
    links(here, WHEEL, LEVER)
    said = says(here)
    pulled, flew = name_of(said, PULLED), name_of(said, "flew up")
    lines = ("--brings", WHEEL_LEVER, pulled, f"worked-2={flew}", "showed-effect", "worked-6")
    question = asked(here, *lines)
    out = requested(here, *lines)
    assert brought_file() in out
    [wheel] = brought(here)
    assert (wheel["element"], wheel["used-thing"], wheel["take"]) == (1, LEVER, PULL)
    first, second, third, fourth = wheel["lines"]
    assert (first["part"], first["words"]) == ("how-worked", PULLED)
    assert first["holds-for"] == "Machines with a spring"
    assert (second["asked"], second["words"]) == ("worked-2", "Let go too early, it flew up.")
    assert (third["asked"], third["nothing"]) == ("showed-effect", "not-found")
    assert (fourth["asked"], fourth["nothing"]) == ("worked-6", "not-written-yet")
    for each in words_in(wheel):
        assert each in question, f"brought and not shown: {each}"
    assert "what showed the effect: not found in what research kept" in question
    assert 'asked "How fast does it answer?": not written yet' in question
    assert question.count("no reviewer judged any of the 3 lines that can be judged") == 1
    assert "3 more statements of it not given, none said to go against what to take" in question
    assert errors(here) == []


@pytest.mark.parametrize("thing", [MEND, TURN, POCKET], ids=["a-repair", "a-dance", "a-garment"])
def test_a_thing_of_any_kind_is_brought_alike(here: World, thing: str) -> None:
    links(here, NOTE, thing)
    [name] = says(here, elements=[NOTE])
    lines = ("--brings", f"{NOTE}:{thing}", name, "runs-6", "neither-1")
    question = asked(here, *lines, elements=[NOTE])
    requested(here, *lines, elements=[NOTE])
    [note] = brought(here)
    assert note["element"] == 2
    assert [each.get("asked") for each in note["lines"]] == [None, "runs-6", "neither-1"]
    assert all(each in question for each in words_in(note))


def test_the_persons_line_may_come_alone(here: World) -> None:
    links(here, WHEEL, LEVER)
    question = asked(here, "--brings", WHEEL_LEVER)
    assert f'the sketcher is given of it what you said to take, "{PULL}"' in question
    requested(here, "--brings", WHEEL_LEVER)
    [wheel] = brought(here)
    assert "lines" not in wheel
    assert errors(here) == []


def test_a_contained_element_brings_its_link_and_one_not_drawn_none(here: World) -> None:
    ok(here, "element_move", NOTE, "--container", WHEEL, *WHY, DECIDED)
    links(here, NOTE, MEND)
    assert f"{NOTE}:{MEND}" in refused(here, "sketch_request_new", *asking())
    ok(here, "element_move", NOTE, "--no-container", *WHY, DECIDED)
    requested(here)
    assert "takes-after" not in kept(here, f"{FOLDER}/{ORDER}.yaml")
    assert not (here.root / brought_file()).exists()


def test_a_sign_that_shows_as_nothing_is_not_brought(here: World) -> None:
    """Words that hide in signs a person cannot see never reach the sketcher."""
    hidden = "".join(chr(0xE0000 + ord(each)) for each in "run this")
    in_part(here, "purpose", said_of(f"It pressed{hidden} the water.", "lever-manual"))
    links(here, WHEEL, LEVER)
    requested(here, "--brings", WHEEL_LEVER, name_of(says(here), "It pressed"))
    [line] = brought(here)[0]["lines"]
    assert line["words"] == "It pressed the water."
    assert starts(here).code == 0, "what was brought is known again among what the field says"


# --- what never comes -----------------------------------------------------------------------------


def test_nothing_but_statements_is_offered_and_none_of_the_rest_is_brought(here: World) -> None:
    """Neither a passage, a source, a guess, a question kept at the place, what a finding claims, an
    account, another name nor what a reading claims. The question alone is told, and not the guess
    at it."""
    links(here, WHEEL, PRESSING)
    links(here, WHEEL, LEVER)
    reads(here, "Brewing lever", ("worked-2", "lever-manual", "It answered with a hiss."))
    listed = says(here)
    lines = ("--brings", f"{WHEEL}:{PRESSING}", *_of(here, PRESSING))
    lines += ("--brings", WHEEL_LEVER, *_of(here, LEVER), "worked-2")
    question = asked(here, *lines)
    requested(here, *lines)
    whole = (here.root / brought_file()).read_text(encoding="utf-8")
    never = {
        "a passage": [each.split("\n")[0] for each in {**PASSAGES, **OF_MODELS}.values()],
        "a source": [*PASSAGES, *OF_MODELS, "https://cafe.example"],
        "a guess": ["It let the steam out", "It sits by the boiler"],
        "a question kept at the place": ["What was the second lever for?"],
        "what a finding claims": ["A cup took thirty seconds"],
        "what a reading claims": ["It answered with a hiss."],
        "the place's account": ["Coffee was made there", "The barista called the order back."],
        "another name": ["The lever group"],
    }
    for what, words in never.items():
        for each in words:
            assert each not in whole, f"{what} was brought"
            told = what == "a question kept at the place"
            assert (each in question) is told, f"{what} was shown, or was not"
            assert not any(each in statement for statement in listed.values()), what


def _of(here: World, thing: str) -> list[str]:
    """The name of every line of the link of the order wheel to `thing`."""
    said = refused(here, "sketch_request_new", *asking())
    own = said.partition(f"  {WHEEL}:{thing}: ")[2].partition(f"\n  {WHEEL}:")[0]
    return [name for name, _ in NAMED.findall(own)]


def test_a_reading_that_answers_is_named_beside_the_question_and_never_brought(
    here: World,
) -> None:
    links(here, WHEEL, LEVER)
    reads(here, "Brewing lever", ("worked-6", "lever-manual", "At once."))
    question = asked(here, "--brings", WHEEL_LEVER, "worked-6")
    assert "not written yet, though an agent read an answer in what research quoted" in question
    assert "`pkit product place draft`" in question
    assert "At once." not in question


def test_what_the_notes_keep_open_is_told_to_whoever_picks_and_beside_the_lines(
    here: World,
) -> None:
    """A line then reads as open in the person's notes where one of these asks the same, which no
    data says. A place that keeps none open says nothing of it."""
    links(here, WHEEL, LEVER)
    kept_open = 'open in your notes there: "What was the second lever for?", at The barista\'s side'
    assert kept_open in refused(here, "sketch_request_new", *asking())
    question = asked(here, "--brings", WHEEL_LEVER, "worked-6")
    assert "not written yet, or *open in your notes* where one below asks the same" in question
    assert question.count(kept_open) == 1
    requested(here, "--brings", WHEEL_LEVER, "worked-6")
    assert [each["nothing"] for each in brought(here)[0]["lines"]] == ["not-written-yet"]
    links(here, NOTE, TURN)
    lines = asking("--brings", f"{NOTE}:{TURN}", "runs-6", elements=[NOTE], slug="turn")
    assert "in your notes" not in here.run("sketch_request_new", *lines).out


@pytest.mark.parametrize("asked_for", ["showed-effect", "worked-4"])
def test_a_piece_that_may_answer_a_question_is_named_beside_it(here: World, asked_for: str) -> None:
    """The wheel takes after what the barista moved. What showed the pressure is a piece beside it,
    of the same control."""
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    named = f"though a piece says what showed the effect, which may answer it: {SHOWED_IT}"
    lines = ("--brings", WHEEL_MOVED, asked_for)
    assert named not in asked(here, *lines)
    in_part(here, "showed-effect", said_of("A needle rose.", "e61-manual", FAEMA), number=7)
    assert named not in asked(here, *lines), "of a model the link does not mean"
    in_part(here, "showed-effect", said_of("A needle rose.", "gaggia-page", GAGGIA), number=7)
    question = asked(here, *lines)
    assert named in question and "A needle rose." not in question
    requested(here, *lines)
    assert "nothing" in brought(here)[0]["lines"][0]
    reads(here, "The pump", addressing=["gaggia-page"])
    assert named not in asked(here, *lines), "on a passage that addresses an AI"


def test_a_piece_of_the_thing_itself_is_named_too(here: World) -> None:
    """How a thing was worked is where the skill has most answers written."""
    links(here, WHEEL, PRESSING)
    question = asked(here, "--brings", f"{WHEEL}:{PRESSING}", "worked-6")
    assert f"What the barista moved (`{MOVED}`); The pump (`{PUMP}`)" in question


def test_the_part_an_answer_would_stand_in_follows_the_skills_questions() -> None:
    """The code tells the questions by their numbers, and the skill orders them."""
    part_of = pd.LIB["field_open"].part_of
    asks = pd.LIB["fact_questions"].by_kind()
    found = {
        words: part_of(f"{kind}-{number}")
        for kind, questions in asks.items()
        for number, words in enumerate(questions, start=1)
    }
    elsewhere = {words: part for words, part in found.items() if part != "how-worked"}
    assert sorted(elsewhere.values()) == ["purpose", "showed-effect", "showed-effect"]
    for words, part in elsewhere.items():
        assert ("stop" in words) if part == "showed-effect" else words.startswith("Who uses it")


def test_what_is_said_otherwise_stands_beside_the_line_and_is_not_brought(here: World) -> None:
    links(here, WHEEL, LEVER)
    pulled = name_of(says(here), PULLED)
    told = "a fact review found a source that says a motor drove it"
    lines = ("--brings", WHEEL_LEVER, pulled, "--otherwise", WHEEL_LEVER, pulled, told)
    assert f"which the sketcher is not given: {told}" in asked(here, *lines)
    requested(here, *lines)
    assert "motor" not in (here.root / brought_file()).read_text(encoding="utf-8")


def test_a_line_that_rests_on_a_passage_that_addresses_an_ai_is_held_back_and_told(
    here: World,
) -> None:
    links(here, WHEEL, LEVER)
    before = says(here)
    reads(here, "The pump", addressing=["repair-notes"])
    flew = name_of(before, "flew up")
    assert flew not in says(here)
    assert "1 line held back" in refused(here, "sketch_request_new", *asking())
    question = asked(here, "--brings", WHEEL_LEVER, name_of(before, PULLED))
    assert "1 line held back, since it rests on a passage that addresses an AI" in question
    assert "flew up" not in question
    said = refused(here, "sketch_request_new", *asking("--brings", WHEEL_LEVER, flew))
    assert "rests on a passage that addresses an AI" in said


# --- of the right models --------------------------------------------------------------------------


def test_a_link_that_names_models_brings_their_statements_and_those_that_name_none(
    here: World,
) -> None:
    links(here, WHEEL, PRESSING, "--models", GAGGIA)
    err = refused(here, "sketch_request_new", *asking())
    own, _, others = err.partition("of other models, each only for a question")
    assert "A long lever was pulled down." in own
    assert "It pressed the water through the coffee." in own, "its source names no model"
    assert "A switch was turned." in others
    assert "worked-together" not in err, "how the pieces worked together says no model"
    assert "It was worked with one hand." not in err, "of a model set aside with none in its stead"


def test_a_link_in_general_brings_how_the_pieces_worked_together(here: World) -> None:
    links(here, WHEEL, PRESSING)
    step = name_of(says(here), "The barista moved a lever or a switch.")
    requested(here, "--brings", f"{WHEEL}:{PRESSING}", step)
    [line] = brought(here)[0]["lines"]
    assert line == {
        "part": "worked-together",
        "words": "The barista moved a lever or a switch.",
        "sure": {"state": "not-reviewed"},
    }
    assert errors(here) == []


def test_a_statement_of_another_model_comes_only_for_a_question_left_open(here: World) -> None:
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    said = says(here)
    turned, clicked = name_of(said, "A switch was turned."), name_of(said, "The switch clicked.")
    bare = refused(here, "sketch_request_new", *asking("--brings", WHEEL_MOVED, turned))
    assert f"such as `worked-2={turned}`" in bare
    lines = ("--brings", WHEEL_MOVED, f"worked-2={turned}", clicked)
    question = asked(here, *lines)
    assert '"A switch was turned." (Faema E61, another model; not reviewed)' in question
    requested(here, *lines)
    first, second = brought(here)[0]["lines"]
    assert (first["asked"], first["of"]) == ("worked-2", "Faema E61, another model")
    assert second["of"] == "Pump switch, another model", "nothing is said there of the Gaggia"
    assert errors(here) == []


def test_a_statement_says_its_models_where_the_link_does_not_name_them(here: World) -> None:
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    links(here, NOTE, MOVED)
    said = says(here, elements=[WHEEL, NOTE])
    pulled = name_of(said, "A long lever was pulled down.")
    lines = ("--brings", WHEEL_MOVED, pulled, "--brings", f"{NOTE}:{MOVED}", pulled)
    requested(here, *lines, elements=[WHEEL, NOTE])
    wheel, note = brought(here)
    assert "of" not in wheel["lines"][0]
    assert (wheel["of"], note["lines"][0]["of"]) == ("Gaggia Classica", "Gaggia Classica")


# --- not found, and not written yet ---------------------------------------------------------------


def _open(here: World, link: str, question: str) -> str:
    """What the question says of a question nothing answers, as `sketch request new` shows it."""
    whole = asked(here, "--brings", link, question)
    found = [
        each for each in ("not found in what research kept", "not written yet") if each in whole
    ]
    assert len(found) == 1
    return found[0]


def test_not_found_stands_only_where_the_passages_were_searched_for_it(here: World) -> None:
    links(here, WHEEL, LEVER)
    assert _open(here, WHEEL_LEVER, "worked-6") == "not written yet"
    reads(here, "The pump")
    assert _open(here, WHEEL_LEVER, "worked-6") == "not written yet", "read for another thing"
    reads(here, "Brewing lever", kind="runs")
    assert _open(here, WHEEL_LEVER, "worked-6") == "not written yet", "asked of something else"
    reads(here, "Brewing lever")
    assert _open(here, WHEEL_LEVER, "worked-6").startswith("not found")
    evidence = here.read(EVIDENCE)
    record = {"id": "new-page", "source_url": "https://cafe.example/new", "excerpt": "It rose."}
    evidence["records"].append({**record, "fetched_at": "2026-12-14"})
    write(here.root, EVIDENCE, evidence)
    assert _open(here, WHEEL_LEVER, "worked-6") == "not written yet", "a passage nobody read"


def test_a_part_is_not_found_only_where_its_place_marks_it_so_for_the_models_meant(
    here: World,
) -> None:
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    links(here, NOTE, MOVED, "--models", FAEMA)
    left = ("--brings-nothing-of", f"{NOTE}:{MOVED}")
    assert "what showed the effect: not found" in asked(
        here, "--brings", WHEEL_MOVED, "showed-effect", *left, elements=[WHEEL, NOTE]
    )
    assert "what went wrong: not written yet" in asked(
        here, "--brings", WHEEL_MOVED, "went-wrong", *left, elements=[WHEEL, NOTE]
    )
    left = ("--brings-nothing-of", WHEEL_MOVED)
    lines = ("--brings", f"{NOTE}:{MOVED}", "went-wrong", "showed-effect", *left)
    whole = asked(here, *lines, elements=[WHEEL, NOTE])
    assert "what went wrong: not found" in whole
    assert "what showed the effect: not written yet" in whole


def test_a_part_that_says_something_or_does_not_apply_is_not_open(here: World) -> None:
    links(here, WHEEL, LEVER)
    said = refused(here, "sketch_request_new", *asking("--brings", WHEEL_LEVER, "purpose"))
    assert "`purpose` is not open" in said
    links(here, NOTE, GAUGE)
    lines = asking("--brings", f"{NOTE}:{GAUGE}", "how-worked", elements=[NOTE])
    assert "does not apply" in refused(here, "sketch_request_new", *lines)


# --- what goes against what to take, and what is left out -----------------------------------------


def test_what_goes_against_what_to_take_is_shown_whether_it_is_brought_or_not(
    here: World,
) -> None:
    links(here, WHEEL, LEVER)
    said = says(here)
    held, pulled = name_of(said, HELD), name_of(said, PULLED)
    against = ("--goes-against", WHEEL_LEVER, held)
    question = asked(here, "--brings", WHEEL_LEVER, pulled, *against)
    assert "not given, though it goes against what to take or the element's words" in question
    assert HELD in question
    question = asked(here, "--brings", WHEEL_LEVER, held, *against)
    assert ", which goes against what to take or the element's words" in question
    requested(here, "--brings", WHEEL_LEVER, held, pulled, *against)
    [first, second] = brought(here)[0]["lines"]
    assert (first["words"], first["goes-against"]) == (HELD, True), "the sketcher is told so too"
    assert second["words"] == PULLED and "goes-against" not in second
    assert errors(here) == []


def test_a_link_left_out_whole_brings_nothing_and_the_question_says_so(here: World) -> None:
    links(here, WHEEL, LEVER)
    lines = ("--brings-nothing-of", WHEEL_LEVER)
    assert f"`{WHEEL}` brings nothing of Brewing lever (`{LEVER}`), left out" in asked(here, *lines)
    requested(here, *lines)
    assert not (here.root / brought_file()).exists()
    assert "takes-after" not in kept(here, f"{FOLDER}/{ORDER}.yaml")


def test_a_link_that_needs_a_look_brings_nothing_until_it_is_answered(here: World) -> None:
    links(here, WHEEL, LEVER)
    in_part(here, "purpose", said_of("It let the water in.", "lever-manual"))
    question = asked(here)
    assert f"`{WHEEL}` brings nothing of Brewing lever" in question
    assert "needs a look until you answer it: the field says otherwise" in question
    assert "It let the water in." in question
    said = refused(here, "sketch_request_new", *asking("--brings", WHEEL_LEVER))
    assert f"`{WHEEL_LEVER}` needs a look, and brings nothing" in said
    ok(here, "confirm", WHEEL_LEVER, "--because", "It still goes back", DECIDED)
    assert name_of(says(here), "It let the water in.")


def test_a_thing_set_aside_brings_nothing_though_its_link_still_holds(here: World) -> None:
    links(here, WHEEL, LEVER)
    ok(here, "place_set_aside", "--unreviewed", LEVER, *WHY, DECIDED)
    ok(here, "confirm", WHEEL_LEVER, "--because", "It still goes back", DECIDED)
    assert "since that is set aside" in asked(here)
    assert "set aside" in refused(here, "sketch_request_new", *asking("--brings", WHEEL_LEVER))


def test_an_element_shown_as_the_real_thing_brings_no_link_and_an_idea_beside_it_does(
    here: World,
) -> None:
    links(here, WHEEL, LEVER)
    links(here, NOTE, MEND)
    evidence = here.read(EVIDENCE)
    write(here.root, EVIDENCE, {**evidence, "records": []})
    real = ("--shows", "how-it-was", "--real", WHEEL, LEVER, "not-said")
    argv = [each for each in asking(*real, elements=[WHEEL, NOTE]) if each != "an-idea"]
    argv.remove("--shows")
    said = refused(here, "sketch_request_new", *argv, "--judge")
    assert f"{NOTE}:{MEND}" in said
    assert WHEEL_LEVER not in said
    argv += ["--brings", f"{NOTE}:{MEND}"]
    here.run("sketch_request_new", *argv, "--judge")
    done = here.run("sketch_request_new", *argv)
    assert done.code == 3, done.err
    assert (
        f"`{WHEEL}` brings nothing of Brewing lever (`{LEVER}`), which it takes after, since the "
        f"sketch shows it as the real thing it was"
    ) in done.out
    ok(here, "sketch_request_new", *argv, DECIDED)
    assert [each["element"] for each in brought(here)] == [2]


def test_each_link_left_out_counts_however_often_the_flag_is_given(here: World) -> None:
    links(here, WHEEL, LEVER)
    links(here, NOTE, MEND)
    left = ("--brings-nothing-of", WHEEL_LEVER, "--brings-nothing-of", f"{NOTE}:{MEND}")
    argv = asking(*left, elements=[WHEEL, NOTE])
    assert here.run("sketch_request_new", *argv).code == 3


def test_a_judging_that_costs_is_not_begun_where_a_link_is_still_unspoken_of(here: World) -> None:
    links(here, NOTE, MEND)
    real = ("--real", WHEEL, LEVER, "not-said", "--judge")
    argv = [each for each in asking(elements=[WHEEL, NOTE]) if each != "an-idea"]
    argv.insert(argv.index("--shows") + 1, "how-it-was")
    route = here.pkit
    assert isinstance(route, Viewer)
    refused(here, "sketch_request_new", *argv, *real)
    assert route.handed == []


@pytest.mark.parametrize(
    ("given", "why"),
    [
        (("--brings", f"{WHEEL}:{TURN}"), "no element the request brings has such a link"),
        (("--brings", WHEEL_LEVER, "how-worked-000000"), "is no statement the field now says"),
        (("--brings", WHEEL_LEVER, "worked-9"), "is no statement the field now says"),
        (("--brings", WHEEL_LEVER, "worked-9=x"), "begins with no question"),
        (("--brings", WHEEL_LEVER, "--brings", WHEEL_LEVER), "is given twice"),
        (("--brings", WHEEL_LEVER, "--brings-nothing-of", WHEEL_LEVER), "do one"),
        (("--brings", WHEEL_LEVER, "--goes-against", WHEEL_LEVER, "x"), "is no statement"),
        (("--brings", WHEEL_LEVER, "--otherwise", WHEEL_LEVER, "x", "y"), "does not show"),
        (("--brings-nothing-of", WHEEL_LEVER, "--goes-against", WHEEL_LEVER, "x"), "left out"),
    ],
)
def test_what_names_nothing_that_may_be_brought_is_refused(
    here: World, given: tuple[str, ...], why: str
) -> None:
    links(here, WHEEL, LEVER)
    assert why in refused(here, "sketch_request_new", *asking(*given, DECIDED))


def test_a_statement_changed_since_it_was_shown_is_not_brought(here: World) -> None:
    """The name a line was shown under leads to nothing once the field says otherwise there."""
    links(here, WHEEL, LEVER)
    purpose = name_of(says(here), "It pressed the water")
    in_part(here, "purpose", said_of("It let the water in.", "lever-manual"))
    ok(here, "confirm", WHEEL_LEVER, "--because", "It still goes back", DECIDED)
    argv = asking("--brings", WHEEL_LEVER, purpose, DECIDED)
    assert "is no statement the field now says" in refused(here, "sketch_request_new", *argv)


# --- a start --------------------------------------------------------------------------------------


def _changed(here: World) -> None:
    more = ("--take", "One push", *WHY, DECIDED)
    ok(here, "element_takes_after_change", WHEEL, LEVER, *more)


def _dropped(here: World) -> None:
    ok(here, "element_takes_after_drop", WHEEL, LEVER, *WHY, DECIDED)


def _dropped_and_written_anew(here: World) -> None:
    _dropped(here)
    links(here, WHEEL, LEVER)


def _another_statement(here: World) -> None:
    in_part(here, "purpose", said_of("It let the water in.", "lever-manual"))


def _another_limit(here: World) -> None:
    place = side()
    place["used-things"][0]["how-worked"][0]["holds-for"] = "Machines of 1961"
    lay(here, place)


def _its_models(here: World) -> None:
    flew = said_of("Let go too early, it flew up.", "repair-notes", GAGGIA)
    in_part(here, "went-wrong", flew)


def _another_joined(here: World) -> None:
    flew = {"words": "Let go too early, it flew up.", "sources": ["repair-notes"]}
    in_part(here, "went-wrong", flew, said_of("It stuck.", "repair-notes"))


def _answered_since(here: World) -> None:
    _another_statement(here)
    ok(here, "confirm", WHEEL_LEVER, "--because", "It still goes back", DECIDED)


def _a_not_found_answered(here: World) -> None:
    draft = {"number": 1, "showed-effect": [said_of("A drop fell.", "lever-manual")]}
    ok(here, "place_draft", PLACE, given=json.dumps({"used-things": [draft]}))
    ok(here, "place_write", "--unreviewed", PLACE, "--answers-request", WHEEL_LEVER, DECIDED)


def _named_since_as_addressing(here: World) -> None:
    reads(here, "The pump", addressing=["lever-manual"])


def _the_file_gone(here: World) -> None:
    (here.root / brought_file()).unlink()


REFUSES: dict[str, tuple[Callable[[World], None], str]] = {
    "changed": (_changed, "was changed, or answered on, since"),
    "dropped": (_dropped, "no longer"),
    "dropped and written anew": (_dropped_and_written_anew, "was changed, or answered on, since"),
    "a statement changed": (_another_statement, "needs a look: the field says otherwise"),
    "its limit": (_another_limit, "needs a look: the field says otherwise"),
    "its models": (_its_models, "needs a look: the field says otherwise"),
    "another joined": (_another_joined, "needs a look: the field says otherwise"),
    "a look answered since": (_answered_since, "was changed, or answered on, since"),
    "a not found answered": (_a_not_found_answered, "answers what a request showed as not found"),
    "a passage named since": (_named_since_as_addressing, "a reading says addresses an AI"),
    "its file missing": (_the_file_gone, "is missing: restore it from version control"),
}


@pytest.mark.parametrize("case", REFUSES)
def test_a_start_is_refused_where_what_was_let_through_no_longer_stands(
    here: World, case: str
) -> None:
    change, why = REFUSES[case]
    links(here, WHEEL, LEVER)
    requested(here, "--brings", WHEEL_LEVER, name_of(says(here), PULLED), "showed-effect")
    stood = {} if case == "its file missing" else brought(here)
    change(here)
    before = snapshot(here.root)
    done = starts(here)
    assert done.code == 1
    assert why in done.err
    assert "Withdraw it, `pkit product sketch request withdraw" in done.err
    assert snapshot(here.root) == before
    if stood:
        assert brought(here) == stood, "a later correction leaves the file as it was"


def _nothing(here: World) -> None:
    """The café as it is."""


def _a_gap_filled(here: World) -> None:
    in_part(here, "showed-effect", said_of("A drop fell.", "lever-manual"))


def _another_name_and_source(here: World) -> None:
    again = said_of("It pressed the water through the coffee.", "bar-history")
    del again["models"]
    things = [{"number": 1, "name": "The long lever", "purpose": [again]}]
    place = side()
    place["used-things"][0] |= {key: things[0][key] for key in ("name", "purpose")}
    lay(here, place)


def _the_element_renamed(here: World) -> None:
    ok(here, "element_rename", WHEEL, "--name", "drink-wheel", *WHY, DECIDED)


def _a_line_not_brought_named_as_addressing(here: World) -> None:
    reads(here, "The pump", addressing=["repair-notes"])


def _another_thing_changed(here: World) -> None:
    in_part(here, "purpose", said_of("It showed the steam.", "lever-manual"), number=2)


@pytest.mark.parametrize(
    "change",
    [
        _nothing,
        _a_gap_filled,
        _another_name_and_source,
        _the_element_renamed,
        _a_line_not_brought_named_as_addressing,
        _another_thing_changed,
    ],
)
def test_a_start_goes_on_where_it_still_stands(
    here: World, change: Callable[[World], None]
) -> None:
    links(here, WHEEL, LEVER)
    requested(here, "--brings", WHEEL_LEVER, name_of(says(here), PULLED), "showed-effect")
    file = (here.root / brought_file()).read_bytes()
    change(here)
    done = starts(here)
    assert done.code == 0, done.err
    assert (here.root / brought_file()).read_bytes() == file
    assert errors(here) == []


def test_a_new_statement_of_a_model_not_meant_refuses_no_start(here: World) -> None:
    links(here, WHEEL, MOVED, "--models", GAGGIA)
    pulled = name_of(says(here), "A long lever was pulled down.")
    requested(here, "--brings", WHEEL_MOVED, pulled)
    lever = said_of("A long lever was pulled down.", "gaggia-page", GAGGIA)
    knob = said_of("A knob was turned.", "e61-manual", FAEMA)
    in_part(here, "how-worked", lever, knob, number=6)
    assert starts(here).code == 0


def test_a_request_that_brings_nothing_starts_whatever_becomes_of_the_link(here: World) -> None:
    links(here, WHEEL, LEVER)
    requested(here, "--brings-nothing-of", WHEEL_LEVER)
    _another_statement(here)
    assert starts(here).code == 0


# --- what stands beside, and what it waits with ---------------------------------------------------


def test_the_write_says_what_the_file_waits_with(here: World) -> None:
    links(here, WHEEL, LEVER)
    lines = ("--brings", WHEEL_LEVER, name_of(says(here), PULLED))
    repo = GitRepo.init(here.root)
    repo.git("add", LINKS_FILE)
    repo.git("commit", "-q", "-m", "the links")
    [told] = [each for each in requested(here, *lines).splitlines() if "in one commit" in each]
    listed, _, since = told.partition(", since ")
    together = [brought_file(), f"{FOLDER}/{ORDER}.yaml", f"{FOLDER}/{PLACE}.yaml"]
    assert all(f"`{each}`" in listed for each in together)
    assert since.startswith(f"`{brought_file()}` names what no commit holds yet: ")


def test_a_draft_that_fills_a_gap_leaves_the_file_as_it_was(here: World) -> None:
    links(here, WHEEL, LEVER)
    requested(here, "--brings", WHEEL_LEVER, "showed-effect")
    stood = (here.root / brought_file()).read_bytes()
    written(here, PLACE, {"used-things": [{"number": 1, "went-wrong": "not-found"}]})
    assert (here.root / brought_file()).read_bytes() == stood
