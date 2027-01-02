"""Writing a field place with its review (product-development DEC-017 points 3, 4 and 7), through
the commands `place write`, `place set-aside` and `place judge --as-it-stands`: what was judged is
what is written; what the review goes against, and what is left out and would mislead, is written
only with the person's why, and shown so; why there is no review is written by the command alone, or
as the person's word. No agent judges here: a stand-in answers each run
(`tests/product_development_place_judging.py`)."""

from __future__ import annotations

import dataclasses
import re
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_place_judging as feast
from tests import product_development_world as pd
from tests.product_development_place_judging import (
    COUPLES_PAID,
    EVERY_COUPLE,
    FIDDLE,
    FROM_THE_LOFT,
    INNKEEPER_PAID,
    LAST_DANCE,
    MOST_COUPLES,
    OPENED,
    PASSAGES,
    PLACE,
    PLACE_FILE,
    REVIEW_FILE,
    WAITS,
    Judge,
    Reviewer,
    drafted,
    is_judging,
    judged,
    left,
    lines,
    read_for,
    statement,
    under,
    written,
)
from tests.product_development_reading import CUT, FOLDER, PRODUCT, keep, quoted_for
from tests.product_development_viewer import Viewer
from tests.product_development_world import DECIDED, World, ok

MORE = {"verdict": "says-more", "said-by": [], "why": "The letter says most."}
HOME = "Some couples went home before the last dance."

#: An element that takes after a thing of the floor, and the product's links.
DRUM = f"{PRODUCT}--el-001-drum"
LINKS_FILE = f"{FOLDER}/{PRODUCT}--takes-after.yaml"

#: The person's whys for both, as `place write` takes them.
KEPT = ("--despite", "statement-4", "The priest told us so.")
LEFT = (
    *("--despite", "left-out-1", "It belongs to another feast."),
    *("--left-out", "left-out-1", "That a few had gone home by then."),
)


@pytest.fixture
def reviewer() -> Reviewer:
    return Reviewer(reading=feast.reads)


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reviewer: Reviewer) -> World:
    """A draft of the floor that waits, over four passages that were read for it."""
    world = quoted_for(tmp_path / "repo", monkeypatch, Viewer(reviewer))
    keep(world, PASSAGES)
    drafted(world, feast.draft())
    read_for(world)
    return world


@pytest.fixture
def kept(here: World) -> World:
    """The same, judged with all of it holding, and written."""
    assert judged(here).code == 0
    assert written(here).code == 0
    return here


def place(here: World) -> dict[str, Any]:
    return pd.read(here.root, PLACE_FILE)


def review(here: World) -> dict[str, dict[str, Any]]:
    """What the kept review holds, by the name of the account's place and of each thing."""
    return {each["name"]: each for each in pd.read(here.root, REVIEW_FILE)["of"]}


def judgings(here: World) -> int:
    return sum(map(is_judging, here.pkit.handed))


def sound(here: World) -> bool:
    found = [
        *pd.LIB["checks"].check(here.root).findings,
        *pd.LIB["holding"].data_validation(here.root, here.root, pd.LOCATION),
    ]
    return not [each for each in found if each.severity == "error"]


# --- what was judged is what is written -----------------------------------------------------------


def test_a_draft_is_written_with_its_review_beside_it(here: World) -> None:
    told = judged(here).out
    assert f"To write it: `pkit product place write {PLACE}`" in told
    assert not (here.root / REVIEW_FILE).exists()
    assert written(here).code == 0
    held = review(here)
    assert set(held) == {feast.NAME, "Last dance", "Fiddle"}
    assert held["Last dance"]["passages"] == {"kept": 4, "read": 4}
    numbers = [each["number"] for one in held.values() for each in one["verdicts"]]
    assert sorted(numbers) == list(range(1, 9))
    assert not (here.root / WAITS).exists()
    assert sound(here)
    assert "on one site" in ok(here, "show", PLACE)


