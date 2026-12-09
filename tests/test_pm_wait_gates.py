"""What holds a Task back by its waits — `_lib/wait_gates`, and the pool's readiness in
sequence, `_lib/task_pool.Readiness` ([project-management:DEC-085-issue-waits] points
3, 8 and 11, [pkit:ADR-109] point 10).

With the key on, a Task is held by an open wait of its own or of an ancestor's, by an
answer that is not whole, and where it declares neither its waits nor that it waits
for nothing. The merge counts only the Task's own waits, and sets aside a wait on an
issue the change itself closes. With the key off, only the `## Dependencies` section's
prose holds a Task, as before. A key that cannot be read holds a Task that either
reading would hold.

GitHub is faked by `World` (`tests/pm_waits_world`).
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.in_process import CAPABILITIES, load
from tests.pm_waits_world import Issue, World

(
    wait_gates,
    task_pool,
    waits,
    containment,
    axis_labels,
    waits_key,
    default_branch,
    wait_writes,
) = load(
    "project-management",
    "wait_gates",
    "task_pool",
    "waits",
    "containment",
    "axis_labels",
    "waits_key",
    "default_branch",
    "wait_writes",
)

ROOT = CAPABILITIES / "project-management"
ISSUE_TYPES = YAML(typ="safe").load((ROOT / "schemas" / "issue-types.yaml").read_text("utf-8"))
ON = waits_key.Key("on", "`waits_checks` is on")
OFF = waits_key.Key("off", "`waits_checks` is off")
UNREAD = waits_key.Key("unread", "`waits_checks` could not be read: no default branch")
NOTHING = "Feature: #5\n\n## Dependencies\n\n- Blocked by: nothing\n"
#: The key as a gate reads it, kept before the suite answers it off in each test.
GATE_KEY = wait_gates.gate_key


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch) -> World:
    fake = World()
    for module in (waits, containment):
        monkeypatch.setattr(module, "_gh_call", fake)
    monkeypatch.setattr(waits, "_default_branch", lambda config: "main")
    waits.forget_service_answers()
    return fake.add(
        Issue(1, title="[EPIC] An epic", body="Milestone: [#3](../milestone/3)\n"),
        Issue(5, title="[Feature] A feature", body="EPIC: #1\n", parent=1),
        Issue(10, parent=5),
        Issue(20),
        Issue(21, state="closed", reason="completed"),
        Issue(22, state="closed", reason="not_planned"),
    )


def _answer(number: int, *, own_only: bool = False) -> Any:
    reader = waits.Reader({}, selection=axis_labels.WaitsSelection(), issue_types=ISSUE_TYPES)
    return reader.read(number, own_only=own_only)


# ---- what holds a Task back -------------------------------------------------------


def test_a_task_that_declares_it_waits_for_nothing_is_held_by_nothing(world) -> None:
    assert wait_gates.held(_answer(10)) == []


def test_an_open_wait_of_its_own_holds_a_task(world) -> None:
    world.issues[10].blocked_by = [20, 21]
    world.issues[10].body = "Feature: #5\n\n## Dependencies\n\nNamed #20 and #21.\n"
    assert wait_gates.held(_answer(10)) == ["#10 waits on #20, whose work has not landed"]


def test_a_wait_on_an_issue_closed_otherwise_still_holds(world) -> None:
    world.issues[10].blocked_by = [22]
    [reason] = wait_gates.held(_answer(10))
    assert reason.startswith("#10 waits on #22, whose work has not landed (#22 closed as not")


def test_an_ancestors_wait_holds_the_start_but_not_the_merge(world) -> None:
    world.issues[5].blocked_by = [20]
    assert wait_gates.held(_answer(10)) == [
        "its ancestor #5 waits on #20, whose work has not landed"
    ]
    assert wait_gates.held(_answer(10, own_only=True), own_only=True) == []


def test_a_task_that_declares_neither_is_held(world) -> None:
    world.issues[10].body = "Feature: #5\n\n## What\n\nIt is.\n"
    [reason] = wait_gates.held(_answer(10))
    assert "#10 declares neither its waits nor that it waits for nothing" in reason


def test_an_answer_that_is_not_whole_holds_a_task(world) -> None:
    world.links_fail.add(10)
    [reason] = wait_gates.held(_answer(10))
    assert reason.startswith("#10's waits could not be read in full: #10's blocked-by links could")


def test_an_ancestors_answer_that_is_not_whole_holds_only_the_start(world) -> None:
    world.links_fail.add(5)
    [reason] = wait_gates.held(_answer(10))
    assert reason.startswith("#10's ancestors' waits could not be read in full")
    assert wait_gates.held(_answer(10, own_only=True), own_only=True) == []


def test_a_wait_on_an_issue_the_change_closes_holds_no_merge(world) -> None:
    world.issues[10].blocked_by = [20]
    answer = _answer(10, own_only=True)
    assert wait_gates.held(answer, own_only=True, closes=(10, 20)) == []
    assert wait_gates.held(answer, own_only=True, closes=(10,)) != []


# ---- the base a Task's change merges into -------------------------------------------


MARKED = "Integration: integration/big\nFeature: #5\n"


@pytest.mark.parametrize(
    ("body", "base", "refused"),
    [
        pytest.param("Feature: #5\n", "main", None, id="unmarked-into-default"),
        pytest.param(MARKED, "integration/big", None, id="marked"),
        pytest.param(MARKED, "main", "merges only into it", id="marked-into-default"),
        pytest.param("Feature: #5\n", "integration/big", "merges into none", id="unmarked"),
    ],
)
def test_a_task_merges_only_into_the_integration_branch_it_names(body, base, refused) -> None:
    said = wait_gates.base_refusal(10, body, base)
    assert (said is None) == (refused is None)
    if refused is not None:
        assert said is not None and refused in said


# ---- the pool's readiness in sequence -----------------------------------------------


def _readiness(key: Any) -> Any:
    reader = waits.Reader({}, selection=axis_labels.WaitsSelection(), issue_types=ISSUE_TYPES)
    return task_pool.Readiness(key, answer=reader.read)


def test_with_the_key_off_only_the_prose_holds_a_task(world) -> None:
    world.issues[5].blocked_by = [20]
    prose = "Feature: #5\n\n## Dependencies\n\nAfter #20.\n"
    assert _readiness(OFF).held(10, NOTHING, {20}) is None
    assert _readiness(OFF).held(10, prose, {20}) == "its dependencies name the open issue(s) #20"
    assert task_pool.Readiness().held(10, prose, {20}) is not None


def test_with_the_key_on_the_prose_holds_nothing_and_the_waits_hold(world) -> None:
    prose = "Feature: #5\n\n## Dependencies\n\n- Blocked by: nothing\n\nSee #20.\n"
    world.issues[10].body = prose
    assert _readiness(ON).held(10, prose, {20}) is None
    world.issues[5].blocked_by = [20]
    assert _readiness(ON).held(10, prose, {20}) == (
        "its ancestor #5 waits on #20, whose work has not landed"
    )


def test_where_the_key_cannot_be_read_either_reading_holds_a_task(world) -> None:
    prose = "Feature: #5\n\n## Dependencies\n\n- Blocked by: nothing\n\nAfter #20.\n"
    world.issues[10].body = prose
    held = _readiness(UNREAD).held(10, prose, {20})
    assert held is not None and "#20" in held and "could not be read" in held
    assert _readiness(UNREAD).held(10, NOTHING, {20}) is None


# ---- the key, as a gate reads it ----------------------------------------------------


def _branch(**kw) -> Any:
    fields = {"name": "main", "declared": True, "ref": "origin/main", "commit": "abc1234"}
    fields.update(kw)
    branch = default_branch.Branch(problem=None, **fields)
    return default_branch.Reading(branch, None)


def test_a_gate_fetches_the_default_branch_before_it_reads_the_key(monkeypatch) -> None:
    fetched: list[tuple[str, str]] = []
    monkeypatch.setattr(default_branch, "read", lambda **_k: _branch(resolved="remote"))
    monkeypatch.setattr(waits_key, "read", lambda *_a, **_k: ON)

    def fetch(_root: Path, remote: str, name: str) -> str | None:
        fetched.append((remote, name))
        return None

    assert GATE_KEY(ROOT, fetch=fetch) == ON
    assert fetched == [("origin", "main")]


def test_a_fetch_that_fails_leaves_the_key_unread(monkeypatch) -> None:
    monkeypatch.setattr(default_branch, "read", lambda **_k: _branch(resolved="remote"))
    monkeypatch.setattr(waits_key, "read", lambda *_a, **_k: OFF)
    key = GATE_KEY(ROOT, fetch=lambda *_a: "could not resolve host")
    assert key.unread
    assert "could not be fetched from `origin` (could not resolve host)" in key.said


def test_a_default_branch_with_no_remote_is_read_with_no_fetch(monkeypatch) -> None:
    monkeypatch.setattr(default_branch, "read", lambda **_k: _branch(ref="main", resolved="local"))
    monkeypatch.setattr(waits_key, "read", lambda *_a, **_k: OFF)

    def fetch(*_a: object) -> str | None:
        raise AssertionError("fetched")

    assert GATE_KEY(ROOT, fetch=fetch) == OFF


def test_a_clone_that_never_fetched_the_default_branch_fetches_it_from_origin(monkeypatch) -> None:
    monkeypatch.setattr(default_branch, "read", lambda **_k: _branch(ref=None, commit=None))
    monkeypatch.setattr(waits_key, "read", lambda *_a, **_k: ON)
    fetched: list[str] = []
    GATE_KEY(ROOT, fetch=lambda _r, remote, _n: fetched.append(remote))
    assert fetched == ["origin"]


def test_a_default_branch_the_backbone_cannot_answer_leaves_the_key_unread(monkeypatch) -> None:
    def unanswered(**_k: object) -> Any:
        raise default_branch.Unanswered("`pkit default-branch` is not there")

    monkeypatch.setattr(default_branch, "read", unanswered)
    key = GATE_KEY(ROOT, fetch=lambda *_a: None)
    assert key.unread and "is not there" in key.said


def test_the_fetch_runs_git_with_no_prompt(monkeypatch, tmp_path) -> None:
    seen: dict[str, Any] = {}

    def run(argv, **kw):
        seen.update(argv=argv, env=kw["env"])
        return subprocess.CompletedProcess(argv, 128, "", "fatal: no remote\n")

    monkeypatch.setattr(wait_gates.subprocess, "run", run)
    assert wait_gates._fetch(tmp_path, "origin", "main") == "fatal: no remote"
    assert seen["argv"][-3:] == ["--no-tags", "origin", "main"]
    assert seen["env"]["GIT_TERMINAL_PROMPT"] == "0"


# ---- the start gate -----------------------------------------------------------------


def _start(key: Any, *, bypass: str | None = None, dry_run: bool = False):
    return wait_gates.start_gate(
        ROOT, {}, 10, verb="start-work", bypass=bypass, dry_run=dry_run, key=key, answer=_answer
    )


def test_with_the_key_off_the_start_gate_reads_nothing(world) -> None:
    world.issues[10].blocked_by = [20]
    assert (
        wait_gates.start_gate(ROOT, {}, 10, verb="start-work", bypass=None, key=OFF, answer=_fail)
        == wait_gates.Start()
    )


def _fail(_number: int) -> Any:
    raise AssertionError("the waits were read")


def test_a_task_held_by_its_waits_is_refused_its_start(world) -> None:
    world.issues[5].blocked_by = [20]
    start = _start(ON)
    assert start.refusal is not None and not start.bypassed
    assert "[refused] start-work #10: its waits hold it back" in start.refusal
    assert "its ancestor #5 waits on #20, whose work has not landed" in start.refusal
    assert '--bypass-waits "<reason>"' in start.refusal


def test_a_task_its_waits_do_not_hold_starts(world) -> None:
    start = _start(ON)
    assert start.refusal is None and not start.bypassed
    assert start.note is not None and "none open" in start.note


def test_a_key_that_cannot_be_read_refuses_the_start(world) -> None:
    start = _start(UNREAD)
    assert start.refusal is not None
    assert "a gate that cannot read the key refuses" in start.refusal


def test_a_bypass_posts_its_reason_once_and_lets_the_task_start(world, monkeypatch) -> None:
    world.issues[10].blocked_by = [20]
    posted: list[tuple[int, str, str]] = []
    monkeypatch.setattr(
        wait_gates,
        "post_audit_once",
        lambda kind, number, key, body, config: posted.append((number, key, body)) or True,
    )
    monkeypatch.setattr(wait_gates.audit, "render_audit_comment", lambda root, why: f"> {why}")
    start = _start(ON, bypass="built in one change with #20")
    assert start.bypassed and start.refusal is None
    [(number, key, body)] = posted
    assert number == 10 and "built in one change with #20" in body
    assert "The start of #10 was let through while its waits hold it back" in body
    assert key in body


def test_a_bypass_whose_comment_cannot_be_posted_starts_nothing(world, monkeypatch) -> None:
    world.issues[10].blocked_by = [20]
    monkeypatch.setattr(wait_gates, "post_audit_once", lambda *a, **k: False)
    monkeypatch.setattr(wait_gates.audit, "render_audit_comment", lambda root, why: why)
    start = _start(ON, bypass="because")
    assert start.refusal is not None and "could not be written" in start.refusal


def test_a_dry_run_bypass_posts_nothing(world, monkeypatch) -> None:
    world.issues[10].blocked_by = [20]
    monkeypatch.setattr(wait_gates, "post_audit_once", lambda *a, **k: pytest.fail("posted"))
    start = _start(ON, bypass="because", dry_run=True)
    assert start.bypassed and start.note is not None and start.note.startswith("[dry-run]")


# ---- the gate on a change -------------------------------------------------------------


def _gate(world: World, key: Any, *, phase: str, base: str = "main", closes=(10,)):
    checked: list[object] = []

    def run_check(change, **_kw):
        checked.append(change)
        return wait_gates.change_waits.Found()

    reader = waits.Reader({}, selection=axis_labels.WaitsSelection(), issue_types=ISSUE_TYPES)
    gate = wait_gates.change_gate(
        ROOT,
        {},
        phase=phase,
        pr=99,
        base=base,
        head="abc",
        head_branch="feat/10-x",
        cross_repository=False,
        closes=closes,
        key=key,
        run_check=run_check,
        read_waits=reader,
    )
    return gate, checked


@pytest.fixture
def change(monkeypatch: pytest.MonkeyPatch):
    """The change the gate reads, made with no fetch and no backbone."""
    made = wait_gates.change_waits.Change(99, "main", "b", "abc", "main", "d", (10,), (10,))
    monkeypatch.setattr(wait_gates, "read_change", lambda *a: made)
    return made


def test_with_the_key_off_the_change_gate_checks_nothing(world, change) -> None:
    world.issues[10].blocked_by = [20]
    gate, checked = _gate(world, OFF, phase=wait_gates.MERGE)
    assert gate == wait_gates.Gate() and checked == []


def test_the_merge_is_refused_while_a_wait_of_the_tasks_own_is_open(world, change) -> None:
    world.issues[10].blocked_by = [20]
    gate, _ = _gate(world, ON, phase=wait_gates.MERGE)
    assert gate.refusals == ("#10 waits on #20, whose work has not landed",)


def test_a_wait_on_an_issue_the_change_closes_holds_no_merge_at_the_gate(world, change) -> None:
    world.issues[10].blocked_by = [20]
    gate, _ = _gate(world, ON, phase=wait_gates.MERGE, closes=(10, 20))
    assert gate.refusals == ()


def test_an_ancestors_wait_holds_no_merge(world, change) -> None:
    world.issues[5].blocked_by = [20]
    gate, checked = _gate(world, ON, phase=wait_gates.MERGE)
    assert gate.refusals == () and checked == [change]
    assert gate.note is not None and "rests on no unfinished work" in gate.note


def test_the_merge_into_a_base_its_task_does_not_name_is_refused(world, change) -> None:
    world.issues[10].body = "Integration: integration/big\n" + NOTHING
    gate, _ = _gate(world, ON, phase=wait_gates.MERGE)
    [refusal] = gate.refusals
    assert "merges only into it" in refusal


def test_the_review_reads_no_wait_of_the_task(world, change) -> None:
    world.issues[10].blocked_by = [20]
    gate, checked = _gate(world, ON, phase=wait_gates.REVIEW)
    assert gate.refusals == () and checked == [change]


def test_a_key_that_cannot_be_read_refuses_the_change(world, change) -> None:
    gate, checked = _gate(world, UNREAD, phase=wait_gates.REVIEW)
    assert "a gate that cannot read the key refuses" in gate.refusals[0] and checked == []


def test_a_change_that_cannot_be_read_is_refused(world, monkeypatch) -> None:
    monkeypatch.setattr(wait_gates, "read_change", lambda *a: "the base could not be fetched")
    gate, checked = _gate(world, ON, phase=wait_gates.REVIEW)
    assert gate.refusals == (
        "what the change rests on could not be read: the base could not be fetched",
    )
    assert checked == []


def test_an_issue_that_is_no_task_meets_no_start_gate(world, monkeypatch) -> None:
    world.issues[5].blocked_by = [20]
    world.issues[10].blocked_by = [20]
    made = waits.Reader({}, selection=axis_labels.WaitsSelection(), issue_types=ISSUE_TYPES)
    monkeypatch.setattr(wait_gates, "reader", lambda root, config: made)
    feature = wait_gates.start_gate(ROOT, {}, 5, verb="start-work", bypass=None, key=ON)
    assert feature == wait_gates.Start()
    task = wait_gates.start_gate(ROOT, {}, 10, verb="start-work", bypass=None, key=ON)
    assert task.refusal is not None


# ---- leaving an integration branch ----------------------------------------------------
# Until a merged pull request brings the branch into the default branch, or its owner
# closes as not planned, no edit removes its marker from an issue, the owner's own
# among them, and no move puts an issue that names it under a parent outside its
# owner (DEC-085 point 8).

BIG = "Integration: integration/big\n"


@pytest.fixture
def branch(world: World) -> World:
    """Feature #40 owns `integration/big`, with Task #41 and Feature #42 under it, and
    Task #43 under #42; Feature #5 lies outside it."""
    return world.add(
        Issue(40, title="[Feature] Big", body=f"{BIG}EPIC: #1\n", parent=1),
        Issue(41, body=f"{BIG}Feature: #40\n\n{NOTHING}", parent=40),
        Issue(42, title="[Feature] Part", body=f"{BIG}Feature: #40\n", parent=40),
        Issue(43, body=f"{BIG}Feature: #42\n\n{NOTHING}", parent=42),
    )


