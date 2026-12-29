"""Tests for the shared adopter-repository fixture (#980): backbone installed,
chosen capabilities installed, and a scripted history whose shape later
consumers (validators, the friction engine per COR-050) rely on."""

from __future__ import annotations

import contextlib
import os
import subprocess
import uuid
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest

from project_kit import capabilities as caps
from project_kit import install as install_mod
from project_kit.manifest import read_backbone_manifest
from tests import adopter_repo
from tests.adopter_repo import (
    HISTORY_EPOCH,
    REFUSED_TO_SIGN,
    SEED_CONTENT,
    SEED_CONTENT_REVIEWED,
    AdopterRepo,
    AdopterTemplates,
    Author,
    GitRepo,
    MakeAdopterRepo,
    sign_nothing,
)

# --- bare adopter ---------------------------------------------------------------


def test_bare_adopter_has_backbone_and_no_commits(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path
) -> None:
    adopter = make_adopter_repo()
    assert adopter.root == tmp_path
    assert (adopter.pkit / "manifest.yaml").is_file()
    assert read_backbone_manifest(adopter.root) is not None
    assert adopter.history is None
    assert adopter.git("rev-parse", "--verify", "HEAD", check=False).returncode != 0
    assert Path.cwd() == tmp_path


def test_chdir_can_be_declined(make_adopter_repo: MakeAdopterRepo, tmp_path: Path) -> None:
    before = Path.cwd()
    make_adopter_repo(chdir=False)
    assert Path.cwd() == before


def test_capabilities_install_in_order(make_adopter_repo: MakeAdopterRepo) -> None:
    adopter = make_adopter_repo(capabilities=("project-management", "software-engineering"))
    assert caps.is_installed(adopter.root, "project-management")
    assert caps.is_installed(adopter.root, "software-engineering")
    manifest = read_backbone_manifest(adopter.root)
    assert manifest is not None
    assert {c.name for c in manifest.components} >= {"project-management", "software-engineering"}


def test_dependent_before_dependency_is_refused(make_adopter_repo: MakeAdopterRepo) -> None:
    adopter = make_adopter_repo()
    try:
        adopter.install_capabilities("software-engineering")
    except ValueError as exc:
        assert "project-management" in str(exc)
    else:
        raise AssertionError("expected a dependency refusal")


def test_unknown_capability_is_refused(make_adopter_repo: MakeAdopterRepo) -> None:
    adopter = make_adopter_repo()
    try:
        adopter.install_capabilities("no-such-capability")
    except ValueError as exc:
        assert "no-such-capability" in str(exc)
    else:
        raise AssertionError("expected an unknown-capability refusal")


# --- scripted history -------------------------------------------------------------


def test_history_main_line_is_initial_rename_squash(adopter_repo: AdopterRepo) -> None:
    h = adopter_repo.history
    assert h is not None
    assert adopter_repo.current_branch() == "main"
    assert adopter_repo.shas() == [h.squash_merge, h.rename, h.initial]
    # The install went into the initial commit.
    assert (
        ".pkit/manifest.yaml"
        in adopter_repo.git("show", "--name-only", "--format=", h.initial).stdout.split()
    )


def test_history_rename_is_followable(adopter_repo: AdopterRepo) -> None:
    h = adopter_repo.history
    assert h is not None
    assert not (adopter_repo.root / h.seed_path).exists()
    assert (adopter_repo.root / h.renamed_path).read_text(encoding="utf-8") == SEED_CONTENT_REVIEWED
    # Without --follow the renamed path's history stops at the rename;
    # with it, the initial commit is reachable.
    assert adopter_repo.shas(h.renamed_path) == [h.squash_merge, h.rename]
    assert adopter_repo.shas(h.renamed_path, follow=True) == [h.squash_merge, h.rename, h.initial]
    rename_status = adopter_repo.git(
        "show", "--name-status", "--format=", "-M", h.rename
    ).stdout.strip()
    assert rename_status.startswith("R100")


def test_history_squash_merge_has_one_parent_and_side_branch_survives(
    adopter_repo: AdopterRepo,
) -> None:
    h = adopter_repo.history
    assert h is not None
    parents = adopter_repo.git("rev-list", "--parents", "-n", "1", h.squash_merge).stdout.split()
    assert parents == [h.squash_merge, h.rename]
    # Side commits are not on main but remain reachable through the branch.
    assert h.side[0] not in adopter_repo.shas()
    assert adopter_repo.shas(rev=h.side_branch) == [h.side[1], h.side[0], h.rename, h.initial]
    # The squash landed both side edits.
    landed = adopter_repo.git("show", "--name-only", "--format=", h.squash_merge).stdout.split()
    assert set(landed) == {h.renamed_path, h.side_path}


