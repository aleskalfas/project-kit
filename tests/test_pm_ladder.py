"""The ladder of the work — `_lib/ladder` and `show-ladder` (#1548).

Each step of an EPIC's ladder carries one state, read from the tracker: done, running
now, ready now, after the steps it waits on, waiting on a person's decision, or unknown
where what it waits on cannot be told, which is never shown as ready. What a step waits
on is read as the pool reads it, by the key that turns on the checks of waits
([project-management:DEC-085-issue-waits] points 3 and 11). A ready step that touches no
file another open step touches is marked side by side.

GitHub is faked by `World` (`tests/pm_waits_world`): EPIC #1 holds Features #5 and #6.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.in_process import CAPABILITIES, load
from tests.pm_waits_world import Issue, World

(ladder, waits, containment, axis_labels, waits_key, show_ladder) = load(
    "project-management",
    "ladder",
    "waits",
    "containment",
    "axis_labels",
    "waits_key",
    "show-ladder.py",
)

ROOT = CAPABILITIES / "project-management"
ISSUE_TYPES = YAML(typ="safe").load((ROOT / "schemas" / "issue-types.yaml").read_text("utf-8"))
NOTHING = "\n\n## Dependencies\n\n- Blocked by: nothing\n"


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch) -> World:
    fake = World()
    for module in (waits, containment):
        monkeypatch.setattr(module, "_gh_call", fake)
    monkeypatch.setattr(waits, "_default_branch", lambda config: "main")
    waits.forget_service_answers()
    return fake.add(
        Issue(1, title="[EPIC] Waits between issues", body="Milestone: [#3](../milestone/3)\n"),
        Issue(5, title="[Feature] Readers read waits", body="EPIC: #1\n", parent=1),
        Issue(6, title="[Feature] Writers write waits", body="EPIC: #1\n", parent=1),
    )


def _task(number: int, title: str, parent: int = 5, body: str = NOTHING, **kw: Any) -> Issue:
    return Issue(
        number, title=f"[Task] {title}", body=f"Feature: #{parent}{body}", parent=parent, **kw
    )


def _view(
    *,
    key: str = waits_key.ON,
    states: Mapping[int, str] | None = None,
    prs: Sequence[Mapping[str, Any]] | str = (),
    records: Any = None,
    still_open: Sequence[int] = (),
    epics: Sequence[int] = (1,),
    held: Mapping[int, str] | None = None,
    idle: Mapping[int, str] | None = None,
) -> Any:
    reader = waits.Reader({}, selection=axis_labels.WaitsSelection(), issue_types=ISSUE_TYPES)
    given = dict(states or {})
    facts = ladder.Facts(
        source=reader,
        key=key,
        state_of=lambda number: given.get(number, ladder.BACKLOG),
        still_open=frozenset(still_open),
        prs=prs,
        records=records,
        held=dict(held or {}),
        idle=dict(idle or {}),
    )
    return ladder.build(epics, facts)


def _steps(view: Any) -> dict[int, Any]:
    return {
        step.number: step for each in view.ladders for group in each.groups for step in group.steps
    }


# ---- the groups --------------------------------------------------------------------


def test_each_feature_is_a_group_and_the_epics_own_tasks_one_of_their_own(world) -> None:
    world.add(
        _task(10, "Read one issue's waits"),
        _task(20, "Write a link", parent=6),
        Issue(30, title="[Task] Name the waits", body="EPIC: #1" + NOTHING, parent=1),
    )
    [epic] = _view().ladders
    assert epic.words == "Waits between issues"
    assert [(g.number, g.words, g.own) for g in epic.groups] == [
        (1, "Waits between issues", True),
        (5, "Readers read waits", False),
        (6, "Writers write waits", False),
    ]
    assert [[s.number for s in g.steps] for g in epic.groups] == [[30], [10], [20]]


def test_a_group_with_no_task_says_so(world) -> None:
    text = ladder.render(_view())
    assert "  Readers read waits\n    No step is filed yet." in text


# ---- each state ----------------------------------------------------------------------


def test_a_task_closed_as_completed_is_done_and_one_closed_otherwise_is_no_step(world) -> None:
    world.add(
        _task(10, "Done work", state="closed", reason="completed"),
        _task(11, "Dropped work", state="closed", reason="not_planned"),
    )
    steps = _steps(_view())
    assert steps[10].state == ladder.DONE
    assert 11 not in steps


def test_a_task_in_progress_or_in_review_or_closed_by_an_open_pull_request_runs(world) -> None:
    world.add(_task(10, "Building"), _task(11, "In review"), _task(12, "Has a pull request"))
    prs = [{"number": 900, "closingIssuesReferences": [{"number": 12}], "files": []}]
    steps = _steps(_view(states={10: "in-progress", 11: "review"}, prs=prs))
    assert [steps[n].state for n in (10, 11, 12)] == [ladder.RUNNING] * 3


def test_a_running_step_whose_change_is_held_says_by_which_change(world) -> None:
    """A step whose pull request waits behind a change ahead it clashes with
    (project-management DEC-090 point 6) is still running, and the view says so."""
    world.add(_task(10, "Building"), _task(11, "Also building"))
    holds = {10: "its change waits behind “Read waits” (PR #900)"}
    view = _view(states={10: "review", 11: "review"}, held=holds)
    steps = _steps(view)
    assert steps[10].state == ladder.RUNNING and steps[10].held == holds[10]
    assert steps[11].held == ""
    text = ladder.render(view)
    assert "held: its change waits behind “Read waits” (PR #900)" in text
    assert text.count("held: its change") == 1


def test_a_running_step_whose_change_is_idle_and_holds_another_says_what_follows(
    world,
) -> None:
    """A step whose pull request has had no work for days and holds another is
    marked idle, since the next test of the change it holds returns it to draft
    (project-management DEC-092 point 2)."""
    world.add(_task(10, "Left alone"), _task(11, "Building"))
    idle = {10: "its change has had no commit, review or mark as ready for review since"}
    view = _view(states={10: "review", 11: "review"}, idle=idle)
    steps = _steps(view)
    assert steps[10].state == ladder.RUNNING and steps[10].idle == idle[10]
    assert steps[11].idle == ""
    text = ladder.render(view)
    assert f"idle: {idle[10]}" in text
    assert text.count("idle: its change") == 1
    assert "idle  " in text.split("Legend:")[1]


def test_the_view_marks_the_step_an_idle_holding_change_closes() -> None:
    holds = show_ladder.clashes.Holds(idle={900: show_ladder.clashes.Idle("2026-11-23", (901,))})
    prs = [
        {"number": 900, "closingIssuesReferences": [{"number": 10}]},
        {"number": 901, "closingIssuesReferences": [{"number": 11}]},
    ]
    words = show_ladder._idle_steps(holds, prs)
    assert list(words) == [10]
    assert "since 2026-11-23 and holds PR #901" in words[10]
    assert "returns it to draft" in words[10]


def test_a_task_in_backlog_that_waits_on_nothing_open_is_ready(world) -> None:
    world.add(_task(10, "Ready work"), _task(11, "Waits on done work", body=""))
    world.add(_task(12, "Done work", state="closed", reason="completed"))
    world.issues[11].blocked_by = [12]
    steps = _steps(_view())
    assert steps[10].state == ladder.READY
    assert steps[11].state == ladder.READY


def test_a_task_that_waits_on_an_open_issue_comes_after_it(world) -> None:
    world.add(_task(10, "First"), _task(11, "Second", body=""), _task(12, "Third", body=""))
    world.issues[11].blocked_by = [10]
    world.issues[12].blocked_by = [11]
    view = _view()
    steps = _steps(view)
    assert steps[11].state == ladder.AFTER
    assert [a.number for a in steps[11].after] == [10]
    group = view.ladders[0].groups[0]
    assert [s.number for s in group.steps] == [10, 11, 12]
    text = ladder.render(view)
    assert "[after]   Second — after step 1" in text
    assert "[after]   Third — after step 2" in text


def test_a_step_that_waits_comes_after_the_step_it_waits_on_whatever_its_state(world) -> None:
    world.add(
        _task(10, "Not scheduled"),
        _task(11, "Cannot be told"),
        _task(12, "Waits on the unscheduled", body=""),
        _task(13, "Waits on the untold", body=""),
    )
    world.issues[12].blocked_by = [10]
    world.issues[13].blocked_by = [11]
    view = _view(states={10: ladder.TODO, 11: "unknown-state"})
    steps = _steps(view)
    assert [steps[n].state for n in (10, 11, 12, 13)] == [
        ladder.DECIDE,
        ladder.UNKNOWN,
        ladder.AFTER,
        ladder.AFTER,
    ]
    order = [s.number for s in view.ladders[0].groups[0].steps]
    # By state alone both waiting steps would lead; each comes after what it waits on.
    assert order == [10, 12, 11, 13]
    text = ladder.render(view)
    assert " 2. [after]   Waits on the unscheduled — after step 1" in text
    assert " 4. [after]   Waits on the untold — after step 3" in text


def test_a_running_step_comes_after_the_step_it_waits_on_and_stays_running(world) -> None:
    world.add(_task(10, "Ready first"), _task(11, "Already building", body=""))
    world.issues[11].blocked_by = [10]
    view = _view(states={11: "in-progress"})
    step = _steps(view)[11]
    assert (step.state, step.after) == (ladder.RUNNING, ())
    # By state alone the running step would lead; it comes after what it waits on.
    assert [s.number for s in view.ladders[0].groups[0].steps] == [10, 11]
    assert " 2. [running] Already building\n" in ladder.render(view)


def test_waits_in_a_loop_still_list_every_step_once(world) -> None:
    world.add(_task(10, "One", body=""), _task(11, "Other", body=""), _task(12, "Free"))
    world.issues[10].blocked_by = [11]
    world.issues[11].blocked_by = [10]
    group = _view().ladders[0].groups[0]
    assert sorted(s.number for s in group.steps) == [10, 11, 12]
    assert group.steps[0].number == 12


def test_a_task_inherits_the_wait_of_its_feature(world) -> None:
    world.add(_task(10, "Under a feature that waits"), _task(20, "Elsewhere", parent=6))
    world.issues[5].blocked_by = [20]
    view = _view()
    [awaited] = _steps(view)[10].after
    assert (awaited.number, awaited.through) == (20, 5)
    assert "after “Elsewhere”, which “Readers read waits” waits on" in ladder.render(view)


def test_a_task_not_scheduled_yet_waits_on_a_persons_decision(world) -> None:
    world.add(_task(10, "Not scheduled"))
    step = _steps(_view(states={10: ladder.TODO}))[10]
    assert step.state == ladder.DECIDE
    assert step.decide == ("it is not scheduled yet",)


def test_a_task_that_cites_a_record_not_accepted_waits_on_a_persons_decision(world) -> None:
    world.add(
        _task(10, "Builds on a proposal", body="\n\nRests on ADR-013 and ADR-002." + NOTHING),
        _task(11, "Builds on a record in review", body="\n\nRests on ADR-023." + NOTHING),
    )
    asked: list[tuple[int, list[str], str | None]] = []

    def records(number: int) -> Any:
        def states(ids: Sequence[str], slug: str | None) -> Mapping[str, str | None]:
            asked.append((number, list(ids), slug))
            return {"ADR-013": "proposed", "ADR-002": "accepted", "ADR-023": None}

        return states

    steps = _steps(_view(records=records))
    ids = ["ADR-013", "ADR-002", "ADR-023"]
    assert asked == [(10, ids, None), (11, ids, None)]
    assert steps[10].state == ladder.DECIDE
    assert steps[10].decide == ("ADR-013 is proposed, not accepted yet",)
    assert steps[11].decide == ("ADR-023 is not on the default branch yet",)


def test_a_record_a_tasks_own_branch_changes_holds_only_the_other_tasks(world) -> None:
    # Filing gives no status for a record the Task's own branch changes (DEC-085
    # point 7), so the Task that carries the proposal is not held by it.
    world.add(
        _task(10, "Carries the proposal", body="\n\nRests on ADR-013." + NOTHING),
        _task(11, "Builds on the proposal", body="\n\nRests on ADR-013." + NOTHING),
    )

    def records(number: int) -> Any:
        return lambda ids, slug: {} if number == 10 else {"ADR-013": "proposed"}

    steps = _steps(_view(records=records))
    assert steps[10].state == ladder.READY
    assert steps[11].state == ladder.DECIDE


def test_the_command_reads_each_steps_records_as_filing_reads_them_for_its_issue(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    made: list[tuple[Any, int | None, Any]] = []

    def record_states(root: Any, *, issue: int | None = None, lookup: Any = None) -> Any:
        made.append((root, issue, lookup))
        return lambda ids, slug: {}

    monkeypatch.setattr(show_ladder.wait_filing, "record_states", record_states)
    records_for = show_ladder._records_for(tmp_path)
    records_for(10)
    records_for(11)
    assert [(root, issue) for root, issue, _lookup in made] == [(tmp_path, 10), (tmp_path, 11)]
    assert made[0][2] is made[1][2] is not None


def test_records_whose_status_cannot_be_read_leave_a_step_unknown(world) -> None:
    world.add(_task(10, "Cites a record", body="\n\nRests on ADR-013." + NOTHING))
    view = _view(records=lambda number: lambda ids, slug: "the default branch could not be read")
    assert _steps(view)[10].state == ladder.UNKNOWN
    assert not view.whole


def test_a_record_lookup_that_fails_leaves_a_step_unknown_through_the_command(
    world, tmp_path: Any
) -> None:
    # Filing gives no status where `pkit refs lookup` gave no answer; the ladder
    # reads that as could not tell, never as no hold.
    world.add(_task(10, "Cites a record", body="\n\nRests on ADR-013." + NOTHING))
    not_checked = show_ladder.decision_ids.NotChecked("`pkit` is not on PATH")
    view = _view(records=show_ladder._records_for(tmp_path, read=lambda ids: not_checked))
    step = _steps(view)[10]
    assert step.state == ladder.UNKNOWN
    assert not step.side_by_side
    assert "`pkit` is not on PATH" in step.unknown[-1]
    assert "[partial]" in ladder.render(view)


def test_a_record_the_lookup_leaves_untold_leaves_its_step_unknown(world, tmp_path: Any) -> None:
    # ADR-013 is held but names no one file, ADR-055 is not answered: neither can be
    # told. ADR-023 no record holds, which filing's check of the cited ids reports.
    world.add(
        _task(10, "Cites a record with no one file", body="\n\nRests on ADR-013." + NOTHING),
        _task(11, "Cites an id no record holds", body="\n\nRests on ADR-023." + NOTHING),
        _task(12, "Cites an id not answered", body="\n\nRests on ADR-055." + NOTHING),
    )
    answered = show_ladder.decision_ids.Answered({"ADR-013": True, "ADR-023": False})
    view = _view(records=show_ladder._records_for(tmp_path, read=lambda ids: answered))
    steps = _steps(view)
    assert [steps[n].state for n in (10, 11, 12)] == [ladder.UNKNOWN, ladder.READY, ladder.UNKNOWN]
    assert "names no one file" in steps[10].unknown[-1]
    assert "gave no answer" in steps[12].unknown[-1]
    assert not view.whole


# ---- what cannot be told is never ready ----------------------------------------------


def test_a_task_whose_waits_cannot_be_read_is_unknown_never_ready(world) -> None:
    world.add(_task(10, "Links fail"))
    world.links_fail.add(10)
    step = _steps(_view())[10]
    assert step.state == ladder.UNKNOWN
    assert step.unknown[0].startswith("its waits could not be read in full: ")
    assert "[unknown] Links fail — cannot be told: its waits could not" in ladder.render(_view())


def test_a_wait_whose_end_cannot_be_told_leaves_the_task_unknown(world) -> None:
    world.add(_task(10, "Waits on an issue closed with no reason given", body=""))
    world.add(_task(11, "Closed, how not said", parent=6, state="closed"))
    world.issues[10].blocked_by = [11]
    assert _steps(_view())[10].state == ladder.UNKNOWN


def test_a_task_that_declares_nothing_is_unknown_with_the_key_on(world) -> None:
    world.add(_task(10, "Declares nothing", body="\n\n## What\n\nIt is.\n"))
    step = _steps(_view())[10]
    assert step.state == ladder.UNKNOWN
    assert "declares neither" in step.unknown[0]


def test_an_ancestors_waits_that_cannot_be_read_leave_the_task_unknown(world) -> None:
    world.add(_task(10, "Under a feature whose links fail"))
    world.links_fail.add(5)
    assert _steps(_view())[10].state == ladder.UNKNOWN


def test_a_task_whose_lifecycle_state_cannot_be_told_is_unknown(world) -> None:
    world.add(_task(10, "No card"))
    assert _steps(_view(states={10: "undetermined"}))[10].state == ladder.UNKNOWN


def test_children_that_cannot_be_read_mark_the_view_partial(world) -> None:
    world.children_fail.add(5)
    view = _view()
    assert not view.whole
    assert "the children of #5 could not be read in full" in view.reasons[0]
    assert ladder.render(view).splitlines()[2].startswith("[partial]")


# ---- the key ---------------------------------------------------------------------------


def test_with_the_key_off_the_dependencies_section_alone_holds_a_step(world) -> None:
    world.add(
        _task(10, "Open"),
        _task(11, "Named in prose", body="\n\n## Dependencies\n\nAfter #10.\n"),
        _task(12, "Declares nothing", body="\n\n## What\n\nIt is.\n"),
        _task(13, "Linked only", body="\n\n## What\n\nIt is.\n"),
    )
    world.issues[13].blocked_by = [10]
    steps = _steps(_view(key=waits_key.OFF, still_open=(10, 11, 12, 13)))
    assert steps[11].state == ladder.AFTER
    assert steps[12].state == ladder.READY
    assert steps[13].state == ladder.READY


def test_where_the_key_cannot_be_read_both_readings_hold_a_step(world) -> None:
    world.add(
        _task(10, "Open"),
        _task(
            11,
            "Named in prose",
            body="\n\n## Dependencies\n\nAfter #10.\n\n- Blocked by: nothing\n",
        ),
        _task(12, "Linked only"),
    )
    world.issues[12].blocked_by = [10]
    world.issues[12].body = "Feature: #5\n\n## What\n\nIt is.\n"
    steps = _steps(_view(key=waits_key.UNREAD, still_open=(10, 11, 12)))
    assert steps[11].state == ladder.AFTER
    assert steps[12].state == ladder.AFTER


# ---- side by side ---------------------------------------------------------------------


def _notes(*paths: str) -> str:
    named = ", ".join(f"`{path}`" for path in paths)
    return f"\n\n## Implementation notes\n\nChanges {named}.{NOTHING}"


def test_ready_steps_that_touch_different_files_run_side_by_side(world) -> None:
    world.add(
        _task(10, "Touches a", body=_notes("scripts/a.py")),
        _task(11, "Touches b", body=_notes("scripts/b.py")),
        _task(12, "Names no file"),
    )
    view = _view()
    assert all(step.side_by_side for step in _steps(view).values())
    assert "[ready]   Touches a — side by side" in ladder.render(view)


def test_ready_steps_that_touch_one_file_run_in_turn(world) -> None:
    world.add(
        _task(10, "Touches a", body=_notes("scripts/a.py")),
        _task(11, "Touches a too", body=_notes("scripts/a.py", "scripts/c.py")),
    )
    view = _view()
    steps = _steps(view)
    assert steps[10].shares == ((11, "scripts/a.py"),)
    assert steps[11].shares == ((10, "scripts/a.py"),)
    assert "Touches a too — in turn: shares `scripts/a.py` with step 1" in ladder.render(view)


def test_a_ready_step_that_touches_a_file_a_running_pull_request_changes_runs_in_turn(
    world,
) -> None:
    world.add(_task(10, "Running"), _task(11, "Touches a", body=_notes("scripts/a.py")))
    prs = [
        {
            "number": 900,
            "closingIssuesReferences": [{"number": 10}],
            "files": [{"path": "scripts/a.py"}],
        }
    ]
    steps = _steps(_view(prs=prs))
    assert steps[10].state == ladder.RUNNING
    assert steps[11].shares == ((10, "scripts/a.py"),)


def test_pull_requests_that_cannot_be_read_mark_the_view_partial(world) -> None:
    world.add(_task(10, "Ready"))
    view = _view(prs="gh exited 1")
    assert not view.whole
    assert _steps(view)[10].state == ladder.READY


def test_the_files_the_notes_name() -> None:
    body = (
        "## What\n\nTouches `scripts/elsewhere.py`.\n\n"
        "## Implementation notes\n\n"
        "- Read through `./scripts/_lib/waits.py` and `README.md`, as tests/test_x.py does.\n"
        "- See `the reader`, https://example.com/a/b.html and `scripts/_lib/`.\n"
        "<!-- `hidden/file.py` -->\n\n"
        "## Doc impact\n\n- [ ] `docs/page.md`\n"
    )
    assert ladder.notes_files(body) == (
        "scripts/_lib/waits.py",
        "README.md",
        "tests/test_x.py",
        "scripts/_lib",
    )


# ---- rendering --------------------------------------------------------------------------


def test_steps_read_in_plain_words_with_numbers_only_on_request(world) -> None:
    world.add(_task(10, "Read one issue's waits"))
    view = _view()
    plain = ladder.render(view)
    assert "Read one issue's waits" in plain
    assert "#10" not in plain and "[Task]" not in plain
    numbered = ladder.render(view, numbers=True)
    assert "Read one issue's waits (#10)" in numbered
    assert "Waits between issues (#1)" in numbered


def test_the_render_carries_a_legend_of_every_state() -> None:
    text = ladder.render(ladder.View(()))
    legend = text[text.index("Legend:") :]
    for state in ladder.STATES:
        assert f"[{state}]" in legend
    assert "side by side" in legend and "in turn" in legend


def test_words_drop_the_title_prefix() -> None:
    assert ladder.words_of("[Task] Read waits") == "Read waits"
    assert ladder.words_of("Plain") == "Plain"


# ---- the command's choice of EPICs -------------------------------------------------------


def _kind(row: dict[str, Any]) -> str | None:
    return "epic" if str(row.get("title") or "").startswith("[EPIC]") else "task"


def test_the_command_shows_every_open_epic_or_those_named() -> None:
    rows = {
        3: {"title": "[EPIC] Open", "state": "OPEN"},
        1: {"title": "[EPIC] Also open", "state": "OPEN"},
        2: {"title": "[EPIC] Closed", "state": "CLOSED"},
        4: {"title": "[Task] A task", "state": "OPEN"},
    }
    assert show_ladder._epics([], rows, _kind) == [1, 3]
    assert show_ladder._epics([2, 2], rows, _kind) == [2]
    assert "#4 is no EPIC" in show_ladder._epics([4], rows, _kind)
    assert "#9 is no issue" in show_ladder._epics([9], rows, _kind)
