"""What the fact review of a field place says beside a statement's words (DEC-020 point 2; DEC-021
point 2): whether it is said of just what its source speaks of, and whether a passage it cites means
each used thing it names. Through `place judge` on an oil lamp's table, by the stand-in reviewer of
`tests/product_development_place_judging.py`, as `show`, `status` and the findings then tell it, and
beside verdicts given before either was judged. No agent runs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_field_place import lay
from tests.product_development_lamp import (
    FLAME,
    KNOB,
    LAMPS,
    TABLE,
    TALL,
    WICK,
    WICKED,
    knob,
    said,
    table,
    thing,
    with_a_lamp,
)
from tests.product_development_place_judging import (
    Judge,
    Reviewer,
    is_judging,
    lines,
    text_of,
    under,
)
from tests.product_development_place_review import judgeable, reviewed
from tests.product_development_reading import decided
from tests.product_development_viewer import FOLDER, PRODUCT, Handed, Viewer
from tests.product_development_world import DECIDED, World, ok
from tests.test_product_development_acted_on import acts
from tests.test_product_development_field_places import errors

REVIEW = f"{FOLDER}/{TABLE}.fact-review.yaml"
AS_IT_STANDS = ("place_judge", TABLE, "--as-it-stands")
ACTED = "/used-things/2/acted-on/0"

RAISED = "Turning it raised the wick."
OF = ["Oil lamps", "Lamps with a wick", "Tall lamp"]
BOOK = {"passage": "lamp-book", "quote": "Turning the knob raised the wick", "models": OF}
#: What the run says of a statement held by the book, at its level.
HOLDS = {"verdict": "holds", "said-by": [BOOK], "level": "right"}


def names(*meant: bool | str, **more: Any) -> dict[str, Any]:
    """What the run says of each thing named, in their order: that the book means it, or not, or
    that the passage given does."""
    found = [
        {"name": number, "meant": bool(each), "passages": [_by(each)] if each else [], "why": ""}
        for number, each in enumerate(meant, 1)
    ]
    return {"names": [{**each, **more} for each in found]}


def _by(meant: bool | str) -> str:
    return meant if isinstance(meant, str) else "lamp-book"


@pytest.fixture
def reviewer() -> Reviewer:
    return Reviewer()


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reviewer: Reviewer) -> World:
    """The table, its passages read for its knob."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    here = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer(reviewer)))
    with_a_lamp(here)
    done = decided(here, "--place", TABLE, "--thing", "The knob", "a knob", "worked")
    assert done.code == 0, done.err
    return here


def raised(*of: str, **more: Any) -> dict[str, Any]:
    return said(RAISED, *of, **more)


def judged(here: World, *flags: str) -> pd.Run:
    """`place judge` of the table as it is kept, as a person says yes to it."""
    asked = here.run(*AS_IT_STANDS, *flags)
    return here.run(*AS_IT_STANDS, *flags, DECIDED) if asked.code == 3 else asked


def judgings(here: World) -> list[Handed]:
    return [each for each in here.pkit.handed if is_judging(each)]


def found(here: World, reviewer: Reviewer, place: dict[str, Any], **given: Any) -> str:
    """What judging `place` prints, where the run gives this on the statement of the knob."""
    lay(here, place)
    reviewer.judging = Judge({RAISED: given})
    done = judged(here)
    assert done.code == 0, done.err
    return done.out


def kept(here: World) -> dict[str, Any]:
    """The verdict the review keeps on the statement of the knob."""
    every = [each for one in here.read(REVIEW)["of"] for each in one.get("verdicts", ())]
    [verdict] = [each for each in every if each.get("words") == RAISED]
    return verdict


def shown(here: World, thing_id: str = KNOB) -> list[str]:
    return [line.strip() for line in ok(here, "show", thing_id).splitlines()]


def status(here: World) -> str:
    """What the status says is open of the table."""
    told = [line.strip() for line in ok(here, "status").splitlines()]
    return told[next(at for at, each in enumerate(told) if each.startswith(TABLE)) + 1]


NAMES_WICK = {"used-things": [WICK]}


# --- what the run is given -----------------------------------------------------------------------


