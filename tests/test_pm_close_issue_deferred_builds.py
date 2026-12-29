"""close-issue holds a completed close of an issue that claims a deferred build
([project-management:DEC-087-deferred-builds-claimed] point 5).

A Task closed as completed (`manual-completed`), a container closed by the cascade,
and a leaf closed through the merged pull request that left it open are held for the
person unless an artefact marks each point the issue claims. The hold is shown; a
`--yes` without the go-ahead on each point, or a run off a terminal, was authorised
before it was shown, and is refused, writing nothing. `--close-unmarked <point>` is
the go-ahead: the issue closes as completed, and the close comment records that the
point closed not shown built. A close where a mark shows the build passes. A close as
not planned holds nothing, and names each point it leaves that no other open issue
claims.

What the hold finds is `_lib/claim_closes`'s, tested in `test_pm_claim_closes.py`:
here it is stood in, and each `gh` call is faked, as in
`test_pm_close_issue_completed.py`.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
CAP_ROOT = REPO_ROOT / ".pkit" / "capabilities" / "project-management"
SCRIPT_PATH = CAP_ROOT / "scripts" / "close-issue.py"

POINT = "PRJ-012#4"
START = "once the reads repeat"
RESULT = "the findings are filed as #908"
COMPLETED = ["42", "--mode", "completed", "--result", RESULT, "--yes"]
CASCADE = ["42", "--mode", "cascade-eligibility-close", "--yes"]
THROUGH_PR = ["42", "--mode", "pr-merge", "--pr", "77", "--yes"]
GO_AHEAD = ["--close-unmarked", POINT]
CLAIMS = f"\n## Deferred builds\n\nBuilds: {POINT}\n"
WENT_AHEAD = f"Closed as completed though nothing shows {POINT} built, on the person's go-ahead"


@pytest.fixture(scope="module")
def ci():
    module_name = "pm_close_issue_deferred_builds_under_test"
    spec = importlib.util.spec_from_file_location(module_name, SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _task(*, claims: bool = True) -> dict:
    return {
        "title": "[Task] Build the cache's read path",
        "body": "EPIC: #10\n\n## What\nx\n\n## Acceptance criteria\n\n- [x] built\n"
        + (CLAIMS if claims else ""),
        "state": "OPEN",
        "labels": [{"name": "state:in-progress"}],
        "milestone": None,
    }


def _container() -> dict:
    return {
        "title": "[Feature] The cache",
        "body": "EPIC: #10\n\n## What\nx\n" + CLAIMS,
        "state": "OPEN",
        "labels": [{"name": "state:in-progress"}],
        "milestone": None,
    }


def _held(ci) -> Any:
    held = ci.claim_closes.Held(POINT, 42, START, claimants=(50,))
    return ci.claim_closes.Hold((held,))


class _Stdin:
    def __init__(self, tty: bool) -> None:
        self._tty = tty

    def isatty(self) -> bool:
        return self._tty


def _run(
    ci,
    monkeypatch,
    argv: list[str],
    *,
    issue: dict,
    hold: Any = None,
    tty: bool = False,
    reply: str = "",
) -> SimpleNamespace:
    """Run main() on #42 with every other gate passed. The hold finds ``hold``, none
    by default; each `gh` call, each call of the hold and each prompt is recorded."""
    monkeypatch.setattr(sys, "argv", ["close-issue", *argv])
    monkeypatch.setattr(sys, "stdin", _Stdin(tty))
    monkeypatch.setattr(ci, "resolve_capability_root", lambda _explicit: CAP_ROOT)
    monkeypatch.setattr(ci.bootstrap_gate, "enforce", lambda *a, **k: True)
    monkeypatch.setattr(ci.session_guard, "enforce", lambda **k: True)
    monkeypatch.setattr(ci, "load_adopter_config", lambda _root: {})
    monkeypatch.setattr(ci, "_read_members", lambda *a: [])
    monkeypatch.setattr(
        ci,
        "resolve_invoker_identity",
        lambda **k: SimpleNamespace(github_login="me", unresolved_cause=None),
    )
    monkeypatch.setattr(ci, "check_membership", lambda *a: SimpleNamespace(allowed=True))
    monkeypatch.setattr(ci.axis_labels, "load_substrate_map", lambda *_a, **_k: None)
    monkeypatch.setattr(ci, "fire_hooks", lambda *a, **k: None)
    monkeypatch.setattr(ci, "journal_move", lambda *a, **k: None)
    monkeypatch.setattr(ci, "_gh_get_issue", lambda n, _config: issue if n == 42 else None)
    monkeypatch.setattr(ci, "_engine_cascade_fold", lambda _n: {"opened": True})
    monkeypatch.setattr(
        ci.containment,
        "read_issue_record",
        lambda _config, *, issue_number: ci.containment.IssueRecord(issue=issue, parent=None),
    )
    monkeypatch.setattr(ci.composed_move, "invoke_move_issue", lambda *a, **k: 0)
    merged = {
        "number": 77,
        "state": "MERGED",
        "mergedAt": "2026-11-30T10:00:00Z",
        "url": "u",
        "headRefName": "feat/42-cache",
        "body": "## Summary\n",
    }
    monkeypatch.setattr(ci, "_gh_get_pr", lambda _n, _config: merged)
    monkeypatch.setattr(
        ci,
        "gh_get_pr",
        lambda _n, _config, *, fields: {"headRefOid": "beef", "baseRefName": "integration"},
    )
    monkeypatch.setattr(ci.pr_head, "base_remote", lambda _base: "origin")
    asked: list[dict[str, Any]] = []
    found = hold if hold is not None else ci.claim_closes.Hold()

    def find(closing, **kwargs):
        asked.append({"closing": closing, **kwargs})
        return found

    monkeypatch.setattr(ci.claim_closes, "find", find)
    listed: list[bool] = []

    def open_claimants(_config):
        listed.append(True)
        return ci.claim_closes.Claimants({POINT: (42,)})

    monkeypatch.setattr(ci.claim_closes, "open_claimants", open_claimants)
    prompts: list[str] = []

    def answer(prompt: str) -> str:
        prompts.append(prompt)
        return reply

    monkeypatch.setattr("builtins.input", answer)
    calls: list[list[str]] = []

    def fake_gh_run(cmd, config, **kwargs):
        calls.append(cmd)
        stdout = ""
        if cmd[:3] == ["gh", "issue", "view"] and "comments" in cmd:
            stdout = json.dumps({"comments": []})
        return subprocess.CompletedProcess(cmd, 0, stdout=stdout, stderr="")

    monkeypatch.setattr(ci, "gh_run", fake_gh_run)
    rc = ci.main()
    writes = [c for c in calls if c[:3] != ["gh", "issue", "view"]]
    return SimpleNamespace(rc=rc, writes=writes, asked=asked, prompts=prompts, listed=listed)


def _comment(rec) -> str:
    comment = next(c for c in rec.writes if c[:3] == ["gh", "issue", "comment"])
    return comment[comment.index("--body") + 1]


CLOSED = ["gh", "issue", "close", "42", "--reason", "completed"]


# ---- held ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("argv", "issue"),
    [(COMPLETED, _task()), (CASCADE, _container()), (THROUGH_PR, _task())],
    ids=["manual-completed", "cascade", "through-a-merged-pr"],
)
def test_a_completed_close_with_no_mark_is_held_and_writes_nothing(
    ci, monkeypatch, capsys, argv: list[str], issue: dict
) -> None:
    rec = _run(ci, monkeypatch, argv, issue=issue, hold=_held(ci))
    assert rec.rc == 1
    assert rec.writes == []
    captured = capsys.readouterr()
    assert f"{ci.claim_closes.TAG} {POINT}, claimed by #42, built once {START}" in captured.out
    assert "[held]" in captured.err and "is held for the person" in captured.err
    assert f"--close-unmarked {POINT}`" in captured.err
    assert "pkit pm close-issue 42 --mode" in captured.err


def test_off_a_terminal_without_yes_the_run_that_goes_ahead_carries_yes(
    ci, monkeypatch, capsys
) -> None:
    argv = [a for a in COMPLETED if a != "--yes"]
    rec = _run(ci, monkeypatch, argv, issue=_task(), hold=_held(ci))
    assert rec.rc == 1 and rec.writes == []
    assert f"--yes --close-unmarked {POINT}`" in capsys.readouterr().err


def test_the_close_is_asked_at_the_tip_and_through_a_pr_at_its_merged_head_too(
    ci, monkeypatch
) -> None:
    rec = _run(ci, monkeypatch, COMPLETED, issue=_task())
    [asked] = rec.asked
    assert [c.number for c in asked["closing"]] == [42]
    assert asked["head"] is None and asked["source"] is None
    assert asked["root"] == ci.sync_switch.repo_root(CAP_ROOT)

    rec = _run(ci, monkeypatch, THROUGH_PR, issue=_task())
    [asked] = rec.asked
    assert asked["head"] == "beef"
    assert asked["source"] == ci.pr_head.Source("origin", "refs/pull/77/head")


def test_a_dry_run_shows_the_hold_and_stops_nothing(ci, monkeypatch, capsys) -> None:
    rec = _run(ci, monkeypatch, [*COMPLETED, "--dry-run"], issue=_task(), hold=_held(ci))
    assert rec.rc == 0 and rec.writes == []
    assert ci.claim_closes.TAG in capsys.readouterr().out


# ---- the go-ahead -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("argv", "issue"),
    [(COMPLETED, _task()), (CASCADE, _container()), (THROUGH_PR, _task())],
    ids=["manual-completed", "cascade", "through-a-merged-pr"],
)
def test_the_go_ahead_closes_it_as_completed_and_the_comment_records_it(
    ci, monkeypatch, argv: list[str], issue: dict
) -> None:
    rec = _run(ci, monkeypatch, [*argv, *GO_AHEAD], issue=issue, hold=_held(ci))
    assert rec.rc == 0
    assert CLOSED in rec.writes
    comment = _comment(rec)
    assert WENT_AHEAD in comment
    assert "it stays owed a mark" in comment
    assert "DEC-087-deferred-builds-claimed" in comment


def test_at_a_terminal_the_question_names_the_points_and_a_yes_goes_ahead(ci, monkeypatch) -> None:
    argv = [a for a in COMPLETED if a != "--yes"]
    rec = _run(ci, monkeypatch, argv, issue=_task(), hold=_held(ci), tty=True, reply="y")
    assert rec.prompts == [f"Close as completed, though nothing shows {POINT} built? [y/N] "]
    assert rec.rc == 0 and CLOSED in rec.writes
    assert WENT_AHEAD in _comment(rec)


def test_at_a_terminal_a_no_closes_nothing(ci, monkeypatch) -> None:
    argv = [a for a in COMPLETED if a != "--yes"]
    rec = _run(ci, monkeypatch, argv, issue=_task(), hold=_held(ci), tty=True, reply="n")
    assert rec.rc == 0 and rec.writes == []


# ---- passes -------------------------------------------------------------------------


def test_a_close_a_mark_shows_built_passes_with_no_note(ci, monkeypatch, capsys) -> None:
    rec = _run(ci, monkeypatch, COMPLETED, issue=_task())
    assert rec.rc == 0 and CLOSED in rec.writes
    assert "deferred build" not in _comment(rec)
    assert ci.claim_closes.TAG not in capsys.readouterr().out


# ---- a close as not planned ---------------------------------------------------------


def test_a_close_as_not_planned_holds_nothing_and_names_a_point_it_leaves_unclaimed(
    ci, monkeypatch, capsys
) -> None:
    argv = ["42", "--reason", "superseded", "--yes"]
    rec = _run(ci, monkeypatch, argv, issue=_task(), hold=_held(ci))
    assert rec.rc == 0
    assert ["gh", "issue", "close", "42", "--reason", "not planned"] in rec.writes
    assert rec.asked == []
    assert f"[deferred build left unclaimed] #42 claimed {POINT}" in capsys.readouterr().out


def test_a_close_as_not_planned_of_an_issue_that_claims_nothing_lists_nothing(
    ci, monkeypatch
) -> None:
    argv = ["42", "--reason", "superseded", "--yes"]
    rec = _run(ci, monkeypatch, argv, issue=_task(claims=False))
    assert rec.rc == 0
    assert rec.listed == []
