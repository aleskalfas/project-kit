"""The clone's cleanup where the project says nothing, and what no longer holds a finished
worktree (COR-084 points 2, 4 and 5; ADR-127 points 1 and 2).

Each test builds a clone as `tests/test_workspace_cleanup.py` does. Its default branch
also holds the core record that turns the cleanup on, as an upgraded project's does, and
its worktrees stand inside the project's folder. A merge is recorded as the backbone
records one, a moment after the worktree's own files, since a file's status-change time
cannot be set back.
"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

import pytest
from click.testing import CliRunner

from project_kit import merged_heads, upgrade
from project_kit import workspace_cleanup as cleanup
from project_kit import workspace_usage as usage
from project_kit import worktree_parking as parking
from project_kit.cli import main
from tests.adopter_repo import DEFAULT_AUTHOR, GitRepo, MakeAdopterRepo, sign_nothing
from tests.test_workspace_cleanup import CONFIG, DAY, _clone, _move_remote, _read, _run

RECORD = ".pkit/decisions/core/COR-084-one-place-and-cleanup.md"
ACCEPTED = "---\nid: COR-084\nstatus: accepted\n---\n"
HOUR = 3600
MINUTE = 60


@pytest.fixture(autouse=True)
def no_running_programs(monkeypatch: pytest.MonkeyPatch) -> None:
    """No running program works in any test worktree; the machine's own are not read."""
    monkeypatch.setattr(usage, "running_folders", lambda: frozenset())


def _entries(**entries: bool) -> str:
    """A configuration whose standing consents hold `entries`, `_` standing for `-`."""
    lines = [f"    {kind.replace('_', '-')}: {str(on).lower()}\n" for kind, on in entries.items()]
    return "cleanup:\n  standing-consents:\n" + "".join(lines)


def _project(tmp_path: Path, config: str = "", record: str | None = ACCEPTED) -> GitRepo:
    """A clone whose default branch holds `config` and the record on the cleanup, and
    where git ignores the agent workspace, as `pkit init` and `pkit sync` have it do."""
    clone = _clone(tmp_path, config)
    with (clone.root / ".git" / "info" / "exclude").open("a") as exclude:
        exclude.write(".agent-workspace/\n")
    if record is not None:
        clone.commit("upgrade", {RECORD: record})
        clone.git("push", "-q", "origin", "main")
    return clone


def _tree(clone: GitRepo, name: str, branch: str | None, at: Path | None = None) -> GitRepo:
    """A worktree inside the project's folder, or at `at`."""
    path = at if at is not None else clone.root / ".claude" / "worktrees" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    on = ["--detach"] if branch is None else ["-b", branch]
    clone.git("worktree", "add", "-q", *on, str(path))
    return GitRepo(path)


def _arm(clone: GitRepo, landing: str = "landing") -> None:
    """Show the clone the words, and land the change `landing` after them."""
    cleanup.run_unattended(clone.root)
    _move_remote(clone, landing)


def _merge(clone: GitRepo, tree: GitRepo, monkeypatch: pytest.MonkeyPatch) -> None:
    """Commit to the worktree's branch, and record its merge two seconds from now."""
    head = tree.commit("work", {"work.txt": "work\n"})
    monkeypatch.setenv("GIT_COMMITTER_DATE", f"@{int(time.time()) + 2} +0000")
    assert merged_heads.record(clone.root, tree.current_branch(), head) is None
    monkeypatch.delenv("GIT_COMMITTER_DATE")


def _removed(clone: GitRepo, after: float) -> list[str]:
    """What a run `after` seconds from now removes."""
    run = cleanup.run_unattended(clone.root, now=time.time() + after)
    return [removed.item for removed in run.removed_worktrees + run.removed_entries]


# ---- which kinds are on --------------------------------------------------------------------