def _leaves(number: int, *, after: str | None = None, new_parent=None):
    reader = waits.Reader({}, selection=axis_labels.WaitsSelection(), issue_types=ISSUE_TYPES)
    writer = wait_writes.Writer(
        {},
        reader=reader,
        selection=axis_labels.WaitsSelection(),
        key_on=True,
        issue_types=ISSUE_TYPES,
        capability_root=ROOT,
    )
    before = reader.record(number).issue["body"]
    return wait_gates.leave_refusals(
        reader,
        number=number,
        before=before,
        after=before if after is None else after,
        new_parent=new_parent,
        ancestors=writer.ancestors,
    )


def _unmarked(world: World, number: int) -> str:
    return world.issues[number].body.removeprefix(BIG)


def test_removing_a_marker_from_an_issue_under_an_unmerged_branch_is_refused(branch) -> None:
    [reason] = _leaves(41, after=_unmarked(branch, 41))
    assert reason.startswith(
        "the edit removes the marker `Integration: integration/big` from #41 while "
        "`integration/big` has not merged into the default branch, and its owner #40 has not "
        "closed as not planned;"
    )
    assert reason.endswith(
        "a Task leaves its integration branch only by being closed as not planned and filed "
        "anew outside it (DEC-085 point 8)"
    )


def test_removing_the_owners_own_marker_is_refused(branch) -> None:
    [reason] = _leaves(40, after=_unmarked(branch, 40))
    assert "from #40, the branch's owner, while" in reason