def test_a_draft_nobody_judged_is_refused(here: World) -> None:
    done = written(here)
    assert done.code == 1 and not (here.root / PLACE_FILE).exists()
    assert "nobody held this against what research quoted yet" in done.err
    assert f"`pkit product place judge {PLACE}`" in done.err


def test_a_draft_whose_words_changed_since_its_review_is_refused(here: World) -> None:
    judged(here)
    draft = feast.draft()
    draft["used-things"][0]["how-worked"] = [statement(MOST_COUPLES)]
    drafted(here, draft)
    done = written(here)
    assert done.code == 1 and not (here.root / PLACE_FILE).exists()
    assert "the words changed since they were judged, of `Last dance`" in done.err


@pytest.mark.parametrize(
    "changed",
    [
        {"holds-for": "The feast of 1911"},
        {"sources": ["newspaper"]},
        {"sources": ["parish-letter", "newspaper"]},
    ],
    ids=["its-limit", "its-passage", "one-passage-more"],
)
def test_a_statement_is_more_than_its_words(here: World, changed: dict[str, Any]) -> None:
    judged(here)
    draft = feast.draft()
    draft["used-things"][0]["how-worked"] = [{**statement(EVERY_COUPLE), **changed}]
    drafted(here, draft)
    assert "the words changed since" in written(here).err


def test_a_passage_that_changed_since_has_the_draft_judged_again(here: World) -> None:
    judged(here)
    keep(here, {**PASSAGES, "parish-letter": "Most couples danced on, and the eldest opened."})
    drafted(here, feast.draft())
    assert "the words changed since" in written(here).err


def test_what_the_person_says_yes_to_is_what_is_open_and_what_is_one(
    here: World, reviewer: Reviewer
) -> None:
    reviewer.judging = Judge({EVERY_COUPLE: MORE})
    judged(here)
    asked = here.run("place_write", PLACE, *KEPT)
    assert asked.code == 3
    assert f"{FIDDLE}  Fiddle" in asked.out and "each of them one thing" in asked.out
    # What holds stands as a number, and only what is open in its words.
    assert EVERY_COUPLE in asked.out and INNKEEPER_PAID not in asked.out
    assert "7 statements and marks hold" in asked.out
    assert "An agent compared the rest with their passages. You did not." in asked.out
    assert "Kept against the review, statement-4, since The priest told us so." in asked.out


def test_a_review_told_otherwise_than_it_was_shown_is_refused(here: World) -> None:
    judged(here)
    # Only a question is new, so nothing is judged again, and the person saw another draft.
    draft = {**feast.draft(), "questions": [{"question": "Who swept the floor?"}]}
    drafted(here, draft)
    done = written(here)
    assert done.code == 1 and "not what was shown last" in done.err
    before = judgings(here)
    assert judged(here).code == 0 and judgings(here) == before
    assert written(here).code == 0


def test_a_later_change_asks_for_a_new_yes(kept: World) -> None:
    drafted(kept, {"used-things": [{"number": 1, "how-worked": [statement(MOST_COUPLES)]}]}, PLACE)
    asked = kept.run("place_judge", PLACE)
    assert asked.code == 3


def test_what_a_change_leaves_alone_keeps_its_verdicts(kept: World) -> None:
    before = review(kept)
    drafted(kept, {"used-things": [{"number": 1, "how-worked": [statement(MOST_COUPLES)]}]}, PLACE)
    assert judged(kept).code == 0 and written(kept).code == 0
    after = review(kept)
    assert after["Fiddle"] == before["Fiddle"]
    words = [each.get("words") for each in after["Last dance"]["verdicts"]]
    assert words == [MOST_COUPLES, None]


# --- the person's whys ----------------------------------------------------------------------------


def open_points(reviewer: Reviewer) -> None:
    """Have the review go against one statement, and find one thing left out."""
    reviewer.judging = Judge({EVERY_COUPLE: MORE}, [left(HOME, 1, thing=2)])


