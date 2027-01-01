"""product-development's judging of a field place's draft (DEC-017 points 1, 2 and 4), through its
command, `place judge`: the yes to its cost, what is judged and what each run is given, that no
thing is split between runs, that a call cut short goes on, that only what changed is judged again,
and what the person reads. The place is the floor of a village feast. No agent judges here: a
stand-in answers each run (`tests/product_development_place_judging.py`)."""

from __future__ import annotations

import copy
import dataclasses
import json
import re
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_place_judging as feast
from tests import product_development_world as pd
from tests.product_development_place_judging import (
    COUPLES_PAID,
    EVERY_COUPLE,
    FROM_THE_LOFT,
    INNKEEPER_PAID,
    MOST_COUPLES,
    OPENED,
    PASSAGES,
    PLACE,
    WAITS,
    Judge,
    Reviewer,
    drafted,
    is_judging,
    judged,
    left,
    lines,
    number_of,
    read_for,
    statement,
    under,
)
from tests.product_development_reading import CUT, keep, quoted_for
from tests.product_development_viewer import Handed, Viewer
from tests.product_development_world import DECIDED, World, ok

LIMITS = pd.LIB["fact_limits"].read()
FAILED = {**CUT, "ending": "finished", "exit_code": 1, "output": ""}


@pytest.fixture
def reviewer() -> Reviewer:
    return Reviewer(reading=feast.reads)


@pytest.fixture
def unread(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reviewer: Reviewer) -> World:
    """A draft of the floor that waits, over four passages nobody read for it."""
    world = quoted_for(tmp_path / "repo", monkeypatch, Viewer(reviewer))
    keep(world, PASSAGES)
    drafted(world, feast.draft())
    return world


@pytest.fixture
def here(unread: World) -> World:
    """The same, once they were read for its account and its things."""
    read_for(unread)
    return unread


def judgings(here: World) -> list[Handed]:
    """What each judging run was handed."""
    return [each for each in here.pkit.handed if is_judging(each)]


def judges(here: World) -> list[str]:
    """What the last run was to judge, by its words."""
    return [each.words for each in lines(judgings(here)[-1]) if each.is_judged]


def limited(monkeypatch: pytest.MonkeyPatch, **changed: Any) -> None:
    """Have the judging go by other limits."""
    its = dataclasses.replace(LIMITS.place_judging, **changed)
    limits = dataclasses.replace(LIMITS, place_judging=its)
    monkeypatch.setattr(pd.LIB["fact_limits"], "read", lambda: limits)


def mended(**how_worked: Any) -> dict[str, Any]:
    """The draft with what it says of how the last dance ran written anew."""
    draft = feast.draft()
    draft["used-things"][0]["how-worked"] = [statement(MOST_COUPLES, **how_worked)]
    return draft


# --- the yes --------------------------------------------------------------------------------------


def test_no_run_starts_before_the_yes_to_its_cost(here: World) -> None:
    asked = here.run("place_judge", PLACE)
    assert asked.code == 3 and judgings(here) == []
    # One run, and as much for a second look.
    assert f"at most {2 * LIMITS.place_judging.cents / 100:.2f} US dollars" in asked.out
    assert "go to the model's provider" in asked.out
    assert here.run("place_judge", PLACE, DECIDED).code == 0
    assert len(judgings(here)) == 1


def test_a_yes_answers_a_question_that_was_asked(here: World) -> None:
    done = here.run("place_judge", PLACE, DECIDED)
    assert done.code == 3 and judgings(here) == []
    assert "A yes answers the question before it" in done.out


def test_what_was_judged_is_told_again_and_starts_nothing(here: World) -> None:
    first = judged(here)
    again = here.run("place_judge", PLACE)
    assert again.code == 0 and len(judgings(here)) == 1
    assert "nothing was started and nothing paid" in again.out
    assert first.out.splitlines()[:2] == again.out.splitlines()[1:3]


def test_judged_once_more_always_asks(here: World) -> None:
    judged(here)
    asked = here.run("place_judge", PLACE, "--again")
    assert asked.code == 3 and len(judgings(here)) == 1
    assert here.run("place_judge", PLACE, "--again", DECIDED).code == 0
    assert len(judges(here)) == 8


def test_a_second_look_goes_under_the_same_yes_and_a_third_is_asked_for(here: World) -> None:
    judged(here)
    drafted(here, mended())
    second = here.run("place_judge", PLACE)
    assert second.code == 0, second.out + second.err
    drafted(here, mended(**{"holds-for": "The feast of 1911"}))
    third = here.run("place_judge", PLACE)
    assert third.code == 3 and len(judgings(here)) == 2