def test_the_run_is_told_the_things_a_statement_names_and_the_levels_there_are(
    here: World, reviewer: Reviewer
) -> None:
    both = raised(TALL, **{"used-things": [WICK, FLAME]})
    found(here, reviewer, knob(acted_on=[both]), **HOLDS, **names(True, True))
    [handed] = judgings(here)
    text = text_of(handed)
    assert "Names: (1) The wick; (2) The flame" in text
    [levels] = under(handed, "the models there are")
    assert "Lamps with a wick: a group of types; is one of Oil lamps" in levels
    assert "Tall lamp: a type; is one of Lamps with a wick" in levels
    assert "its `level`" in handed.brief and "its `names`" in handed.brief


# --- the things it names -------------------------------------------------------------------------


def test_a_thing_the_passage_means_is_judged_and_told_at_both_ends(
    here: World, reviewer: Reviewer
) -> None:
    found(here, reviewer, knob(acted_on=[raised(TALL, **NAMES_WICK)]), **HOLDS, **names(True))
    [act] = acts(here).on(WICK)
    assert (act.judged, act.sure.state, act.sure.sites) == ("holds", "sites", 1)
    meant = f"says so of: {WICK} The wick  (that one meant: yes, on one site)"
    assert meant in shown(here) and meant in shown(here, WICK)
    assert kept(here)["said-by"][0]["used-things"] == [WICK]
    assert errors(here) == []


def test_a_wrong_thing_named_is_found_and_taken_off_its_statement_stays(
    here: World, reviewer: Reviewer
) -> None:
    both = raised(TALL, **{"used-things": [WICK, FLAME]})
    told = found(here, reviewer, knob(acted_on=[both]), **HOLDS, **names(True, False))
    assert "It names The flame, which no passage it cites means." in told
    [by_wick], [by_flame] = acts(here).on(WICK), acts(here).on(FLAME)
    assert (by_wick.judged, by_flame.judged) == ("holds", "says-more")
    assert (by_wick.sure.state, by_flame.sure.state) == ("sites", "contested")
    assert any(RAISED in line and "on one site" in line for line in shown(here))
    assert "1 thing named that no passage means" in status(here)
    assert errors(here) == []
    # The name is taken off, and what is left of it holds.
    told = found(
        here, reviewer, knob(acted_on=[raised(TALL, **NAMES_WICK)]), **HOLDS, **names(True)
    )
    assert "statement-" not in told
    assert acts(here).on(FLAME) == ()
    assert acts(here).on(WICK)[0].judged == "holds"


def test_one_with_a_wrong_thing_named_counts_neither_as_holding_nor_on_one_site(
    here: World, reviewer: Reviewer
) -> None:
    told = found(
        here, reviewer, knob(acted_on=[raised(TALL, **NAMES_WICK)]), **HOLDS, **names(False)
    )
    assert "It names The wick, which no passage it cites means." in told
    assert "0 statements and marks hold." in told


def test_a_thing_not_meant_takes_the_persons_why(here: World, reviewer: Reviewer) -> None:
    found(here, reviewer, knob(acted_on=[raised(TALL, **NAMES_WICK)]), **HOLDS, **names(False))
    name = f"statement-{kept(here)['number']}"
    ok(here, "place_write", TABLE, "--despite", name, "I saw it.", DECIDED)
    assert "kept against its review, because I saw it." in "\n".join(shown(here))
    assert errors(here) == []


def test_naming_a_thing_later_has_the_statement_judged_again(
    here: World, reviewer: Reviewer
) -> None:
    found(here, reviewer, knob(acted_on=[raised(TALL)]), **HOLDS)
    lay(here, knob(acted_on=[raised(TALL, **NAMES_WICK)]))
    assert acts(here).on(WICK)[0].judged == "not-judged"
    reviewer.judging = Judge({RAISED: {**HOLDS, **names(True)}})
    assert judged(here).code == 0
    assert len(judgings(here)) == 2
    assert acts(here).on(WICK)[0].judged == "holds"


