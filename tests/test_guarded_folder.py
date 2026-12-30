"""No file tool writes where the clones that judge a change lie (ADR-130 point 2).

Each test drives the real permission hook as Claude Code does, against a project whose main
checkout holds `.pkit-local/guarded/`, a linked worktree and a run's own clone.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

REPO = Path(__file__).resolve().parents[1]
ADAPTER = REPO / ".pkit" / "adapters" / "claude-code"
HOOK = ADAPTER / "permission-hook.py"
CORE_SETTINGS = ADAPTER / "settings" / "core" / "settings.json"

MODES = ("default", "acceptEdits", "plan", "auto", "dontAsk", "bypassPermissions")


@dataclass(frozen=True)
class Project:
    """A main checkout, a linked worktree of it, the guarded folder in the main checkout,
    and a run's own clone in that folder."""

    main: Path
    tree: Path
    guarded: Path
    clone: Path


def _git(folder: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid", *args],
        cwd=folder,
        check=True,
        capture_output=True,
    )


@pytest.fixture
def project(tmp_path: Path) -> Project:
    main = tmp_path / "project"
    for kept in (("permissions", "decide.py"), ("schemas", "privilege-catalog.yaml")):
        copied = main.joinpath(".pkit", *kept)
        copied.parent.mkdir(parents=True)
        shutil.copy(REPO.joinpath(".pkit", *kept), copied)
    _git(tmp_path, "init", "--quiet", str(main))
    _git(main, "add", ".")
    _git(main, "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "start")
    tree = main / ".pkit-local" / "trees" / "work"
    _git(main, "worktree", "add", "--quiet", "--detach", str(tree))
    guarded = main / ".pkit-local" / "guarded"
    clone = guarded / "run-1" / "clone"
    clone.parent.mkdir(parents=True)
    _git(main, "clone", "--quiet", "--no-local", str(main), str(clone))
    return Project(main=main, tree=tree, guarded=guarded, clone=clone)


def _answer(
    start: Path,
    target: Path | str,
    *,
    tool: str = "Write",
    mode: str = "acceptEdits",
    cwd: Path | None = None,
    python: str = sys.executable,
) -> tuple[str | None, str]:
    """The hook's decision and reason on `tool`'s write to `target`, in a session started in
    `start`; the decision is None where the hook leaves the call to the harness."""
    named = "notebook_path" if tool == "NotebookEdit" else "file_path"
    payload = {
        "tool_name": tool,
        "tool_input": {named: str(target)},
        "cwd": str(cwd or start),
        "permission_mode": mode,
    }
    done = subprocess.run(
        [python, str(HOOK)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env={
            "CLAUDE_PROJECT_DIR": str(start),
            "PATH": os.environ["PATH"],
            "HOME": str(start.parent),
        },
        check=True,
    )
    if not done.stdout.strip():
        return None, ""
    answer: dict[str, Any] = json.loads(done.stdout)["hookSpecificOutput"]
    return answer["permissionDecision"], answer["permissionDecisionReason"]


def _denied(start: Path, target: Path | str, **call: Any) -> bool:
    decision, reason = _answer(start, target, **call)
    return decision == "deny" and "ADR-130" in reason


@pytest.mark.parametrize("mode", MODES)
def test_a_write_there_is_denied_in_every_mode(project: Project, mode: str) -> None:
    check = project.guarded / "run-1" / "clone" / "check.py"
    assert _denied(project.tree, check, mode=mode)
    assert _denied(project.main, check, mode=mode)


@pytest.mark.parametrize("tool", ["Edit", "MultiEdit", "NotebookEdit", "Write"])
def test_each_tool_that_writes_a_file_is_denied(project: Project, tool: str) -> None:
    assert _denied(project.tree, project.guarded / "check.py", tool=tool)


def test_reading_there_is_left_alone(project: Project) -> None:
    decision, _ = _answer(project.tree, project.guarded / "check.py", tool="Read")
    assert decision != "deny"


@pytest.mark.parametrize(
    "spelled",
    [
        pytest.param(lambda p: p.guarded, id="the folder itself"),
        pytest.param(lambda p: p.guarded / "new" / "deep" / "f.py", id="folders not made yet"),
        pytest.param(lambda p: f"{p.tree}/../../guarded/f.py", id="climbing out of the tree"),
        pytest.param(lambda p: "../../guarded/f.py", id="relative to the session's folder"),
        pytest.param(lambda p: f"  {p.guarded}/f.py ", id="with spaces the harness strips"),
        pytest.param(lambda p: p.main / ".PKIT-Local" / "Guarded" / "f.py", id="another case"),
        pytest.param(lambda p: "~/work/../../guarded/f.py", id="from the home folder"),
    ],
)
def test_every_spelling_of_the_path_is_denied(
    project: Project, spelled: Callable[[Project], Path | str]
) -> None:
    assert _denied(project.tree, spelled(project))


def test_the_deny_holds_before_the_folder_exists(project: Project) -> None:
    project.guarded.rename(project.main / "aside")
    assert _denied(project.tree, project.guarded / "f.py")


def test_a_link_that_leads_there_is_denied(project: Project) -> None:
    (project.tree / "folder").symlink_to(project.guarded)
    (project.tree / "file.py").symlink_to(project.guarded / "check.py")
    assert _denied(project.tree, project.tree / "folder" / "f.py")
    assert _denied(project.tree, project.tree / "file.py")


def test_a_link_out_of_the_folder_is_denied_by_its_name(project: Project) -> None:
    (project.guarded / "out").symlink_to(project.tree)
    assert _denied(project.tree, project.guarded / "out" / "f.py")


def test_a_path_that_climbs_out_behind_a_link_is_denied_either_way(project: Project) -> None:
    (project.tree / "clone").symlink_to(project.clone)
    assert _denied(project.tree, f"{project.tree}/clone/../f.py")


def test_the_main_checkouts_folder_is_known_whatever_path_reaches_it(project: Project) -> None:
    held = project.main / "elsewhere"
    project.guarded.rename(held)
    project.guarded.symlink_to(held)
    assert _denied(project.tree, held / "f.py")
    assert _denied(project.main, held / "f.py")


def test_another_projects_folder_is_denied(project: Project, tmp_path: Path) -> None:
    assert _denied(project.tree, tmp_path / "other" / ".pkit-local" / "guarded" / "f.py")


def test_a_runs_own_clone_stays_open_to_it(project: Project) -> None:
    assert _answer(project.clone, project.clone / "notes.md")[0] is None
    assert _answer(project.clone, "notes.md")[0] is None


def test_a_run_writes_nowhere_else_in_the_folder(project: Project) -> None:
    other = project.guarded / "run-2" / "clone"
    assert _denied(project.clone, other / "check.py")
    assert _denied(project.clone, project.clone.parent / "settings.json")
    assert _denied(project.clone, project.clone / ".pkit-local" / "guarded" / "f.py")
    (project.clone / "way").symlink_to(project.guarded)
    assert _denied(project.clone, project.clone / "way" / "f.py")


def test_a_session_whose_shell_moved_into_a_clone_does_not_own_it(project: Project) -> None:
    assert _denied(project.main, "check.py", cwd=project.clone)


def test_a_session_started_in_the_folder_itself_owns_nothing(project: Project) -> None:
    (project.guarded / ".git").mkdir()
    assert _denied(project.guarded, project.guarded / "f.py")
    assert _denied(project.guarded / "run-1", project.clone / "check.py")


@pytest.mark.parametrize("name", ["guarded/f.py", ".pkit-local/trees/f.py", "src/f.py"])
def test_a_write_beside_the_folder_is_left_alone(project: Project, name: str) -> None:
    assert _answer(project.tree, project.tree / name)[0] is None
    assert _answer(project.main, project.main / name)[0] is None


def test_the_guard_holds_where_the_decision_core_is_missing(project: Project) -> None:
    (project.tree / ".pkit" / "permissions" / "decide.py").unlink()
    assert _denied(project.tree, project.guarded / "f.py")


def test_the_guard_holds_under_the_system_python(project: Project) -> None:
    python = Path("/usr/bin/python3")
    if not python.exists():
        pytest.skip("no /usr/bin/python3 on this machine")
    assert _denied(project.tree, project.guarded / "f.py", python=str(python))
    assert _answer(project.clone, project.clone / "f.py", python=str(python))[0] is None


def test_the_settings_every_project_receives_carry_the_deny() -> None:
    denies = json.loads(CORE_SETTINGS.read_text(encoding="utf-8"))["permissions"]["deny"]
    assert "Edit(/.pkit-local/guarded/**)" in denies