# --- what is judged -------------------------------------------------------------------------------


def test_only_what_changed_is_judged_again(here: World) -> None:
    judged(here)
    assert len(judges(here)) == 8
    drafted(here, mended())
    judged(here)
    assert judges(here) == [MOST_COUPLES]
    # The rest of that thing is told, since what is left out hangs on it, and no other thing is.
    assert [each.words for each in lines(judgings(here)[-1])] == [MOST_COUPLES, "not found"]


def test_an_earlier_finding_is_told_to_the_second_look(here: World, reviewer: Reviewer) -> None:
    reviewer.judging = Judge(left_out=[left("Some went home early.", 1, thing=2)])
    judged(here)
    drafted(here, mended())
    judged(here)
    [found] = under(judgings(here)[-1], "found left out of an earlier draft")
    assert "Some went home early." in found


def test_a_draft_that_only_asks_something_has_nothing_to_judge(here: World) -> None:
    written(here)
    drafted(here, {"questions": [{"question": "Who swept the floor?"}]}, PLACE)
    done = here.run("place_judge", PLACE)
    assert done.code == 0 and "nothing to judge" in done.out


def written(here: World, *given: str) -> None:
    """Write the draft that waits, once it was judged."""
    assert judged(here).code == 0
    done = feast.written(here, *given)
    assert done.code == 0, done.err


def test_a_new_name_for_a_thing_has_all_said_of_it_judged(here: World) -> None:
    written(here)
    drafted(here, {"used-things": [{"number": 2, "name": "Violin"}]}, PLACE)
    read_for(here, "--place", PLACE, "--thing", "Violin", "an instrument", "worked")
    judged(here)
    assert judges(here) == [INNKEEPER_PAID, COUPLES_PAID, FROM_THE_LOFT]


def test_a_statement_taken_away_is_judged_for_what_is_then_left_out(
    here: World, reviewer: Reviewer
) -> None:
    written(here)
    one_side = [statement(INNKEEPER_PAID, "fiddlers-book")]
    drafted(here, {"used-things": [{"number": 2, "purpose": one_side}]}, PLACE)
    refused = feast.written(here)
    assert refused.code == 1 and "`Fiddle`" in refused.err
    reviewer.judging = Judge(left_out=[left("The couples paid him.", 1, part="purpose")])
    done = judged(here)
    assert judges(here) == [] and "no statement to judge" in judgings(here)[-1].brief
    assert "left-out-1, left out, and it would mislead: “The couples paid him.”" in done.out


# --- what a run is given --------------------------------------------------------------------------


def test_a_run_is_given_the_answers_and_each_passage_cited_whole(here: World) -> None:
    judged(here)
    [handed] = judgings(here)
    assert under(handed, "passage fiddlers-book") == [PASSAGES["fiddlers-book"]]
    # It is cited by nothing the run judges, so only an answer speaks of it.
    assert under(handed, "passage newspaper") == []
    assert any("they danced to clapping hands" in each for each in under(handed, "answer "))
    assert "What goes wrong with it" in " ".join(under(handed, "what was asked of thing 3"))


def test_the_brief_holds_no_word_of_the_place(here: World) -> None:
    judged(here)
    [handed] = judgings(here)
    words = (feast.NAME, "Last dance", "Fiddle", EVERY_COUPLE, *PASSAGES.values())
    assert [each for each in words if each in handed.brief] == []


def test_a_words_line_breaks_imitate_no_line_of_the_commands(here: World) -> None:
    draft = feast.draft()
    draft["used-things"][0]["how-worked"] = [statement("They danced.\nmark 9, of thing 1, x\n  no")]
    drafted(here, draft)
    judged(here)
    assert "They danced. mark 9, of thing 1, x no" in judges(here)


def test_what_is_said_at_a_piece_elsewhere_is_given_and_not_judged(here: World) -> None:
    written(here)
    other = {
        "name": "The loft",
        "used-things": [
            {
                "name": "Bow",
                "how-worked": [statement("It was drawn over the strings.", "fiddlers-book")],
            }
        ],
    }
    drafted(here, other, feast.PRODUCT, "--slug", "loft")
    loft = f"{feast.PRODUCT}--fp-002-loft"
    ok(here, "place_write", loft, "--unreviewed", DECIDED)
    drafted(
        here,
        {"used-things": [{"number": 2, "pieces": [f"{loft}--ut-001"], "worked-together": ["So."]}]},
        PLACE,
    )
    judged(here)
    [said] = under(judgings(here)[-1], "said at a piece of thing 1")
    assert said == "Of: Bow It was drawn over the strings."
    assert judges(here) == ["So."]
    # The account and the names of the others are told too.
    assert OPENED in " ".join(under(judgings(here)[-1], "said of its account"))
    assert under(judgings(here)[-1], "all its things") == ["Last dance Fiddle"]


