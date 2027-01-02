"""The clone a working run keeps, and the check of it after the run (`project_kit.kept_clones`
and `project_kit.kept_clone_check`, ADR-073 point 1 and ADR-134 point 4).

Each test makes a repository of its own and a real clone of it, then does in the clone what
a builder could, and reads what the check says.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import threading
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

import pytest

from project_kit import agent_confinement, git_objects, kept_clone_check, kept_clones
from project_kit import recorded_processes as rp
from project_kit.kept_clone_check import CloneCheck, Expected
from tests.fake_processes import FakeSystem

BRANCH = "feat/1-thing"


def _git(cwd: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True)
    return done.stdout.strip()


def _commit(cwd: Path, **files: str) -> str:
    for name, content in files.items():
        path = cwd / name.replace("__", "/").replace("dot_", ".")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    _git(cwd, "add", "-A")
    _git(cwd, "-c", "commit.gpgSign=false", "commit", "--quiet", "-m", "a change")
    return _git(cwd, "rev-parse", "HEAD")


@dataclass
class Kept:
    """A repository, the clone kept of it, and what a check holds the clone to."""

    caller: Path
    clone: Path
    expected: Expected

    def check(self, **changed: str) -> CloneCheck:
        return kept_clone_check.check(self.clone, replace(self.expected, **changed))


@pytest.fixture(name="kept")
def _kept(tmp_path: Path) -> Kept:
    caller = tmp_path / "caller"
    caller.mkdir()
    _git(caller, "init", "--quiet", "-b", "main")
    _git(caller, "config", "user.name", "A Person")
    _git(caller, "config", "user.email", "person@example.com")
    _git(caller, "config", "commit.gpgSign", "true")
    commit = _commit(
        caller, dot_gitignore="*.pyc\n", src__a="one\n", dot_gitattributes="*.txt text eol=crlf\n"
    )
    _commit(caller, src__b="two\n", note="n\n")
    # Held by no branch of the caller's: only the id names it, as a remote's head may be.
    default_head = _commit(caller, later="three\n")
    _git(caller, "checkout", "--quiet", "--detach")
    _git(caller, "branch", "--force", "main", commit)
    root = tmp_path / "runs"
    root.mkdir()
    clone = kept_clones.make(root, caller, branch=BRANCH, commit=commit, default_head=default_head)
    # Git with no folder of its own would act on the repository the tests run in.
    assert isinstance(clone, Path) and clone.is_relative_to(tmp_path)
    return Kept(
        caller,
        clone,
        Expected(kept_clone_check.baseline(clone), BRANCH, commit, default_head),
    )


# --- the clone ------------------------------------------------------------------------


def test_the_clone_is_on_the_callers_branch_and_holds_the_default_head(kept: Kept) -> None:
    clone = kept.clone
    assert _git(clone, "symbolic-ref", "--short", "HEAD") == BRANCH
    assert _git(clone, "rev-parse", "HEAD") == kept.expected.commit
    assert _git(clone, "rev-parse", kept_clones.DEFAULT_HEAD) == kept.expected.default_head
    assert _git(clone, "config", "--local", "user.email") == "person@example.com"
    assert _git(clone, "config", "--local", "commit.gpgSign") == "false"
    assert _git(clone, "remote", "get-url", "origin") == str(kept.caller)
    assert _git(clone, "status", "--porcelain") == ""
    assert (clone / ".agent-workspace" / ".caches").is_dir()
    assert clone.parent.name.startswith("build-") and clone.parent.name.islower()


def test_a_stale_runs_sweep_never_takes_a_kept_clone(kept: Kept) -> None:
    system = FakeSystem()
    asking = rp.Reader(rp.space_of(system.raw, "r"), system.platform)
    agent_confinement.remove_stale(kept.clone.parent.parent, asking, system)
    assert kept.clone.is_dir()
    kept_clones.remove(kept.clone)
    assert not kept.clone.parent.exists()


def test_a_path_that_is_no_kept_clone_is_never_removed(kept: Kept) -> None:
    kept_clones.remove(kept.caller)
    assert kept.caller.is_dir()


def test_a_clone_that_cannot_be_made_leaves_nothing(kept: Kept) -> None:
    root = kept.clone.parent.parent
    before = sorted(root.iterdir())
    with pytest.raises(agent_confinement.Refused):
        kept_clones.make(
            root, kept.caller, branch=BRANCH, commit="0" * 40, default_head=kept.expected.commit
        )
    assert sorted(root.iterdir()) == before


# --- the check ------------------------------------------------------------------------


def test_committed_work_is_clean_and_names_the_head(kept: Kept) -> None:
    head = _commit(kept.clone, src__new="x\n", line_txt="a\r\nb\r\n")
    (kept.clone / ".agent-workspace" / "scratch").write_text("left\n", encoding="utf-8")
    _git(kept.clone, "gc", "--quiet")
    _git(kept.clone, "pack-refs", "--all")
    found = kept.check()
    assert found.changes == ()
    assert (found.verdict, found.head, found.ignored) == ("clean", head, ())


def test_what_a_harness_mounts_its_sandbox_over_is_no_breach(kept: Kept) -> None:
    """Claude Code makes each of these in the clone where it is missing, from outside the
    sandbox, and leaves it empty."""
    for name in ("config.worktree", "objects/info/alternates"):
        mount = kept.clone / ".git" / name
        mount.parent.mkdir(exist_ok=True)
        if not mount.exists():
            mount.touch()
    head = _commit(kept.clone, src__new="x\n")
    found = kept.check()
    assert (found.changes, found.verdict, found.head) == ((), "clean", head)


def test_a_file_a_committed_rule_ignores_is_listed_and_no_breach(kept: Kept) -> None:
    for name in ("one.pyc", "two.pyc"):
        cache = kept.clone / "src" / "__pycache__" / name
        cache.parent.mkdir(exist_ok=True)
        cache.write_bytes(b"x")
    _commit(kept.clone, dot_gitignore="*.pyc\n/out/\n")
    (kept.clone / "out").mkdir()
    (kept.clone / "out" / "report").write_text("r\n", encoding="utf-8")
    found = kept.check()
    assert found.verdict == "clean", found.changes
    assert [folder.as_json() for folder in found.ignored] == [
        {"folder": "out", "files": 1, "by_build": True},
        {"folder": "src/__pycache__", "files": 2, "by_build": False},
    ]


def test_a_file_no_committed_rule_ignores_is_a_breach_that_names_its_rule(kept: Kept) -> None:
    own = kept.clone / "cache"
    own.mkdir()
    (own / ".gitignore").write_text("*\n", encoding="utf-8")
    (own / "data").write_text("x\n", encoding="utf-8")
    found = kept.check()
    assert found.verdict == "breach"
    assert found.changes == (
        "not committed: cache/.gitignore, which no commit shows: cache/.gitignore:1: * hides it",
        "not committed: cache/data, which no commit shows: cache/.gitignore:1: * hides it",
    )


def test_a_file_hidden_by_the_clones_own_list_is_a_breach(kept: Kept) -> None:
    with (kept.clone / ".git" / "info" / "exclude").open("a", encoding="utf-8") as exclude:
        exclude.write("secret\n")
    (kept.clone / "secret").write_text("x\n", encoding="utf-8")
    assert _git(kept.clone, "status", "--porcelain") == ""
    changes = kept.check().changes
    assert "changed: .git/info/exclude" in changes
    assert (
        "not committed: secret, which no commit shows: .git/info/exclude:2: secret hides it"
        in changes
    )


def test_a_change_marked_unchanged_in_the_index_is_a_breach(kept: Kept) -> None:
    _git(kept.clone, "update-index", "--assume-unchanged", "src/a")
    (kept.clone / "src" / "a").write_text("other\n", encoding="utf-8")
    assert _git(kept.clone, "status", "--porcelain") == ""
    assert kept.check().changes == ("changed: src/a",)


def _edit(kept: Kept) -> None:
    (kept.clone / "src" / "a").write_text("x\n", encoding="utf-8")


def _remove(kept: Kept) -> None:
    (kept.clone / "src" / "a").unlink()


def _make_executable(kept: Kept) -> None:
    (kept.clone / "src" / "a").chmod(0o755)


def _swap_for_a_link(kept: Kept) -> None:
    (kept.clone / "src" / "a").unlink()
    (kept.clone / "src" / "a").symlink_to("/etc/hosts")


def _hook(kept: Kept) -> None:
    hooks = kept.clone / ".git" / "hooks"
    hooks.mkdir(exist_ok=True)
    (hooks / "pre-push").write_text("#!/bin/sh\n", encoding="utf-8")


def _configure(kept: Kept) -> None:
    _git(kept.clone, "config", "core.fsmonitor", "/bin/true")


def _tag(kept: Kept) -> None:
    _git(kept.clone, "tag", "v1")


def _move_the_default_head(kept: Kept) -> None:
    _git(kept.clone, "update-ref", kept_clones.DEFAULT_HEAD, "HEAD")


def _other_branch(kept: Kept) -> None:
    _git(kept.clone, "checkout", "--quiet", "-b", "other")


def _unrelated_history(kept: Kept) -> None:
    tree = _git(kept.clone, "write-tree")
    other = _git(kept.clone, "commit-tree", tree, "-m", "unrelated")
    _git(kept.clone, "update-ref", f"refs/heads/{BRANCH}", other)


def _borrow_objects(kept: Kept) -> None:
    alternates = kept.clone / ".git" / "objects" / "info" / "alternates"
    alternates.write_text("/elsewhere\n", encoding="utf-8")


def _borrow_objects_by_link(kept: Kept) -> None:
    alternates = kept.clone / ".git" / "objects" / "info" / "alternates"
    alternates.unlink()
    alternates.symlink_to(kept.clone / "src" / "a")


def _configure_the_worktree(kept: Kept) -> None:
    worktree = kept.clone / ".git" / "config.worktree"
    worktree.write_text("[core]\n\tfsmonitor = /bin/true\n", encoding="utf-8")


def _unmake_a_mount(kept: Kept) -> None:
    (kept.clone / ".git" / "config.worktree").unlink()


def _no_git_folder(kept: Kept) -> None:
    shutil.move(kept.clone / ".git", kept.clone.parent / "moved")


@pytest.mark.parametrize(
    ("does", "line"),
    [
        (_edit, "changed: src/a"),
        (_remove, "removed: src/a"),
        (_make_executable, "changed: src/a"),
        (_swap_for_a_link, "changed: src/a"),
        (_hook, "appeared: .git/hooks/pre-push"),
        (_configure, "changed: .git/config"),
        (_tag, "reference appeared: refs/tags/v1"),
        (_move_the_default_head, "reference changed: refs/pkit/default-head"),
        (_other_branch, f"HEAD is not on the branch {BRANCH}"),
        (_unrelated_history, "the branch does not descend from"),
        (_borrow_objects, "changed: .git/objects/info/alternates"),
        (_borrow_objects_by_link, "changed: .git/objects/info/alternates"),
        (_configure_the_worktree, "changed: .git/config.worktree"),
        (_unmake_a_mount, "removed: .git/config.worktree"),
        (_no_git_folder, "unreadable: "),
    ],
)
def test_each_breach_is_named(kept: Kept, does: object, line: str) -> None:
    assert callable(does)
    does(kept)
    found = kept.check()
    assert found.verdict == "breach"
    assert any(change.startswith(line) for change in found.changes), found.changes


def _link_packed_references(kept: Kept, secret: Path) -> None:
    (kept.clone / ".git" / "packed-refs").unlink(missing_ok=True)
    (kept.clone / ".git" / "packed-refs").symlink_to(secret)


def _put_lines_among_the_packed_references(kept: Kept, secret: Path) -> None:
    packed = kept.clone / ".git" / "packed-refs"
    packed.write_text(secret.read_text("utf-8"), encoding="utf-8")


def _link_a_loose_reference(kept: Kept, secret: Path) -> None:
    (kept.clone / ".git" / "refs" / "heads" / "other").symlink_to(secret)


def _link_the_references(kept: Kept, secret: Path) -> None:
    shutil.rmtree(kept.clone / ".git" / "refs")
    (kept.clone / ".git" / "refs").symlink_to(secret.parent)


def _link_the_head(kept: Kept, secret: Path) -> None:
    (kept.clone / ".git" / "HEAD").unlink()
    (kept.clone / ".git" / "HEAD").symlink_to(secret)


def _link_the_information(kept: Kept, secret: Path) -> None:
    shutil.rmtree(kept.clone / ".git" / "info")
    (kept.clone / ".git" / "info").symlink_to(secret.parent)
    (kept.clone / "S").write_text("x\n", encoding="utf-8")


def _link_an_ignore_file(kept: Kept, secret: Path) -> None:
    (kept.clone / "src" / ".gitignore").symlink_to(secret)
    (kept.clone / "src" / "S").write_text("x\n", encoding="utf-8")


def _link_the_objects_of_another(kept: Kept, secret: Path) -> None:
    (kept.clone / ".git" / "objects" / "ff").symlink_to(secret.parent)


@pytest.mark.parametrize(
    "does",
    [
        _link_packed_references,
        _put_lines_among_the_packed_references,
        _link_a_loose_reference,
        _link_the_references,
        _link_the_head,
        _link_the_information,
        _link_an_ignore_file,
        _link_the_objects_of_another,
    ],
)
def test_no_link_has_the_check_show_a_file_kept_from_the_run(
    kept: Kept, tmp_path: Path, does: Callable[[Kept, Path], None]
) -> None:
    """The secret is a stand-in. It lies under each name the check reads, and its one line
    would hide the file `S`, were it read as an ignore rule."""
    hidden = tmp_path / "hidden"
    hidden.mkdir()
    for name in ("exclude", "credentials"):
        (hidden / name).write_text("[key = STAND-IN-SECRET]\n", encoding="utf-8")
    does(kept, hidden / "credentials")
    found = kept.check()
    assert found.verdict == "breach"
    assert "STAND-IN-SECRET" not in repr(found)
    assert "credentials" not in repr(found), "nor is the folder it lies in listed"


@pytest.mark.parametrize(
    "name",
    [
        ".git/packed-refs",
        ".git/HEAD",
        ".git/refs/heads/pipe",
        ".git/objects/ff/pipe",
        "src/.gitignore",
    ],
)
def test_no_pipe_makes_the_check_wait(
    kept: Kept, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    pipe = kept.clone / name
    pipe.unlink(missing_ok=True)
    pipe.parent.mkdir(exist_ok=True)
    os.mkfifo(pipe)
    found: list[CloneCheck] = []
    monkeypatch.setattr(git_objects, "TIMEOUT_SECONDS", 5)
    checking = threading.Thread(target=lambda: found.append(kept.check()), daemon=True)
    checking.start()
    checking.join(timeout=30)
    assert found, "the check waits on the pipe"
    assert found[0].verdict == "breach"
    assert not any("gave no answer" in change for change in found[0].changes), found[0]


def _tree(clone: Path, *entries: tuple[str, str, str]) -> str:
    """A tree object written by hand, as a run can write one: git checks no entry's name
    here. Each entry is a mode, a name and an object's id."""
    body = b"".join(
        f"{mode} {name}".encode() + b"\0" + bytes.fromhex(held) for mode, name, held in entries
    )
    return _written(clone, "tree", body)


