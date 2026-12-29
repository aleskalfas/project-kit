"""Clone-local instance identity — set-instance / _lib.instance_identity (DEC-035).

Pins the opt-in per-clone id: write/read/clear round-trips, the fail-closed
tolerance (a missing / corrupt runtime file reads as an unset clone, never an
error, so the activation gate degrades to the no-op default), and the positive-int
constraint. In a project with a topology (DEC-059 point 6), the runtime file
keeps the seat the clone took as a hint, and set-instance refuses a typed number.

A linked worktree with no identity file of its own shares its clone's whole
identity, read and written through git's common directory: the number, the key
and the seat, and the runtime folder the clone's pace register lies in. A
worktree with a file of its own keeps it, and where git names no main working
tree, as for a bare repository, a worktree reads its own file alone.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.adopter_repo import GitRepo

REPO_ROOT = Path(__file__).resolve().parent.parent
LIB = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts" / "_lib"
MODULE = LIB / "instance_identity.py"
CAPABILITY = Path(".pkit") / "capabilities" / "project-management"


@pytest.fixture(scope="module")
def ident():
    # The module reads git's common directory through `_lib.session_guard`.
    for path in (LIB, LIB.parent):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))
    spec = importlib.util.spec_from_file_location("pm_instance_identity_under_test", MODULE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["pm_instance_identity_under_test"] = module
    spec.loader.exec_module(module)
    return module


def test_absent_reads_as_unset(ident, tmp_path: Path) -> None:
    """A clone that never set an id reads None — the no-op activation default."""
    assert ident.read_instance_id(tmp_path) is None


def test_write_then_read_round_trip(ident, tmp_path: Path) -> None:
    path = ident.write_instance_id(tmp_path, 2)
    assert path == ident.identity_path(tmp_path)
    assert path.is_file()
    assert ident.read_instance_id(tmp_path) == 2


def test_overwrite_replaces(ident, tmp_path: Path) -> None:
    ident.write_instance_id(tmp_path, 2)
    ident.write_instance_id(tmp_path, 5)
    assert ident.read_instance_id(tmp_path) == 5


def test_clear_removes_and_is_idempotent(ident, tmp_path: Path) -> None:
    ident.write_instance_id(tmp_path, 3)
    assert ident.clear_instance_id(tmp_path) is True
    assert ident.read_instance_id(tmp_path) is None
    assert ident.clear_instance_id(tmp_path) is False  # already unset — no error


def test_non_positive_id_refused(ident, tmp_path: Path) -> None:
    for bad in (0, -1):
        with pytest.raises(ValueError):
            ident.write_instance_id(tmp_path, bad)


def test_bool_is_not_a_valid_id(ident, tmp_path: Path) -> None:
    """`True` is an int subclass — guard against it being taken as instance 1."""
    with pytest.raises(ValueError):
        ident.write_instance_id(tmp_path, True)


def test_corrupt_file_reads_as_unset(ident, tmp_path: Path) -> None:
    """A malformed runtime file fails closed to the no-op default, never crashes."""
    path = ident.identity_path(tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{ not json", encoding="utf-8")
    assert ident.read_instance_id(tmp_path) is None

    path.write_text('{"instance": "two"}', encoding="utf-8")  # wrong type
    assert ident.read_instance_id(tmp_path) is None


# ---- the clone's key (DEC-058 point 5) ------------------------------------------


def test_a_clone_has_no_key_until_it_is_asked_for_one(ident, tmp_path: Path) -> None:
    assert ident.read_clone_key(tmp_path) is None
    assert not ident.identity_path(tmp_path).exists()


def test_the_key_is_generated_once_and_kept(ident, tmp_path: Path) -> None:
    key = ident.ensure_clone_key(tmp_path)
    assert key and len(key) == 32
    assert ident.ensure_clone_key(tmp_path) == key
    assert ident.read_clone_key(tmp_path) == key
    # A key alone sets no instance id: the activation gate stays off.
    assert ident.read_instance_id(tmp_path) is None


def test_two_clones_get_keys_of_their_own(ident, tmp_path: Path) -> None:
    assert ident.ensure_clone_key(tmp_path / "a") != ident.ensure_clone_key(tmp_path / "b")


def test_setting_and_clearing_the_id_keeps_the_key(ident, tmp_path: Path) -> None:
    key = ident.ensure_clone_key(tmp_path)
    ident.write_instance_id(tmp_path, 4)
    assert ident.read_clone_key(tmp_path) == key and ident.read_instance_id(tmp_path) == 4
    assert ident.clear_instance_id(tmp_path) is True
    assert ident.read_instance_id(tmp_path) is None
    assert ident.read_clone_key(tmp_path) == key
    assert ident.clear_instance_id(tmp_path) is False  # the key alone is no id


def test_a_corrupt_file_holds_no_key(ident, tmp_path: Path) -> None:
    path = ident.identity_path(tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{ not json", encoding="utf-8")
    assert ident.read_clone_key(tmp_path) is None


# ---- the seat's hint (DEC-059 point 6) ------------------------------------------


def test_the_seat_a_clone_took_is_kept_beside_its_key_and_number(ident, tmp_path: Path) -> None:
    assert ident.read_seat_hint(tmp_path) is None
    key = ident.ensure_clone_key(tmp_path)
    ident.write_instance_id(tmp_path, 4)
    ident.write_seat_hint(tmp_path, "worker-1")
    assert ident.read_seat_hint(tmp_path) == "worker-1"
    assert ident.clear_seat_hint(tmp_path) is True
    assert ident.read_seat_hint(tmp_path) is None
    assert ident.read_clone_key(tmp_path) == key and ident.read_instance_id(tmp_path) == 4
    assert ident.clear_seat_hint(tmp_path) is False


def test_clearing_the_number_keeps_the_seat(ident, tmp_path: Path) -> None:
    ident.write_instance_id(tmp_path, 4)
    ident.write_seat_hint(tmp_path, "worker-1")
    assert ident.clear_instance_id(tmp_path) is True
    assert ident.read_seat_hint(tmp_path) == "worker-1"
    assert ident.clear_seat_hint(tmp_path) is True
    assert not ident.identity_path(tmp_path).exists()


def test_a_seat_is_named_or_not_kept(ident, tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        ident.write_seat_hint(tmp_path, "")


# ---- set-instance in a project with a topology (DEC-059 point 6) -----------------

SCRIPTS = LIB.parent
TOPOLOGY_REL = ".pkit/capabilities/project-management/project/topology.yaml"


@pytest.fixture(scope="module")
def script():
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location(
        "pm_set_instance_under_test", SCRIPTS / "set-instance.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["pm_set_instance_under_test"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(autouse=True)
def fresh_branch(monkeypatch: pytest.MonkeyPatch) -> None:
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    from _lib import default_branch

    monkeypatch.setattr(default_branch, "_read", {})
    monkeypatch.setattr(default_branch, "_warned", set())


def _backbone(tip: str | None = "c0ffee") -> Any:
    def run(argv: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        document = {
            "schema_version": 1,
            "default_branch": {
                "name": "main",
                "source": "default",
                "ref": "origin/main",
                "commit": tip,
                "resolved": "remote" if tip else None,
                "problem": None,
                "unborn": False,
            },
            "base": {
                "ref": "origin/main",
                "tip": tip,
                "fork": tip,
                "resolved": "remote" if tip else None,
                "problem": None,
            },
        }
        return subprocess.CompletedProcess(argv, 0, json.dumps(document), "")

    return run


def _git(topology: bool) -> Any:
    text = json.dumps({"schema_version": 1, "seats": [{"name": "w", "role": "worker"}]})

    def run(args: list[str]) -> subprocess.CompletedProcess[str]:
        if args[0] == "ls-tree":
            held = f"{TOPOLOGY_REL}\0" if topology else ""
            return subprocess.CompletedProcess(args, 0, held, "")
        return subprocess.CompletedProcess(args, 0, text, "")

    return run


def _root(tmp_path: Path) -> Path:
    root = tmp_path / ".pkit" / "capabilities" / "project-management"
    root.mkdir(parents=True)
    return root


def test_a_typed_number_is_refused_where_the_default_branch_holds_a_topology(
    script, tmp_path: Path
) -> None:
    refusal = script.typed_number_refusal(_root(tmp_path), run=_backbone(), git=_git(True))
    assert refusal is not None
    assert "origin/main at c0ffee holds a topology" in refusal
    assert "`pkit pm take-seat`" in refusal


def test_a_typed_number_stands_where_the_default_branch_holds_none(script, tmp_path: Path) -> None:
    assert script.typed_number_refusal(_root(tmp_path), run=_backbone(), git=_git(False)) is None


def test_no_number_is_typed_on_a_guess(script, tmp_path: Path) -> None:
    """COR-054 point 4: where the default branch cannot be resolved."""
    refusal = script.typed_number_refusal(_root(tmp_path), run=_backbone(None), git=_git(True))
    assert refusal is not None and "could not be read from the default branch" in refusal


# ---- a clone and its linked worktrees (DEC-059 point 6, DEC-035 point 1) ----------


def _clone(root: Path) -> GitRepo:
    """A repository with the capability's folder committed, so each worktree has it.
    It runs no hook, so a machine's own hooks neither slow nor steer the test."""
    repo = GitRepo.init(root)
    repo.git("config", "core.hooksPath", os.devnull)
    repo.commit("init", {(CAPABILITY / "README.md").as_posix(): "pm\n"})
    return repo