def test_nothing_goes_against_its_review_without_a_why(here: World, reviewer: Reviewer) -> None:
    open_points(reviewer)
    told = judged(here).out
    assert '--despite statement-4 "<why>" --despite left-out-1 "<why>" --left-out' in told
    for given in ((), KEPT, LEFT, (*KEPT, *LEFT[:3]), (*KEPT, *LEFT[3:])):
        done = written(here, *given)
        assert done.code == 1 and "no why is given" in done.err, given
    assert not (here.root / PLACE_FILE).exists()


def test_what_is_kept_against_its_review_is_written_with_the_why_and_shown_so(
    here: World, reviewer: Reviewer
) -> None:
    open_points(reviewer)
    judged(here)
    assert written(here, *KEPT, *LEFT).code == 0
    dance = place(here)["used-things"][0]
    [against] = dance["kept-against"]
    assert (against["part"], against["words"], against["why"]) == (
        *("how-worked", EVERY_COUPLE),
        "The priest told us so.",
    )
    [gone] = dance["left-out"]
    assert gone["words"] == "That a few had gone home by then." and gone["by"] == pd.PERSON
    assert sound(here)
    shown = ok(here, "show", PLACE)
    assert f"{EVERY_COUPLE}  (contested)" in shown and "The priest told us so." in shown
    assert "That a few had gone home by then." in shown and HOME not in shown


@pytest.mark.parametrize(
    ("given", "said"),
    [
        (("--despite", "statement-1", "So."), "asks for no why against `statement-1`"),
        ((*KEPT, *KEPT), "is given twice"),
        (("--despite", "statement-4", "  "), "no words"),
        (("--left-out", "statement-4", "So."), "asks for no words for `statement-4`"),
        ((*KEPT, *LEFT[:3], "--left-out", "left-out-1", HOME.upper()), "in the review's words"),
    ],
    ids=["holds", "twice", "empty", "no-omission", "the-reviews-words"],
)
def test_a_why_that_answers_nothing_is_refused(
    here: World, reviewer: Reviewer, given: tuple[str, ...], said: str
) -> None:
    open_points(reviewer)
    judged(here)
    done = written(here, *given)
    assert done.code == 1 and said in done.err


def test_what_was_kept_against_its_review_is_not_asked_again(
    here: World, reviewer: Reviewer
) -> None:
    open_points(reviewer)
    judged(here)
    written(here, *KEPT, *LEFT)
    # Another part of the same thing changes, and the run finds again what was left out knowingly.
    clogs = {"number": 1, "acted-on": [statement("They wore clogs.")]}
    drafted(here, {"used-things": [clogs]}, PLACE)
    reviewer.judging = Judge(left_out=[left(HOME, 1, known=1)])
    judged(here)
    handed = [each for each in here.pkit.handed if is_judging(each)][-1]
    assert under(handed, "left out knowingly 1") == ["That a few had gone home by then."]
    assert [each.words for each in lines(handed) if each.is_judged] == ["They wore clogs."]
    assert written(here).code == 0
    dance = place(here)["used-things"][0]
    assert len(dance["kept-against"]) == len(dance["left-out"]) == 1


def test_a_why_goes_once_it_is_of_nothing(here: World, reviewer: Reviewer) -> None:
    open_points(reviewer)
    judged(here)
    written(here, *KEPT, *LEFT)
    drafted(here, {"used-things": [{"number": 1, "how-worked": [statement(MOST_COUPLES)]}]}, PLACE)
    reviewer.judging = Judge()
    judged(here)
    assert written(here).code == 0
    dance = place(here)["used-things"][0]
    assert "kept-against" not in dance and "left-out" not in dance
    assert review(here)["Last dance"]["left-out"] == []


# --- a link that takes in what is written ---------------------------------------------------------

BROKE = "A string broke at every feast."