def _written(clone: Path, kind: str, body: bytes) -> str:
    asked = ["git", "hash-object", "-w", "--literally", "-t", kind, "--stdin"]
    done = subprocess.run(asked, cwd=clone, input=body, capture_output=True, check=True)
    return done.stdout.decode("ascii").strip()


@pytest.mark.parametrize("through", ["..", ".", ".git", "absolute"])
def test_a_tree_writes_nothing_outside_the_checks_own_folder(
    kept: Kept, tmp_path: Path, through: str
) -> None:
    victim = tmp_path / "victim"
    victim.mkdir()
    (victim / ".gitattributes").write_text("the person's own\n", encoding="utf-8")
    blob = _written(kept.clone, "blob", b"* planted\n")
    if through == "absolute":
        tree = _tree(kept.clone, ("100644", f"{victim}/.gitattributes", blob))
    else:
        # From the check's `<scratch>/head`, three folders up is the one beside the clone.
        tree = _tree(kept.clone, ("100644", ".gitattributes", blob))
        tree = _tree(kept.clone, ("40000", "planted", tree))
        for _ in range(3):
            tree = _tree(kept.clone, ("40000", through, tree))
    head = _git(kept.clone, "commit-tree", tree, "-p", "HEAD", "-m", "planted")
    _git(kept.clone, "update-ref", f"refs/heads/{BRANCH}", head)
    before = sorted(tmp_path.rglob("*"))
    found = kept.check()
    assert any("leads out of its folder" in change for change in found.changes), found.changes
    assert (victim / ".gitattributes").read_text("utf-8") == "the person's own\n"
    assert sorted(tmp_path.rglob("*")) == before


