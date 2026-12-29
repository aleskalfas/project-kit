"""The key that turns on the checks of an issue's waits — `_lib/waits_key`
([pkit:ADR-109] point 10, [project-management:DEC-085-issue-waits] point 11).

The key is read as the default branch holds it: from git objects at the commit the
backbone resolves that branch to, never from the working tree. Its three answers:
the key as that commit holds it, off where absent; off before the branch's first
commit in a repository with no remote; and a key that cannot be read, with why and
the fixes COR-054 point 4 names, where the branch resolves to no commit or the
configuration there cannot be read.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load

(waits_key, default_branch) = load("project-management", "waits_key", "default_branch")

CONFIG = ".pkit/capabilities/project-management/project/config.yaml"


@pytest.fixture(autouse=True)
def _fresh_answers(monkeypatch: pytest.MonkeyPatch) -> None:
    """The backbone's answer is asked once a run; each test is a run of its own."""
    monkeypatch.setattr(default_branch, "_read", {})


@pytest.mark.parametrize(
    ("config", "state"),
    [
        pytest.param({}, "off", id="absent"),
        pytest.param({"waits_checks": False}, "off", id="false"),
        pytest.param({"waits_checks": True}, "on", id="true"),
        pytest.param({"waits_checks": "yes"}, "unread", id="neither"),
    ],
)
def test_only_true_turns_the_checks_on_and_a_value_it_does_not_know_is_unread(
    config: dict, state: str
) -> None:
    assert waits_key.state_in(config) == state


def _git(root: Path, *args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True)
    return proc.stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / CONFIG).parent.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    _git(root, "config", "commit.gpgsign", "false")
    return root


def _capability(root: Path) -> Path:
    return root / ".pkit" / "capabilities" / "project-management"


def _commit(root: Path, text: str | None) -> str:
    path = root / CONFIG
    if text is not None:
        path.write_text(text, encoding="utf-8")
        _git(root, "add", CONFIG)
    _git(root, "commit", "-q", "--allow-empty", "-m", "config")
    return _git(root, "rev-parse", "HEAD")


def _backbone(commit: str | None, *, unborn: bool = False):
    """The backbone's answer to `pkit repository base --json`: the default branch
    resolved to ``commit``, before its first commit, or to no commit."""

    def run(argv: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        branch = {
            "name": "main",
            "source": "default",
            "ref": "origin/main" if commit else None,
            "commit": commit,
            "resolved": "remote" if commit else None,
            "problem": None if commit or unborn else "origin/main is not there",
            "unborn": unborn,
        }
        base = {"ref": "main", "tip": commit, "fork": commit, "resolved": None, "problem": None}
        document = {"schema_version": 1, "default_branch": branch, "base": base}
        return subprocess.CompletedProcess(argv, 0, json.dumps(document), "")

    return run


@pytest.mark.parametrize(
    ("text", "state"),
    [
        pytest.param("waits_checks: true\n", "on", id="on"),
        pytest.param("waits_checks: false\n", "off", id="off"),
        pytest.param("gh:\n  host: github.com\n", "off", id="absent"),
        pytest.param(None, "off", id="no-configuration"),
    ],
)
def test_the_key_is_read_as_the_default_branch_holds_it(repo: Path, text, state) -> None:
    commit = _commit(repo, text)
    key = waits_key.read(_capability(repo), run=_backbone(commit))
    assert key.state == state
    assert f"origin/main at {commit[:7]}" in key.said


def test_the_working_tree_turns_nothing_on_or_off(repo: Path) -> None:
    commit = _commit(repo, "waits_checks: false\n")
    (repo / CONFIG).write_text("waits_checks: true\n", encoding="utf-8")
    assert waits_key.read(_capability(repo), run=_backbone(commit)).state == "off"


def test_before_the_first_commit_with_no_remote_the_key_is_absent_and_off(repo: Path) -> None:
    key = waits_key.read(_capability(repo), run=_backbone(None, unborn=True))
    assert key.state == "off" and not key.unread
    assert "has no commit yet" in key.said


def test_a_branch_that_resolves_to_no_commit_leaves_the_key_unread_with_its_fixes(
    repo: Path,
) -> None:
    key = waits_key.read(_capability(repo), run=_backbone(None))
    assert key.unread and not key.on
    assert "origin/main is not there" in key.said
    assert "fetch the default branch" in key.said
    assert "repository.default-branch" in key.said


def test_a_backbone_that_does_not_answer_leaves_the_key_unread(repo: Path) -> None:
    def broken(argv: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(argv, 1, "", "Error: the backbone broke\n")

    key = waits_key.read(_capability(repo), run=broken)
    assert key.unread
    assert "the backbone broke" in key.said


@pytest.mark.parametrize(
    ("text", "why"),
    [
        pytest.param("waits_checks: [true\n", "does not parse", id="no-yaml"),
        pytest.param("- a list\n", "is not a mapping", id="not-a-mapping"),
        pytest.param("waits_checks: on-ish\n", "neither `true` nor `false`", id="neither"),
    ],
)
def test_a_configuration_that_cannot_be_read_leaves_the_key_unread(
    repo: Path, text: str, why: str
) -> None:
    commit = _commit(repo, text)
    key = waits_key.read(_capability(repo), run=_backbone(commit))
    assert key.unread
    assert why in key.said
