"""lean-business's suspensions, reviews and briefing (lean-business DEC-001 point 10; DEC-002
points 11, 12 and 15; DEC-003 points 4 and 5): a cycle suspended, resumed and reviewed, and
the status that orients a person coming back to an idea.

Each runs in this process on a copy of the fixture idea, on a day the test names, against
an engine that asks the same predicates as the engine itself (`tests/lean_business_world.py`).
The fixture's cycle, `first`, has a window from 2026-11-01 for 90 days, was suspended from
2026-12-20 until 2027-01-03, and was reviewed on 2027-02-15; its two experiments are
decided. A second cycle, planned here after it, has a window from 2027-03-10 for 60 days,
through 2027-05-08, and its draft a time box from 2027-03-12 through 2027-03-25."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from tests import lean_business_world as lb

#: A day after the fixture's cycle was decided, when the next may be planned.
DAY = date(2027, 3, 1)

FIRST = "meal-plan--first"
SECOND = "meal-plan--second"
SECOND_FILE = f"{lb.IDEA}/cycles/second.yaml"
PLAN = (
    "--variant",
    "direct",
    "--start",
    "2027-03-10",
    "--days",
    "60",
    "--objective",
    "Show that households keep paying for a planned week",
    "--key-result",
    "direct:revenue:30",
    "--constraint-step",
    "revenue",
    "--constraint-evidence",
    "Few of those who came back paid",
)

DRAFT = "meal-plan--weekly-calls"
DRAFT_FILE = f"{lb.IDEA}/experiments/weekly-calls.yaml"
LANDING_PAGE = "meal-plan--landing-page"

#: The prompts of the cycle's process definition.
RESUME_PROMPT = (
    "Resume the cycle on the day given, the day you came back? Its days count again from then, "
    "and its window falls later by the days the suspension covered; where the window, so moved, "
    "has ended, the cycle goes into review."
)


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> lb.World:
    return lb.world(tmp_path, monkeypatch, DAY)


def on(world: lb.World, day: date) -> None:
    world.engine.on = day


@lb.built_once
def planned(world: lb.World) -> None:
    """The second cycle planned on `DAY`."""
    run = world.run("plan_cycle", SECOND, *PLAN, "--person-decided")
    assert run.code == 0, run.err


@lb.built_once
def declared(world: lb.World) -> None:
    """The second cycle planned, and a generative experiment in it declared on `DAY`."""
    planned(world)
    run = world.run(
        "new_experiment",
        DRAFT,
        "--kind",
        "generative",
        "--assumption",
        "direct--planning-takes-long",
        "--cycle",
        "second",
    )
    assert run.code == 0, run.err
    run = world.run(
        "draft_experiment",
        DRAFT,
        "--learn",
        "Whether a weekly call keeps households planning",
        "--stopping-rule",
        "Twelve calls, or three in a row that bring nothing new",
        "--fit",
        "8/calls that tell the same story",
        "--start",
        "2027-03-12",
        "--end",
        "2027-03-25",
    )
    assert run.code == 0, run.err
    assert world.run("record_estimate", DRAFT, "6", "--person-decided").code == 0
    assert world.run("declare", DRAFT, "--person-decided").code == 0


def first_only(world: lb.World, change: Any = None) -> None:
    """The fixture's first cycle with its review taken away, and with `change` made to it,
    and with no experiment beside it."""
    for experiment in (world.root / lb.IDEA / "experiments").iterdir():
        experiment.unlink()

    def edited(data: Any) -> None:
        del data["review"]
        if change is not None:
            change(data)

    world.edit(lb.CYCLE, edited)


def suspended_on_day_50(data: Any) -> None:
    """Decision 23's example: the window's day 50, 2026-12-20, the first day away, and the
    suspension recorded on day 120, 2027-02-28, not yet resumed."""
    data["suspensions"] = [
        {
            "reason": "A family matter",
            "first-day": date(2026, 12, 20),
            "by": lb.PERSON,
            "when": date(2027, 2, 28),
        }
    ]


def cycle_moves(world: lb.World) -> list[tuple[str, str, str, str, str]]:
    return [move for move in world.engine.moves if move[0] == "cycle-lifecycle"]


def briefing(world: lb.World) -> dict[str, Any]:
    run = world.run("status", "meal-plan", "--json")
    assert run.code == 0, run.err
    (idea,) = json.loads(run.out)["ideas"]
    return idea


def drawn(world: lb.World, variant: str) -> list[str]:
    """The variant's canvas as `pkit lean canvas` draws it, indented as the briefing draws
    it."""
    run = world.run("canvas", variant)
    assert run.code == 0, run.err
    return [f"    {line}" for line in run.out.splitlines()]


# --- suspend ----------------------------------------------------------------------------------


def test_suspend_records_an_ongoing_suspension_and_moves_the_cycle_into_suspended(
    world: lb.World,
) -> None:
    declared(world)
    on(world, date(2027, 3, 20))
    run = world.run(
        "suspend",
        SECOND,
        "--reason",
        "A move of house",
        "--since",
        "2027-03-18",
        "--person-decided",
    )
    assert run.code == 0, run.err
    assert world.read(SECOND_FILE)["suspensions"] == [
        {
            "reason": "A move of house",
            "first-day": date(2027, 3, 18),
            "by": lb.PERSON,
            "when": date(2027, 3, 20),
        }
    ]
    assert cycle_moves(world) == [("cycle-lifecycle", SECOND, "running", "suspended", lb.PERSON)]
    assert (
        "Its window: 2027-03-10 through 2027-05-08 before this, from 2027-03-10, with no end "
        "yet after it." in run.out
    )
    assert (
        f"`{DRAFT}` had started by 2027-03-18, so it keeps its time box, 2027-03-12 through "
        f"2027-03-25" in run.out
    )
    assert f"`pkit lean resume {SECOND}` resumes it" in run.out


def test_suspend_moves_an_experiment_not_started_by_its_first_day(world: lb.World) -> None:
    declared(world)
    on(world, date(2027, 3, 14))
    run = world.run(
        "suspend",
        SECOND,
        "--reason",
        "Ill",
        "--since",
        "2027-03-11",
        "--resumed",
        "2027-03-13",
        "--person-decided",
    )
    assert run.code == 0, run.err
    assert world.read(SECOND_FILE)["suspensions"][0]["resumed"] == {
        "day": date(2027, 3, 13),
        "by": lb.PERSON,
        "when": date(2027, 3, 14),
    }
    assert (
        f"`{DRAFT}`'s time box: 2027-03-12 through 2027-03-25 before this, 2027-03-13 through "
        f"2027-03-26 after it." in run.out
    )
    assert "2027-03-10 through 2027-05-10 after it" in run.out
    # Running before the write and after it, the cycle takes no move.
    assert cycle_moves(world) == []


def test_suspend_recorded_late_takes_a_cycle_in_review_back_to_running(world: lb.World) -> None:
    planned(world)
    on(world, date(2027, 5, 12))
    run = world.run(
        "suspend",
        SECOND,
        "--reason",
        "Family",
        "--since",
        "2027-04-01",
        "--resumed",
        "2027-04-11",
        "--person-decided",
    )
    assert run.code == 0, run.err
    assert cycle_moves(world) == [("cycle-lifecycle", SECOND, "in-review", "running", lb.PERSON)]
    assert "2027-03-10 through 2027-05-18 after it" in run.out


def test_suspend_refuses_a_cycle_planned_suspended_or_decided(world: lb.World) -> None:
    planned(world)
    run = world.run("suspend", SECOND, "--reason", "Ill", "--since", "2027-03-01")
    assert run.code == 1
    assert "is planned, and its window has not started, on 2027-03-10" in run.err
    assert f"`pkit lean change-plan {SECOND} --days <n>`" in run.err
    run = world.run("suspend", FIRST, "--reason", "Ill", "--since", "2027-03-01")
    assert run.code == 1
    assert f"`{FIRST}` is decided" in run.err
    on(world, date(2027, 3, 20))
    argv = ("--reason", "Ill", "--since", "2027-03-18", "--person-decided")
    assert world.run("suspend", SECOND, *argv).code == 0
    run = world.run("suspend", SECOND, *argv)
    assert run.code == 1
    assert (
        f"is suspended already: nothing is recorded on a suspended cycle but resuming it, "
        f"`pkit lean resume {SECOND}`" in run.err
    )


@pytest.mark.parametrize(
    "argv",
    [
        ("suspend", "first", "--reason", "Ill", "--since", "2027-03-01"),
        ("resume", "first"),
        ("review_cycle", "first", "--reached", "1", "--decision", "persevere", "--reasons", "-"),
    ],
)
def test_the_cycle_commands_read_a_cycle_by_its_own_part(
    world: lb.World, argv: tuple[str, ...]
) -> None:
    run = world.run(*argv)
    assert run.code == 1
    assert "no cycle's id" not in run.err
    assert f"`{FIRST}`" in run.err


def test_suspend_refuses_a_suspension_that_breaks_its_rules(world: lb.World) -> None:
    declared(world)
    on(world, date(2027, 3, 15))
    assert world.run("reach_stopping_rule", DRAFT, "--person-decided").code == 0
    on(world, date(2027, 3, 20))
    kept = lb.snapshot(world.root)
    # A covered day that holds recorded work: the stopping rule reached on 2027-03-15.
    run = world.run(
        "suspend", SECOND, "--reason", "Ill", "--since", "2027-03-14", "--person-decided"
    )
    assert run.code == 1
    assert "the suspension breaks its rules" in run.err
    assert "2027-03-15" in run.err
    # A first day later than today.
    run = world.run(
        "suspend", SECOND, "--reason", "Ill", "--since", "2027-03-25", "--person-decided"
    )
    assert run.code == 1
    assert "the suspension breaks its rules" in run.err
    run = world.run("suspend", SECOND, "--reason", " ", "--since", "2027-03-18")
    assert run.code == 1
    assert "give --reason its words" in run.err
    assert lb.snapshot(world.root) == kept


def test_suspend_off_a_terminal_prints_its_question_and_writes_nothing(world: lb.World) -> None:
    planned(world)
    on(world, date(2027, 3, 20))
    kept = lb.snapshot(world.root)
    run = world.run("suspend", SECOND, "--reason", "Ill", "--since", "2027-03-18")
    assert run.code == 3
    assert (
        f"Record that your life stopped `{SECOND}` from 2027-03-18, for this reason: Ill?"
        in run.out + run.err
    )
    assert lb.snapshot(world.root) == kept


# --- resume -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("resumed", "lands"),
    [
        (date(2027, 1, 19), "running"),
        (date(2027, 1, 18), "in-review"),
        (date(2026, 12, 30), "in-review"),
    ],
    ids=["on-day-80-into-running", "on-day-79-into-review", "on-day-60-into-review"],
)
def test_resume_lands_in_running_or_in_review_as_decision_23s_example_has_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, resumed: date, lands: str
) -> None:
    # Decision 23's example: a window of days 1 to 90, suspended on day 50 and recorded on
    # day 120. Resumed on day 80 or later, its window, moved, holds today; earlier, it ended
    # before today, and the cycle goes into review.
    world = lb.world(tmp_path, monkeypatch, date(2027, 2, 28))
    first_only(world, suspended_on_day_50)
    run = world.run("resume", FIRST, "--on", resumed.isoformat(), "--person-decided")
    assert run.code == 0, run.err
    assert cycle_moves(world) == [("cycle-lifecycle", FIRST, "suspended", lands, lb.PERSON)]
    assert world.read(lb.CYCLE)["suspensions"][0]["resumed"] == {
        "day": resumed,
        "by": lb.PERSON,
        "when": date(2027, 2, 28),
    }
    assert f"`{FIRST}` moved from suspended to {lands}." in run.out


def test_resume_takes_today_where_no_day_is_given_and_asks_the_definitions_prompt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = lb.world(tmp_path, monkeypatch, date(2027, 2, 28))
    first_only(world, suspended_on_day_50)
    run = world.run("resume", FIRST, terminal=True, answers=[True])
    assert run.code == 0, run.err
    assert run.asked == [RESUME_PROMPT]
    assert world.read(lb.CYCLE)["suspensions"][0]["resumed"]["day"] == date(2027, 2, 28)
    assert (
        f"Resuming `{FIRST}` on 2027-02-28: the suspension from 2026-12-20 until 2027-02-28, "
        f"70 days: A family matter; recorded on 2027-02-28, 70 days after its first day." in run.out
    )
    assert (
        "Its window: from 2026-11-01, with no end yet before this, 2026-11-01 through "
        "2027-04-09 after it." in run.out
    )
    assert cycle_moves(world) == [("cycle-lifecycle", FIRST, "suspended", "running", lb.PERSON)]


def test_resume_refuses_a_cycle_not_suspended_and_a_day_its_rules_refuse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = lb.world(tmp_path, monkeypatch, date(2027, 2, 28))
    first_only(world, suspended_on_day_50)
    kept = lb.snapshot(world.root)
    run = world.run("resume", FIRST, "--on", "2026-12-10", "--person-decided")
    assert run.code == 1
    assert "resuming on 2026-12-10 breaks the suspension's rules" in run.err
    run = world.run("resume", FIRST, "--on", "2027-03-01", "--person-decided")
    assert run.code == 1
    assert lb.snapshot(world.root) == kept
    assert world.run("resume", FIRST, "--person-decided").code == 0
    run = world.run("resume", FIRST, "--person-decided")
    assert run.code == 1
    assert f"`{FIRST}` stands running, not suspended: only a suspended cycle resumes" in run.err


def test_resume_refuses_a_suspended_cycle_with_no_suspension_or_two_to_resume_from(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The engine reads a cycle suspended only where one suspension is ongoing, so the first
    # case needs an engine that disagrees with the file: here, the fixture's suspension,
    # resumed, is all the file holds. Two ongoing at once are a break the engine lets through.
    world = lb.world(tmp_path, monkeypatch, date(2027, 2, 28))
    first_only(world)
    kept = lb.snapshot(world.root)
    with monkeypatch.context() as stubbed:
        stubbed.setattr(world.engine, "_state", lambda process, subject: "suspended")
        run = world.run("resume", FIRST, "--person-decided")
    assert run.code == 1
    assert (
        f"`{FIRST}` stands suspended, yet records no suspension without a resumption, so there "
        f"is none to resume from" in run.err
    )
    assert "leaves it suspended" not in run.err
    assert lb.snapshot(world.root) == kept

    def twice(data: Any) -> None:
        suspended_on_day_50(data)
        data["suspensions"].append(dict(data["suspensions"][0], **{"first-day": date(2027, 1, 5)}))

    world.edit(lb.CYCLE, twice)
    run = world.run("resume", FIRST, "--person-decided")
    assert run.code == 1
    assert f"`{FIRST}` has 2 suspensions ongoing, and resuming from one leaves it" in run.err


# --- review-cycle -----------------------------------------------------------------------------


def in_review(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> lb.World:
    """The fixture's cycle on 2027-02-15, after its window, its review taken away."""
    world = lb.world(tmp_path, monkeypatch, date(2027, 2, 15))
    world.edit(lb.CYCLE, lambda data: data.pop("review"))
    return world