def test_a_verdict_on_a_thing_counts_only_while_that_has_its_name(
    here: World, reviewer: Reviewer
) -> None:
    acted = [raised(TALL, **NAMES_WICK)]
    found(here, reviewer, knob(acted_on=acted), **HOLDS, **names(True))
    lay(here, table(thing(3, "The knob", acted_on=acted), thing(4, "The spirit flask")))
    assert acts(here).on(WICK)[0].judged == "not-judged"
    assert any(RAISED in line and "on one site" in line for line in shown(here))


@pytest.mark.parametrize(
    "given",
    [
        {},
        {"names": [{"name": 1, "meant": True, "passages": []}]},
        names("maker-leaflet"),
        {"names": [{"name": 7, "meant": True, "passages": ["lamp-book"]}]},
        {"names": [{"name": 1, "meant": "surely", "passages": ["lamp-book"]}]},
    ],
)
def test_what_says_nothing_that_stands_of_a_thing_leaves_it_not_judged(
    here: World, reviewer: Reviewer, given: dict[str, Any]
) -> None:
    told = found(here, reviewer, knob(acted_on=[raised(TALL, **NAMES_WICK)]), **HOLDS, **given)
    assert acts(here).on(WICK)[0].judged == "not-judged"
    assert "Nobody judged whether a passage it cites means The wick." in told
    assert ("Dropped 1 of what the run said" in told) == bool(given)
    assert "1 thing named and not judged" in status(here)


def test_of_several_words_on_one_thing_the_worst_stands(here: World, reviewer: Reviewer) -> None:
    both = {"names": [*names(True)["names"], *names(False)["names"]]}
    found(here, reviewer, knob(acted_on=[raised(TALL, **NAMES_WICK)]), **HOLDS, **both)
    assert acts(here).on(WICK)[0].judged == "says-more"


def test_a_contested_act_never_stands_above_one_that_holds(here: World) -> None:
    first, second = raised(TALL, **NAMES_WICK), said("It lifted it.", TALL, **NAMES_WICK)
    lay(here, knob(acted_on=[first, second]))
    reviews = pd.LIB["field_place_reviews"]
    against = reviews.NamedJudged(WICK, "The wick", "says-more")
    holds = reviews.NamedJudged(WICK, "The wick", "holds")
    by = (reviews.SaidBy("lamp-book", "raised the wick", (TALL,), used_things=(WICK,)),)
    second_at = ACTED.replace("acted-on/0", "acted-on/1")
    level = {"level": "right"}
    reviewed(
        here,
        TABLE,
        {
            ACTED: {"named": (against,), **level},
            second_at: {"named": (holds,), "said_by": by, **level},
        },
    )
    assert [each.statement.words for each in acts(here).on(WICK)] == ["It lifted it.", RAISED]
    assert [each.statement.words for each in acts(here).of(KNOB)] == ["It lifted it.", RAISED]
    told = [line for line in shown(here, WICK) if line.startswith("- ")]
    assert told[0].startswith("- It lifted it.") and told[1].startswith(f"- {RAISED}")


# --- the level it is said of ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("level", "said_so"),
    [
        ("too-general", "said of more than its source speaks of"),
        ("too-narrow", "said of less than its source speaks of"),
    ],
)
def test_a_statement_at_the_wrong_level_is_found_though_its_words_hold(
    here: World, reviewer: Reviewer, level: str, said_so: str
) -> None:
    told = found(here, reviewer, knob(acted_on=[raised(LAMPS)]), **{**HOLDS, "level": level})
    assert kept(here)["verdict"] == "says-more" and kept(here)["level"] == level
    assert f"It is {said_so}." in told and "said of Oil lamps" in told
    [line] = [each for each in shown(here) if each.startswith(f"- {RAISED}")]
    assert line.endswith(f"(contested; {said_so})")
    assert status(here).startswith("1 contested, 1 at the wrong level")
    assert errors(here) == []


def test_a_statement_at_its_own_level_holds_and_nothing_of_it_is_open(
    here: World, reviewer: Reviewer
) -> None:
    told = found(here, reviewer, knob(acted_on=[raised(WICKED)]), **HOLDS)
    assert "statement-" not in told
    assert kept(here)["level"] == "right"
    assert "All that `" in here.run(*AS_IT_STANDS).out


