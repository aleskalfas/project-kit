"""An issue under a parent its type may not sit under does not move (#1313).

The containment graph in `issue-types.yaml` ([project-management:DEC-005-linking-and-containment])
is refused where a parent is written. An issue already under such a parent, filed before
that refusal or outside the scripts, stays where it is: `move-issue` refuses to move it,
before anything is written, and names the `set-field --parent` that mends it. The one move
it lets through, with a warning, is the move to done that follows a merged pull request
(`--merged-pr`), since the merge has already been made. A parent that cannot be checked
holds no move back.

These run the real move-issue and the real engine on an in-memory GitHub
(`tests/pm_lifecycle_world.py`), the issue's parent read through the containment seam
from its native link.
"""

from __future__ import annotations

from pathlib import Path
from types import ModuleType

import pytest

from tests.pm_lifecycle_world import Tracker, World, load_script, make_engine_repo, wire

#: The fix the refusal names, for issue #2.
MEND = (
    "Move #2 under a feature, an umbrella or an epic first: "
    "`pkit pm set-field 2 --parent <number>`."
)


@pytest.fixture(scope="module")
def ci() -> ModuleType:
    return load_script("create-issue.py", "pm_create_issue_move_containment")


@pytest.fixture(scope="module")
def pi() -> ModuleType:
    return load_script("promote-issue.py", "pm_promote_issue_move_containment")


@pytest.fixture(scope="module")
def mi() -> ModuleType:
    return load_script("move-issue.py", "pm_move_issue_move_containment")


@pytest.fixture(scope="module")
def hist() -> ModuleType:
    return load_script("history.py", "pm_history_move_containment")


@pytest.fixture
def world(tmp_path: Path, ci, pi, mi, hist, monkeypatch: pytest.MonkeyPatch) -> World:
    """No map and no board: the kit's own labels carry the state and the type."""
    world = World(Tracker(), make_engine_repo(tmp_path), ci, pi, mi, hist)
    wire(world, monkeypatch)
    return world


def _task_under(world: World, parent_title: str, state: str) -> int:
    """Task #2 in `state`, natively a sub-issue of #1, an issue titled `parent_title`."""
    parent = world.file_issue(title=parent_title, labels=())
    task = world.file_issue()
    world.tracker.native_parents[task] = parent
    labels = world.labels(task)
    labels[:] = [*(label for label in labels if not label.startswith("state:")), f"state:{state}"]
    assert (parent, task) == (1, 2)
    return task


def _written(world: World, number: int) -> tuple[tuple[str, ...], int, int]:
    """What the tracker and the engine hold of the issue: its labels, its comments
    and its journaled moves."""
    return (
        tuple(world.labels(number)),
        len(world.tracker.comments[number]),
        len(world.moves(number)),
    )


@pytest.mark.parametrize("dry_run", [False, True], ids=["move", "dry-run"])
def test_a_task_under_a_task_is_refused_its_move_and_told_the_fix(
    world: World, capsys: pytest.CaptureFixture[str], dry_run: bool
) -> None:
    task = _task_under(world, "[Task] another task", "backlog")
    before = _written(world, task)

    code = world.move(task, "in-progress", *(["--dry-run"] if dry_run else []))

    err = capsys.readouterr().err
    assert code == 1
    assert (
        "[hard-reject] transition 'backlog' → 'in-progress' refused: #2's native parent is #1"
        in err
    )
    assert "a task may not sit under #1, which is a task" in err
    assert MEND in err
    assert _written(world, task) == before, "nothing written or journaled"


def test_a_task_under_a_feature_moves(world: World, capsys: pytest.CaptureFixture[str]) -> None:
    task = _task_under(world, "[Feature] a capability", "backlog")

    assert world.move(task, "in-progress") == 0

    assert "state:in-progress" in world.labels(task)
    assert "may not sit under" not in capsys.readouterr().err


def test_a_parent_whose_type_cannot_be_told_holds_no_move_back(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    task = _task_under(world, "an issue with no type", "backlog")

    assert world.move(task, "in-progress") == 0

    assert "state:in-progress" in world.labels(task)
    assert "may not sit under" not in capsys.readouterr().err


def test_the_move_to_done_without_a_merged_pull_request_is_refused(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    task = _task_under(world, "[Task] another task", "review")

    assert world.move(task, "done") == 1

    err = capsys.readouterr().err
    assert "[hard-reject] transition 'review' → 'done' refused" in err
    assert MEND in err
    assert "state:review" in world.labels(task)


def test_the_move_to_done_after_a_merged_pull_request_is_warned_of_and_made(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    """The merge has already been made, so refusing the move would only leave the
    issue's state behind its work."""
    task = _task_under(world, "[Task] another task", "review")

    assert world.move(task, "done", "--merged-pr", "50") == 0

    err = capsys.readouterr().err
    assert "[warn] #2: #2's native parent is #1, and a task may not sit under #1" in err
    assert MEND in err
    assert "The move to done goes on, since PR #50 has merged already." in err
    assert "[hard-reject]" not in err
    assert "state:done" in world.labels(task)
