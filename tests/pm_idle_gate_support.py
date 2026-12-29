"""The host as project-management's gate on new work reads it
([project-management:DEC-094-idle-changes-gate-new-work]), for the tests of the
commands that start a Task.

The gate reads the open pull requests through the query of the line
(`_lib/clashes`), and the bypasses from the comments on the Tasks assigned to the
person, through its own `gh` calls, where it also posts a bypass's audit. Both
reach one in-memory host here, never GitHub. The days are stood in for as the
default branch would hold them, the clock is fixed, and so is whether the project
runs seats where no clone tells it.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

#: The moment the gate reads at, unless a test moves it.
NOW = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)


def iso(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def pull(
    number: int,
    idle_days: int,
    *,
    title: str = "",
    draft: bool = False,
    mine: bool = True,
    closes: tuple[int, ...] = (),
    asked_of_person: bool = False,
) -> dict[str, Any]:
    """An open pull request as the query of the line reads it: its last commit and
    its opening ``idle_days`` before :data:`NOW`, no review, and ``mine`` where the
    account that reads it authored it."""
    moment = iso(NOW - timedelta(days=idle_days))
    requests = [{"requestedReviewer": {"__typename": "User"}}] if asked_of_person else []
    return {
        "number": number,
        "title": title or f"change {number}",
        "isDraft": draft,
        "createdAt": moment,
        "headRefOid": f"{number:040d}",
        "baseRefName": "main",
        "viewerDidAuthor": mine,
        "timelineItems": {"nodes": []},
        "comments": {"nodes": []},
        "commits": {"nodes": [{"commit": {"committedDate": moment}}]},
        "reviews": {"nodes": []},
        "reviewRequests": {"nodes": requests},
        "closingIssuesReferences": {
            "nodes": [{"number": n, "labels": {"nodes": []}} for n in closes]
        },
    }


@dataclass
class Host:
    """The open pull requests, every comment on the Tasks assigned to the person,
    each audit the gate posted, by Task, and how many times the pull requests were
    read."""

    pulls: list[dict[str, Any]]
    comments: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    posted: list[tuple[int, str]] = field(default_factory=list[tuple[int, str]])
    pulls_read: int = 0


def _done(argv: list[str], payload: object) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(argv, 0, json.dumps(payload), "")


def stand_in(
    gate: Any,
    monkeypatch: pytest.MonkeyPatch,
    host: Host,
    *,
    days: int = 7,
    now: datetime = NOW,
    seats: bool = False,
) -> Host:
    """Every read and post of the loaded gate ``gate`` (`_lib/idle_gate`) reaches
    ``host``, at ``now``, with ``days`` as `idle_change_days` and ``seats`` as whether
    the default branch declares a topology."""
    said = f"`idle_change_days` is {days}"
    monkeypatch.setattr(gate, "read_days", lambda _root: gate.idle_changes.Days(days, said))
    monkeypatch.setattr(gate, "now", lambda: now)
    monkeypatch.setattr(gate.clashes, "now", lambda: now)
    monkeypatch.setattr(gate, "runs_seats", lambda _root: seats)

    def pulls(argv: list[str], _config: dict[str, Any], **_kw: Any) -> Any:
        host.pulls_read += 1
        page = {"pageInfo": {"hasNextPage": False}, "nodes": host.pulls}
        return _done(argv, {"data": {"repository": {"pullRequests": page}}})

    def issues(argv: list[str], _config: dict[str, Any], **_kw: Any) -> Any:
        if argv[1:3] == ["api", "graphql"]:
            nodes = [{"comments": {"nodes": host.comments}}]
            page = {"pageInfo": {"hasNextPage": False}, "nodes": nodes}
            return _done(argv, {"data": {"repository": {"issues": page}}})
        if argv[1:3] == ["issue", "view"]:
            return _done(argv, {"comments": host.comments})
        if argv[1:3] == ["issue", "comment"]:
            host.posted.append((int(argv[3]), argv[5]))
            posted = {"body": argv[5], "createdAt": iso(now)}
            host.comments.append({**posted, "viewerDidAuthor": True, "includesCreatedEdit": False})
            return _done(argv, {})
        raise AssertionError(f"the gate made a call the host does not answer: {argv}")

    monkeypatch.setattr(gate.clashes, "gh_run", pulls)
    monkeypatch.setattr(gate, "gh_run", issues)
    return host