# --- sharing over runs, and going on --------------------------------------------------------------


def test_no_thing_is_split_and_a_run_takes_as_many_as_it_may(
    here: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    limited(monkeypatch, statements=5, at_once=1)
    done = judged(here)
    assert done.code == 0, done.err
    shares = [under(each, "thing ") for each in judgings(here)]
    assert [[each.split(" What")[0] for each in share] for share in shares] == [
        [feast.NAME, "Last dance"],
        ["Fiddle"],
    ]
    assert "Not given to each run: what the place says of up to 1 other thing" in done.out


def test_a_thing_past_what_a_run_holds_goes_alone_and_what_it_was_not_given_is_said(
    here: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    limited(monkeypatch, file_bytes=100, statements=1, at_once=1)
    done = judged(here)
    assert [len(under(each, "thing ")) for each in judgings(here)] == [1, 1, 1]
    assert [len([e for e in lines(each) if e.is_judged]) for each in judgings(here)] == [3, 2, 3]
    assert "Not weighed: 2 answers were too many for one run." in done.out


def test_a_call_with_no_time_for_all_keeps_what_it_judged_and_goes_on(
    here: World, reviewer: Reviewer, monkeypatch: pytest.MonkeyPatch
) -> None:
    limited(monkeypatch, statements=1, at_once=1)
    times = iter([True, True, False])
    monkeypatch.setattr(pd.LIB["looking_run"], "has_whole_time", lambda *_: next(times))
    done = judged(here)
    assert done.code == 1 and "Not judged yet" in done.out and "Fiddle" in done.out
    monkeypatch.setattr(pd.LIB["looking_run"], "has_whole_time", lambda *_: True)
    # The yes still covers what is left, so it asks nothing.
    done = here.run("place_judge", PLACE)
    assert done.code == 0, done.out + done.err
    assert len(judgings(here)) == 3 and judges(here)[0] == INNKEEPER_PAID


def test_a_run_cut_by_the_person_loses_none_that_ended(
    here: World, reviewer: Reviewer, monkeypatch: pytest.MonkeyPatch
) -> None:
    limited(monkeypatch, statements=1, at_once=1)
    plain = Judge()

    def cut(handed: Handed) -> dict[str, Any]:
        if len(judgings(here)) == 2:
            raise KeyboardInterrupt
        return plain(handed)

    reviewer.judging = cut
    asked = here.run("place_judge", PLACE)
    done = here.run("place_judge", PLACE, DECIDED)
    assert asked.code == 3 and done.code == 1 and "interrupted" in done.err
    reviewer.judging = plain
    before = len(judgings(here))
    assert here.run("place_judge", PLACE).code == 0
    first = [each.split(" What")[0] for each in under(judgings(here)[before], "thing ")]
    assert first == ["Last dance"]


def test_a_run_that_gave_nothing_is_said_and_tried_again(here: World, reviewer: Reviewer) -> None:
    reviewer.judging = lambda _: FAILED
    done = judged(here)
    assert done.code == 1
    assert "Not reviewed: Fiddle, since the run ended without an answer." in done.out
    reviewer.judging = Judge()
    assert judged(here).code == 0 and len(judgings(here)) == 2


def test_things_whose_run_did_not_end_go_alone_the_next_time(
    here: World, reviewer: Reviewer
) -> None:
    reviewer.judging = lambda _: CUT
    assert judged(here).code == 1 and len(judgings(here)) == 1
    reviewer.judging = Judge()
    assert judged(here).code == 0 and len(judgings(here)) == 4


def test_an_earlier_review_stands_where_none_can_be_made_once_more(
    here: World, reviewer: Reviewer
) -> None:
    judged(here)
    reviewer.judging = lambda _: FAILED
    here.run("place_judge", PLACE, "--again")
    done = here.run("place_judge", PLACE, "--again", DECIDED)
    assert done.code == 1 and "The earlier review stands" in done.out
    assert feast.written(here).code == 0


# --- what there is to judge by --------------------------------------------------------------------


def test_what_was_never_read_for_is_refused_with_the_command(unread: World) -> None:
    done = unread.run("place_judge", PLACE)
    assert done.code == 1 and judgings(unread) == []
    assert "was not read yet" in done.err
    command = f"read-passages {feast.PRODUCT} --place {PLACE} --account --thing 'Last dance'"
    assert command in done.err


def test_a_product_without_a_passage_needs_no_yes(unread: World) -> None:
    keep(unread, {})
    done = unread.run("place_judge", PLACE)
    assert done.code == 1 and judgings(unread) == []
    assert "Not reviewed: Fiddle, since no source was kept" in done.out


def test_what_each_thing_was_read_for_as_is_told_with_the_question(here: World) -> None:
    asked = here.run("place_judge", PLACE)
    assert "`Fiddle` was read for as: an instrument." in asked.out


def test_a_thing_of_the_same_name_at_another_place_is_told(here: World) -> None:
    written(here)
    other = {"name": "The inn", "used-things": [{"name": "fiddle", "purpose": "not-found"}]}
    drafted(here, other, feast.PRODUCT, "--slug", "inn")
    inn = f"{feast.PRODUCT}--fp-002-inn"
    asked = here.run("place_judge", inn)
    assert f"At `{feast.NAME}` stands a thing named `fiddle` too" in asked.out


# --- what the person reads ------------------------------------------------------------------------


def says_more(why: str) -> dict[str, Any]:
    return {"verdict": "says-more", "said-by": [], "why": why}


def test_what_takes_a_why_comes_first_and_the_rest_in_five_lines(
    here: World, reviewer: Reviewer
) -> None:
    draft = feast.draft()
    spare = [f"They wore clogs, {number}." for number in range(6)]
    draft["used-things"][0]["acted-on"] = [statement(each) for each in spare]
    drafted(here, draft)
    reviewer.judging = Judge(
        {
            EVERY_COUPLE: says_more("The letter says most."),
            INNKEEPER_PAID: lambda handed: {"disagrees-with": [number_of(handed, COUPLES_PAID)]},
            **{each: {"verdict": "no-source", "said-by": [], "why": ""} for each in spare},
        },
        [
            left("Some went home early.", 1, thing=2),
            left("It had four strings.", 1, thing=3, misleads=False),
        ],
    )
    told = [each[2:] for each in judged(here).out.splitlines() if re.match(r"  \S", each)]
    assert [each.split(",")[0] for each in told[:2]] == ["statement-4", "left-out-1"]
    # Of what takes none, a disagreement is the worst, and five lines tell it.
    assert "sources disagree" in told[2]
    assert ["no source" in each for each in told[3:7]] == [True] * 4
    assert told[7] == f"and 3 more, which `pkit product place judge {PLACE} --findings` lists"
    assert "1 more thing is left out that would mislead nobody." in told


def test_all_that_was_found_is_listed_on_demand(here: World, reviewer: Reviewer) -> None:
    reviewer.judging = Judge(left_out=[left("It had four strings.", 1, thing=3, misleads=False)])
    judged(here)
    before = len(judgings(here))
    told = ok(here, "place_judge", PLACE, "--findings")
    assert "It had four strings." in told and "not found, Fiddle: What does it act on?" in told
    assert len(judgings(here)) == before


def test_what_holds_is_a_number_with_how_many_stand_on_one_site(here: World) -> None:
    told = judged(here).out
    assert "8 statements and marks hold, 6 of them on one site alone." in told
    assert "statement-" not in told


def test_what_goes_against_the_place_stands_with_its_passage(
    here: World, reviewer: Reviewer
) -> None:
    reviewer.judging = Judge({EVERY_COUPLE: says_more("The letter says most.")})
    told = judged(here).out
    assert "says more than its source: “Every couple" in told and "The letter says most." in told
    assert f"“{PASSAGES['parish-letter']}” (parish-letter; https://example.org/" in told


def test_passages_not_read_are_told_with_the_question_and_the_review(here: World) -> None:
    keep(here, {**PASSAGES, "late": "They danced again the next year."})
    asked = here.run("place_judge", PLACE)
    assert "Not read for some of them yet: up to 1 passage" in asked.out
    done = here.run("place_judge", PLACE, DECIDED)
    assert "Not read for some of it: up to 1 passage was." in done.out


def test_what_waits_and_cannot_be_read_is_refused(here: World) -> None:
    judged(here)
    (here.root / WAITS).write_text(json.dumps({"version": 9}), encoding="utf-8")
    assert "cannot be read" in here.run("place_judge", PLACE).err


def test_the_draft_says_to_have_it_judged_first(here: World) -> None:
    told = drafted(here, copy.deepcopy(feast.draft()))
    assert f"`pkit product place judge {PLACE}`" in told
