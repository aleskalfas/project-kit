"""Of which model a passage is, where it names none and the title of its page does
(product-development DEC-014 point 2): what each run is given of the title, what then counts, what
the person is told of it, and that only what may gain by it is judged anew. Through the commands, on
an oil lamp's table, by stand-ins for the reviewer. No agent runs."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_field_place import lay
from tests.product_development_lamp import LAMPS, TABLE, TALL, knob, said, with_a_lamp
from tests.product_development_layers import shown as layered
from tests.product_development_layers import thing as of_the_page
from tests.product_development_origins_drawn import an_idea_at
from tests.product_development_place_judging import Judge, Reviewer, lines, text_of, under
from tests.product_development_place_review import judgeable, reviewed
from tests.product_development_reading import EVIDENCE, FOLDER, READ, an_answer, decided, in_file
from tests.product_development_reading import said as answers
from tests.product_development_viewer import PRODUCT, Handed, Viewer
from tests.product_development_world import DECIDED, World, ok
from tests.test_product_development_field_places import errors
from tests.test_product_development_place_levels import (
    ACTED,
    AS_IT_STANDS,
    BOOK,
    HOLDS,
    RAISED,
    REVIEW,
    found,
    judged,
    judgings,
    kept,
    raised,
    shown,
)
from tests.test_product_development_places_page import markup_of, read

MANUAL = "Tall lamp: the maker's manual"
READ_FOR = ("--place", TABLE, "--thing", "The knob", "a knob", "worked")
BY_ITS_TITLE = "of Tall lamp, by its page's title"
UNSAID = "its words hold, but no source says of which model"


def held(*of: dict[str, Any]) -> dict[str, Any]:
    """What the run says: that the book says it, `of` giving its models, once for each entry."""
    return {**HOLDS, "said-by": [{**BOOK, "models": [], **each} for each in of or ({},)]}


BY_TITLE = held({"models": ["Tall lamp"], "models-by": "title"})


def titled(here: World, title: str | None, slug: str = "lamp-book") -> None:
    """Have research call the page of the passage `slug` this, or nothing at all."""
    evidence = here.read(EVIDENCE)
    for each in evidence["records"]:
        if each["id"] == slug:
            each.pop("title", None)
            each.update({"title": title} if title else {})
    pd.write(here.root, EVIDENCE, evidence)


@pytest.fixture
def reviewer() -> Reviewer:
    return Reviewer()


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reviewer: Reviewer) -> World:
    """The table, the book's page titled as the tall lamp's manual, and its passages read."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    here = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer(reviewer)))
    with_a_lamp(here)
    titled(here, MANUAL)
    done = decided(here, *READ_FOR)
    assert done.code == 0, done.err
    return here


# --- judging a field place ------------------------------------------------------------------------


def test_the_run_is_given_each_title_apart_from_the_passages_words(
    here: World, reviewer: Reviewer
) -> None:
    found(here, reviewer, knob(acted_on=[raised(TALL)]), **BY_TITLE)
    [handed] = judgings(here)
    assert under(handed, "its page's title") == [MANUAL]
    assert MANUAL not in under(handed, "passage lamp-book")[0]
    assert "none of the passage's own words" in text_of(handed).splitlines()[0]


def test_a_model_known_by_the_title_alone_counts_and_is_told_as_that(
    here: World, reviewer: Reviewer
) -> None:
    told = found(here, reviewer, knob(acted_on=[raised(TALL)]), **BY_TITLE)
    assert "statement-" not in told and "1 statement or mark holds" in told
    [by] = kept(here)["said-by"]
    assert (by["models"], by["models-by"], by["title"]) == ([TALL], "title", MANUAL)
    assert any(RAISED in line and "on one site" in line for line in shown(here))
    assert any(line.endswith(BY_ITS_TITLE) for line in shown(here))
    assert "Of Tall lamp, by its page's title." in read(markup_of(here))
    assert errors(here) == []


def test_a_model_the_passage_names_is_told_as_before(here: World, reviewer: Reviewer) -> None:
    found(here, reviewer, knob(acted_on=[raised(TALL)]), **HOLDS)
    assert "models-by" not in kept(here)["said-by"][0]
    assert not any("by its page's title" in line for line in shown(here))


@pytest.mark.parametrize("passage_first", [True, False])
def test_what_the_passage_names_wins_over_its_title(
    here: World, reviewer: Reviewer, passage_first: bool
) -> None:
    both = [{"models": ["Oil lamps"]}, {"models": ["Tall lamp"], "models-by": "title"}]
    place = knob(acted_on=[raised(LAMPS, TALL)])
    told = found(here, reviewer, place, **held(*(both if passage_first else reversed(both))))
    assert kept(here)["said-by"][0]["models"] == [LAMPS]
    assert "says it of Tall lamp." in told and "say it without Tall lamp" in told