def test_a_gap_a_link_fills_with_what_is_contested_asks_for_no_look(
    kept: World, reviewer: Reviewer
) -> None:
    """The person just let it stand, so the link records that they knew."""
    drum = ("--element", "drum", "product", "Keeps the time")
    ok(kept, "element_new_together", PRODUCT, DECIDED, *drum)
    ok(kept, "element_takes_after_new", DRUM, FIDDLE, "--take", "It leads them all", DECIDED)
    fiddle = {"number": 2, "went-wrong": [statement(BROKE, "newspaper")]}
    drafted(kept, {"used-things": [fiddle]}, PLACE)
    reviewer.judging = Judge({BROKE: MORE})
    [finding] = set(re.findall(r"--despite (statement-\d+)", judged(kept).out))
    done = written(kept, "--despite", finding, "The innkeeper told us so.")
    assert done.code == 0, done.err
    [link] = pd.kept(kept, LINKS_FILE)["links"]
    assert [each["words"] for each in link["contested"]] == [BROKE]
    assert f"{BROKE}  (contested)" in ok(kept, "show", PLACE)
    assert "needs a look" not in ok(kept, "status")
    assert sound(kept)


# --- why there is no review -----------------------------------------------------------------------


def test_why_no_review_was_made_is_written_from_the_run_that_was_tried(
    here: World, reviewer: Reviewer
) -> None:
    reviewer.judging = lambda _: CUT
    assert judged(here).code == 1
    asked = here.run("place_write", PLACE)
    # Nobody looked, so the person is shown each statement beside its passage.
    assert f'parish-letter: "{PASSAGES["parish-letter"]}"' in asked.out
    assert "Not reviewed: Fiddle, since the run did not end in its time." in asked.out
    assert "unchecked" in asked.out and "You did not." not in asked.out
    assert written(here).code == 0
    assert review(here)["Fiddle"]["not-reviewed"] == {
        "why": "timed-out",
        "words": "the run did not end in its time",
    }
    assert sound(here) and "(not reviewed)" in ok(here, "show", PLACE)


def test_what_the_run_left_unjudged_is_shown_in_full(here: World, reviewer: Reviewer) -> None:
    reviewer.judging = Judge({EVERY_COUPLE: {"said-by": []}})
    assert judged(here).code == 0
    asked = here.run("place_write", PLACE).out
    assert "not judged: “Every couple" in asked and "unchecked" in asked
    assert f'parish-letter: "{PASSAGES["parish-letter"]}"' in asked


def test_that_the_person_wants_no_review_is_written_as_their_word(here: World) -> None:
    asked = here.run("place_write", PLACE, "--unreviewed")
    assert asked.code == 3
    assert "Not reviewed, since you want no review of it: " in asked.out
    assert INNKEEPER_PAID in asked.out
    assert written(here, "--unreviewed").code == 0
    declined = review(here)["Fiddle"]["declined"]
    assert declined["by"] == pd.PERSON and "not-reviewed" not in review(here)["Fiddle"]
    assert sound(here)


def test_what_was_judged_is_no_more_to_be_declined(here: World, reviewer: Reviewer) -> None:
    open_points(reviewer)
    judged(here)
    done = written(here, "--unreviewed")
    assert done.code == 1 and "leave `--unreviewed` out" in done.err


def test_what_was_judged_still_takes_its_why_beside_what_is_declined(
    here: World, reviewer: Reviewer
) -> None:
    open_points(reviewer)
    judged(here)
    draft = feast.draft()
    draft["used-things"][1]["how-worked"] = [statement("It was played.", "fiddlers-book")]
    drafted(here, draft)
    assert "no why is given" in written(here, "--unreviewed").err
    assert written(here, "--unreviewed", *KEPT, *LEFT).code == 0
    held = review(here)
    assert "declined" in held["Fiddle"] and "declined" not in held["Last dance"]


def test_a_change_that_says_nothing_of_the_field_needs_no_review(kept: World) -> None:
    drafted(kept, {"questions": [{"question": "Who swept the floor?"}]}, PLACE)
    assert written(kept).code == 0
    drafted(kept, {"name": "The dance floor"}, PLACE)
    done = written(kept, "--despite", "statement-1", "So.")
    assert done.code == 1 and "nothing in this is judged" in done.err
    assert written(kept).code == 0


# --- a thing set aside ----------------------------------------------------------------------------

