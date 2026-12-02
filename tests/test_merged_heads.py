"""The merged heads a clone records as it lands them (ADR-113 point 2; ADR-061 point 1).

The backbone's deletion of a merged pull request's head branch records the head the
pull request merged at, as `refs/pkit/merged/<branch>`, whenever its reading finds the
pull request merged at the head named, whatever becomes of the branch. A record git
refuses is a warning, and the deletion's outcome stands.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pytest

from project_kit import merged_heads, session_guard
from project_kit import pull_request_landing as landing
from tests import hosting_fake as fake
from tests.adopter_repo import GitRepo


@pytest.fixture
def repo(tmp_path: Path) -> GitRepo:
    repo = GitRepo.init(tmp_path / "work")
    repo.commit("first", {"README.md": "one\n"})
    return repo


def test_a_record_is_read_back_with_when_it_was_written(repo: GitRepo) -> None:
    before = int(time.time())
    assert merged_heads.record(repo.root, "fix/1-one", repo.head()) is None
    [found] = merged_heads.read(repo.root).values()
    assert (found.branch, found.head) == ("fix/1-one", repo.head())
    assert found.recorded_at is not None and found.recorded_at >= before - 1


def test_a_record_whose_name_clashes_as_a_folder_is_refused_with_git_s_reason(
    repo: GitRepo,
) -> None:
    assert merged_heads.record(repo.root, "fix", repo.head()) is None
    warning = merged_heads.record(repo.root, "fix/one", repo.head())
    assert warning
    assert set(merged_heads.read(repo.root)) == {"fix"}


def test_a_record_of_an_object_the_clone_lacks_is_refused(repo: GitRepo) -> None:
    assert merged_heads.record(repo.root, "fix/2", fake.HEAD)
    assert merged_heads.read(repo.root) == {}


def test_a_record_is_deleted_only_while_it_names_the_head(repo: GitRepo) -> None:
    first = repo.head()
    merged_heads.record(repo.root, "fix/3", first)
    repo.commit("second", {"README.md": "two\n"})
    assert not merged_heads.delete(repo.root, "fix/3", repo.head())
    assert merged_heads.delete(repo.root, "fix/3", first)
    assert merged_heads.read(repo.root) == {}


def _deletion(
    repo: GitRepo, monkeypatch: pytest.MonkeyPatch, **fields: Any
) -> landing.BranchDeletion:
    host = fake.HostingService(head_oid=repo.head(), **fields)
    host.refs[host.head_ref] = repo.head()
    monkeypatch.setattr(landing, "gh_runner", lambda cwd: host)
    monkeypatch.setattr(landing, "_sleep", lambda seconds: None)
    cleared = session_guard.clear(repo.root, confirmed=False, interactive=False)
    assert isinstance(cleared, session_guard.Clearance)
    if fields.get("state") != "OPEN":
        host.merge_now()
    return landing.delete_branch(496, expect=repo.head(), cwd=repo.root, clearance=cleared)


@pytest.mark.parametrize("branch_there", [True, False], ids=["deleted", "gone"])
def test_the_deletion_records_the_head_it_read_merged(
    repo: GitRepo, monkeypatch: pytest.MonkeyPatch, branch_there: bool
) -> None:
    monkeypatch.delenv(session_guard.CLAUDE_CODE_ANCHOR, raising=False)
    host_fields: dict[str, Any] = {}
    deletion = _deletion(repo, monkeypatch, **host_fields)
    assert deletion.recorded and not deletion.record_warning
    records = merged_heads.read(repo.root)
    assert records["fix/42-land-it"].head == repo.head()
    assert deletion.as_json()["recorded"] is True


def test_a_deletion_refused_as_not_merged_records_nothing(
    repo: GitRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(session_guard.CLAUDE_CODE_ANCHOR, raising=False)
    deletion = _deletion(repo, monkeypatch, state="OPEN")
    assert deletion.outcome == landing.REFUSED
    assert not deletion.recorded
    assert merged_heads.read(repo.root) == {}


def test_a_record_git_refuses_is_a_warning_and_the_outcome_stands(
    repo: GitRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(session_guard.CLAUDE_CODE_ANCHOR, raising=False)
    merged_heads.record(repo.root, "fix", repo.head())
    deletion = _deletion(repo, monkeypatch, head_ref="fix/one")
    assert deletion.outcome == landing.DELETED
    assert not deletion.recorded and deletion.record_warning
    assert deletion.as_json()["record_warning"] == deletion.record_warning
