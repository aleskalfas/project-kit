"""The listing signed by owner — `list-issues` (DEC-035 point 7).

Each open issue is signed `mine`, `other instance` or `unclaimed` from the
ownership seam's fold of its whole log, and `--mine` narrows the listing to this
instance's own. Each run goes through `main()`: the listing of open issues comes
from a stand-in for `gh issue list`, and each issue's owner from an in-memory
GitHub (`tests/pm_ownership_support.FakeGitHub`).
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tests.adopter_repo import GitRepo
from tests.pm_ownership_support import EARLIEST_TAKE, FakeGitHub, clone_with, topology_with, use

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts" / "list-issues.py"
CAPABILITY = Path(".pkit") / "capabilities" / "project-management"


@pytest.fixture(scope="module")
def li():
    lib_dir = SCRIPT.parent
    sys.path.insert(0, str(lib_dir))
    spec = importlib.util.spec_from_file_location("pm_list_issues_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["pm_list_issues_under_test"] = module
    spec.loader.exec_module(module)
    yield module
    sys.path.remove(str(lib_dir))


@pytest.fixture
def cap_root(tmp_path: Path) -> Path:
    path = tmp_path / ".pkit" / "capabilities" / "project-management"
    (path / "project").mkdir(parents=True)
    return path


def _claim(li, instance: int, **seat: Any) -> str:
    return li.instance_claims.ownership.format_event_comment(
        event="claim", instance=instance, **seat
    )


@pytest.fixture
def run(li, monkeypatch, cap_root):
    """Returns `run(github, *flags, instance=2, root=None) -> rc`: the open
    issues listed are those `github` holds, each assigned as it holds it, this
    clone is `me`'s with `instance` as its id (None: no id). Given a `root`, the
    command runs at that capability root and reads the id from its files."""
    membership = importlib.import_module("_lib.membership")

    def go(
        github: FakeGitHub, *flags: str, instance: int | None = 2, root: Path | None = None
    ) -> int:
        rows = [
            {
                "number": n,
                "title": f"[Task] issue {n}",
                "assignees": [{"login": a} for a in issue.assignees],
                "body": issue.body,
            }
            for n, issue in sorted(github.issues.items(), reverse=True)
        ]

        def gh_list(argv, _config, **_kw):
            assert argv[1:3] == ["issue", "list"]
            return subprocess.CompletedProcess(argv, 0, json.dumps(rows), "")

        if root is None:
            clone_with(li.instance_claims, monkeypatch, instance)
        else:
            monkeypatch.setattr(li.instance_claims, "_snapshot", lambda *_a: None)
        use(li.instance_claims, monkeypatch, github)
        monkeypatch.setattr(li.issue_list, "gh_run", gh_list)
        monkeypatch.setattr(sys, "argv", ["list-issues", *flags])
        monkeypatch.setattr(li, "resolve_capability_root", lambda _e: root or cap_root)
        monkeypatch.setattr(li.bootstrap_gate, "enforce", lambda *a, **k: True)
        monkeypatch.setattr(li.session_guard, "enforce", lambda **k: True)
        monkeypatch.setattr(li, "load_adopter_config", lambda _r: {})
        me = membership.Identity(github_login="me", email=None, kind="user")
        monkeypatch.setattr(li, "resolve_invoker_identity", lambda **k: me)
        monkeypatch.setattr(li, "check_membership", lambda *a: SimpleNamespace(allowed=True))
        return li.main()

    return go


def _three(li) -> FakeGitHub:
    """#1 this clone's (instance 2), #2 instance 3's, #3 nobody's."""
    gh = FakeGitHub()
    for n in (1, 2, 3):
        gh.add(n)
    gh.post(1, _claim(li, 2))
    gh.post(2, _claim(li, 3))
    return gh


def test_each_open_issue_is_signed_by_its_owner(li, run, capsys) -> None:
    assert run(_three(li)) == 0
    out = capsys.readouterr().out
    assert "#1  [mine]  [Task] issue 1  (@me)" in out
    assert "#2  [other instance: instance 3]  [Task] issue 2  (@me)" in out
    assert "#3  [unclaimed]  [Task] issue 3  (@me)" in out


def test_mine_narrows_the_listing_to_this_instance(li, run, capsys) -> None:
    assert run(_three(li), "--mine") == 0
    out = capsys.readouterr().out
    assert "#1  [mine]" in out
    assert "#2 " not in out and "#3 " not in out


def test_another_account_s_instance_is_named_with_its_account(li, run, capsys) -> None:
    gh = FakeGitHub()
    gh.add(4, assignees=("you",))
    gh.post(4, _claim(li, 2), author="you")
    assert run(gh) == 0
    assert "#4  [other instance: instance 2 of @you]" in capsys.readouterr().out


def test_an_owner_that_cannot_be_read_is_signed_unread(li, run, capsys) -> None:
    gh = _three(li)
    gh.failing.add("view")
    assert run(gh, "--mine") == 3
    out = capsys.readouterr().out
    assert "[unread]" in out and "[mine]" in out


def test_a_clone_that_takes_no_part_lists_unsigned(li, run, capsys) -> None:
    assert run(_three(li), instance=None) == 0
    out = capsys.readouterr().out
    assert "unsigned" in out
    assert "#1  [Task] issue 1  (@me)" in out
    assert "[mine]" not in out


def test_mine_refuses_a_clone_that_takes_no_part(li, run, capsys) -> None:
    assert run(_three(li), "--mine", instance=None) == 2
    assert "takes part in no instance ownership" in capsys.readouterr().err


def test_a_seat_s_instance_is_named_by_its_seat(li, run, monkeypatch, capsys) -> None:
    """In a project with a topology, another instance is named by its seat
    (DEC-059 point 6)."""
    ic = li.instance_claims
    held = ic.ownership.Holder
    holders = {
        "worker-2": held(ic.ownership.SEAT_HELD, "me", "k2", EARLIEST_TAKE),
        "api-worker": held(ic.ownership.SEAT_HELD, "me", "k3", EARLIEST_TAKE),
    }
    gh = FakeGitHub()
    gh.add(5)
    gh.post(5, _claim(li, 3, seat="api-worker", seat_number=3, clone="k3"))
    topology_with(ic, monkeypatch, ic.Topology(ic.Seat("worker-2", 2, "worker"), holders), "k2")
    assert run(gh, instance=None) == 0
    assert "#5  [other instance: seat api-worker, instance 3]" in capsys.readouterr().out


def test_a_worktree_with_no_identity_of_its_own_signs_as_its_clone(
    li, run, tmp_path: Path, capsys
) -> None:
    """A session in a linked worktree of the clone, such as a seat's loop, lists
    the clone's issues as its own (DEC-035 point 1, DEC-059 point 6)."""
    clone = GitRepo.init(tmp_path / "clone")
    clone.git("config", "core.hooksPath", os.devnull)
    clone.commit("init", {(CAPABILITY / "README.md").as_posix(): "pm\n"})
    identity = importlib.import_module("_lib.instance_identity")
    identity.write_instance_id(clone.root / CAPABILITY, 2)
    worktree = tmp_path / "wt"
    clone.git("worktree", "add", "-q", "-b", "wt", str(worktree))

    assert run(_three(li), "--mine", root=worktree / CAPABILITY) == 0
    out = capsys.readouterr().out
    assert "#1  [mine]" in out
    assert "#2 " not in out and "#3 " not in out