ASIDE = ("place_set_aside", FIDDLE, "--why", "It is no thing of the floor.")


def aside(here: World, *given: str) -> pd.Run:
    asked = here.run(*ASIDE, *given)
    return here.run(*ASIDE, *given, DECIDED) if asked.code == 3 else asked


def test_a_thing_set_aside_is_judged_for_what_the_place_then_leaves_out(
    kept: World, reviewer: Reviewer
) -> None:
    refused = aside(kept)
    assert refused.code == 1 and "--judge`" in refused.err
    clapped = left("They danced to clapping hands.", 1, part="steps")
    reviewer.judging = Judge(left_out=[clapped])
    done = aside(kept, "--judge")
    assert done.code == 0, done.err
    handed = [each for each in kept.pkit.handed if is_judging(each)][-1]
    [gone] = under(handed, "taken out of the place")
    assert gone == "Fiddle Why: It is no thing of the floor."
    assert any("clapping hands" in each for each in under(handed, "answer "))
    assert "set-aside" not in str(place(kept)["used-things"][1]["states"])
    assert "no why is given" in aside(kept).err
    given = (
        *("--despite", "left-out-1", "It was once."),
        *("--left-out", "left-out-1", "That once they danced to clapping."),
    )
    assert aside(kept, *given).code == 0
    account = place(kept)["account"]
    assert account["left-out"][0]["part"] == "steps"
    assert place(kept)["used-things"][1]["states"][-1]["state"] == "set-aside"
    assert review(kept)[feast.NAME]["left-out"][0]["misleads"] and sound(kept)


def test_what_takes_the_place_of_a_thing_set_aside_is_told_with_it(kept: World) -> None:
    judged_with = aside(kept, "--replaced-by", LAST_DANCE, "--judge")
    assert judged_with.code == 0, judged_with.err
    handed = [each for each in kept.pkit.handed if is_judging(each)][-1]
    said = under(handed, "said of what takes its place")
    assert f"Of: Last dance {EVERY_COUPLE}" in said
    # Set aside for something else than was judged, or for nothing, it is judged again.
    assert "the words changed since they were judged" in aside(kept).err
    assert aside(kept, "--replaced-by", LAST_DANCE).code == 0


def test_a_thing_is_set_aside_without_a_review_on_the_persons_word(kept: World) -> None:
    assert aside(kept, "--unreviewed").code == 0
    assert "declined" in review(kept)[feast.NAME]


def test_a_place_set_aside_whole_is_not_judged(kept: World) -> None:
    whole = ("place_set_aside", PLACE, "--why", "It was no place.")
    assert "nothing of this is judged" in kept.run(*whole, "--judge").err
    before = review(kept)
    ok(kept, *whole, DECIDED)
    assert review(kept) == before


# --- a place as it stands -------------------------------------------------------------------------

AS_IT_STANDS = (PLACE, "--as-it-stands")


def test_a_kept_place_is_judged_as_it_stands_and_its_review_kept_at_once(here: World) -> None:
    written(here, "--unreviewed")
    done = judged(here, *AS_IT_STANDS)
    assert done.code == 0, done.err
    assert f"Kept the review of `{PLACE}`: `{REVIEW_FILE}`." in done.out
    assert all("declined" not in each for each in review(here).values())
    assert sound(here)
    again = here.run("place_judge", *AS_IT_STANDS)
    assert again.code == 0 and "was judged, and no passage was added since" in again.out


