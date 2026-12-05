"""The gate on new work while its author has an idle pull request — `_lib/idle_gate`
([project-management:DEC-094-idle-changes-gate-new-work]).

The commands that start a Task are tested in `tests/test_pm_start_work.py` and
`tests/test_pm_next_task.py`. These tests cover what the gate reads: a change in line
is idle only where no live change ahead holds it, made on a real git repository, and a
bypass is read only from the gate's own audits.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.clash_repo import Repo
from tests.in_process import load
from tests.pm_idle_gate_support import NOW, Host, iso, pull, stand_in

(idle_gate,) = load("project-management", "idle_gate")

_HUMAN = {"review": {"mode": "human"}}


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Repo:
    made = Repo(tmp_path / "repo")
    monkeypatch.chdir(made.root)
    return made


def _in_line(node: dict[str, Any], head: str, minutes: int) -> dict[str, Any]:
    """``node`` with the real head ``head``, marked ready ``minutes`` after the first."""
    ready = iso(NOW - timedelta(days=30) + timedelta(minutes=minutes))
    return {**node, "headRefOid": head, "timelineItems": {"nodes": [{"createdAt": ready}]}}


@pytest.mark.parametrize(("line", "idle"), [(5, False), (9, True)])
def test_a_change_in_line_is_idle_only_where_no_live_change_ahead_holds_it(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, line: int, idle: bool
) -> None:
    """PR #2, the author's, had no work for twenty days. PR #1, ahead of it in line,
    is another's and worked on yesterday: where the two edit the same line, #1 holds
    #2, which waits because the line tells it to (DEC-092 point 1)."""
    ahead = repo.edit("feat/1-a", "b.txt", 5, "ahead")
    mine = repo.edit("feat/2-b", "b.txt", line, "mine")
    pulls = [
        _in_line(pull(1, 1, mine=False), ahead, 0),
        _in_line(pull(2, 20), mine, 10),
    ]
    stand_in(idle_gate, monkeypatch, Host(pulls))
    on = idle_gate.waits_key.Key(idle_gate.waits_key.ON, "`clash_checks` is absent, so on")
    monkeypatch.setattr(idle_gate.clashes, "read_key", lambda _root: on)
    monkeypatch.setattr(idle_gate.clashes, "base_tip", lambda _base: (repo.tip(), ""))
    gate = idle_gate.check(Path("unused"), _HUMAN, clone=None, person="me")
    assert [pr.number for pr in gate.idle] == ([2] if idle else [])


def _audit(body: str, *, days_ago: float = 1, own: bool = True, edited: bool = False) -> dict:
    return {
        "body": body,
        "createdAt": iso(NOW - timedelta(days=days_ago)),
        "viewerDidAuthor": own,
        "includesCreatedEdit": edited,
    }


def test_a_bypass_is_read_only_from_the_gates_own_unedited_audit_of_the_last_week(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    gate = idle_gate.Gate(NOW, (idle_gate.Idle(12, "fix", False, NOW - timedelta(days=21)),))
    until = NOW + timedelta(days=2)
    body, _key = idle_gate.bypass_body(Path("unused"), 42, "urgent", gate, until)
    read = idle_gate.bypasses_in
    assert read([_audit(body)], NOW) == [idle_gate.Bypass(frozenset({12}), until)]
    assert read([_audit(body, own=False)], NOW) == []
    assert read([_audit(body, edited=True)], NOW) == []
    assert read([_audit(body, days_ago=8)], NOW) == []
    # A comment that only carries the marker is no audit the gate posted.
    marker = next(line for line in body.splitlines() if "pkit-idle-bypass" in line)
    assert read([_audit(marker)], NOW) == []
    # No bypass lasts past seven days from its audit, whatever its marker says.
    far = body.replace(iso(until), iso(NOW + timedelta(days=30)))
    assert read([_audit(far, days_ago=1)], NOW) == [
        idle_gate.Bypass(frozenset({12}), NOW + timedelta(days=6))
    ]


def test_where_the_open_pull_requests_cannot_be_read_the_gate_passes_and_says_why(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stand_in(idle_gate, monkeypatch, Host([]))

    def failing(argv: list[str], _config: dict[str, Any], **_kw: Any) -> Any:
        import subprocess

        return subprocess.CompletedProcess(argv, 1, "", "HTTP 502")

    monkeypatch.setattr(idle_gate.clashes, "gh_run", failing)
    gate = idle_gate.check(Path("unused"), _HUMAN, clone=None, person="me")
    assert not gate.refuses
    assert gate.notes == ("the open pull requests could not be read (gh exited 1 (HTTP 502))",)
