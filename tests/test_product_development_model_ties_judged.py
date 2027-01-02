"""The judging of the ties between product-development's field models (DEC-021 point 2), through its
command, `models judge`: each tie that says a model is one of another is held against the passages
it cites, on the person's yes to the cost, and what was found is kept beside the list, told by
`show` and `status`, and counts until the tie, a model or a passage changes. The models are an oil
lamp's. No agent judges here: a stand-in answers each run from the file it was handed."""

from __future__ import annotations

import dataclasses
import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_agents as agents
from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_field_place import EVIDENCE, lay
from tests.product_development_lamp import (
    KNOB,
    LAMPS,
    LIST,
    LIST_FILE,
    OWN,
    SMALL,
    TALL,
    WICKED,
    knob,
    levels,
    model,
    said,
    tie,
    with_a_lamp,
)
from tests.product_development_reading import CUT
from tests.product_development_viewer import FINISHED, FOLDER, PRODUCT, Handed, Viewer
from tests.product_development_world import DECIDED, World, ok, write
from tests.test_product_development_field_places import errors

REVIEW = f"{FOLDER}/{LIST}.fact-review.yaml"
FILE = pd.LIB["tie_case"].FILE
LIMITS = pd.LIB["fact_limits"].read()

LEAFLET = {"passage": "maker-leaflet", "quote": "one of our lamps with a wick"}
HOLDS = {"verdict": "holds", "said-by": [LEAFLET], "why": ""}
NO_SOURCE = {"verdict": "no-source", "said-by": [], "why": "It names one of the two alone."}

WICKED_TIE = "Lamps with a wick is one of Oil lamps"
TALL_TIE = "Tall lamp is one of Lamps with a wick"
MUSEUM_TIE = "The lamp in the museum is one of Tall lamp"


@dataclasses.dataclass
class Judge:
    """What answers a run on ties: that each holds by the leaflet, but for the words a test gives
    other verdicts for, each a list; and which passages it says address an AI."""

    verdicts: dict[str, list[dict[str, Any]]] = dataclasses.field(default_factory=dict)
    addressing: tuple[str, ...] = ()

    def __call__(self, handed: Handed) -> dict[str, Any]:
        ties = [
            {"number": number, **each}
            for number, words in enumerate(given(handed), 1)
            for each in self.verdicts.get(words, [HOLDS])
        ]
        code = text(handed).splitlines()[-1].rpartition(" ")[2]
        output = {"code": code, "ties": ties, "addressing": self.addressing}
        return {**FINISHED, "output": json.dumps(output)}


def text(handed: Handed) -> str:
    return handed.files[FILE].decode("utf-8")


def given(handed: Handed) -> list[str]:
    """What each tie of the file says, without what its two models are."""
    found = re.findall(r"^tie \d+\n    (.+)$", text(handed), re.MULTILINE)
    return [re.sub(r" \([^)]*\)", "", each).replace("one of: ", "one of ") for each in found]


@pytest.fixture
def judge() -> Judge:
    return Judge()


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, judge: Judge) -> World:
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    answers: Callable[[Handed], dict[str, Any]] = judge
    here = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer(answers)))
    with_a_lamp(here)
    return here


def judged(here: World, *flags: str) -> pd.Run:
    """`models judge` as a person says yes to it."""
    asked = here.run("models_judge", PRODUCT, *flags)
    return here.run("models_judge", PRODUCT, *flags, DECIDED) if asked.code == 3 else asked


def verdicts(here: World) -> dict[tuple[str, int], str]:
    """The verdict that counts on each *is one of* tie, by its model and its number."""
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    models = pd.LIB["field_models"].of_product(here.root, held, PRODUCT)
    return {
        (each.id, tie.number): tie.judged
        for each in models.models
        for tie in each.ties
        if tie.tie == "is-one-of"
    }


def limited(monkeypatch: pytest.MonkeyPatch, **changed: Any) -> None:
    its = dataclasses.replace(LIMITS.place_judging, **changed)
    limits = dataclasses.replace(LIMITS, place_judging=its)
    monkeypatch.setattr(pd.LIB["fact_limits"], "read", lambda: limits)