def _worktree(repository: Path, dest: Path) -> Path:
    """Add a linked worktree of the repository at `repository` (its git directory
    when bare) at `dest`, on a branch of its own; answer its capability root."""
    GitRepo(repository).git("worktree", "add", "-q", "-b", dest.name, str(dest))
    return dest / CAPABILITY


def _fields(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def test_a_worktree_with_no_file_reads_the_clones_number_key_and_seat(
    ident, tmp_path: Path
) -> None:
    """The issue's case: a session in a worktree, such as a lead's seat loop or a
    subagent's, acts as the clone it belongs to."""
    clone = _clone(tmp_path / "clone")
    ident.write_instance_id(clone.root / CAPABILITY, 2)
    key = ident.ensure_clone_key(clone.root / CAPABILITY)
    ident.write_seat_hint(clone.root / CAPABILITY, "lead")
    worktree = _worktree(clone.root, tmp_path / "wt")

    assert ident.read_instance_id(worktree) == 2
    assert ident.read_clone_key(worktree) == key
    assert ident.ensure_clone_key(worktree) == key
    assert ident.read_seat_hint(worktree) == "lead"
    assert not ident.identity_path(worktree).exists()


def test_the_first_claim_in_a_worktree_writes_the_clones_file(ident, tmp_path: Path) -> None:
    """A claim on a state issue asks for the key: in a worktree with no file, the
    key it makes is the clone's, kept beside the clone's number."""
    clone = _clone(tmp_path / "clone")
    ident.write_instance_id(clone.root / CAPABILITY, 2)
    worktree = _worktree(clone.root, tmp_path / "wt")

    key = ident.ensure_clone_key(worktree)

    assert not ident.identity_path(worktree).exists()
    assert _fields(ident.identity_path(clone.root / CAPABILITY)) == {"instance": 2, "key": key}
    assert ident.read_clone_key(clone.root / CAPABILITY) == key
    assert ident.read_instance_id(worktree) == 2


def test_a_worktree_of_a_clone_with_no_identity_makes_the_clones(ident, tmp_path: Path) -> None:
    """With no file anywhere, what a worktree writes is the clone's, from the start."""
    clone = _clone(tmp_path / "clone")
    worktree = _worktree(clone.root, tmp_path / "wt")
    assert ident.read_instance_id(worktree) is None

    key = ident.ensure_clone_key(worktree)
    ident.write_seat_hint(worktree, "worker-1")

    assert not ident.identity_path(worktree).exists()
    assert ident.read_clone_key(clone.root / CAPABILITY) == key
    assert ident.read_seat_hint(clone.root / CAPABILITY) == "worker-1"


def test_setting_and_clearing_in_a_worktree_act_on_the_clones_file(ident, tmp_path: Path) -> None:
    clone = _clone(tmp_path / "clone")
    ident.write_seat_hint(clone.root / CAPABILITY, "lead")
    worktree = _worktree(clone.root, tmp_path / "wt")

    written = ident.write_instance_id(worktree, 3)

    assert written == ident.identity_path(clone.root.resolve() / CAPABILITY)
    assert ident.read_instance_id(clone.root / CAPABILITY) == 3
    assert ident.clear_seat_hint(worktree) is True
    assert ident.read_seat_hint(clone.root / CAPABILITY) is None
    assert ident.clear_instance_id(worktree) is True
    assert not ident.identity_path(clone.root / CAPABILITY).exists()
    assert not ident.identity_path(worktree).exists()


def test_a_worktree_with_its_own_file_keeps_it(ident, tmp_path: Path) -> None:
    clone = _clone(tmp_path / "clone")
    ident.write_instance_id(clone.root / CAPABILITY, 2)
    clone_key = ident.ensure_clone_key(clone.root / CAPABILITY)
    worktree = _worktree(clone.root, tmp_path / "wt")
    own = ident.identity_path(worktree)
    own.parent.mkdir(parents=True)
    own.write_text('{"instance": 3}\n', encoding="utf-8")

    assert ident.read_instance_id(worktree) == 3
    own_key = ident.ensure_clone_key(worktree)

    assert own_key != clone_key
    assert _fields(own) == {"instance": 3, "key": own_key}
    assert _fields(ident.identity_path(clone.root / CAPABILITY)) == {
        "instance": 2,
        "key": clone_key,
    }


def test_a_worktrees_own_file_decides_even_when_it_is_corrupt(ident, tmp_path: Path) -> None:
    """A worktree's own file fails closed to unset; it does not fall back to the clone's."""
    clone = _clone(tmp_path / "clone")
    ident.write_instance_id(clone.root / CAPABILITY, 2)
    worktree = _worktree(clone.root, tmp_path / "wt")
    own = ident.identity_path(worktree)
    own.parent.mkdir(parents=True)
    own.write_text("{ not json", encoding="utf-8")

    assert ident.read_instance_id(worktree) is None


def test_the_main_working_tree_never_reads_a_worktrees_file(ident, tmp_path: Path) -> None:
    clone = _clone(tmp_path / "clone")
    worktree = _worktree(clone.root, tmp_path / "wt")
    own = ident.identity_path(worktree)
    own.parent.mkdir(parents=True)
    own.write_text('{"instance": 3}\n', encoding="utf-8")

    assert ident.read_instance_id(clone.root / CAPABILITY) is None


def test_two_worktrees_of_one_clone_share_its_pace_register(ident, tmp_path: Path) -> None:
    """DEC-082 binds one clone with all its sessions: the register and the builds'
    state files lie in one runtime folder for the clone and every worktree of it."""
    clone = _clone(tmp_path / "clone")
    first = _worktree(clone.root, tmp_path / "wt-1")
    second = _worktree(clone.root, tmp_path / "wt-2")
    folder = ident.identity_path(clone.root.resolve() / CAPABILITY).parent

    assert ident.runtime_folder(clone.root / CAPABILITY) == folder
    assert ident.runtime_folder(first) == folder
    assert ident.runtime_folder(second) == folder


def test_a_worktree_with_its_own_identity_counts_in_its_own_register(ident, tmp_path: Path) -> None:
    """Whatever reads the clone's identity reads its register (ADR-100 point 5)."""
    clone = _clone(tmp_path / "clone")
    worktree = _worktree(clone.root, tmp_path / "wt")
    ident.identity_path(worktree).parent.mkdir(parents=True)
    ident.identity_path(worktree).write_text('{"instance": 3}\n', encoding="utf-8")

    assert ident.runtime_folder(worktree) == ident.identity_path(worktree).parent


@pytest.mark.parametrize("git_directory", [".git", "project.git"])
def test_a_worktree_of_a_bare_repository_reads_its_own_file_alone(
    ident, tmp_path: Path, git_directory: str
) -> None:
    """A bare repository has no main working tree: a file where one would sit is not read."""
    source = _clone(tmp_path / "source")
    holder = tmp_path / "project"
    bare = holder / git_directory
    GitRepo(tmp_path).git("clone", "-q", "--bare", str(source.root), str(bare))
    worktree = _worktree(bare, holder / "wt")
    ident.write_instance_id(holder / CAPABILITY, 2)

    assert ident.read_instance_id(worktree) is None
    ident.write_instance_id(worktree, 4)
    assert ident.read_instance_id(worktree) == 4
    assert ident.read_instance_id(holder / CAPABILITY) == 2


def _move_core_bare_to_config_worktree(repository: GitRepo, bare: str) -> None:
    """Turn on `extensions.worktreeConfig` and move `core.bare` into the main
    working tree's `config.worktree`, as git's documentation asks."""
    repository.git("config", "core.repositoryformatversion", "1")
    repository.git("config", "extensions.worktreeConfig", "true")
    repository.git("config", "--unset", "core.bare")
    repository.git("config", "--worktree", "core.bare", bare)


def test_a_worktree_reads_the_clones_with_core_bare_in_config_worktree(
    ident, tmp_path: Path
) -> None:
    clone = _clone(tmp_path / "clone")
    _move_core_bare_to_config_worktree(clone, "false")
    ident.write_instance_id(clone.root / CAPABILITY, 2)
    worktree = _worktree(clone.root, tmp_path / "wt")

    assert ident.read_instance_id(worktree) == 2


def test_a_bare_repository_with_core_bare_in_config_worktree_is_still_bare(
    ident, tmp_path: Path
) -> None:
    source = _clone(tmp_path / "source")
    holder = tmp_path / "project"
    GitRepo(tmp_path).git("clone", "-q", "--bare", str(source.root), str(holder / ".git"))
    _move_core_bare_to_config_worktree(GitRepo(holder / ".git"), "true")
    worktree = _worktree(holder / ".git", holder / "wt")
    ident.write_instance_id(holder / CAPABILITY, 2)

    assert ident.read_instance_id(worktree) is None


def test_a_clone_with_its_git_directory_elsewhere_has_no_main_working_tree_to_read(
    ident, tmp_path: Path
) -> None:
    """`--separate-git-dir`: git records no main working tree, so the local file alone."""
    source = _clone(tmp_path / "source")
    clone = tmp_path / "clone"
    GitRepo(tmp_path).git(
        "clone", "-q", "--separate-git-dir", str(tmp_path / "git-dir"), str(source.root), str(clone)
    )
    ident.write_instance_id(clone / CAPABILITY, 2)
    worktree = _worktree(clone, tmp_path / "wt")

    assert ident.read_instance_id(worktree) is None


def test_a_builders_separate_clone_reads_none_of_its_sources_identity(
    ident, tmp_path: Path
) -> None:
    """The build command's builder works in a `git clone --shared` of the seat's
    clone, never a worktree, and acts as no instance (DEC-063 point 4)."""
    seat = _clone(tmp_path / "seat")
    ident.write_instance_id(seat.root / CAPABILITY, 2)
    ident.ensure_clone_key(seat.root / CAPABILITY)
    ident.write_seat_hint(seat.root / CAPABILITY, "worker-1")
    build = tmp_path / "build"
    GitRepo(tmp_path).git("clone", "-q", "--shared", str(seat.root), str(build))

    assert ident.read_instance_id(build / CAPABILITY) is None
    assert ident.read_clone_key(build / CAPABILITY) is None
    assert ident.read_seat_hint(build / CAPABILITY) is None
    own_folder = ident.identity_path(build / CAPABILITY).parent
    assert ident.runtime_folder(build / CAPABILITY) == own_folder


def test_a_worktree_pointed_at_another_repository_reads_its_own_file(ident, tmp_path: Path) -> None:
    """A worktree's `.git` file, which a sandboxed command can rewrite, steers no
    read or write into a repository whose own record does not name the worktree."""
    clone = _clone(tmp_path / "clone")
    worktree = _worktree(clone.root, tmp_path / "wt")
    other = _clone(tmp_path / "other")
    ident.write_instance_id(other.root / CAPABILITY, 7)
    _worktree(other.root, tmp_path / "other-wt")
    admin = (other.root / ".git" / "worktrees" / "other-wt").resolve()
    (tmp_path / "wt" / ".git").write_text(f"gitdir: {admin}\n", encoding="utf-8")

    assert ident.read_instance_id(worktree) is None
    ident.ensure_clone_key(worktree)
    assert _fields(ident.identity_path(other.root / CAPABILITY)) == {"instance": 7}
    assert ident.identity_path(worktree).is_file()


def test_a_main_working_tree_without_the_capability_is_not_written(ident, tmp_path: Path) -> None:
    """Where the main working tree holds no capability folder, as on a branch
    without it, the worktree keeps its identity in its own folder."""
    clone = _clone(tmp_path / "clone")
    worktree = _worktree(clone.root, tmp_path / "wt")
    clone.git("rm", "-q", "-r", CAPABILITY.as_posix())

    ident.write_instance_id(worktree, 3)

    assert not (clone.root / CAPABILITY).exists()
    assert ident.read_instance_id(worktree) == 3


def test_a_worktree_where_git_cannot_run_reads_as_unset(
    ident, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Fail closed: no git means no clone to read from, never a crash."""
    clone = _clone(tmp_path / "clone")
    ident.write_instance_id(clone.root / CAPABILITY, 2)
    worktree = _worktree(clone.root, tmp_path / "wt")
    monkeypatch.setenv("PATH", str(tmp_path / "no-git-here"))

    assert ident.read_instance_id(worktree) is None


# ---- set-instance in a worktree ---------------------------------------------------


@pytest.fixture
def set_instance(script, monkeypatch: pytest.MonkeyPatch):
    """The `set-instance` script, its prerequisite and foreign-repo gates passed,
    in a project with no topology."""
    monkeypatch.setattr(script.bootstrap_gate, "enforce", lambda *_a, **_k: True)
    monkeypatch.setattr(script.session_guard, "enforce", lambda *_a, **_k: True)
    monkeypatch.setattr(script, "typed_number_refusal", lambda *_a, **_k: None)
    return script


def _run(module: Any, monkeypatch: pytest.MonkeyPatch, capability_root: Path, *args: str) -> int:
    argv = ["set-instance", *args, "--capability-root", str(capability_root)]
    monkeypatch.setattr(sys, "argv", argv)
    return module.main()


def test_show_names_the_main_working_tree_for_the_clones_identity(
    set_instance, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    clone = _clone(tmp_path / "clone")
    set_instance.write_instance_id(clone.root / CAPABILITY, 2)
    worktree = _worktree(clone.root, tmp_path / "wt")

    assert _run(set_instance, monkeypatch, worktree, "--show") == 0
    out = capsys.readouterr().out
    assert out.startswith("instance: 2 (the clone's, read from the main working tree: ")

    own = set_instance.identity_path(worktree)
    own.parent.mkdir(parents=True)
    own.write_text('{"instance": 3}\n', encoding="utf-8")
    assert _run(set_instance, monkeypatch, worktree, "--show") == 0
    assert capsys.readouterr().out == "instance: 3\n"

    own.write_text("{ not json", encoding="utf-8")
    assert _run(set_instance, monkeypatch, worktree, "--show") == 0
    assert capsys.readouterr().out.startswith("instance: unset (the identity file cannot be read: ")


def test_show_names_the_main_working_tree_for_the_clones_seat(
    set_instance, ident, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    clone = _clone(tmp_path / "clone")
    ident.write_seat_hint(clone.root / CAPABILITY, "lead")
    worktree = _worktree(clone.root, tmp_path / "wt")

    assert _run(set_instance, monkeypatch, worktree, "--show") == 0
    out = capsys.readouterr().out
    assert out.startswith("instance: unset\n")
    assert "\nseat: lead, as the clone took it, read from the main working tree: " in out


def test_setting_a_number_in_a_worktree_sets_the_clones(
    set_instance, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    clone = _clone(tmp_path / "clone")
    worktree = _worktree(clone.root, tmp_path / "wt")

    assert _run(set_instance, monkeypatch, worktree, "3") == 0
    out = capsys.readouterr().out
    assert out.startswith("this clone is now instance 3, set from a worktree of it.")
    assert set_instance.read_instance_id(clone.root / CAPABILITY) == 3

    assert _run(set_instance, monkeypatch, worktree, "--clear") == 0
    assert "cleared this clone's instance id" in capsys.readouterr().out
    assert set_instance.read_instance_id(clone.root / CAPABILITY) is None