@pytest.mark.parametrize("given", [None, "general"])
def test_a_level_the_run_did_not_say_is_not_judged_and_judged_by_the_next_call(
    here: World, reviewer: Reviewer, given: str | None
) -> None:
    told = found(here, reviewer, knob(acted_on=[raised(TALL)]), **{**HOLDS, "level": given})
    assert "Nobody judged whether its source speaks of just what it is said of." in told
    assert "its level not judged" in "\n".join(shown(here))
    assert status(here) == "1 statement whose level is not judged"
    reviewer.judging = Judge({RAISED: HOLDS})
    assert "statement-" not in judged(here).out
    assert len(judgings(here)) == 2


def test_a_statement_that_names_no_model_has_no_level(here: World, reviewer: Reviewer) -> None:
    told = found(here, reviewer, knob(acted_on=[raised()]), verdict="holds", **{"said-by": [BOOK]})
    assert "statement-" not in told
    assert "level" not in kept(here)


def test_that_one_had_none_is_judged_with_its_level(here: World, reviewer: Reviewer) -> None:
    lay(here, knob(had_none=[raised(LAMPS)]))
    reviewer.judging = Judge({RAISED: {**HOLDS, "level": "too-general"}})
    assert judged(here).code == 0
    [line] = [each for each in lines(judgings(here)[0]) if each.words == RAISED]
    assert "where there was none" in line.head
    assert any("contested; said of more" in each for each in shown(here) if RAISED in each)


# --- a verdict from before there were either -----------------------------------------------------


def test_a_verdict_given_before_counts_and_says_not_judged_of_what_it_never_covered(
    here: World, reviewer: Reviewer
) -> None:
    lay(here, knob(acted_on=[raised(TALL, **NAMES_WICK)], how_worked=[said("It turned.")]))
    reviewed(here, TABLE)
    before = json.dumps(here.read(REVIEW))
    assert "level" not in before and "used-things" not in before
    assert errors(here) == []
    [line] = [each for each in shown(here) if each.startswith(f"- {RAISED}")]
    assert line.endswith("(on one site; its level not judged)")
    assert acts(here).on(WICK)[0].judged == "not-judged"
    # Only the statement that has either is judged again.
    reviewer.judging = Judge({RAISED: {**HOLDS, **names(True)}})
    assert judged(here).code == 0
    [handed] = judgings(here)
    assert [each.words for each in lines(handed) if each.is_judged] == [RAISED]


def test_a_verdict_given_before_is_good_where_there_is_neither(here: World) -> None:
    lay(here, knob(how_worked=[said("It turned.")]))
    reviewed(here, TABLE)
    assert "All that `" in here.run(*AS_IT_STANDS).out and judgings(here) == []


def test_what_a_statement_is_judged_by_did_not_change_for_one_that_names_nothing(
    here: World,
) -> None:
    lay(here, knob(acted_on=[raised(TALL)]))
    each = judgeable(here, TABLE)[ACTED]
    content = {
        **{"used-thing": 3, "name": "The knob", "part": "acted-on", "words": RAISED},
        **{"holds-for": None, "models": [TALL]},
    }
    passages = pd.LIB["fact_passages"].of_product(here.root, pd.LOCATION, PRODUCT)
    cited = [{"passage": "lamp-book", "words": passages["lamp-book"].fingerprint}]
    of = {"of": "field-place:statement", "content": {**content, "passages": cited}}
    assert each.key == pd.LIB["fingerprint"].take(of)


def test_a_passage_that_addresses_an_ai_means_nothing_by_itself(
    here: World, reviewer: Reviewer
) -> None:
    beside = pd.LIB["place_beside"]
    lay(here, knob(acted_on=[raised(TALL, **NAMES_WICK)]))
    each = judgeable(here, TABLE)[ACTED]
    odd = pd.LIB["field_place_reviews"].SaidBy("lamp-book", "raised the wick", (), True)
    limits = pd.LIB["fact_limits"].read()
    read = beside.read(each, {**HOLDS, **names(True)}, (odd,), limits)
    assert read.named[0].verdict == "not-judged" and read.said_by[0].used_things == ()