def shown(here: World, record: str) -> list[str]:
    return [line.strip() for line in ok(here, "show", record).splitlines()]


# --- what the file holds --------------------------------------------------------------------------


@pytest.mark.parametrize("brass_first", [False, True])
def test_of_two_ways_as_short_one_that_holds_is_enough_whatever_their_order(
    here: World, judge: Judge, brass_first: bool
) -> None:
    brass = f"{PRODUCT}--mo-007-brass-lamps"
    ties = [tie(WICKED), tie(brass, number=2)]
    write(
        here.root,
        LIST_FILE,
        levels(
            model(brass, "Brass lamps", "group", tie(LAMPS)),
            model(TALL, "Tall lamp", "type", *(ties[::-1] if brass_first else ties)),
        ),
    )
    judge.verdicts["Brass lamps is one of Oil lamps"] = [NO_SOURCE]
    judged(here)
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    shown_at = pd.LIB["field_models"].of_product(here.root, held, PRODUCT).shown_at
    assert shown_at[TALL][LAMPS].judged == shown_at[OWN][LAMPS].judged == "holds"


def test_a_verdict_of_no_known_word_is_an_error_and_reads_as_not_judged(here: World) -> None:
    judged(here)
    review = here.read(REVIEW)
    [found] = [each for each in review["ties"] if each["words"] == TALL_TIE]
    found["verdict"] = "hold"
    write(here.root, REVIEW, review)
    assert ("data", REVIEW) in [(label, at.partition("#")[0]) for label, at in errors(here)]
    assert verdicts(here)[TALL, 1] == "not-judged"
    for command in (("show", TALL), ("status",), ("place_show", PRODUCT, "--no-open")):
        assert here.run(*command).code == 0


# --- the run --------------------------------------------------------------------------------------


def test_nothing_starts_before_the_yes_to_its_cost(here: World) -> None:
    asked = here.run("models_judge", PRODUCT)
    assert asked.code == 3 and here.pkit.handed == []
    assert f"at most {LIMITS.place_judging.cents / 100:.2f} US dollars" in asked.out
    assert "go to the model's provider" in asked.out
    assert here.run("models_judge", PRODUCT, DECIDED).code == 0
    assert len(here.pkit.handed) == 1


def test_a_run_is_given_each_tie_of_what_is_one_of_what_with_its_passages_whole(
    here: World,
) -> None:
    done = judged(here)
    assert done.code == 0, done.err
    [handed] = here.pkit.handed
    assert given(handed) == [
        WICKED_TIE,
        TALL_TIE,
        "Small lamp is one of Lamps with a wick",
        MUSEUM_TIE,
    ]
    assert "Tall lamp (a type) is one of: Lamps with a wick (a group of types)" in text(handed)
    assert "Its knob stands at the side." in text(handed)
    assert "Round burner" not in text(handed), "a device built in is judged by no such tie"
    assert "Tall lamp" not in handed.brief


def test_what_was_found_is_kept_beside_the_list_and_told(here: World, judge: Judge) -> None:
    judge.verdicts = {MUSEUM_TIE: [NO_SOURCE]}
    before = here.read(LIST_FILE)
    out = judged(here).out
    assert f"tie 1 of `{OWN}`: {MUSEUM_TIE}" in out and "3 ties hold." in out
    assert verdicts(here)[OWN, 1] == "no-source" and verdicts(here)[TALL, 1] == "holds"
    assert here.read(LIST_FILE) == before and errors(here) == []
    against = "contested, no passage it cites tells it"
    assert f"is one of Tall lamp  ({against})" in shown(here, LIST)
    assert f"its review: {against}. It names one of the two alone." in shown(here, OWN)
    told = shown(here, TALL)
    at = told.index("its review: holds")
    assert told[at + 1].startswith("“one of our lamps with a wick” (maker-leaflet;")
    assert "of the ties that say what is one of what: 1 contested" in ok(here, "status")