def test_naming_another_branch_takes_the_issue_off_its_own(branch) -> None:
    [reason] = _leaves(41, after="Integration: integration/other\n" + _unmarked(branch, 41))
    assert reason.startswith("the edit removes the marker `Integration: integration/big`")


def test_once_the_branch_has_merged_its_marker_may_go(branch) -> None:
    branch.merged["integration/big"] = [40]
    assert _leaves(41, after=_unmarked(branch, 41)) == []


def test_a_merge_that_names_no_issue_as_closed_still_merged_the_branch(branch) -> None:
    branch.merged["integration/big"] = []
    assert _leaves(41, after=_unmarked(branch, 41)) == []


def test_once_the_owner_closed_as_not_planned_its_markers_may_go(branch) -> None:
    branch.issues[40].state, branch.issues[40].reason = "closed", "not_planned"
    assert _leaves(41, after=_unmarked(branch, 41)) == []
    assert _leaves(40, after=_unmarked(branch, 40)) == []


def test_an_owner_closed_as_completed_before_its_branch_merged_still_holds_it(branch) -> None:
    branch.issues[40].state, branch.issues[40].reason = "closed", "completed"
    assert len(_leaves(41, after=_unmarked(branch, 41))) == 1


def test_an_edit_that_keeps_the_marker_is_no_leaving(branch) -> None:
    assert _leaves(41, after=branch.issues[41].body + "More words.\n") == []