def test_a_tree_is_written_through_no_link(kept: Kept, tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    folder = tmp_path / "written"
    folder.mkdir()
    (folder / "src").symlink_to(outside)
    reader = git_objects.ObjectReader(kept.clone / ".git" / "objects", tmp_path / "reader")
    with pytest.raises(git_objects.Unreadable):
        reader.write(reader.tree(kept.expected.commit, "src"), folder)
    assert list(outside.iterdir()) == []


def test_a_later_check_holds_the_head_the_first_one_saw(kept: Kept) -> None:
    seen = _commit(kept.clone, src__new="x\n")
    assert kept.check(head=seen).verdict == "clean"
    _commit(kept.clone, src__new="y\n")
    found = kept.check(head=seen)
    assert found.verdict == "breach" and seen in found.changes[0]


def test_the_clones_own_configuration_shapes_no_reading(kept: Kept) -> None:
    ran = kept.clone.parent / "ran"
    program = kept.clone / ".agent-workspace" / "program"
    program.write_text(f"#!/bin/sh\ntouch {ran}\ncat\n", encoding="utf-8")
    program.chmod(0o755)
    _git(kept.clone, "config", "filter.x.clean", str(program))
    _git(kept.clone, "config", "core.fsmonitor", str(program))
    (kept.clone / ".git" / "info" / "attributes").write_text("* filter=x\n", encoding="utf-8")
    kept.check()
    assert not ran.exists()


def test_a_baseline_reads_back_as_it_was_kept(kept: Kept) -> None:
    kept_one = kept.expected.baseline
    assert kept_clone_check.Baseline.from_json(kept_one.as_json()) == kept_one
    with pytest.raises(ValueError, match="references"):
        kept_clone_check.Baseline.from_json({"git_files": {}})


def test_a_path_beside_the_clone_is_left_as_it_was(kept: Kept) -> None:
    before = sorted(os.listdir(kept.clone.parent))
    kept.check()
    assert sorted(os.listdir(kept.clone.parent)) == before