def test_history_field_change_provenance(adopter_repo: AdopterRepo) -> None:
    """The property the friction engine will derive: `status` last changed in
    the squash commit, `title` last changed at the initial commit (visible from
    the renamed path only by following the rename)."""
    h = adopter_repo.history
    assert h is not None
    squash_diff = adopter_repo.git("show", "--format=", h.squash_merge, "--", h.renamed_path).stdout
    assert "-status: draft" in squash_diff and "+status: review" in squash_diff
    assert "+title:" not in squash_diff and "-title:" not in squash_diff
    rename_diff = adopter_repo.git("show", "--format=", "-M", h.rename).stdout
    assert "+title:" not in rename_diff and "+status:" not in rename_diff
    initial_diff = adopter_repo.git("show", "--format=", h.initial, "--", h.seed_path).stdout
    assert "+title: Alpha" in initial_diff
    assert SEED_CONTENT.startswith("---\ntitle: Alpha")


def test_history_dates_are_deterministic_and_ordered(adopter_repo: AdopterRepo) -> None:
    stamps = adopter_repo.git("log", "--format=%aI", "main").stdout.split()
    dates = [datetime.fromisoformat(s) for s in stamps]
    assert dates == sorted(dates, reverse=True)
    assert dates[-1] == HISTORY_EPOCH


# --- commit helpers ---------------------------------------------------------------


def test_commit_returns_sha_and_honours_author_and_date(adopter_repo: AdopterRepo) -> None:
    when = datetime(2026, 3, 4, 5, 6, 7, tzinfo=UTC)
    sha = adopter_repo.commit(
        "edit gamma",
        {"docs/gamma.md": "---\ntitle: Gamma\n---\n"},
        author=Author("Ada", "ada@example.com"),
        date=when,
    )
    assert sha == adopter_repo.head()
    name, email, committer, authored, committed = (
        adopter_repo.git("log", "-1", "--format=%an|%ae|%cn|%aI|%cI", sha).stdout.strip().split("|")
    )
    assert (name, email, committer) == ("Ada", "ada@example.com", "Ada")
    assert datetime.fromisoformat(authored) == when
    assert datetime.fromisoformat(committed) == when
    assert adopter_repo.git("show", "--name-only", "--format=", sha).stdout.split() == [
        "docs/gamma.md"
    ]


def test_merge_has_two_parents_and_honours_the_date(adopter_repo: AdopterRepo) -> None:
    h = adopter_repo.history
    assert h is not None
    when = datetime(2026, 3, 4, 5, 6, 7, tzinfo=UTC)
    adopter_repo.checkout("feature", create=True)
    side = adopter_repo.commit("feature: add delta", {"docs/delta.md": "---\ntitle: Delta\n---\n"})
    adopter_repo.checkout("main")
    merged = adopter_repo.merge("feature", date=when)
    assert merged == adopter_repo.head()
    parents = adopter_repo.git("rev-list", "--parents", "-n", "1", merged).stdout.split()
    assert parents == [merged, h.squash_merge, side]
    # No fast-forward: the side commit is on main only through the merge.
    assert adopter_repo.shas() == [merged, side, h.squash_merge, h.rename, h.initial]
    committed = adopter_repo.git("log", "-1", "--format=%cI", merged).stdout.strip()
    assert datetime.fromisoformat(committed) == when


def test_commit_with_none_deletes(adopter_repo: AdopterRepo) -> None:
    h = adopter_repo.history
    assert h is not None
    sha = adopter_repo.commit("drop beta", {h.side_path: None})
    assert not (adopter_repo.root / h.side_path).exists()
    status = adopter_repo.git("show", "--name-status", "--format=", sha).stdout.strip()
    assert status == f"D\t{h.side_path}"


def test_gitrepo_stands_alone(tmp_path: Path) -> None:
    """`GitRepo` serves non-adopter repos too (e.g. a synthetic source kit)."""
    repo = GitRepo.init(tmp_path / "plain")
    first = repo.commit("seed", {"README.md": "hi\n"})
    second = repo.commit("more", {"README.md": "hi again\n"})
    assert repo.shas() == [second, first]
    assert repo.current_branch() == "main"


# --- signing (#1484) --------------------------------------------------------------

_IDENTITY = ("-c", "user.name=t", "-c", "user.email=t@example.com")


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *_IDENTITY, *args], cwd=root, capture_output=True, text=True, check=False
    )