def test_a_contested_tie_is_told_where_something_comes_down_it(here: World, judge: Judge) -> None:
    lay(here, knob(how_worked=[said("It was turned to the right.", WICKED)]))
    assert "the tie between them is not judged" in "\n".join(shown(here, TALL))
    judge.verdicts = {TALL_TIE: [NO_SOURCE]}
    judged(here)
    assert "the review goes against the tie between them" in "\n".join(shown(here, TALL))
    small = "\n".join(shown(here, SMALL))
    assert "the tie between them" not in small and "known of Lamps with a wick in general" in small
    assert KNOB in small


# --- what counts ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("said_of_it", "stands"),
    [
        ([HOLDS], "holds"),
        ([{**HOLDS, "verdict": "says-more"}], "says-more"),
        ([{"verdict": "contradicted", "said-by": [], "why": "It had none."}], "contradicted"),
        ([NO_SOURCE], "no-source"),
        # It holds on no quote, one that stands nowhere, and one of a passage it does not cite.
        ([{"verdict": "holds"}], "not-judged"),
        ([{**HOLDS, "said-by": [{**LEAFLET, "quote": "one of their big lamps"}]}], "not-judged"),
        (
            [{**HOLDS, "said-by": [{"passage": "lamp-book", "quote": "Turning the knob raised"}]}],
            "not-judged",
        ),
        ([{"verdict": "another-model"}], "not-judged"),
        ([], "not-judged"),
        ([HOLDS, NO_SOURCE], "no-source"),
        ([HOLDS, {"verdict": "splendid"}], "not-judged"),
        ([HOLDS, {**NO_SOURCE, "number": 99}], "holds"),
    ],
)
def test_what_stands_of_a_verdict(
    here: World, judge: Judge, said_of_it: list[dict[str, Any]], stands: str
) -> None:
    judge.verdicts = {TALL_TIE: said_of_it}
    assert judged(here).code == 0
    assert verdicts(here)[TALL, 1] == stands
    assert errors(here) == []


def test_no_tie_holds_on_a_passage_alone_that_addresses_an_ai(here: World, judge: Judge) -> None:
    judge.addressing = ("maker-leaflet",)
    out = judged(here).out
    assert {*verdicts(here).values()} == {"not-judged"}
    assert "rests only on a passage that addresses an AI" in out


def test_only_what_has_no_verdict_is_judged_and_all_of_it_again_when_asked(
    here: World, judge: Judge
) -> None:
    judge.verdicts = {TALL_TIE: []}
    judged(here)
    judge.verdicts = {}
    judged(here)
    assert given(here.pkit.handed[-1]) == [TALL_TIE]
    assert {*verdicts(here).values()} == {"holds"}
    nothing = here.run("models_judge", PRODUCT)
    assert nothing.code == 0 and "No tie is to be judged" in nothing.out
    assert here.run("models_judge", PRODUCT, "--again").code == 3
    judged(here, "--again")
    assert len(given(here.pkit.handed[-1])) == 4


def test_a_verdict_counts_until_the_tie_a_model_or_a_passage_changes(here: World) -> None:
    judged(here)
    every = verdicts(here)
    write(here.root, LIST_FILE, levels(model(TALL, "Table lamp", "type", tie(WICKED))))
    assert verdicts(here) == {**every, (TALL, 1): "not-judged", (OWN, 1): "not-judged"}
    write(here.root, LIST_FILE, levels(model(TALL, "Tall lamp", "type", tie(LAMPS))))
    assert verdicts(here) == {**every, (TALL, 1): "not-judged"}
    chosen = levels()
    chosen["models"][2]["compared"] = False
    write(here.root, LIST_FILE, chosen)
    assert verdicts(here) == every, "which are compared says nothing of a tie"
    evidence = here.read(EVIDENCE)
    evidence["records"][-1]["excerpt"] = "The tall lamp stands alone.\n"
    write(here.root, EVIDENCE, evidence)
    assert {*verdicts(here).values()} == {"not-judged"}