def test_no_model_is_taken_from_a_title_the_run_was_not_given(
    here: World, reviewer: Reviewer
) -> None:
    titled(here, None)
    told = found(here, reviewer, knob(acted_on=[raised(TALL)]), **BY_TITLE)
    assert MANUAL not in text_of(judgings(here)[0])
    assert "Dropped 1 of what the run said" in told
    assert "models" not in kept(here)["said-by"][0]


def test_words_that_hold_with_no_model_said_are_no_words_without_a_source(
    here: World, reviewer: Reviewer
) -> None:
    told = found(here, reviewer, knob(acted_on=[raised(TALL)]), **held())
    [finding] = [line for line in told.splitlines() if "statement-" in line]
    assert "the words hold, but no source says of which model" in finding
    assert "Name a source that does, or write “model not said”" in finding
    assert "no source:" not in told
    assert "0 statements and marks hold." in told
    [line] = [each for each in shown(here) if each.startswith(f"- {RAISED}")]
    assert line.endswith(f"({UNSAID})")
    assert UNSAID.capitalize() in read(markup_of(here))
    # No why is asked for it, and none is taken.
    name = re.findall(r"statement-\d+", finding)[0]
    assert here.run("place_write", TABLE, "--despite", name, "I saw it.", DECIDED).code != 0


def test_words_no_passage_says_still_have_no_source(here: World, reviewer: Reviewer) -> None:
    nothing = {"verdict": "no-source", "said-by": [], "why": ""}
    told = found(here, reviewer, knob(acted_on=[raised(TALL)]), **nothing)
    assert "no source:" in told and "the words hold" not in told


# --- a verdict from before the title was given ----------------------------------------------------


def before(here: World, *models: str, **otherwise: Any) -> None:
    """A review kept before a run was given any title, where the book says the statement of
    `models`."""
    lay(here, knob(acted_on=[raised(TALL)], how_worked=[said("It turned.", TALL)]))
    by = pd.LIB["field_place_reviews"].SaidBy("lamp-book", "raised the wick", models)
    good = {"level": "right"}
    other = ACTED.replace("acted-on", "how-worked")
    reviewed(here, TABLE, {ACTED: {**good, "said_by": (by,), **otherwise}, other: good})


@pytest.mark.parametrize("otherwise", [{}, {"verdict": "says-more", "level": "too-narrow"}])
def test_one_that_failed_for_its_model_alone_is_judged_anew_and_once(
    here: World, reviewer: Reviewer, otherwise: dict[str, Any]
) -> None:
    before(here, **otherwise)
    if not otherwise:
        assert any("the title of its page was not looked at yet" in each for each in shown(here))
    reviewer.judging = Judge({RAISED: held()})
    assert judged(here).code == 0
    [handed] = judgings(here)
    assert [each.words for each in lines(handed) if each.is_judged] == [RAISED]
    # The title was looked at now, and says nothing of it: there is nothing more to ask.
    assert "All that `" in here.run(*AS_IT_STANDS).out and len(judgings(here)) == 1


def test_one_that_holds_is_not_judged_anew(here: World) -> None:
    before(here, TALL)
    assert "All that `" in here.run(*AS_IT_STANDS).out and judgings(here) == []


def test_one_whose_words_are_at_fault_is_not_judged_anew(here: World) -> None:
    before(here, verdict="contradicted", why="It lowered it.")
    assert "All that `" in here.run(*AS_IT_STANDS).out and judgings(here) == []


def test_a_model_known_by_a_title_counts_only_while_the_page_has_it(
    here: World, reviewer: Reviewer
) -> None:
    found(here, reviewer, knob(acted_on=[raised(TALL)]), **BY_TITLE)
    titled(here, "Small lamp: the maker's manual")
    assert not any(line.endswith(BY_ITS_TITLE) for line in shown(here))
    assert any(UNSAID in line for line in shown(here))
    reviewer.judging = Judge({RAISED: held()})
    assert judged(here).code == 0 and len(judgings(here)) == 2


def test_a_draft_judged_without_the_title_is_judged_again_with_it(
    here: World, reviewer: Reviewer
) -> None:
    titled(here, None)
    lay(here, knob(purpose=[said("It set the light.")]))
    ok(here, "place_draft", TABLE, given=json.dumps(_changed(raised(TALL))))
    reviewer.judging = Judge({RAISED: held()})
    assert "says of which model" in _judged_draft(here)
    number = len(judgings(here))
    _judged_draft(here)
    assert len(judgings(here)) == number
    titled(here, MANUAL)
    reviewer.judging = Judge({RAISED: BY_TITLE})
    assert "says of which model" not in _judged_draft(here)
    assert len(judgings(here)) > number