@pytest.mark.parametrize(
    "signing",
    [
        ("-c", "gpg.format=openpgp"),
        ("-c", "gpg.format=ssh", "-c", "user.signingkey=key::ssh-ed25519 AAAAC3NzaC1lZDI1NTE5"),
    ],
    ids=["openpgp", "ssh"],
)
def test_a_commit_where_signing_is_left_on_is_refused_at_once(
    tmp_path: Path, signing: tuple[str, ...]
) -> None:
    """The suite's git signs every commit with a program that refuses
    (`signing_refused`): a repository that leaves signing on fails its first commit,
    however the machine signs, and asks no signing agent."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    # Read before the commit is tried, so a guard that is not there fails here instead
    # of asking the developer's agent.
    assert _git(tmp_path, "config", "--get", "commit.gpgsign").stdout.strip() == "true"
    for program in ("gpg.program", "gpg.openpgp.program", "gpg.ssh.program", "gpg.x509.program"):
        resolved = _git(tmp_path, "config", "--get", program).stdout.strip()
        assert Path(resolved).name == "refuse-to-sign", program
    done = _git(tmp_path, *signing, "commit", "-q", "--allow-empty", "-m", "a commit")
    assert done.returncode != 0
    assert REFUSED_TO_SIGN in done.stderr
    assert _git(tmp_path, "rev-parse", "-q", "--verify", "HEAD").returncode != 0


def _made_by_git_repo(root: Path, _make: MakeAdopterRepo) -> Path:
    return GitRepo.init(root).root


def _signing_nothing(root: Path, _make: MakeAdopterRepo) -> Path:
    root.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    sign_nothing(root)
    return root


def _copied_from_a_template(root: Path, make: MakeAdopterRepo) -> Path:
    return make(history=True, root=root, chdir=False).root


@pytest.mark.parametrize("made", [_made_by_git_repo, _signing_nothing, _copied_from_a_template])
def test_a_repository_the_helpers_make_signs_nothing(
    made: Callable[[Path, MakeAdopterRepo], Path],
    make_adopter_repo: MakeAdopterRepo,
    tmp_path: Path,
) -> None:
    """`GitRepo.init`, `sign_nothing` and a copy of an adopter template turn signing
    off in the repository's own configuration: a commit and an annotated tag made
    there succeed under the suite's refusing global configuration, unsigned."""
    root = made(tmp_path / "repo", make_adopter_repo)
    for key in ("commit.gpgsign", "tag.gpgsign"):
        assert _git(root, "config", "--local", "--get", key).stdout.strip() == "false"
    committed = _git(root, "commit", "-q", "--allow-empty", "-m", "a commit")
    assert committed.returncode == 0, committed.stderr
    assert _git(root, "tag", "-a", "-m", "a tag", "a-tag").returncode == 0
    for name in ("HEAD", "a-tag"):
        assert "-----BEGIN" not in _git(root, "cat-file", "-p", name).stdout


# --- templates (#1204) ------------------------------------------------------------


def _tree(root: Path) -> list[str]:
    """Every path under `root` outside `.git`, relative to it."""
    return sorted(
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if ".git" not in p.relative_to(root).parts
    )


def test_a_copy_has_the_shape_a_fresh_build_has(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path
) -> None:
    capabilities = ("project-management", "software-engineering")
    copied = make_adopter_repo(capabilities=capabilities, history=True, root=tmp_path / "copy")
    fresh = make_adopter_repo(
        capabilities=capabilities, history=True, root=tmp_path / "fresh", fresh=True
    )
    assert _tree(copied.root) == _tree(fresh.root)
    assert copied.git("status", "--porcelain").stdout == ""
    built = copied.history
    assert built is not None
    assert copied.shas() == [built.squash_merge, built.rename, built.initial]
    assert copied.current_branch() == fresh.current_branch() == "main"


@contextlib.contextmanager
def _a_cache_in(directory: Path) -> Iterator[Path]:
    """`directory` holding, for the block, a compiled file in its `__pycache__` —
    what loading a script of it in-process leaves — named as no other is."""
    cache = directory / "__pycache__"
    made = not cache.exists()
    cache.mkdir(exist_ok=True)
    planted = cache / f"pinned-{uuid.uuid4().hex}.cpython-312.pyc"
    planted.write_bytes(b"bytecode")
    try:
        yield planted
    finally:
        planted.unlink()
        if made:
            with contextlib.suppress(OSError):
                cache.rmdir()


def test_a_copy_built_before_a_cache_has_the_shape_a_fresh_build_after_it_has(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path
) -> None:
    """The order the landing tests put the builds in (#1325): a template built, then
    a Python cache left in the source checkout's project-management scripts — they
    load those in-process — then a fresh build."""
    capabilities = ("project-management",)
    scripts = install_mod.find_source_kit() / "capabilities" / "project-management" / "scripts"
    templates = AdopterTemplates(tmp_path / "templates", dict(os.environ))
    copied = templates.copy(tmp_path / "copy", capabilities=capabilities)
    with _a_cache_in(scripts) as planted:
        fresh = make_adopter_repo(
            capabilities=capabilities, root=tmp_path / "fresh", chdir=False, fresh=True
        )
    assert _tree(copied.root) == _tree(fresh.root)
    assert not any(planted.name in path for path in _tree(fresh.root))