def test_worktrees_go_where_the_project_says_nothing_and_old_entries_do_not(
    tmp_path: Path,
) -> None:
    clone = _project(tmp_path)
    _tree(clone, "wt-idle", "feat/idle")
    clone.write({".agent-workspace/draft.txt": "a proposal\n"})
    _arm(clone)
    assert _removed(clone, 15 * DAY) == ["wt-idle"]
    assert (clone.root / ".agent-workspace" / "draft.txt").is_file()


@pytest.mark.parametrize(
    "record", [None, ACCEPTED.replace("accepted", "proposed")], ids=["none", "proposed"]
)
def test_nothing_goes_unasked_before_the_default_branch_holds_the_accepted_record(
    tmp_path: Path, record: str | None
) -> None:
    clone = _project(tmp_path, record=record)
    tree = _tree(clone, "wt-idle", "feat/idle")
    _arm(clone)
    # A record in the working tree alone, as an upgrade not landed yet leaves it.
    clone.write({RECORD: ACCEPTED})
    assert _removed(clone, 15 * DAY) == []
    assert tree.root.is_dir()
    clone.commit("upgrade", {RECORD: ACCEPTED})
    clone.git("push", "-q", "origin", "main")
    _arm(clone, "next")
    assert _removed(clone, 15 * DAY) == ["wt-idle"]


def test_an_entry_of_false_turns_its_kind_off_and_leaves_the_other_on(tmp_path: Path) -> None:
    clone = _project(tmp_path, _entries(finished_worktrees=False))
    _arm(clone)
    shown = cleanup.run_unattended(clone.root)
    assert shown.consents == [cleanup.UNTOUCHED]


@pytest.mark.parametrize(
    "config",
    [
        "cleanup:\n  standing-consents:\n",
        "cleanup:\n  standing-consents:\n    everything: true\n",
        "cleanup:\n  standing-consents:\n    finished-worktrees: maybe\n",
        "cleanup: [\n",
    ],
    ids=["no mapping", "unknown kind", "no yes or no", "no YAML"],
)
def test_a_setting_that_does_not_read_turns_every_kind_off(tmp_path: Path, config: str) -> None:
    clone = _project(tmp_path, config)
    _tree(clone, "wt-idle", "feat/idle")
    _arm(clone)
    run = cleanup.run_unattended(clone.root, now=time.time() + 15 * DAY)
    assert run.consents == [] and not run.removed_worktrees
    assert any("no standing consent is read" in line for line in run.said)
    clone.commit("mend", {CONFIG: "repository: {}\n"})
    clone.git("push", "-q", "origin", "main")
    mended = cleanup.run_unattended(clone.root)
    assert mended.consents == sorted([cleanup.FINISHED, cleanup.UNTOUCHED])


def test_a_worktree_outside_the_projects_folder_goes_only_where_the_entry_says_true(
    tmp_path: Path,
) -> None:
    silent = _project(tmp_path / "silent")
    _tree(silent, "wt-inside", "feat/inside")
    _tree(silent, "", "release/1", at=tmp_path / "silent" / "release-1.x")
    _arm(silent)
    assert _removed(silent, 15 * DAY) == ["wt-inside"]
    given = _project(tmp_path / "given", _entries(untouched_worktrees=True))
    _tree(given, "", "release/1", at=tmp_path / "given" / "release-1.x")
    _arm(given)
    assert _removed(given, 15 * DAY) == ["release-1.x"]


def test_without_a_main_checkout_only_worktrees_in_the_git_folder_go_unasked(
    tmp_path: Path,
) -> None:
    clone = _project(tmp_path)
    _arm(clone)
    here = _tree(clone, "wt-here", "feat/here")
    _tree(clone, "wt-beside", "feat/beside")
    _tree(clone, "", "feat/within", at=clone.root / ".git" / "trees" / "wt-within")
    clone.git("config", "core.bare", "true")
    assert _removed(here, 15 * DAY) == ["wt-within"]