def _judged_draft(here: World) -> str:
    asked = here.run("place_judge", TABLE)
    done = here.run("place_judge", TABLE, DECIDED) if asked.code == 3 else asked
    assert done.code == 0, done.err
    return done.out


def _changed(statement: dict[str, Any]) -> dict[str, Any]:
    return {"used-things": [{"number": 3, "acted-on": [statement]}]}


# --- reading the passages -------------------------------------------------------------------------


def test_a_reading_names_a_model_by_the_title_and_says_so(here: World, reviewer: Reviewer) -> None:
    given: list[Handed] = []

    def reads(handed: Handed) -> dict[str, Any]:
        given.append(handed)
        quote = "Turning the knob raised the wick"
        tall = an_answer("maker-leaflet", "Its knob stands at the side", model="tall lamp")
        return answers(
            handed,
            an_answer("lamp-book", quote, model="Tall lamp"),
            an_answer("lamp-book", quote, model="Small lamp", question=None),
            tall,
        )

    here.pkit.answer = reads
    done = decided(here, "--thing", "knob", "sets the light", "worked")
    assert done.code == 0, done.err
    text = given[0].files["passages.txt"].decode("utf-8")
    assert f"its page's title\n    {MANUAL}\n" in text
    assert MANUAL not in in_file(given[0])["lamp-book"]
    of = [(each.get("model"), each.get("model-by")) for each in _answered_of_the_knob(here)]
    assert of == [("Tall lamp", "title"), (None, None), ("tall lamp", None)]
    assert errors(here) == []


def test_what_was_read_before_stays_read_once_its_page_has_a_title(here: World) -> None:
    number = len(here.pkit.handed)
    titled(here, "Another title")
    done = here.run(READ, PRODUCT, *READ_FOR)
    assert done.code == 0 and len(here.pkit.handed) == number


def test_a_model_the_passage_writes_in_other_capitals_is_the_passages(
    here: World, reviewer: Reviewer
) -> None:
    here.pkit.answer = lambda handed: answers(
        handed,
        an_answer("maker-leaflet", "Its knob stands at the side", model="TALL lamp"),
    )
    titled(here, "TALL lamp: a leaflet", "maker-leaflet")
    done = decided(here, "--thing", "knob", "sets the light", "worked")
    assert done.code == 0, done.err
    [answer] = _answered_of_the_knob(here)
    assert answer["model"] == "tall lamp" and "model-by" not in answer


def _answered_of_the_knob(here: World) -> list[dict[str, Any]]:
    """The answers the reading of the knob holds."""
    [reading] = [
        held
        for path in (here.root / f"{FOLDER}/readings").glob("*.yaml")
        if (held := here.read(path.relative_to(here.root).as_posix()))["name"] == "knob"
    ]
    return reading["answers"]


# --- what a sketch's card says --------------------------------------------------------------------


def test_the_card_of_a_sketch_says_of_which_model_its_quote_is(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    here = an_idea_at(tmp_path / "repo", monkeypatch)
    turned = "It was turned to the right."
    review = here.read(REVIEW)
    [verdict] = [
        each
        for one in review["of"]
        for each in one.get("verdicts", ())
        if each.get("words") == turned
    ]
    [by] = verdict["said-by"]
    titled(here, MANUAL, by["passage"])
    by.update({"title": MANUAL, "models": [TALL], "models-by": "title"})
    pd.write(here.root, REVIEW, review)
    assert [each.model for each in _card(here, turned).quotes] == ["Tall lamp, by its page's title"]
    del by["models"], by["models-by"]
    pd.write(here.root, REVIEW, review)
    told = _card(here, turned)
    assert told.found.startswith(UNSAID.capitalize()) and told.doubtful
    assert [each.model for each in told.quotes] == [None]


def _card(here: World, words: str) -> Any:
    [thing] = of_the_page(layered(here), "Order wheel").origin.after
    return next(each.statement for each in thing.said if each.statement.words == words)


def test_what_a_statement_is_judged_by_does_not_know_the_title(here: World) -> None:
    lay(here, knob(acted_on=[raised(TALL)]))
    first = judgeable(here, TABLE)[ACTED].key
    titled(here, "Another title")
    assert judgeable(here, TABLE)[ACTED].key == first
