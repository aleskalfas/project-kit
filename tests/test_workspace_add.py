"""`pkit workspace add`: a Task's working tree at the default branch's tip, in the
clone's `.pkit-local/trees/` (ADR-127 point 4).

Each test runs the command against a clone of a bare remote that moved on since the
clone was made, so a tree at the clone's own reading of it stands at the wrong commit.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest
from click.testing import CliRunner, Result

from project_kit import workspace_add
from project_kit.cli import main
from tests.adopter_repo import DEFAULT_AUTHOR, GitRepo, sign_nothing

CONSENTING = "cleanup:\n  standing-consents:\n    finished-worktrees: true\n"


@dataclass(frozen=True)
class Host:
    """A bare remote, the repository that pushes to it, and a clone of it."""

    remote: Path
    pusher: GitRepo
    clone: GitRepo

    def tip(self) -> str:
        return GitRepo(self.remote).git("rev-parse", "refs/heads/main").stdout.strip()

    def trees(self) -> Path:
        return self.clone.root / ".pkit-local" / "trees"

    def registered(self) -> list[str]:
        listed = self.clone.git("worktree", "list", "--porcelain").stdout.splitlines()
        return [line.removeprefix("worktree ") for line in listed if line.startswith("worktree ")]


@pytest.fixture
def host(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Host:
    """The clone, one commit behind its remote, with the working directory in it. No test
    is confined, whatever runs the suite."""
    monkeypatch.delenv("SANDBOX_RUNTIME", raising=False)
    monkeypatch.setattr(workspace_add, "FIRST_PROCESS", tmp_path / "no-such-process")
    pusher = GitRepo.init(tmp_path / "pusher")
    pusher.commit("first", {"README.md": "one\n", ".pkit/project/config.yaml": CONSENTING})
    remote = tmp_path / "origin.git"
    pusher.git("clone", "-q", "--bare", str(pusher.root), str(remote))
    pusher.git("clone", "-q", str(remote), str(tmp_path / "clone"))
    pusher.commit("second", {"README.md": "two\n"})
    pusher.git("push", "-q", str(remote), "main")
    clone = GitRepo(tmp_path / "clone")
    sign_nothing(clone.root)
    clone.git("config", "user.name", DEFAULT_AUTHOR.name)
    clone.git("config", "user.email", DEFAULT_AUTHOR.email)
    monkeypatch.chdir(clone.root)
    return Host(remote, pusher, clone)


def _add(*args: str) -> Result:
    return CliRunner().invoke(main, ["workspace", "add", *args])


# ---- the tree --------------------------------------------------------------------------


def test_the_tree_stands_detached_at_the_tip_the_host_holds(host: Host) -> None:
    result = _add("412")

    assert result.exit_code == 0, result.output
    tree = GitRepo(host.trees() / "412")
    assert tree.head() == host.tip()
    assert tree.git("symbolic-ref", "-q", "HEAD", check=False).returncode == 1
    assert (tree.root / "README.md").read_text(encoding="utf-8") == "two\n"
    assert host.clone.git("status", "--porcelain").stdout == ""


def test_from_a_linked_tree_it_goes_in_the_main_checkout(
    host: Host, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert _add("412").exit_code == 0
    monkeypatch.chdir(host.trees() / "412")

    assert _add("413").exit_code == 0

    assert (host.trees() / "413" / "README.md").is_file()
    assert not (host.trees() / "412" / ".pkit-local").exists()


def test_a_git_folder_apart_from_its_checkout_is_followed_back_from_a_tree_inside(
    host: Host, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host.clone.git("init", "-q", "--separate-git-dir", str(tmp_path / "apart"))
    assert _add("412").exit_code == 0
    monkeypatch.chdir(host.trees() / "412")
    assert _add("413").exit_code == 0
    assert (host.trees() / "413" / "README.md").is_file()

    outside = tmp_path / "outside"
    host.clone.git("worktree", "add", "-q", "--detach", str(outside))
    monkeypatch.chdir(outside)
    asked = _add("414")
    assert asked.exit_code == 1
    assert "--path" in asked.stderr


def test_the_tip_is_the_branch_the_local_one_tracks_on_a_remote_of_any_name(host: Host) -> None:
    host.clone.git("remote", "rename", "origin", "upstream")
    assert _add("412").exit_code == 0
    assert GitRepo(host.trees() / "412").head() == host.tip()


def test_a_clone_with_no_remote_gets_a_tree_at_its_own_branch_and_is_told(host: Host) -> None:
    host.clone.git("remote", "remove", "origin")
    result = _add("412")
    assert result.exit_code == 0, result.output
    assert GitRepo(host.trees() / "412").head() == host.clone.head()
    assert "local branch" in result.stderr


def test_a_tip_that_cannot_be_fetched_makes_no_tree(host: Host) -> None:
    host.remote.rename(host.remote.with_name("gone.git"))
    result = _add("412")
    assert result.exit_code == 1
    assert "not fetched" in result.stderr
    assert not (host.trees() / "412").exists()


def test_json_is_all_that_standard_output_holds(host: Host) -> None:
    made = _add("412", "--json")
    assert made.exit_code == 0, made.output
    document = json.loads(made.stdout)
    assert document["added"] == str(host.trees().resolve() / "412")
    assert document["commit"] == host.tip()
    refused = _add("412", "--json")
    assert refused.exit_code == 1
    assert json.loads(refused.stdout)["added"] is None


def test_a_name_git_registered_otherwise_is_told(host: Host, tmp_path: Path) -> None:
    host.clone.git("worktree", "add", "-q", "--detach", str(tmp_path / "412"))
    made = _add("412", "--json")
    assert made.exit_code == 0, made.output
    document = json.loads(made.stdout)
    entry = host.clone.root / ".git" / "worktrees" / document["registered"]
    assert document["registered"] != "412"
    assert (entry / "gitdir").read_text(encoding="utf-8").startswith(document["added"])


@pytest.mark.parametrize("name", ["../out", "a/b", ".hidden", "--force", "two words", ""])
def test_a_name_that_is_no_folders_name_is_refused(host: Host, name: str) -> None:
    result = _add("--", name)
    assert result.exit_code == 1
    assert "no name for a tree" in result.stderr
    assert len(host.registered()) == 1


# ---- the cleanup first -----------------------------------------------------------------


def test_the_cleanup_runs_first_and_its_words_are_shown(host: Host) -> None:
    host.remote.rename(host.remote.with_name("gone.git"))  # so the run stops after it
    result = _add("412")
    assert result.exit_code == 1
    log = (host.clone.root / ".git" / "pkit-cleanup.log").read_text(encoding="utf-8")
    assert [json.loads(line)["route"] for line in log.splitlines()] == ["unattended"]
    assert "Finished worktrees" in result.stderr


def test_a_cleanup_that_fails_is_a_warning(host: Host) -> None:
    (host.clone.root / ".git" / "pkit-cleanup.log").mkdir()
    result = _add("412")
    assert result.exit_code == 0, result.output
    assert "[warn] the clone's cleanup failed" in result.stderr
    assert GitRepo(host.trees() / "412").head() == host.tip()


# ---- the folder it refuses -------------------------------------------------------------


def test_a_folder_that_is_a_link_is_refused(host: Host, tmp_path: Path) -> None:
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (host.clone.root / ".pkit-local").symlink_to(elsewhere)
    result = _add("412")
    assert result.exit_code == 1
    assert "symlink" in result.stderr
    assert list(elsewhere.iterdir()) == []


def test_a_trees_folder_that_is_a_link_is_refused(host: Host, tmp_path: Path) -> None:
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (host.clone.root / ".pkit-local").mkdir(mode=0o700)
    host.trees().symlink_to(elsewhere)
    result = _add("412")
    assert result.exit_code == 1
    assert "symlink" in result.stderr
    assert list(elsewhere.iterdir()) == []


def test_a_folder_git_tracks_any_of_is_refused(host: Host) -> None:
    host.clone.commit("track it", {".pkit-local/notes.txt": "x\n"})
    (host.clone.root / ".pkit-local").chmod(0o700)
    result = _add("412")
    assert result.exit_code == 1
    assert "git tracks files" in result.stderr
    assert len(host.registered()) == 1


@pytest.mark.parametrize("mode", [0o770, 0o707])
def test_a_folder_another_account_can_write_is_refused(host: Host, mode: int) -> None:
    folder = host.clone.root / ".pkit-local"
    folder.mkdir()
    folder.chmod(mode)
    result = _add("412")
    assert result.exit_code == 1
    assert "another account" in result.stderr
    assert len(host.registered()) == 1


# ---- the places it cannot use ----------------------------------------------------------


def test_inside_a_linux_sandbox_it_refuses_and_names_the_persons_terminal(
    host: Host, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setenv("SANDBOX_RUNTIME", "1")
    result = _add("412")
    assert result.exit_code == 1
    assert "your own terminal" in result.stderr
    assert "pkit workspace add 412" in result.stderr
    assert len(host.registered()) == 1
    assert not (host.clone.root / ".git" / "pkit-cleanup.log").exists()


def test_a_sandbox_is_told_by_its_first_process_too_and_on_linux_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = tmp_path / "comm"
    monkeypatch.setattr(workspace_add, "FIRST_PROCESS", first)
    monkeypatch.setattr(sys, "platform", "linux")
    first.write_text("bwrap\n", encoding="utf-8")
    assert workspace_add.sandbox_sign({}) is not None
    first.write_text("systemd\n", encoding="utf-8")
    assert workspace_add.sandbox_sign({}) is None
    monkeypatch.setattr(sys, "platform", "darwin")
    assert workspace_add.sandbox_sign({"SANDBOX_RUNTIME": "1"}) is None


def test_around_a_bare_repository_it_asks_for_a_path_and_takes_it(
    host: Host, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    around = tmp_path / "around"
    around.mkdir()
    bare = around / ".git"
    subprocess.run(["git", "clone", "-q", "--bare", str(host.remote), str(bare)], check=True)
    checkout = around / "main"
    GitRepo(bare).git("worktree", "add", "-q", str(checkout), "main")
    monkeypatch.chdir(checkout)

    asked = _add("412")
    assert asked.exit_code == 1
    assert "--path" in asked.stderr
    assert not (around / ".pkit-local").exists()

    taken = _add("412", "--path", "../412")
    assert taken.exit_code == 0, taken.output
    assert GitRepo(around / "412").head() == host.tip()


def test_a_place_already_taken_is_refused(host: Host, tmp_path: Path) -> None:
    held = tmp_path / "held"
    held.mkdir()
    result = _add("412", "--path", str(held))
    assert result.exit_code == 1
    assert "is taken" in result.stderr
    assert list(held.iterdir()) == []