def test_an_issue_that_names_no_branch_reads_nothing(world) -> None:
    assert _leaves(10, after="Feature: #5\n") == []
    assert world.calls_to("pr") == 0


def test_moving_an_issue_out_from_under_the_owner_is_refused(branch) -> None:
    [reason] = _leaves(41, new_parent=5)
    assert reason.startswith(
        "moving #41 under #5 takes it out from under #40, the owner of `integration/big`, "
        "while `integration/big` has not merged"
    )


@pytest.mark.parametrize("parent", [40, 42], ids=["to-the-owner", "under-the-owner"])
def test_a_move_that_stays_under_the_owner_passes(branch, parent) -> None:
    assert _leaves(43, new_parent=parent) == []


def test_the_owner_itself_moves_freely(branch) -> None:
    assert _leaves(40, new_parent=5) == []


def test_moving_an_issue_under_no_issue_is_refused(branch) -> None:
    """A first line that comes to name a milestone, or goes, takes the issue out from
    under the owner as a move under an issue outside it does."""
    [reason] = _leaves(41, new_parent=wait_gates.NO_ISSUE)
    assert reason.startswith(
        "the move puts #41 under no issue, a milestone or no parent line, which takes it out "
        "from under #40, the owner of `integration/big`, while `integration/big` has not merged"
    )
    assert reason.endswith("filed anew outside it (DEC-085 point 8)")