def test_review_cycle_records_the_review_after_its_progress_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = in_review(tmp_path, monkeypatch)
    run = world.run(
        "review_cycle",
        FIRST,
        "--reached",
        "52",
        "--decision",
        "persevere",
        "--reasons",
        "Retention passed its target",
        "--person-decided",
    )
    assert run.code == 0, run.err
    assert world.read(lb.CYCLE)["review"] == {
        "reached": [52],
        "winning": "[canvas:meal-plan--direct]",
        "decision": "persevere",
        "reasons": "Retention passed its target",
        "by": lb.PERSON,
        "when": date(2027, 2, 15),
    }
    assert cycle_moves(world) == [("cycle-lifecycle", FIRST, "in-review", "decided", lb.PERSON)]
    report = run.out.splitlines()
    assert report[:3] == [
        f"The progress report of `{FIRST}`:",
        "  `meal-plan--direct`, retention: reached 52 of 40, met",
        "  Suspended from 2026-12-20 until 2027-01-03, 14 days: A family matter over the turn "
        "of the year; recorded on 2026-12-21, 1 day after its first day",
    ]
    assert "[persevere-missed]" not in run.out


def test_review_cycle_warns_when_persevering_on_a_missed_objective(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = in_review(tmp_path, monkeypatch)
    run = world.run(
        "review_cycle",
        FIRST,
        "--reached",
        "30",
        "--winning",
        "direct",
        "--decision",
        "persevere",
        "--reasons",
        "A near miss with a clear cause",
        "--person-decided",
    )
    assert run.code == 0, run.err
    assert "  `meal-plan--direct`, retention: reached 30 of 40, missed" in run.out
    assert "`meal-plan--direct` missed the objective, so persevering draws a warning" in run.out
    assert "[persevere-missed]" in run.out


def test_review_cycle_pivots_only_on_a_decided_experiment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = in_review(tmp_path, monkeypatch)
    pivot = ("--reached", "30", "--decision", "pivot", "--reasons", "Pay per week instead")
    run = world.run("review_cycle", FIRST, *pivot, "--person-decided")
    assert run.code == 1
    assert "a pivot names at least one as its evidence" in run.err
    run = world.run("review_cycle", FIRST, *pivot, "--evidence", "landing-page", "--person-decided")
    assert run.code == 0, run.err
    assert world.read(lb.CYCLE)["review"]["evidence"] == [f"[experiment:{LANDING_PAGE}]"]


def test_review_cycle_refuses_what_its_review_cannot_hold(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = in_review(tmp_path, monkeypatch)
    kept = lb.snapshot(world.root)
    decision = ("--decision", "persevere", "--reasons", "It worked")
    run = world.run("review_cycle", FIRST, "--reached", "52", "--reached", "3", *decision)
    assert run.code == 1
    assert "--reached gives 2 numbers, and the objective has 1 key result" in run.err
    run = world.run("review_cycle", FIRST, "--reached", "many", *decision)
    assert run.code == 1
    assert "--reached is a number, and `many` is none" in run.err
    run = world.run("review_cycle", FIRST, "--reached", "52", "--winning", "two-sided", *decision)
    assert run.code == 1
    assert "the winning variant, `meal-plan--two-sided`, is not one the cycle explored" in run.err
    run = world.run(
        "review_cycle", FIRST, "--reached", "52", "--evidence", "nothing-like-it", *decision
    )
    assert run.code == 1
    assert "there is no experiment `meal-plan--nothing-like-it`" in run.err
    assert lb.snapshot(world.root) == kept


def test_review_cycle_needs_the_winner_named_where_the_cycle_explored_several(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = in_review(tmp_path, monkeypatch)
    world.edit(lb.CYCLE, lambda data: data["variants"].append("[canvas:meal-plan--two-sided]"))
    run = world.run(
        "review_cycle", FIRST, "--reached", "52", "--decision", "pause", "--reasons", "Stop"
    )
    assert run.code == 1
    assert (
        "the cycle explored `meal-plan--direct`, `meal-plan--two-sided`: name the one that did "
        "best with --winning" in run.err
    )


def test_review_cycle_refuses_a_cycle_not_in_review(
    world: lb.World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    decision = ("--reached", "52", "--decision", "pause", "--reasons", "Stop")
    run = world.run("review_cycle", FIRST, *decision)
    assert run.code == 1
    assert f"`{FIRST}` is decided already" in run.err
    planned(world)
    run = world.run("review_cycle", SECOND, "--reached", "3", *decision[2:])
    assert run.code == 1
    assert (
        f"`{SECOND}` is planned, and a cycle is reviewed once its window has ended: its "
        f"window falls 2027-03-10 through 2027-05-08" in run.err
    )
    later = lb.world(tmp_path / "suspended", monkeypatch, date(2027, 2, 28))
    first_only(later, suspended_on_day_50)
    run = later.run("review_cycle", FIRST, *decision)
    assert run.code == 1
    assert f"is suspended: it is resumed first, `pkit lean resume {FIRST}`" in run.err


# --- the briefing -----------------------------------------------------------------------------


def quiet(world: lb.World) -> None:
    """The fixture's cycle running from 2026-11-01, nothing recorded on it since it was
    planned on 2026-10-20: no suspension, no review and no experiment."""
    first_only(world, lambda data: data.pop("suspensions"))


@pytest.mark.parametrize(
    ("day", "offered"),
    [(date(2026, 11, 20), False), (date(2026, 11, 21), True)],
    ids=["after-20-days-none", "after-21-days-offered"],
)
def test_status_offers_to_record_a_silence_of_three_weeks_as_a_suspension(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, day: date, offered: bool
) -> None:
    world = lb.world(tmp_path, monkeypatch, day)
    quiet(world)
    idea = briefing(world)
    if not offered:
        assert idea["offer"] is None
        return
    command = (
        f"pkit lean suspend {FIRST} --reason <why> --since 2026-11-01 --resumed <the day you "
        f"came back>"
    )
    assert idea["offer"] == {
        "cycle": FIRST,
        "last_work": "2026-10-20",
        "first_day": "2026-11-01",
        "window_end": "2027-01-29",
        "window_end_if_back_today": "2027-02-18",
        "command": command,
    }
    run = world.run("status", "meal-plan")
    lines = run.out.splitlines()
    assert lines[1:3] == [
        f"  Nothing has been recorded on `{FIRST}` since 2026-10-20. If you were away, the gap "
        f"can be recorded as a suspension from 2026-11-01, which would move the window's end, "
        f"2027-01-29, later by the days you were away: to 2027-02-18, were you back today.",
        f"    {command}",
    ]
    # The offer holds: the suspension it offers is one the command records.
    run = world.run(
        "suspend",
        FIRST,
        "--reason",
        "Away",
        "--since",
        "2026-11-01",
        "--resumed",
        day.isoformat(),
        "--person-decided",
    )
    assert run.code == 0, run.err
    assert briefing(world)["offer"] is None


@pytest.mark.parametrize(
    ("last_work", "offered"),
    [(date(2027, 2, 14), False), (date(2027, 2, 1), False), (date(2027, 1, 22), True)],
    ids=["after-its-window", "11-days-before-its-end", "21-days-before-its-end"],
)
def test_status_counts_only_the_silent_days_within_the_window(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, last_work: date, offered: bool
) -> None:
    # The cycle in review on 2027-03-20, its window ended on 2027-02-12, nothing recorded
    # on it since a result: the days after its window are no silence of it, so only the
    # days from the result through the window's end count.
    world = lb.world(tmp_path, monkeypatch, date(2027, 3, 20))
    world.edit(lb.CYCLE, lambda data: data.pop("review"))

    def late(data: Any) -> None:
        data["result"]["when"] = last_work
        del data["decision"]

    world.edit(f"{lb.IDEA}/experiments/landing-page.yaml", late)
    idea = briefing(world)
    assert idea["cycles"][0]["state"] == "in-review"
    if not offered:
        assert idea["offer"] is None
        return
    assert (idea["offer"]["last_work"], idea["offer"]["first_day"]) == (
        "2027-01-22",
        "2027-01-23",
    )


def test_status_briefs_a_running_cycle_and_its_experiment_in_full(world: lb.World) -> None:
    declared(world)
    on(world, date(2027, 3, 26))
    run = world.run(
        "record_result",
        DRAFT,
        "--measured",
        "9",
        "--evidence",
        "The call notes",
        "--learned",
        "A weekly call keeps them planning",
        "--person-decided",
    )
    assert run.code == 0, run.err
    on(world, date(2027, 3, 27))
    run = world.run("status", "meal-plan")
    assert run.code == 0, run.err
    assert run.out.splitlines() == [
        "The idea `meal-plan`",
        f"  last act: on 2027-03-26, the result of `{DRAFT}`",
        "  goal: 1000000 EUR a year, within 3 years",
        "  cycles:",
        f"    {FIRST}: decided, persevere for `meal-plan--direct`; window 2026-11-01 through "
        "2027-02-12",
        f"    {SECOND}: running, day 18 of 60; window 2027-03-10 through 2027-05-08",
        "      objective: Show that households keep paying for a planned week",
        "      key result: `meal-plan--direct`, revenue, target 30",
        "      constraint: revenue: Few of those who came back paid",
        "  variants:",
        "    meal-plan--direct: shortlisted; 1 open assumption says nothing yet of what the "
        "first build needs",
        "      assumption 1 `meal-plan--direct--planning-takes-long`: being tested",
        "      assumption 2 `meal-plan--direct--pays-monthly`: supported",
        "    meal-plan--two-sided: shelved",
        "  canvases, of the variants neither shelved nor split:",
        *drawn(world, "meal-plan--direct"),
        "  experiments:",
        "    meal-plan--first-interviews: decided, double down; its result, a pass",
        f"    {LANDING_PAGE}: decided, double down; its result, a pass",
        f"    {DRAFT}: due; 2027-03-12 through 2027-03-25",
        "      expected: a fit of 8 calls that tell the same story",
        "      result: a pass, measured 9",
        "  waiting on you:",
        f"    {DRAFT}: its result is recorded, and your next action waits",
        f"      pkit lean decide {DRAFT} correct-course|double-down|stop",
    ]
    idea = briefing(world)
    assert idea["last_act"] == {"day": "2027-03-26", "what": [f"the result of `{DRAFT}`"]}
    second = idea["cycles"][1]
    assert second["window"] == {
        "start": "2027-03-10",
        "end": "2027-05-08",
        "days": 60,
        "counted": 18,
    }
    assert second["key_results"] == [
        {"variant": "meal-plan--direct", "metric": "revenue", "target": 30, "reached": None}
    ]
    assert second["review"] is None
    assert idea["experiments"][2] == {
        "id": DRAFT,
        "state": "due",
        "why": None,
        "kind": "generative",
        "assumption": "meal-plan--direct--planning-takes-long",
        "cycle": SECOND,
        "time_box": {"start": "2027-03-12", "end": "2027-03-25"},
        "expected": "a fit of 8 calls that tell the same story",
        "outcome": "pass",
    }


def test_status_draws_the_canvas_of_each_variant_in_play(world: lb.World) -> None:
    # The direct variant shortlisted and a sketch beside it are drawn, as `canvas` draws
    # each, credit line included; the shelved one is not, nor a variant whose canvas does
    # not read. A canvas holding a value of the wrong shape is drawn all the same.
    sketch = "meal-plan--boxes"
    assert world.run("new_variant", sketch, "--archetype", "direct").code == 0
    run = world.run("add_entry", sketch, "early-adopters", "Parents of twins")
    assert run.code == 0, run.err

    def misshapen(data: Any) -> None:
        data["boxes"]["early-adopters"][0]["triggers"] = 5

    world.edit(f"{lb.IDEA}/variants/boxes/canvas.yaml", misshapen)
    unread = world.root / lb.IDEA / "variants/plots/canvas.yaml"
    unread.parent.mkdir(parents=True)
    unread.write_text("id: [unclosed\n", encoding="utf-8")
    run = world.run("status", "meal-plan")
    assert run.code == 0, run.err
    lines = run.out.splitlines()
    start = lines.index("  canvases, of the variants neither shelved nor split:")
    end = lines.index("  experiments:")
    block = lines[start + 1 : end]
    assert block == [*drawn(world, sketch), *drawn(world, "meal-plan--direct")]
    assert sum(line.startswith("    Arranged as the Lean Canvas") for line in block) == 2


LANDING_FILE = f"{lb.IDEA}/experiments/landing-page.yaml"


@pytest.mark.parametrize(
    ("result", "outcome", "words"),
    [
        ({"measured": 0.06}, "supported", "supported"),
        ({"measured": 0.01}, "refuted", "refuted"),
        ({"measured": 0.06, "spoiled": True}, "inconclusive", "inconclusive"),
    ],
    ids=["passed", "failed", "spoiled"],
)
def test_status_reads_each_assumptions_outcome_from_the_experiment_decided_last(
    world: lb.World, result: dict[str, Any], outcome: str, words: str
) -> None:
    # The landing page, decided, tests the second assumption; one added since is tested by
    # none.
    world.edit(LANDING_FILE, lambda data: data["result"].update(result))
    run = world.run(
        "add_assumption",
        "meal-plan--direct",
        "One household in ten converts",
        "--kind",
        "viability",
        "--input",
        "conversion",
    )
    assert run.code == 0, run.err
    added = "meal-plan--direct--one-household-in-ten-converts"
    (direct, two_sided) = briefing(world)["variants"]
    assert direct["assumptions"] == [
        {"id": "meal-plan--direct--planning-takes-long", "rank": 1, "outcome": "supported"},
        {"id": "meal-plan--direct--pays-monthly", "rank": 2, "outcome": outcome},
        {"id": added, "rank": 3, "outcome": "untested"},
    ]
    assert two_sided["assumptions"] == []
    lines = world.run("status", "meal-plan").out.splitlines()
    at = next(i for i, line in enumerate(lines) if line.startswith("    meal-plan--direct: "))
    assert lines[at + 1 :][:3] == [
        "      assumption 1 `meal-plan--direct--planning-takes-long`: supported",
        f"      assumption 2 `meal-plan--direct--pays-monthly`: {words}",
        f"      assumption 3 `{added}`: untested",
    ]


def test_status_tells_no_outcome_while_an_experiments_file_does_not_read(
    world: lb.World,
) -> None:
    # The unreadable experiment may test any assumption; a list of assumptions that does
    # not read is null, not empty.
    (world.root / lb.IDEA / "experiments/broken.yaml").write_text(
        "id: [unclosed\n", encoding="utf-8"
    )
    (direct, _) = briefing(world)["variants"]
    assert [a["outcome"] for a in direct["assumptions"]] == [None, None]
    lines = world.run("status", "meal-plan").out.splitlines()
    untold = "its outcome cannot be told"
    assert f"      assumption 1 `meal-plan--direct--planning-takes-long`: {untold}" in lines
    listed = f"{lb.IDEA}/variants/direct/assumptions.yaml"
    (world.root / listed).write_text("assumptions: [unclosed\n", encoding="utf-8")
    (direct, _) = briefing(world)["variants"]
    assert direct["assumptions"] is None
    lines = world.run("status", "meal-plan").out.splitlines()
    assert f"      its assumptions, in `{listed}`, cannot be read" in lines


def test_status_gives_null_for_a_list_of_assumptions_or_an_entry_that_does_not_read(
    world: lb.World,
) -> None:
    # A file that reads, but whose list does not, is null, not empty; an entry that does not
    # read is listed, so the list does not look whole without it.
    listed = f"{lb.IDEA}/variants/direct/assumptions.yaml"
    world.edit(listed, lambda data: data["assumptions"].append("nope"))
    (direct, _) = briefing(world)["variants"]
    assert direct["assumptions"][-1] == {"id": None, "rank": None, "outcome": None}
    assert len(direct["assumptions"]) == 3
    lines = world.run("status", "meal-plan").out.splitlines()
    unread = "assumption, its rank unread, whose id cannot be read: its outcome cannot be told"
    assert f"      {unread}" in lines
    world.edit(listed, lambda data: data.update({"assumptions": "nope"}))
    (direct, _) = briefing(world)["variants"]
    assert direct["assumptions"] is None
    lines = world.run("status", "meal-plan").out.splitlines()
    assert f"      its assumptions, in `{listed}`, cannot be read" in lines


def test_status_tells_an_assumption_being_tested_while_an_experiments_file_does_not_read(
    world: lb.World,
) -> None:
    # A declared experiment that reads tests the first assumption, which the unreadable one
    # cannot change; the second's outcome, from an experiment decided, it may.
    declared(world)
    (world.root / lb.IDEA / "experiments/broken.yaml").write_text(
        "id: [unclosed\n", encoding="utf-8"
    )
    (direct, _) = briefing(world)["variants"]
    assert [a["outcome"] for a in direct["assumptions"]] == ["being-tested", None]
    lines = world.run("status", "meal-plan").out.splitlines()
    assert "      assumption 1 `meal-plan--direct--planning-takes-long`: being tested" in lines


def test_status_says_an_idea_is_dropped_once_each_variant_not_split_is_shelved(
    world: lb.World,
) -> None:
    assert briefing(world)["dropped"] is False
    run = world.run("shelve", "meal-plan--direct", "--reason", "No one pays", "--person-decided")
    assert run.code == 0, run.err
    assert briefing(world)["dropped"] is True
    lines = world.run("status", "meal-plan").out.splitlines()
    assert lines[0] == "The idea `meal-plan`, dropped: every variant not split is shelved"
    # No variant is in play, so no canvas is drawn.
    assert not any(line.startswith("  canvases") for line in lines)
    (line,) = world.run("status").out.splitlines()
    assert ", dropped" in line
    # Where a canvas does not read, whether the idea is dropped cannot be told, since its
    # variant may be in play, and each form says so.
    unread = world.root / lb.IDEA / "variants/plots/canvas.yaml"
    unread.parent.mkdir(parents=True)
    unread.write_text("id: [unclosed\n", encoding="utf-8")
    assert briefing(world)["dropped"] is None
    assert world.run("status", "meal-plan").out.splitlines()[0] == (
        "The idea `meal-plan`; whether it is dropped cannot be told, since a variant's canvas "
        "cannot be read"
    )
    (line,) = world.run("status").out.splitlines()
    assert ", whether it is dropped cannot be told" in line
    assert ", dropped" not in line


def test_status_names_a_cycles_acts_as_the_check_names_them(world: lb.World) -> None:
    planned(world)
    first = {"day": "2027-03-01", "what": [f"the first planning of `{SECOND}`"]}
    assert briefing(world)["last_act"] == first
    on(world, date(2027, 3, 2))
    run = world.run("change_plan", SECOND, "--objective", "Keep them", "--person-decided")
    assert run.code == 0, run.err
    changed = {"day": "2027-03-02", "what": [f"the last change to the plan of `{SECOND}`"]}
    assert briefing(world)["last_act"] == changed


def test_status_says_a_result_measured_nothing(world: lb.World) -> None:
    declared(world)
    on(world, date(2027, 3, 26))
    argv = ("--evidence", "The call notes", "--learned", "Too few calls", "--person-decided")
    assert world.run("record_result", DRAFT, *argv).code == 0
    run = world.run("status", "meal-plan")
    assert "      result: neither pass nor fail, nothing measured" in run.out.splitlines()
    assert "None" not in run.out


def _landing_page_lines(world: lb.World) -> list[str]:
    """The landing page's lines among the briefing's experiments: its own, and those beneath
    it."""
    lines = world.run("status", "meal-plan").out.splitlines()
    shown = lines[lines.index("  experiments:") + 1 :]
    start = next(i for i, line in enumerate(shown) if line.startswith(f"    {LANDING_PAGE}: "))
    end = start + 1
    while end < len(shown) and shown[end].startswith(" " * 6):
        end += 1
    return shown[start:end]


def test_status_says_an_experiments_result_cannot_be_read(world: lb.World) -> None:
    # A result that does not read is read as none recorded, so the structured form gives no
    # outcome. The plain form says the result cannot be read, decided or due, rather than
    # leave it out or say that it waits for one; where the file holds none, it waits.
    world.edit(LANDING_FILE, lambda data: data.update({"result": "nope"}))
    (landing,) = (e for e in briefing(world)["experiments"] if e["id"] == LANDING_PAGE)
    assert (landing["state"], landing["outcome"]) == ("decided", None)
    assert _landing_page_lines(world) == [
        f"    {LANDING_PAGE}: decided, double down; its result cannot be read"
    ]
    world.edit(LANDING_FILE, lambda data: data.pop("decision"))
    (landing,) = (e for e in briefing(world)["experiments"] if e["id"] == LANDING_PAGE)
    assert (landing["state"], landing["outcome"]) == ("due", None)
    shown = _landing_page_lines(world)
    assert shown[-1] == "      its result cannot be read"
    assert not any("nope" in line or "waits for its result" in line for line in shown)
    world.edit(LANDING_FILE, lambda data: data.pop("result"))
    assert _landing_page_lines(world)[-1] == "      result: waits for its result"


def test_status_says_a_measurement_cannot_be_read(world: lb.World) -> None:
    # A measurement that is not a number is no number to compare, so the landing page, due,
    # works out to neither, as where nothing was measured; the plain form says what it
    # measured cannot be read, rather than that nothing was.
    def unread(data: Any) -> None:
        del data["decision"]
        data["result"]["measured"] = "lots"

    world.edit(LANDING_FILE, unread)
    (landing,) = (e for e in briefing(world)["experiments"] if e["id"] == LANDING_PAGE)
    assert (landing["state"], landing["outcome"]) == ("due", "neither")
    shown = _landing_page_lines(world)
    assert shown[-1] == "      result: neither pass nor fail, a measurement that cannot be read"
    assert not any("lots" in line for line in shown)


def test_status_shows_what_waits_in_its_order(
    world: lb.World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # After a persevere, the next cycle waits to be planned; after a pause, nothing waits.
    (waiting,) = briefing(world)["waiting"]
    assert waiting["subject"] == "meal-plan"
    assert waiting["command"].startswith("pkit lean plan-cycle meal-plan--<cycle> --variant")

    def paused(data: Any) -> None:
        data["review"]["decision"] = "pause"

    world.edit(lb.CYCLE, paused)
    assert briefing(world)["waiting"] == []
    # A suspended cycle waits to be resumed, first.
    away = lb.world(tmp_path / "suspended", monkeypatch, date(2027, 2, 28))
    first_only(away, suspended_on_day_50)
    assert [w["command"] for w in briefing(away)["waiting"]] == [
        f"pkit lean resume {FIRST} [--on <day>]"
    ]
    # A cycle in review waits for its review.
    review = in_review(tmp_path / "in-review", monkeypatch)
    assert [w["command"].split(" --")[0] for w in briefing(review)["waiting"]] == [
        f"pkit lean review-cycle {FIRST}"
    ]


def reworded(data: Any) -> None:
    """The direct variant's canvas with its problem reworded since its verdicts."""
    data["boxes"]["problem"][0]["text"] = "Planning the week takes an evening"


def test_status_marks_stale_judgements_and_what_takes_each_again(world: lb.World) -> None:
    world.edit(lb.DIRECT, reworded)
    idea = briefing(world)
    direct = idea["variants"][0]
    stale = direct["stale"]
    assert "desirability" in stale
    assert stale[-1] == "shortlisting"
    commands = [w["command"] for w in idea["waiting"]]
    assert commands == [
        *(f"pkit lean judge meal-plan--direct {step} yes|no" for step in stale[:-1]),
        "pkit lean shortlist meal-plan--direct",
    ]
    run = world.run("status", "meal-plan")
    assert f"    meal-plan--direct: shortlisted; stale: {', '.join(stale)}" in run.out


def test_status_lists_a_stale_verdict_on_the_step_judged_next_once(world: lb.World) -> None:
    # A no on desirability leaves the variant sketched, with desirability judged next; an
    # entry added since makes that no stale, and one command takes both.
    variant = "meal-plan--boxes"
    assert world.run("new_variant", variant, "--archetype", "direct").code == 0
    run = world.run("judge", variant, "desirability", "no", "--person-decided")
    assert run.code == 0, run.err
    assert world.run("add_entry", variant, "problem", "Recipes run out").code == 0
    idea = briefing(world)
    assert [v["stale"] for v in idea["variants"] if v["id"] == variant] == [["desirability"]]
    waiting = [w for w in idea["waiting"] if w["subject"] == variant]
    assert waiting == [
        {
            "subject": variant,
            "what": "its verdict on desirability is stale: what it judged changed since",
            "command": f"pkit lean judge {variant} desirability yes|no",
        }
    ]


def test_status_marks_nothing_judged_against_a_goal_that_does_not_read_stale(
    world: lb.World,
) -> None:
    # Whether a verdict judged against the goal, or the shortlisting, is stale cannot be
    # told while the goal's file does not read, so the briefing marks none, as the check
    # marks none. Desirability is judged without the goal.
    world.edit(lb.DIRECT, reworded)
    (world.root / lb.GOAL).write_text("revenue: [unclosed\n", encoding="utf-8")
    idea = briefing(world)
    assert idea["variants"][0]["stale"] == ["desirability"]
    assert [w["command"] for w in idea["waiting"]] == [
        "pkit lean judge meal-plan--direct desirability yes|no"
    ]
    run = world.run("status", "meal-plan")
    assert "    meal-plan--direct: shortlisted; stale: desirability" in run.out.splitlines()


def test_status_says_the_goal_cannot_be_read_where_its_file_does_not_read(
    world: lb.World,
) -> None:
    (world.root / lb.GOAL).write_text("revenue: [unclosed\n", encoding="utf-8")
    why = f"the idea's goal at `{lb.GOAL}` cannot be read"
    idea = briefing(world)
    assert (idea["goal"], idea["goal_why"]) == (None, why)
    run = world.run("status", "meal-plan")
    assert f"  goal: {why}" in run.out.splitlines()
    run = world.run("status")
    assert run.out.startswith("meal-plan: a goal whose file cannot be read, 2 variants")


def test_status_gives_null_for_a_goal_value_that_does_not_read(world: lb.World) -> None:
    def misshapen(data: Any) -> None:
        data["years"] = "ten"
        data["revenue"]["per"] = 12

    world.edit(lb.GOAL, misshapen)
    idea = briefing(world)
    assert idea["goal"] == {"revenue": 1000000, "per": None, "currency": "EUR", "years": None}
    run = world.run("status", "meal-plan")
    assert "  goal: set, but its period and years cannot be read" in run.out.splitlines()


def test_status_gives_null_for_a_value_outside_its_set(world: lb.World) -> None:
    # The structured form gives each set only the values its README lists: one a hand edit
    # wrote outside them does not read.
    world.edit(lb.GOAL, lambda data: data["revenue"].update({"per": "week"}))
    world.edit(lb.CYCLE, lambda data: data["review"].update({"decision": "maybe"}))
    idea = briefing(world)
    assert idea["goal"]["per"] is None
    assert idea["cycles"][0]["review"]["decision"] is None


def test_status_says_in_words_that_a_value_outside_its_set_cannot_be_read(
    world: lb.World,
) -> None:
    # The plain form reads each value as the structured form does, and says where one does
    # not read rather than print null or the word the file holds.
    planned(world)

    def misshapen(data: Any) -> None:
        data["objective"]["key-results"][0]["metric"] = "sales"
        del data["objective"]["key-results"][0]["target"]
        data["constraint"]["step"] = "sales"

    world.edit(SECOND_FILE, misshapen)
    run = world.run("status", "meal-plan")
    assert run.code == 0, run.err
    shown = run.out.splitlines()
    unread = "a step that cannot be read"
    assert f"      key result: `meal-plan--direct`, {unread}, a target that cannot be read" in shown
    assert f"      constraint: {unread}: Few of those who came back paid" in shown
    assert "None" not in run.out and "sales" not in run.out


def test_status_gives_null_for_a_cycles_list_that_does_not_read_and_lists_an_entry_that_does_not(
    world: lb.World,
) -> None:
    # A list the cycle's file holds that does not read is null, since an empty one would say
    # the cycle holds none; an entry that does not read is listed, so the list does not look
    # whole without it. Each form says so.
    planned(world)

    def entries(data: Any) -> None:
        data["objective"]["key-results"].append("nope")
        data["suspensions"] = ["nope"]

    world.edit(SECOND_FILE, entries)
    second = briefing(world)["cycles"][1]
    assert second["key_results"][-1] == dict.fromkeys(("variant", "metric", "target", "reached"))
    assert second["suspensions"] == [dict.fromkeys(("reason", "first_day", "resumed", "recorded"))]
    shown = world.run("status", "meal-plan").out.splitlines()
    unread = (
        "a variant that cannot be read, a step that cannot be read, a target that cannot be read"
    )
    assert f"      key result: {unread}" in shown
    assert "      a suspension that cannot be read" in shown

    def lists(data: Any) -> None:
        data["objective"]["key-results"] = "nope"
        data["suspensions"] = "nope"

    world.edit(SECOND_FILE, lists)
    second = briefing(world)["cycles"][1]
    assert (second["key_results"], second["suspensions"]) == (None, None)
    shown = world.run("status", "meal-plan").out.splitlines()
    assert "      its key results cannot be read" in shown
    assert "      its suspensions cannot be read" in shown


def test_status_gives_what_the_review_recorded_for_a_key_result_that_does_not_read(
    world: lb.World,
) -> None:
    # The review records what each key result reached apart from the key result, at its place
    # in the objective's list, so a key result that does not read still gives that value.
    world.edit(lb.CYCLE, lambda data: data["objective"].update({"key-results": ["nope"]}))
    first = briefing(world)["cycles"][0]
    assert first["key_results"] == [
        {"variant": None, "metric": None, "target": None, "reached": 52}
    ]


def test_status_says_a_cycles_objective_or_constraint_cannot_be_read(world: lb.World) -> None:
    # Every cycle holds both, so one that does not read is said not to, never left out.
    planned(world)

    def misshapen(data: Any) -> None:
        data["objective"]["statement"] = 5
        data["constraint"] = "revenue"

    world.edit(SECOND_FILE, misshapen)
    second = briefing(world)["cycles"][1]
    assert (second["objective"], second["constraint"]) == (None, None)
    shown = world.run("status", "meal-plan").out.splitlines()
    assert "      its objective cannot be read" in shown
    assert "      its constraint cannot be read" in shown


def test_status_says_a_suspensions_value_cannot_be_read(world: lb.World) -> None:
    # The fixture's cycle, its review taken away, comes in full, its suspension with it.
    def misshapen(data: Any) -> None:
        data["suspensions"][0].update({"first-day": "someday", "reason": 5})

    first_only(world, misshapen)
    (suspension,) = briefing(world)["cycles"][0]["suspensions"]
    assert (suspension["first_day"], suspension["reason"]) == (None, None)
    run = world.run("status", "meal-plan")
    assert (
        "      suspended from a day that cannot be read until 2027-01-03: a reason that cannot "
        "be read; recorded on 2026-12-21"
    ) in run.out.splitlines()
    assert "None" not in run.out and "someday" not in run.out


def test_status_says_a_decided_cycles_winning_variant_cannot_be_read(world: lb.World) -> None:
    world.edit(lb.CYCLE, lambda data: data["review"].update({"winning": "nope"}))
    assert briefing(world)["cycles"][0]["review"]["winning"] is None
    shown = world.run("status", "meal-plan").out.splitlines()
    assert (
        f"    {FIRST}: decided, persevere for a variant that cannot be read; window 2026-11-01 "
        "through 2027-02-12"
    ) in shown


def test_status_says_an_outcomes_kind_cannot_be_read_in_the_last_act(world: lb.World) -> None:
    def misshapen(data: Any) -> None:
        data["outcome"].update({"kind": "maybe", "when": date(2027, 2, 20)})

    world.edit(lb.DIRECT, misshapen)
    what = "an outcome of `meal-plan--direct` whose kind cannot be read"
    assert briefing(world)["last_act"] == {"day": "2027-02-20", "what": [what]}
    run = world.run("status", "meal-plan")
    assert f"  last act: on 2027-02-20, {what}" in run.out.splitlines()
    assert "maybe" not in run.out


def _without(key: str) -> Any:
    return lambda data: data["fit"].pop(key)


@pytest.mark.parametrize(
    ("change", "said"),
    [
        (_without("of"), "what its fit counts cannot be read"),
        (_without("count"), "its fit's count cannot be read"),
        (lambda data: data.pop("fit"), "its fit's count and what its fit counts cannot be read"),
        (lambda data: data.update({"kind": "maybe"}), "its kind cannot be read"),
    ],
    ids=["what-it-counts", "its-count", "no-fit", "its-kind"],
)
def test_status_says_a_value_of_a_generative_expectation_cannot_be_read(
    world: lb.World, change: Any, said: str
) -> None:
    # A declared experiment holds its expectation, so one its file does not give does not
    # read either.
    declared(world)
    world.edit(DRAFT_FILE, change)
    (draft,) = (e for e in briefing(world)["experiments"] if e["id"] == DRAFT)
    assert draft["expected"] is None
    run = world.run("status", "meal-plan")
    assert f"      expected: {said}" in run.out.splitlines()
    assert "None" not in run.out and "maybe" not in run.out


def _expected(value: object) -> Any:
    return lambda data: data.update({"expected": value})


def _misshapen_range(data: Any) -> None:
    data["metric"] = "sales"
    data["expected"]["range"]["high"] = "high"


@pytest.mark.parametrize(
    ("change", "said", "read"),
    [
        (_expected({"direction": "at-most", "threshold": 0.1}), "acquisition at most 0.1", True),
        (
            lambda data: None,
            "acquisition at least 0.03, of a 90% range from 0.03 to 0.08",
            True,
        ),
        (_misshapen_range, "its metric and its range's high cannot be read", False),
        (
            _expected({"direction": "sideways"}),
            "its direction and its threshold or range cannot be read",
            False,
        ),
    ],
    ids=["a-threshold", "a-range", "its-metric-and-its-high", "neither"],
)
def test_status_says_a_value_of_an_evaluative_expectation_cannot_be_read(
    world: lb.World, change: Any, said: str, read: bool
) -> None:
    # The landing page, its decision taken away, is due with its result, so its expectation
    # comes in full.
    def undecided(data: Any) -> None:
        del data["decision"]
        change(data)

    world.edit(LANDING_FILE, undecided)
    (landing,) = (e for e in briefing(world)["experiments"] if e["id"] == LANDING_PAGE)
    assert landing["expected"] == (said if read else None)
    run = world.run("status", "meal-plan")
    assert f"      expected: {said}" in run.out.splitlines()
    assert "None" not in run.out and "sales" not in run.out and "sideways" not in run.out


def test_status_lists_a_cycle_and_an_experiment_whose_file_does_not_read(
    world: lb.World,
) -> None:
    # Each stays in the briefing, where it stands cannot be told, and what its file would
    # say is null. A cycle that cannot be read counts as undecided, so no next cycle waits
    # to be planned.
    (world.root / lb.CYCLE).write_text("id: [unclosed\n", encoding="utf-8")
    (world.root / lb.IDEA / "experiments/landing-page.yaml").write_text(
        "id: [unclosed\n", encoding="utf-8"
    )
    idea = briefing(world)
    (cycle,) = idea["cycles"]
    assert cycle["id"] == FIRST and cycle["why"], cycle
    assert {key: value for key, value in cycle.items() if key not in ("id", "why")} == (
        dict.fromkeys(
            ("state", "window", "objective", "key_results", "constraint", "suspensions", "review")
        )
    )
    (landing,) = (e for e in idea["experiments"] if e["id"] == LANDING_PAGE)
    assert landing["why"], landing
    assert {key: value for key, value in landing.items() if key not in ("id", "why")} == (
        dict.fromkeys(("state", "kind", "assumption", "cycle", "time_box", "expected", "outcome"))
    )
    assert idea["waiting"] == []
    shown = world.run("status", "meal-plan").out.splitlines()
    assert f"    {FIRST}: cannot be told: {cycle['why']}" in shown
    assert f"    {LANDING_PAGE}: cannot be told: {landing['why']}" in shown
    every = world.run("status").out.splitlines()
    (line,) = (each for each in every if each.startswith("meal-plan"))
    assert "waiting" not in line