def test_the_command_named_lists_all_that_was_found_once_the_review_is_kept(
    here: World, reviewer: Reviewer
) -> None:
    written(here, "--unreviewed")
    never = here.run("place_judge", *AS_IT_STANDS, "--findings")
    assert never.code == 1 and "nothing of this was judged" in never.err
    unsourced = {"verdict": "no-source", "said-by": [], "why": ""}
    words = ("They danced there.", OPENED, INNKEEPER_PAID, COUPLES_PAID, FROM_THE_LOFT)
    harmless = left("It had four strings.", 1, thing=3, misleads=False)
    reviewer.judging = Judge(
        {EVERY_COUPLE: MORE, **dict.fromkeys(words, unsourced)}, [left(HOME, 1, thing=2), harmless]
    )
    done = judged(here, *AS_IT_STANDS)
    assert f"Kept the review of `{PLACE}`" in done.out and not (here.root / WAITS).exists()
    [named] = re.findall(r"more, which `pkit product place judge ([^`]*)` lists", done.out)
    before = judgings(here)
    told = ok(here, "place_judge", *named.split())
    assert judgings(here) == before
    for each in (*words, EVERY_COUPLE, HOME, "It had four strings."):
        assert each in told
    assert "not found, Fiddle: " in told
    assert "has them judged" not in told


def test_what_was_found_of_a_kept_place_says_what_is_to_be_judged_since(
    kept: World, reviewer: Reviewer
) -> None:
    keep(kept, {**PASSAGES, "diary": "We danced until dawn that year."})
    told = ok(kept, "place_judge", *AS_IT_STANDS, "--findings")
    assert "8 statements and marks hold" in told
    assert "or passages were added since, of: " in told and "Last dance, Fiddle" in told
    # A later try that gave nothing is told beside what the earlier review found.
    reviewer.judging = lambda _: CUT
    assert judged(kept, *AS_IT_STANDS).code == 1
    told = ok(kept, "place_judge", *AS_IT_STANDS, "--findings")
    assert "8 statements and marks hold" in told
    assert "Not reviewed: Fiddle, since the run did not end in its time." in told


def test_passages_added_since_have_a_kept_place_judged_again(kept: World) -> None:
    before = judgings(kept)
    keep(kept, {**PASSAGES, "diary": "We danced until dawn that year."})
    assert judged(kept, *AS_IT_STANDS).code == 0
    handed = [each for each in kept.pkit.handed if is_judging(each)][before]
    assert len([each for each in lines(handed) if each.is_judged]) == 8
    assert review(kept)["Fiddle"]["passages"] == {"kept": 5, "read": 4}


def test_a_kept_statement_the_review_goes_against_reads_contested_and_takes_a_why_later(
    here: World, reviewer: Reviewer
) -> None:
    written(here, "--unreviewed")
    open_points(reviewer)
    assert judged(here, *AS_IT_STANDS).code == 0
    assert f"{EVERY_COUPLE}  (contested)" in ok(here, "show", PLACE)
    done = written(here, *KEPT, *LEFT)
    assert done.code == 0, done.err
    dance = place(here)["used-things"][0]
    assert dance["kept-against"][0]["why"] == "The priest told us so."
    # Answered once, neither asks for a why again.
    assert "asks for no why against `statement-4`" in written(here, *KEPT).err


def test_a_judging_as_it_stands_that_was_cut_goes_on_and_keeps_nothing_before(
    here: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    written(here, "--unreviewed")
    times = iter([True, False, False])
    monkeypatch.setattr(pd.LIB["looking_run"], "has_whole_time", lambda *_: next(times))
    limits = pd.LIB["fact_limits"].read()
    its = dataclasses.replace(limits.place_judging, statements=1, at_once=1)
    small = dataclasses.replace(limits, place_judging=its)
    monkeypatch.setattr(pd.LIB["fact_limits"], "read", lambda: small)
    assert judged(here, *AS_IT_STANDS).code == 1
    assert "declined" in review(here)["Fiddle"]
    monkeypatch.setattr(pd.LIB["looking_run"], "has_whole_time", lambda *_: True)
    assert here.run("place_judge", *AS_IT_STANDS).code == 0
    assert all("verdicts" in each for each in review(here).values())


def test_a_place_that_is_not_there_or_set_aside_is_not_judged(kept: World) -> None:
    assert "no draft of" in kept.run("place_judge", PLACE).err
    ok(kept, "place_set_aside", PLACE, "--why", "It was no place.", DECIDED)
    assert "is set aside" in kept.run("place_judge", *AS_IT_STANDS).err
