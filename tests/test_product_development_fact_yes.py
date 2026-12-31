"""The person's yes to a reading of what research quoted (DEC-015 point 8), through its command,
`research read-passages`: what its question says, and that no run starts but on a sum the person
said yes to, whatever comes between two calls. What the runs cost is counted here as the command
counts it, each at its most."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_reading import (
    CUT,
    GOES_ON,
    KNOB,
    LIMITS,
    PASSAGES,
    PRODUCT,
    READ,
    ROOM,
    SHIFT,
    decided,
    in_file,
    keep,
    limited,
    nothing_said,
    one_file_each,
    printed,
    quoted_for,
    read,
    read_on,
    read_out,
    said,
    spent_on,
    sum_named,
)
from tests.product_development_viewer import Handed, Viewer
from tests.product_development_world import DECIDED, World, snapshot

#: Where what a reading leaves for its next call lies.
LEFT = f".agent-workspace/product-development/readings-left/{PRODUCT}"

#: As many passages as fill several files.
MANY = {f"page-{at:03d}": f"Of counter {at}. " + "Words of it. " * 30 for at in range(300)}


@pytest.fixture
def reviewer() -> Viewer:
    return Viewer(nothing_said)


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reviewer: Viewer) -> World:
    return quoted_for(tmp_path / "repo", monkeypatch, reviewer)


def asked_for(here: World, *things: str) -> float:
    """The one sum the question for `things` names, in US cents."""
    asked = here.run(READ, PRODUCT, *(things or KNOB))
    assert asked.code == 3
    return sum_named(asked)


def asks_and_starts_nothing(reviewer: Viewer, call: Callable[[], pd.Run]) -> pd.Run:
    """What `call` came to, which has to name a sum, exit as one that needs the person's word, and
    start no run."""
    before = len(reviewer.handed)
    done = call()
    assert done.code == 3 and "Nothing was read." in done.out and sum_named(done) > 0
    assert len(reviewer.handed) == before
    return done


# --- the question ---------------------------------------------------------------------------------


def test_it_says_what_it_may_cost_and_where_the_passages_go_and_waits_for_the_yes(
    here: World, reviewer: Viewer
) -> None:
    before = snapshot(here.root)
    asked = here.run(READ, PRODUCT, *KNOB)
    assert asked.code == 3
    for words in ("4 passages", "`steam knob`", "at most", "US dollars in all", "2 minutes"):
        assert words in asked.out
    assert "go to the model's provider again" in asked.out
    # Only that it was asked is kept.
    [new] = snapshot(here.root).items() - before.items()
    assert reviewer.handed == [] and new[0].startswith(LEFT)


def test_the_sum_before_the_yes_counts_each_file_once_and_half_as_much_again(
    here: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Four files read one after another take four calls of a minute and a half, and two more where
    # as much is read again as the sum has room for.
    one_file_each(monkeypatch)
    asked = here.run(READ, PRODUCT, *KNOB)
    assert sum_named(asked) == pytest.approx(1.5 * 4 * LIMITS.cents_of(200), abs=2)
    assert "some 9 minutes" in asked.out


def test_a_run_on_a_whole_file_is_counted_at_thirty_cents() -> None:
    assert LIMITS.cents_of(LIMITS.file_bytes) == pytest.approx(30)
    assert LIMITS.share_again == 0.5


def test_the_question_stays_short_however_much_there_is_to_say(
    here: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    read(here, *SHIFT)
    one_file_each(monkeypatch, files=2)
    asked = here.run(READ, PRODUCT, *KNOB).out
    assert "the first 2 of 4 passages" in asked and "`shift handover`" in asked
    assert len(re.findall(r"[.?](?=\s|$)", asked)) < 5
    # How many files and runs that takes tells the person nothing.
    assert not re.search(r"\b(files?|calls?|runs?)\b", asked)


# --- one yes, its sum, and the calls it covers ----------------------------------------------------


def test_a_yes_to_one_file_has_no_room_to_read_any_of_it_again_and_that_is_no_failure(
    here: World, reviewer: Viewer
) -> None:
    """Half of what the one file costs is less than any run."""
    reviewer.answer = CUT
    done = decided(here, *KNOB)
    assert (done.code, done.err) == (0, "") and "run it again to go on" not in done.out
    assert "To read in smaller files, 4 passages" in done.out
    assert "The sum you said yes to is used up." in done.out
    assert done.out.splitlines()[-1].startswith("With a new yes")
    assert printed(done.out) == [PRODUCT, *KNOB]


def test_later_calls_go_on_under_one_yes_and_never_pass_the_sum_it_named(
    here: World, reviewer: Viewer
) -> None:
    """Every run is cut off, so the most that can be read again is."""
    keep(here, MANY)
    most = asked_for(here)
    reviewer.answer = CUT
    told = read_on(here)
    assert most / (1 + LIMITS.share_again) < spent_on(reviewer) <= most
    assert "The sum you said yes to is used up." in told[-1]
    assert told[-1].splitlines()[-1].startswith("With a new yes")

    # Neither the line that went on nor the yes given before starts anything more.
    asks_and_starts_nothing(reviewer, lambda: here.run(READ, PRODUCT, *KNOB, GOES_ON))
    # The next yes names a sum of its own, and has room for as much again.
    first = spent_on(reviewer)
    named = asked_for(here)
    read_on(here)
    assert first < spent_on(reviewer) <= first + named


def test_another_reading_between_two_calls_leaves_the_sum_of_the_first_as_it_was(
    here: World, reviewer: Viewer
) -> None:
    keep(here, MANY)
    most = asked_for(here)
    reviewer.answer = CUT
    told = read(here, *KNOB)
    while printed(told)[-1] == GOES_ON:
        read(here, *SHIFT)
        done = here.run(READ, *printed(told))
        assert done.code == 0, done.err
        told = done.out
    assert "The sum you said yes to is used up." in told
    assert spent_on(reviewer) <= most < spent_on(reviewer) + spent_on(reviewer, SHIFT[1])


def test_a_product_with_one_stubborn_passage_is_all_but_read_for_the_sum_said_before_the_yes(
    here: World, reviewer: Viewer, monkeypatch: pytest.MonkeyPatch
) -> None:
    keep(here, {f"page-{at:03d}": f"Of counter {at}. " + "Words. " * 57 for at in range(914)})
    # Each call has time for as many runs as go at once, as where each takes its whole time.
    started: dict[float, int] = {}

    def has_room(by: float, _: object) -> bool:
        started[by] = started.get(by, 0) + 1
        return started[by] <= LIMITS.at_once

    monkeypatch.setattr(pd.LIB["looking_run"], "has_whole_time", has_room)
    most = asked_for(here)
    reviewer.answer = lambda handed: CUT if "page-010" in in_file(handed) else said(handed)
    told = read_on(here)
    assert spent_on(reviewer) <= most
    read_so_far = [int(re.findall(r"Read (\d+) of the 914", each)[0]) for each in told]
    assert read_so_far == sorted(read_so_far) and 0 < read_so_far[0] < 300
    assert read_so_far[-1] > 900

    # What little is left around that passage takes one more yes, for a sum as small.
    assert asked_for(here) < most / 3
    told = read_out(here)
    assert "Read 913 of the 914 passages." in told[-1] and "`page-010`" in told[-1]


# --- where no yes covers a call -------------------------------------------------------------------


def _without(path: Path) -> None:
    path.unlink()


def _holding(**changed: Any) -> Callable[[Path], None]:
    """What has the file hold what it did, some of it `changed`."""

    def change(path: Path) -> None:
        path.write_text(json.dumps({**json.loads(path.read_text()), **changed}), encoding="utf-8")

    return change


@pytest.mark.parametrize(
    "harm",
    [
        _without,
        lambda path: path.write_text("", encoding="utf-8"),
        lambda path: path.write_text("[]", encoding="utf-8"),
        _holding(left=float("inf")),
        _holding(left=float("nan")),
        _holding(left="all"),
        _holding(left=10**400),
        _holding(yes=None),
        _holding(things=[["shift handover", "runs"]]),
    ],
    ids=["gone", "empty", "a-list", "no-end", "no-number", "words", "huge", "no-yes", "others"],
)
def test_a_call_that_goes_on_and_finds_its_yes_lost_or_broken_asks_anew(
    here: World, reviewer: Viewer, monkeypatch: pytest.MonkeyPatch, harm: Callable[[Path], None]
) -> None:
    limited(monkeypatch, share_again=ROOM)
    reviewer.answer = CUT
    again = printed(read(here, *KNOB))
    assert again[-1] == GOES_ON
    [kept] = (here.root / LEFT).glob("yes-*.json")
    harm(kept)
    asks_and_starts_nothing(reviewer, lambda: here.run(READ, *again))
    # The person's answer to that very question is a yes like any other.
    before = len(reviewer.handed)
    assert here.run(READ, PRODUCT, *KNOB, DECIDED).code == 0
    assert len(reviewer.handed) > before


def test_a_yes_covers_no_other_things_and_no_other_questions_of_them(
    here: World, reviewer: Viewer, monkeypatch: pytest.MonkeyPatch
) -> None:
    limited(monkeypatch, share_again=ROOM)
    reviewer.answer = CUT
    read(here, *KNOB)
    for things in (SHIFT, (*KNOB, *SHIFT), (*KNOB, "neither")):
        asks_and_starts_nothing(
            reviewer, lambda given=things: here.run(READ, PRODUCT, *given, GOES_ON)
        )
    assert here.run(READ, PRODUCT, *KNOB, GOES_ON).code == 0


def test_a_yes_left_open_that_covers_no_run_any_more_asks_the_person(
    here: World, reviewer: Viewer, monkeypatch: pytest.MonkeyPatch
) -> None:
    limited(monkeypatch, share_again=ROOM)
    reviewer.answer = CUT
    again = printed(read(here, *KNOB))
    limited(monkeypatch, cents_answer=10_000.0)
    asks_and_starts_nothing(reviewer, lambda: here.run(READ, *again))


def test_a_yes_given_twice_to_one_question_is_one_yes(
    here: World, reviewer: Viewer, monkeypatch: pytest.MonkeyPatch
) -> None:
    """As by a caller that sends its last command again, or never asked."""
    asks_and_starts_nothing(reviewer, lambda: here.run(READ, PRODUCT, *SHIFT, DECIDED))
    limited(monkeypatch, share_again=ROOM)
    reviewer.answer = CUT
    read(here, *KNOB)
    asks_and_starts_nothing(reviewer, lambda: here.run(READ, PRODUCT, *KNOB, DECIDED))


def test_a_yes_to_less_than_is_left_now_asks_with_the_new_sum(
    here: World, reviewer: Viewer
) -> None:
    named = asked_for(here)
    keep(here, {**PASSAGES, **MANY})
    done = asks_and_starts_nothing(reviewer, lambda: here.run(READ, PRODUCT, *KNOB, DECIDED))
    assert sum_named(done) > named


def test_at_a_terminal_the_answer_there_is_the_yes_and_a_no_starts_nothing(
    here: World, reviewer: Viewer
) -> None:
    refused = here.run(READ, PRODUCT, *KNOB, terminal=True, answers=[False])
    assert refused.code == 1 and reviewer.handed == []
    done = here.run(READ, PRODUCT, *KNOB, terminal=True, answers=[True])
    assert done.code == 0 and "Read 4 of the 4 passages." in done.out and len(done.asked) == 1


def test_a_new_yes_and_one_given_before_are_not_said_at_once(here: World) -> None:
    with pytest.raises(SystemExit) as ended:
        here.run(READ, PRODUCT, *KNOB, DECIDED, GOES_ON)
    assert ended.value.code == 2


# --- two calls at once ----------------------------------------------------------------------------


def meanwhile(
    reviewer: Viewer, call: Callable[[], pd.Run], then: Callable[[Handed], dict[str, Any]]
) -> list[pd.Run]:
    """Have the next run of the reviewer wait while `call` runs from its start to its end, and every
    run answer as `then` says. Returns what `call` came to, once it ran."""
    came: list[pd.Run] = []
    calls = [call]

    def answer(handed: Handed) -> dict[str, Any]:
        if calls:
            came.append(calls.pop()())
        return then(handed)

    reviewer.answer = answer
    return came


def test_two_calls_under_one_yes_spend_its_sum_once(
    here: World, reviewer: Viewer, monkeypatch: pytest.MonkeyPatch
) -> None:
    keep(here, MANY)
    limited(monkeypatch, at_once=1)
    most = asked_for(here)
    other = meanwhile(reviewer, lambda: here.run(READ, PRODUCT, *KNOB, GOES_ON), then=lambda _: CUT)
    done = here.run(READ, PRODUCT, *KNOB, DECIDED)
    assert done.code == 0 and [each.code for each in other] == [0]
    assert most / (1 + LIMITS.share_again) < spent_on(reviewer) <= most
    assert printed(done.out) == [PRODUCT, *KNOB]
    asks_and_starts_nothing(reviewer, lambda: here.run(READ, PRODUCT, *KNOB, GOES_ON))


def test_two_calls_that_answer_one_question_take_one_yes(here: World, reviewer: Viewer) -> None:
    keep(here, MANY)
    most = asked_for(here)
    other = meanwhile(reviewer, lambda: here.run(READ, PRODUCT, *KNOB, DECIDED), then=nothing_said)
    assert here.run(READ, PRODUCT, *KNOB, DECIDED).code == 0
    assert [each.code for each in other] == [3]
    assert spent_on(reviewer) <= most


def test_a_yes_given_while_another_call_reads_is_not_that_calls_to_spend(
    here: World, reviewer: Viewer, monkeypatch: pytest.MonkeyPatch
) -> None:
    keep(here, MANY)
    limited(monkeypatch, at_once=1)
    first = asked_for(here)
    second: list[float] = []

    def given_anew() -> pd.Run:
        second.append(asked_for(here))
        limited(monkeypatch, at_once=1, call=0.0)
        done = here.run(READ, PRODUCT, *KNOB, DECIDED)
        limited(monkeypatch, at_once=1)
        return done

    [run] = [meanwhile(reviewer, given_anew, then=lambda _: CUT)]
    done = here.run(READ, PRODUCT, *KNOB, DECIDED)
    # The first call stops at the one run it had paid for, and leaves the second yes whole.
    assert len(reviewer.handed) == 1 and spent_on(reviewer) <= first
    assert "ended the yes this one read under" in done.out
    assert printed(run[0].out)[-1] == GOES_ON
    read_left = here.run(READ, *printed(run[0].out))
    assert read_left.code == 0
    assert spent_on(reviewer) <= first + second[0]


def test_two_readings_at_once_keep_what_the_runs_of_both_came_to(
    here: World, reviewer: Viewer
) -> None:
    meanwhile(reviewer, lambda: decided(here, *SHIFT), then=lambda _: CUT)
    read(here, *KNOB)
    held = json.loads((here.root / LEFT / "tries.json").read_text(encoding="utf-8"))
    assert {key for key, *_ in held} == {KNOB[1], SHIFT[1]}