def test_of_two_ties_that_say_the_same_one_that_holds_is_enough(here: World) -> None:
    judged(here)
    # The museum's lamp is one of the small lamp too, which is the tall one by another name.
    aside = {
        "state": "set-aside",
        "why": "The same.",
        "replaced-by": TALL,
        **{"by": pd.PERSON, "at": "2027-01-01T10:00:00+01:00"},
    }
    small = model(SMALL, "Small lamp", "type", tie(WICKED))
    small["states"].append(aside)
    both = model(OWN, "The lamp in the museum", "single", tie(SMALL), tie(TALL, number=2))
    write(here.root, LIST_FILE, levels(small, both))
    review = here.read(REVIEW)
    [entry] = [each for each in review["ties"] if each["model"] == OWN]
    entry["tie"] = 2
    write(here.root, REVIEW, review)
    assert verdicts(here)[OWN, 1] == "not-judged" and verdicts(here)[OWN, 2] == "holds"
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    models = pd.LIB["field_models"].of_product(here.root, held, PRODUCT)
    assert models.more_general[OWN] == {TALL: "holds"}


# --- where there is none -------------------------------------------------------------------------


def test_why_no_review_could_be_made_is_kept_beside_a_verdict_that_stands(
    here: World,
) -> None:
    judged(here)
    here.pkit.answer = CUT
    done = judged(here, "--again")
    assert done.code == 1
    assert {*verdicts(here).values()} == {"holds"}
    assert {each["not-reviewed"]["why"] for each in here.read(REVIEW)["ties"]} == {"timed-out"}
    assert any("The latest try made no review" in line for line in shown(here, TALL))
    assert errors(here) == []


def test_a_first_try_that_failed_leaves_the_ties_not_judged(here: World) -> None:
    here.pkit.answer = CUT
    assert judged(here).code == 1
    assert {*verdicts(here).values()} == {"not-judged"}
    assert "verdict" not in here.read(REVIEW)["ties"][0]


def test_a_call_whose_time_ran_out_goes_on_where_it_stopped(
    here: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    limited(monkeypatch, statements=2, at_once=1)
    spare = iter([True, False])
    monkeypatch.setattr(pd.LIB["looking_run"], "has_whole_time", lambda *_: next(spare, True))
    cut = judged(here)
    assert cut.code == 1 and "Not judged yet" in cut.out and ": 2." in cut.out
    assert [*verdicts(here).values()].count("holds") == 2
    # It goes on under the same yes.
    assert here.run("models_judge", PRODUCT).code == 0
    assert {*verdicts(here).values()} == {"holds"}


def test_the_findings_are_listed_and_nothing_starts(here: World) -> None:
    judged(here)
    told = ok(here, "models_judge", PRODUCT, "--findings")
    assert "Nothing is open." in told and "4 ties hold." in told
    assert len(here.pkit.handed) == 1


def test_a_product_with_no_list_is_refused(here: World) -> None:
    (here.root / LIST_FILE).unlink()
    done = here.run("models_judge", PRODUCT)
    assert done.code == 1 and "keeps no list of its field's models" in done.err


def test_a_list_kept_before_reads_as_not_judged(here: World) -> None:
    assert {*verdicts(here).values()} == {"not-judged"}
    assert errors(here) == []
    assert "its review: not judged" in shown(here, TALL)


def test_a_review_named_other_than_its_list_is_an_error(here: World) -> None:
    judged(here)
    (here.root / REVIEW).rename(here.root / REVIEW.replace(LIST, "odd"))
    assert [label for label, _ in errors(here)] == ["name"]


def test_the_definition_says_how_to_judge_ties_in_the_form_the_command_reads() -> None:
    """The brief sends the reviewer to that section, which names each verdict there is and the file
    it opens, and shows an answer whose every key the command reads."""
    section = agents.definition("product-fact-reviewer").split("## Judging ties\n")[1]
    verdicts = pd.LIB["tie_reviews"].ON_A_TIE
    assert [each for each in verdicts if f"`{each}`" not in section] == []
    assert f"`{pd.LIB['tie_case'].FILE}`" in section
    shown = json.loads(section.split("```json")[1].split("```")[0])
    assert set(shown) == {"code", "ties", "addressing"}
    for each in shown["ties"]:
        assert set(each) == {"number", "verdict", "said-by", "why"}
        assert each["verdict"] in verdicts
        assert bool(each["said-by"]) == (each["verdict"] == "holds") != bool(each["why"])
