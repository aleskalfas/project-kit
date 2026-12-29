"""`.pkit-local/`, the folder of a clone for what pkit makes there: `init` and `sync`
make it with a `.gitignore` of its own, and refuse it where it is not safe to write
(ADR-127 point 4)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from project_kit import local_folder, sync
from tests.adopter_repo import GitRepo, MakeAdopterRepo

LOCAL = ".pkit-local"


def _status(root: Path) -> str:
    return GitRepo(root).git("status", "--porcelain", "--", LOCAL).stdout


def test_init_makes_the_folder_and_git_ignores_all_of_it(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    root = make_adopter_repo().root

    assert (root / LOCAL / ".gitignore").is_file()
    (root / LOCAL / "trees" / "note.txt").write_text("x\n", encoding="utf-8")
    assert _status(root) == ""


def test_sync_makes_a_missing_folder_and_mends_its_ignore_file(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    root = make_adopter_repo().root
    ignore = root / LOCAL / ".gitignore"
    assert ignore.is_file()
    whole = ignore.read_text(encoding="utf-8")
    ignore.write_text("# emptied\n", encoding="utf-8")

    sync.run_sync(root)
    assert ignore.read_text(encoding="utf-8") == whole

    ignore.unlink()
    (root / LOCAL / "trees").rmdir()
    (root / LOCAL).rmdir()
    sync.run_sync(root)
    assert _status(root) == ""
    assert ignore.read_text(encoding="utf-8") == whole


def test_sync_writes_nothing_through_a_link(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make_adopter_repo(root=tmp_path / "project").root
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    folder = root / LOCAL
    if folder.exists():
        folder.rename(tmp_path / "aside")
    folder.symlink_to(elsewhere)

    sync.run_sync(root)

    assert list(elsewhere.iterdir()) == []
    assert "refused" in capsys.readouterr().out


def test_a_second_run_changes_nothing(tmp_path: Path) -> None:
    repo = GitRepo.init(tmp_path / "repo")
    assert [verb for verb, _ in local_folder.ensure(repo.root)] == ["created"]
    assert [verb for verb, _ in local_folder.ensure(repo.root)] == ["unchanged"]


def test_a_dry_run_makes_nothing(tmp_path: Path) -> None:
    repo = GitRepo.init(tmp_path / "repo")
    assert [verb for verb, _ in local_folder.ensure(repo.root, dry_run=True)] == ["would create"]
    assert not (repo.root / LOCAL).exists()


def test_a_umask_that_lets_the_group_write_does_not_make_a_folder_refused_later(
    tmp_path: Path,
) -> None:
    repo = GitRepo.init(tmp_path / "repo")
    before = os.umask(0o002)
    try:
        local_folder.ensure(repo.root)
    finally:
        os.umask(before)
    assert local_folder.refused(repo.root) is None


def test_a_linked_tree_gets_no_folder_of_its_own(tmp_path: Path) -> None:
    repo = GitRepo.init(tmp_path / "repo")
    repo.commit("first", {"README.md": "one\n"})
    linked = tmp_path / "linked"
    repo.git("worktree", "add", "-q", "--detach", str(linked))

    assert [verb for verb, _ in local_folder.ensure(linked)] == ["skipped"]
    assert not (linked / LOCAL).exists()
    assert not (repo.root / LOCAL).exists()


def test_a_folder_outside_a_repository_is_made(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    assert [verb for verb, _ in local_folder.ensure(project)] == ["created"]
