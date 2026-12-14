"""The `record-bypass` command: the bypass of a git operation's rule, recorded before it runs.

No command of project-management runs a force-push or `git commit --no-verify`,
so an agent records a bypass of their rules with `record-bypass`, which posts the
audit comment through the audit writer (project-management DEC-103 point 5).
Each test runs the command's `main` on its arguments, with the capability's own
schemas, and stands in only for GitHub (`gh`), the account and the guards.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

from tests.in_process import load, run_main

CAPABILITY = Path(__file__).resolve().parents[1] / ".pkit" / "capabilities" / "project-management"

TODAY = "2026-12-13"
REASON = "rebased on main to take the fix the review asked for"

Completed = subprocess.CompletedProcess[str]


class FakeGitHub:
    """GitHub as `gh` reaches it for one number: an issue or a pull request with
    comments, which keeps a new comment, as posted unedited by the account `gh`
    posts as, unless told to refuse it; or a number it cannot read."""

    def __init__(
        self,
        *,
        pull_request: bool,
        comments: list[dict] | None = None,
        refuse: bool = False,
        missing: bool = False,
    ) -> None:
        self.pull_request = pull_request
        self.comments = list(comments or [])
        self.refuse = refuse
        self.missing = missing
        self.calls: list[list[str]] = []

    def __call__(self, args: list[str], config: dict, **kwargs: Any) -> Completed:
        self.calls.append(list(args))
        if args[:2] == ["gh", "api"]:
            if self.missing:
                return Completed(args, 1, "", "HTTP 404: Not Found")
            issue: dict[str, Any] = {"title": "a task", "comments": len(self.comments)}
            if self.pull_request:
                issue["pull_request"] = {"url": "https://example.invalid/pr"}
            return Completed(args, 0, json.dumps(issue), "")
        if args[2:3] == ["view"]:
            return Completed(args, 0, json.dumps({"comments": self.comments}), "")
        if args[2:3] == ["comment"]:
            if self.refuse:
                return Completed(args, 1, "", "HTTP 403")
            own = {"body": args[5], "viewerDidAuthor": True, "includesCreatedEdit": False}
            self.comments.append(own)
            return Completed(args, 0, "", "")
        raise AssertionError(f"unexpected gh call: {args}")

    def posted(self) -> list[tuple[str, str]]:
        """Each comment posted: the subject `gh` posted on, and the body."""
        return [(call[1], call[5]) for call in self.calls if call[2:3] == ["comment"]]


@pytest.fixture
def command(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    (script,) = load("project-management", "record-bypass.py")
    monkeypatch.setattr(script.bootstrap_gate, "enforce", lambda *a, **k: True)
    monkeypatch.setattr(script.session_guard, "enforce", lambda **k: True)
    monkeypatch.setattr(script, "read_members", lambda *a: [])
    monkeypatch.setattr(script, "resolve_invoker_identity", lambda **k: None)
    monkeypatch.setattr(script, "check_membership", lambda *a: SimpleNamespace(allowed=True))
    monkeypatch.setattr(script, "load_adopter_config", lambda _root: {})
    monkeypatch.setattr(script, "_today", lambda: TODAY)
    return script


def _run(script: ModuleType, github: FakeGitHub, *args: str) -> Completed:
    setattr(script, "gh_run", github)  # noqa: B010 a fresh module each test, its `gh` GitHub's stand-in
    return run_main(script, *args, "--capability-root", str(CAPABILITY), "--yes")


def test_a_force_push_after_review_is_recorded_on_the_pull_request(command) -> None:
    github = FakeGitHub(pull_request=True)

    result = _run(command, github, "496", "--rule", "force-push.after-review", "--reason", REASON)

    assert result.returncode == 0, result.stderr
    posted = github.posted()
    assert len(posted) == 1
    subject, body = posted[0]
    assert subject == "pr"
    lines = body.splitlines()
    assert lines[0] == "<!-- pkit-audit -->"
    assert lines[1] == f"Bypassed: {REASON}"
    assert "Git rule bypassed (`force-push.after-review`)" in body
    assert TODAY in body
    assert lines[-1].startswith("<!-- pkit-audit-key: record-bypass:")


def test_a_commit_past_the_hooks_is_recorded_on_the_issue(command) -> None:
    github = FakeGitHub(pull_request=False)

    result = _run(command, github, "4016", "--rule", "no-verify", "--reason", REASON)

    assert result.returncode == 0, result.stderr
    posted = github.posted()
    assert len(posted) == 1
    subject, body = posted[0]
    assert subject == "issue"
    assert "Git rule bypassed (`no-verify`)" in body


def test_a_retry_finds_its_comment_and_posts_none(command) -> None:
    github = FakeGitHub(pull_request=True)
    args = ("496", "--rule", "force-push.after-review", "--reason", REASON)

    first = _run(command, github, *args)
    retry = _run(command, github, *args)

    assert (first.returncode, retry.returncode) == (0, 0), retry.stderr
    assert len(github.posted()) == 1


@pytest.mark.parametrize("rule", ["body.placeholder.empty-checkbox-section", "rebase"])
def test_a_rule_outside_the_git_operations_is_refused(command, rule) -> None:
    github = FakeGitHub(pull_request=True)

    result = _run(command, github, "496", "--rule", rule, "--reason", REASON)

    assert result.returncode == 1
    assert "force-push.after-review" in result.stderr
    assert github.calls == []


def test_a_rule_with_no_bypass_is_refused(command) -> None:
    github = FakeGitHub(pull_request=True)

    result = _run(command, github, "496", "--rule", "force-push.shared-branch", "--reason", REASON)

    assert result.returncode == 1
    assert "hard-reject" in result.stderr
    assert github.calls == []


def test_an_empty_reason_is_refused(command) -> None:
    github = FakeGitHub(pull_request=True)

    result = _run(command, github, "496", "--rule", "no-verify", "--reason", "  ")

    assert result.returncode == 2
    assert github.calls == []


def test_a_comment_github_refuses_stops_the_git_operation(command) -> None:
    github = FakeGitHub(pull_request=True, refuse=True)

    result = _run(command, github, "496", "--rule", "no-verify", "--reason", REASON)

    assert result.returncode == 3
    assert "do not run the git operation" in result.stderr


def test_no_comment_is_posted_where_the_projection_is_off(command, monkeypatch) -> None:
    monkeypatch.setattr(
        command, "load_adopter_config", lambda _root: {"audit": {"projection": "off"}}
    )
    github = FakeGitHub(pull_request=True)

    result = _run(command, github, "496", "--rule", "no-verify", "--reason", REASON)

    assert result.returncode == 0, result.stderr
    assert "audit.projection is off" in result.stdout
    assert "PR #496" in result.stdout
    assert github.posted() == []


def _projection(command: ModuleType, monkeypatch: pytest.MonkeyPatch, projection: str) -> None:
    config = {"audit": {"projection": projection}} if projection else {}
    monkeypatch.setattr(command, "load_adopter_config", lambda _root: config)


@pytest.mark.parametrize("projection", ["", "off"])
def test_a_foreign_repository_is_refused_whatever_the_projection(
    command, monkeypatch, projection
) -> None:
    _projection(command, monkeypatch, projection)
    monkeypatch.setattr(command.session_guard, "enforce", lambda **k: False)
    github = FakeGitHub(pull_request=True)

    result = _run(command, github, "496", "--rule", "no-verify", "--reason", REASON)

    assert result.returncode == 1
    assert "audit.projection is off" not in result.stdout
    assert github.calls == []


@pytest.mark.parametrize("projection", ["", "off"])
def test_a_number_github_cannot_read_fails_whatever_the_projection(
    command, monkeypatch, projection
) -> None:
    _projection(command, monkeypatch, projection)
    github = FakeGitHub(pull_request=True, missing=True)

    result = _run(command, github, "999999", "--rule", "no-verify", "--reason", REASON)

    assert result.returncode == 2
    assert "#999999 could not be read" in result.stderr
    assert "HTTP 404" in result.stderr
    assert github.posted() == []


def test_a_caller_who_is_no_member_is_refused(command, monkeypatch) -> None:
    refusal = "record-bypass: someone is not a member of this project"
    monkeypatch.setattr(
        command,
        "check_membership",
        lambda *a: SimpleNamespace(allowed=False, refusal_message=refusal),
    )
    github = FakeGitHub(pull_request=True)

    result = _run(command, github, "496", "--rule", "no-verify", "--reason", REASON)

    assert result.returncode == 1
    assert refusal in result.stderr
    assert github.calls == []


def test_a_dry_run_prints_the_comment_and_posts_none(command) -> None:
    github = FakeGitHub(pull_request=True)

    result = _run(command, github, "496", "--rule", "no-verify", "--reason", REASON, "--dry-run")

    assert result.returncode == 0, result.stderr
    assert "(dry-run) would post:" in result.stdout
    assert f"  Bypassed: {REASON}" in result.stdout
    assert "Git rule bypassed (`no-verify`)" in result.stdout
    assert github.posted() == []


def test_the_same_bypass_on_a_later_day_posts_again(command, monkeypatch) -> None:
    github = FakeGitHub(pull_request=True)
    args = ("496", "--rule", "force-push.after-review", "--reason", REASON)

    first = _run(command, github, *args)
    monkeypatch.setattr(command, "_today", lambda: "2026-12-14")
    later = _run(command, github, *args)

    assert (first.returncode, later.returncode) == (0, 0), later.stderr
    bodies = [body for _subject, body in github.posted()]
    assert len(bodies) == 2
    assert TODAY in bodies[0]
    assert "2026-12-14" in bodies[1]