def _with_its_git_folder_apart(tmp_path: Path, kind: str, config: str = "") -> GitRepo:
    """A clone as `_project` builds it, its git folder not in its checkout: moved to a
    folder of its own, or into the repository that holds the clone as a submodule."""
    outer = tmp_path / "outer"
    clone = _project(outer, config)
    if kind == "separate":
        (tmp_path / "store").mkdir()
        clone.git("init", "-q", f"--separate-git-dir={tmp_path / 'store' / 'project'}")
    else:
        holder = GitRepo.init(outer)
        holder.commit("the outer repository's own", {"outer.txt": "outer\n"})
        holder.git("submodule", "add", "-q", str(outer / "origin.git"), clone.root.name)
        holder.git("submodule", "absorbgitdirs", clone.root.name)
    assert (clone.root / ".git").is_file()
    return clone


@pytest.mark.parametrize("kind", ["separate", "submodule"])
def test_with_the_git_folder_apart_worktrees_in_it_or_in_the_checkout_go_unasked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    clone = _with_its_git_folder_apart(tmp_path, kind)
    common = Path(_run(clone.root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    inside = _tree(clone, "wt-inside", "feat/inside")
    _tree(clone, "", "feat/within", at=common / "trees" / "wt-within")
    # Beside the checkout: in a submodule's case, inside the outer repository.
    beside = _tree(clone, "", "release/1", at=clone.root.parent / "release-1.x")
    _arm(clone)
    assert sorted(_removed(clone, 15 * DAY)) == ["wt-inside", "wt-within"]
    assert beside.root.is_dir()
    monkeypatch.chdir(clone.root)
    done = CliRunner().invoke(main, ["workspace", "restore", "wt-inside"])
    assert done.exit_code == 0, done.output
    assert inside.current_branch() == "feat/inside"


def test_a_submodules_cleanup_reads_its_own_checkout_and_nothing_of_the_outer_repository(
    tmp_path: Path,
) -> None:
    clone = _with_its_git_folder_apart(tmp_path, "submodule")
    clone.write({".agent-workspace/draft.txt": "a proposal\n"})
    beside = _tree(clone, "", "release/1", at=clone.root.parent / "release-1.x")
    outer = GitRepo(clone.root.parent)
    outer.git("update-ref", f"{usage.PARKED_PREFIX}wt-outer/20260101T000000Z", "HEAD")
    reading = _read(beside)
    assert [entry.item for entry in reading.entries] == ["entry:./draft.txt"]
    assert reading.parked == []


def test_a_run_that_finds_no_main_checkout_still_removes_what_the_entry_covers(
    tmp_path: Path,
) -> None:
    config = _entries(untouched_worktrees=True)
    clone = _with_its_git_folder_apart(tmp_path, "separate", config)
    here = _tree(clone, "", "feat/here", at=tmp_path / "wt-here")
    _tree(clone, "", "release/1", at=tmp_path / "release-1.x")
    _arm(clone)
    # Nothing says where the checkout is: git keeps no record, and no worktree is in it.
    assert _removed(here, 15 * DAY) == ["release-1.x"]


# ---- each clone shows the new words --------------------------------------------------------


def test_a_clone_armed_by_the_earlier_words_shows_the_new_ones_and_waits_for_a_landing(
    tmp_path: Path,
) -> None:
    clone = _project(tmp_path, _entries(untouched_worktrees=True))
    _tree(clone, "wt-idle", "feat/idle")
    common = Path(_run(clone.root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    earlier = {"schema_version": 1, "kinds": {cleanup.UNTOUCHED: {"words": 1, "commit": "0" * 40}}}
    (common / cleanup.MARK).write_text(json.dumps(earlier))
    first = cleanup.run_unattended(clone.root, now=time.time() + 15 * DAY)
    assert len(first.words) == 2 and not first.removed_worktrees
    assert "throwaway repository" in first.words[1]
    assert _removed(clone, 15 * DAY) == []
    _move_remote(clone, "landing")
    assert _removed(clone, 15 * DAY) == ["wt-idle"]


# ---- when a worktree goes ------------------------------------------------------------------


def test_a_finished_worktree_goes_with_its_landing_its_scratch_not_saved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _project(tmp_path)
    _arm(clone)
    tree = _tree(clone, "wt-merged", "feat/merged")
    tree.write({".agent-workspace/notes.txt": "scratch\n", "draft.txt": "uncommitted\n"})
    _merge(clone, tree, monkeypatch)
    assert _removed(clone, MINUTE) == ["wt-merged"]
    parking.restore(clone.root, "wt-merged", None, None)
    assert (tree.root / "draft.txt").read_text() == "uncommitted\n"
    assert not (tree.root / ".agent-workspace" / "notes.txt").exists()


def test_a_finished_worktree_whose_workspace_changed_after_the_merge_waits_two_hours(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _project(tmp_path)
    _arm(clone)
    tree = _tree(clone, "wt-busy", "feat/busy")
    _merge(clone, tree, monkeypatch)
    time.sleep(3.1)
    tree.write({".agent-workspace/notes.txt": "still writing\n"})
    assert _removed(clone, MINUTE) == []
    assert _removed(clone, 2 * HOUR + MINUTE) == ["wt-busy"]


def test_a_finished_worktree_with_no_recorded_merge_waits_two_hours(tmp_path: Path) -> None:
    clone = _project(tmp_path)
    _arm(clone)
    tree = _tree(clone, "wt-web", "feat/web")
    tree.commit("work", {"work.txt": "work\n"})
    clone.git("merge", "-q", "--ff-only", "feat/web")
    clone.git("push", "-q", "origin", "main")
    assert _removed(clone, HOUR) == []
    assert _removed(clone, 2 * HOUR + MINUTE) == ["wt-web"]


def test_an_unfinished_worktree_goes_after_seven_days_and_its_workspace_comes_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _project(tmp_path)
    _arm(clone)
    tree = _tree(clone, "wt-half", "feat/half")
    tree.write(
        {
            "draft.txt": "uncommitted\n",
            ".agent-workspace/notes/plan[1].md": "the plan\n",
            ".agent-workspace/cache/CACHEDIR.TAG": "Signature: 8a477f597d28d172789f06886806bc55\n",
            ".agent-workspace/cache/blob": "rebuilt\n",
        }
    )
    GitRepo.init(tree.root / ".agent-workspace" / "throwaway").commit("test", {"t.txt": "t\n"})
    assert _removed(clone, 7 * DAY - HOUR) == []
    assert _removed(clone, 7 * DAY + MINUTE) == ["wt-half"]
    assert not tree.root.exists()
    monkeypatch.chdir(clone.root)
    done = CliRunner().invoke(main, ["workspace", "restore", "wt-half"])
    assert done.exit_code == 0, done.output
    workspace = tree.root / ".agent-workspace"
    assert (tree.root / "draft.txt").read_text() == "uncommitted\n"
    assert (workspace / "notes" / "plan[1].md").read_text() == "the plan\n"
    assert sorted(path.name for path in workspace.iterdir()) == ["notes"]


def test_an_unfinished_worktrees_workspace_counts_towards_what_may_be_parked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _project(tmp_path)
    tree = _tree(clone, "wt-large", "feat/large")
    tree.write({".agent-workspace/output.bin": "x" * 50_000})
    monkeypatch.setattr(usage, "PARK_LIMIT_BYTES", 40_000)
    found = _read(clone, now=time.time() + 8 * DAY).worktree("wt-large")
    assert found is not None
    held = [path for keep in found.keeps if keep.kind == usage.LARGE for path, _ in keep.files]
    assert held == [".agent-workspace/output.bin"]


# ---- what no longer holds one --------------------------------------------------------------

MANIFEST = """\
schema_version: 1
backbone_version: 1.0.0
components:
  - kind: capability
    name: project-management
    manifest: .pkit/capabilities/project-management/project/manifest.yaml
"""


def _finished(clone: GitRepo, monkeypatch: pytest.MonkeyPatch, name: str = "wt-done") -> GitRepo:
    tree = _tree(clone, name, f"feat/{name}")
    _merge(clone, tree, monkeypatch)
    return tree


def test_a_capabilitys_folder_holds_a_worktree_only_while_it_holds_a_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _project(tmp_path)
    clone.commit("install", {".pkit/manifest.yaml": MANIFEST})
    clone.git("push", "-q", "origin", "main")
    _arm(clone)
    tree = _finished(clone, monkeypatch)
    state = tree.root / ".agent-workspace" / "project-management"
    (state / "queue").mkdir(parents=True)
    (state / "queue" / "drift.json").write_text("{}\n")
    assert _removed(clone, 3 * HOUR) == []
    (state / "queue" / "drift.json").unlink()
    assert _removed(clone, 3 * HOUR) == ["wt-done"]


def test_a_throwaway_repository_and_an_empty_git_file_go_with_a_finished_worktree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _project(tmp_path)
    _arm(clone)
    tree = _tree(clone, "wt-done", "feat/done")
    scratch = GitRepo.init(tree.root / ".agent-workspace" / "review" / "scratch")
    scratch.commit("test", {"t.txt": "t\n"})
    scratch.write({"t.txt": "changed\n"})
    tree.write({".agent-workspace/fixture/.git": "", ".agent-workspace/fixture/f.txt": "f\n"})
    _merge(clone, tree, monkeypatch)
    assert _removed(clone, MINUTE) == ["wt-done"]


def test_a_detached_worktree_in_a_finished_ones_workspace_is_parked_and_goes_too(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _project(tmp_path)
    _arm(clone)
    tree = _tree(clone, "wt-done", "feat/done")
    inner = _tree(clone, "", None, at=tree.root / ".agent-workspace" / "wt-review")
    inner.write({"finding.txt": "a finding\n"})
    _merge(clone, tree, monkeypatch)
    assert _removed(clone, 3 * HOUR) == ["wt-review", "wt-done"]
    parking.restore(clone.root, "wt-review", None, tmp_path / "back")
    assert (tmp_path / "back" / "finding.txt").read_text() == "a finding\n"


@pytest.mark.parametrize("state", ["on a branch", "locked", "a commit of its own"])
def test_a_worktree_in_a_finished_ones_workspace_that_holds_work_holds_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, state: str
) -> None:
    clone = _project(tmp_path)
    _arm(clone)
    tree = _tree(clone, "wt-done", "feat/done")
    branch = "feat/inner" if state == "on a branch" else None
    inner = _tree(clone, "", branch, at=tree.root / ".agent-workspace" / "wt-review")
    if state == "locked":
        clone.git("worktree", "lock", str(inner.root))
    if state == "a commit of its own":
        inner.commit("kept nowhere else", {"own.txt": "own\n"})
    _merge(clone, tree, monkeypatch)
    assert _removed(clone, 3 * HOUR) == []
    assert inner.root.is_dir() and tree.root.is_dir()
    # Once nothing in it would be lost, it holds the other no more.
    if state == "on a branch":
        inner.git("checkout", "-q", "--detach")
    elif state == "locked":
        clone.git("worktree", "unlock", str(inner.root))
    else:
        clone.git("branch", "kept", inner.head())
    assert _removed(clone, 3 * HOUR) == ["wt-review", "wt-done"]


# ---- the repositories that still hold one --------------------------------------------------


def _held_by(clone: GitRepo, name: str) -> list[str]:
    """Why the worktree `name` is held by what stands in it."""
    found = _read(clone, now=time.time() + 8 * DAY).worktree(name)
    assert found is not None
    return [keep.why for keep in found.keeps if keep.kind == usage.NESTED]


def _nested_clone(source: Path, tree: GitRepo) -> GitRepo:
    """A clone of `source` in the worktree's workspace."""
    target = tree.root / ".agent-workspace" / "clone"
    _run(tree.root, "clone", "-q", str(source), str(target))
    sign_nothing(target)
    nested = GitRepo(target)
    # A clone inherits no identity, and a machine such as CI's may have none of its own.
    nested.git("config", "user.name", DEFAULT_AUTHOR.name)
    nested.git("config", "user.email", DEFAULT_AUTHOR.email)
    return nested


def test_a_repository_with_a_remote_outside_holds_a_worktree_while_it_has_unpushed_work(
    tmp_path: Path,
) -> None:
    clone = _project(tmp_path)
    library = GitRepo.init(tmp_path / "library")
    library.commit("another project", {"lib.txt": "lib\n"})
    tree = _tree(clone, "wt-a", "feat/a")
    nested = _nested_clone(library.root, tree)
    assert _held_by(clone, "wt-a") == []
    nested.write({"new.txt": "new\n"})
    assert ["uncommitted change" in why for why in _held_by(clone, "wt-a")] == [True]
    nested.git("stash", "push", "-q", "--include-untracked")
    nested.write({"lib.txt": "edited\n"})
    nested.git("stash", "push", "-q")
    # The first stash is named by the second's history alone.
    nested.git("stash", "drop", "-q", "stash@{0}")
    assert ["no remote-tracking" in why for why in _held_by(clone, "wt-a")] == [True]


def test_a_repository_whose_remote_lies_in_the_worktree_holds_nothing(tmp_path: Path) -> None:
    clone = _project(tmp_path)
    tree = _tree(clone, "wt-a", "feat/a")
    origin = GitRepo.init(tree.root / ".agent-workspace" / "origin")
    origin.commit("test", {"t.txt": "t\n"})
    nested = _nested_clone(origin.root, tree)
    nested.commit("unpushed", {"u.txt": "u\n"})
    assert _held_by(clone, "wt-a") == []


def test_a_clone_of_the_project_holds_a_worktree_only_for_content_the_clone_lacks(
    tmp_path: Path,
) -> None:
    clone = _project(tmp_path)
    tree = _tree(clone, "wt-a", "feat/a")
    nested = _nested_clone(clone.root, tree)
    nested.git("remote", "remove", "origin")
    assert _held_by(clone, "wt-a") == []
    # Content the clone holds, under another name and in a commit of the same files.
    nested.write({"copy.md": "one\n"})
    nested.git("commit", "-q", "--allow-empty", "-m", "the same files")
    assert _held_by(clone, "wt-a") == []
    nested.write({"README.md": "edited here alone\n"})
    assert ["uncommitted change to README.md" in why for why in _held_by(clone, "wt-a")] == [True]
    nested.commit("made here", {"README.md": "edited here alone\n"})
    nested.git("reset", "-q", "--hard", "HEAD~1")
    assert ["lacks its commit" in why for why in _held_by(clone, "wt-a")] == [True]


def test_a_repository_git_cannot_read_or_that_leads_elsewhere_holds_a_worktree(
    tmp_path: Path,
) -> None:
    clone = _project(tmp_path)
    broken = _tree(clone, "wt-broken", "feat/broken")
    lost = GitRepo.init(broken.root / ".agent-workspace" / "lost")
    lost.lose_object(lost.commit("test", {"t.txt": "t\n"}))
    assert ["git cannot read it" in why for why in _held_by(clone, "wt-broken")] == [True]
    leading = _tree(clone, "wt-leading", "feat/leading")
    elsewhere = GitRepo.init(tmp_path / "elsewhere")
    elsewhere.commit("test", {"t.txt": "t\n"})
    elsewhere.git(
        "worktree", "add", "-q", "--detach", str(leading.root / ".agent-workspace" / "linked")
    )
    assert ["outside the worktree" in why for why in _held_by(clone, "wt-leading")] == [True]


def test_a_repository_a_worktree_outside_rests_on_holds_its_worktree(tmp_path: Path) -> None:
    clone = _project(tmp_path)
    tree = _tree(clone, "wt-a", "feat/a")
    nested = GitRepo.init(tree.root / ".agent-workspace" / "scratch")
    nested.commit("test", {"t.txt": "t\n"})
    nested.git("worktree", "add", "-q", "--detach", str(tmp_path / "resting"))
    assert ["rests on it" in why for why in _held_by(clone, "wt-a")] == [True]


def test_reading_a_nested_repository_runs_no_program_its_configuration_names(
    tmp_path: Path,
) -> None:
    clone = _project(tmp_path)
    tree = _tree(clone, "wt-a", "feat/a")
    nested = _nested_clone(clone.root, tree)
    ran = tmp_path / "ran"
    program = tmp_path / "monitor"
    program.write_text(f"#!/bin/sh\ntouch '{ran}'\n")
    program.chmod(0o755)
    nested.git("config", "core.fsmonitor", str(program))
    nested.git("status")
    assert ran.exists(), "the program runs where git reads the configuration"
    ran.unlink()
    assert _held_by(clone, "wt-a") == []
    assert not ran.exists()


# ---- what the person sees ------------------------------------------------------------------


def test_the_listing_names_what_goes_with_a_worktree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _project(tmp_path)
    tree = _tree(clone, "wt-done", "feat/done")
    GitRepo.init(tree.root / ".agent-workspace" / "scratch").commit("test", {"t.txt": "t\n"})
    monkeypatch.chdir(clone.root)
    listed = CliRunner().invoke(main, ["workspace", "usage"])
    assert listed.exit_code == 0, listed.output
    assert "goes with it, not saved: the repository .agent-workspace/scratch" in listed.output
    assert "finished-worktrees: on, no entry turning it off" in listed.output
    assert "old-workspace-entries: not consented" in listed.output


# ---- the upgrade (COR-084 point 5) ---------------------------------------------------------


def _upgraded(
    adopter: GitRepo, capsys: pytest.CaptureFixture[str], config: str | None = None
) -> str:
    """What the upgrade that brings the record says, in a project that committed a version
    without it, its configuration `config`."""
    if config is not None:
        adopter.write({CONFIG: config})
    record = adopter.root / RECORD
    shutil.copy(record, adopter.root.parent / "record.md")
    record.unlink()
    manifest = adopter.root / ".pkit" / "manifest.yaml"
    lines = manifest.read_text().splitlines(keepends=True)
    manifest.write_text(
        "".join(
            "backbone_version: 0.1.0\n" if line.startswith("backbone_version:") else line
            for line in lines
        )
    )
    adopter.commit("a version without the record")
    capsys.readouterr()
    upgrade.run_upgrade(adopter.root, self_update=False)
    return capsys.readouterr().out


def test_the_upgrade_says_what_an_absent_entry_means_and_changes_nothing(
    make_adopter_repo: MakeAdopterRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    adopter = make_adopter_repo()
    said = _upgraded(adopter, capsys, _entries(finished_worktrees=False))
    assert (adopter.root / RECORD).is_file()
    assert "no entry for untouched-worktrees, which means yes" in said
    assert (adopter.root / CONFIG).read_text() == _entries(finished_worktrees=False)
    assert not (adopter.root / ".git" / cleanup.MARK).exists()


def test_the_upgrade_says_nothing_where_each_kind_has_its_yes_or_no(
    make_adopter_repo: MakeAdopterRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    given = _entries(finished_worktrees=True, untouched_worktrees=False)
    assert "which means yes" not in _upgraded(make_adopter_repo(), capsys, given)