def test_the_owner_itself_moves_under_no_issue_freely(branch) -> None:
    assert _leaves(40, new_parent=wait_gates.NO_ISSUE) == []


def test_once_the_branch_has_merged_a_move_under_no_issue_passes(branch) -> None:
    branch.merged["integration/big"] = [40]
    assert _leaves(41, new_parent=wait_gates.NO_ISSUE) == []


@pytest.mark.parametrize(
    ("before", "to", "moved"),
    [
        ("Feature: #40\n", 40, None),
        ("Feature: #40\n", 5, 5),
        ("Feature: #40\n", None, wait_gates.NO_ISSUE),
        ("Milestone: [#3](../milestone/3)\n", None, None),
        ("Milestone: [#3](../milestone/3)\n", 40, 40),
        ("## What\nx\n", None, None),
    ],
    ids=[
        "same-issue",
        "another-issue",
        "issue-to-none",
        "none-to-none",
        "none-to-issue",
        "no-line",
    ],
)
def test_parent_move_tells_what_a_first_line_moves_the_issue_to(before, to, moved) -> None:
    assert wait_gates.parent_move(before, to) == moved


def test_a_move_whose_new_parent_cannot_be_placed_is_refused(branch) -> None:
    branch.unreadable.add(5)
    [reason] = _leaves(41, new_parent=5)
    assert reason.startswith("whether #5 is under #40, the owner of `integration/big`, could not")


def test_a_branch_whose_merges_cannot_be_read_holds_its_issues(branch, monkeypatch) -> None:
    monkeypatch.setattr(waits, "_default_branch", lambda config: None)
    [reason] = _leaves(41, after=_unmarked(branch, 41))
    assert reason.startswith("whether #41 may leave `integration/big` could not be told, so it")
    assert "the default branch could not be told" in reason


def test_an_edit_that_leaves_nothing_reads_nothing_of_the_branch(branch, monkeypatch) -> None:
    """A read of the branch that would fail refuses no edit that keeps the marker and
    the parent, since nothing of the branch is read for it."""
    monkeypatch.setattr(waits, "_default_branch", lambda config: None)
    assert _leaves(41, after=branch.issues[41].body + "More words.\n") == []
    assert branch.calls_to("pr") == 0


def test_an_owner_that_cannot_be_told_holds_its_issues(branch) -> None:
    branch.unreadable.add(40)
    [reason] = _leaves(41, after=_unmarked(branch, 41))
    assert reason.startswith("whether #41 may leave `integration/big` could not be told")
    assert "#40's record could not be read" in reason