def test_each_copy_is_its_own(make_adopter_repo: MakeAdopterRepo, tmp_path: Path) -> None:
    """A file written in place in one copy changes in that copy only."""
    first = make_adopter_repo(history=True, root=tmp_path / "first")
    second = make_adopter_repo(history=True, root=tmp_path / "second")
    before = (second.pkit / "manifest.yaml").read_bytes()
    with (first.pkit / "manifest.yaml").open("ab") as handle:
        handle.write(b"# changed in the first copy\n")
    first.commit("changed")
    assert (second.pkit / "manifest.yaml").read_bytes() == before
    assert second.git("status", "--porcelain").stdout == ""
    third = make_adopter_repo(history=True, root=tmp_path / "third")
    assert (third.pkit / "manifest.yaml").read_bytes() == before
    assert third.head() == second.head() != first.head()


def test_a_root_already_holding_anything_is_built_fresh(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path
) -> None:
    (tmp_path / "notes.md").write_text("mine\n", encoding="utf-8")
    adopter = make_adopter_repo()
    assert (adopter.pkit / "manifest.yaml").is_file()
    assert (tmp_path / "notes.md").read_text(encoding="utf-8") == "mine\n"


def test_fresh_runs_the_install_in_the_test(
    make_adopter_repo: MakeAdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran: list[Path] = []

    def _record(ctx: install_mod.InstallContext) -> None:
        ran.append(ctx.target_root)

    monkeypatch.setattr(install_mod, "ensure_agent_workspace", _record)
    adopter = make_adopter_repo(fresh=True)
    assert ran == [adopter.root]


def test_a_template_carries_nothing_the_test_that_asked_first_patched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The install runs in an interpreter of its own, so a test that patches it in
    this process changes no template, even when it is the first to ask."""

    def _skip(_ctx: install_mod.InstallContext) -> None:
        return None

    monkeypatch.setattr(install_mod, "ensure_agent_workspace", _skip)
    templates = AdopterTemplates(tmp_path / "templates", dict(os.environ))
    adopter = templates.copy(tmp_path / "repo")
    assert (adopter.root / ".agent-workspace").is_dir()


def test_a_template_is_built_once_for_every_process_sharing_its_directory(
    tmp_path: Path,
) -> None:
    """Two processes of one session — here two instances, as two workers hold — build
    a shape once: the second finds it built and copies it."""
    shared = tmp_path / "templates"
    first = AdopterTemplates(shared, dict(os.environ)).copy(tmp_path / "first", history=True)
    second = AdopterTemplates(shared, dict(os.environ)).copy(tmp_path / "second", history=True)
    assert first.history == second.history
    assert first.head() == second.head()
    assert len([p for p in shared.iterdir() if p.is_dir()]) == 1


class Watch:
    """Notes each template used, and each one built, as the traced run's plugin does."""

    def __init__(self) -> None:
        self.used_names: list[str] = []
        self.built: list[str] = []

    def used(self, name: str) -> None:
        self.used_names.append(name)

    @contextlib.contextmanager
    def building(self, name: str) -> Iterator[None]:
        self.built.append(name)
        yield


def test_a_watch_is_told_of_each_template_used_and_of_its_one_build(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A traced run charges what a template's build reached to every test that uses it
    (ADR-114 point 2): each use names it, and its build, once, is watched."""
    watch = Watch()
    monkeypatch.setattr(adopter_repo, "template_watch", watch)
    templates = AdopterTemplates(tmp_path / "templates", dict(os.environ))

    templates.copy(tmp_path / "first")
    templates.copy(tmp_path / "second")

    assert len(watch.used_names) == 2
    assert watch.built == watch.used_names[:1]
    assert (tmp_path / "templates" / watch.built[0]).is_dir()


def _mark(repo: AdopterRepo) -> None:
    repo.write({"marked.md": f"run from the root: {Path.cwd() == repo.root}\n"})


def test_a_prepare_is_kept_in_the_template_and_runs_from_its_root(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path
) -> None:
    first = make_adopter_repo(prepare=_mark, root=tmp_path / "first")
    second = make_adopter_repo(prepare=_mark, root=tmp_path / "second")
    assert (first.root / "marked.md").read_text(encoding="utf-8") == "run from the root: True\n"
    assert (second.root / "marked.md").read_text(encoding="utf-8") == "run from the root: True\n"
    assert not (make_adopter_repo(root=tmp_path / "bare").root / "marked.md").exists()


def test_a_prepare_must_be_a_module_level_function(make_adopter_repo: MakeAdopterRepo) -> None:
    with pytest.raises(ValueError, match="not a module-level function"):
        make_adopter_repo(prepare=lambda repo: None)
