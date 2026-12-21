"""The clone's cleanup of its worktrees and workspace entries (ADR-121; COR-078).

Each test builds a clone of a bare remote, so the default branch resolves to its
remote-tracking reference, as the cleanup's strict reading needs, and adds linked
worktrees beside it. Times move by the run's `now`, never by the files' own, since a
file's status-change time cannot be set back. No test reads the running programs of
the machine: the reading's answer is fixed to none.
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import time
from pathlib import Path

import pytest
from click.testing import CliRunner

from project_kit import merged_heads, session_guard
from project_kit import workspace_cleanup as cleanup
from project_kit import workspace_usage as usage
from project_kit import worktree_parking as parking
from project_kit.cli import main
from tests.adopter_repo import GitRepo

CONFIG = ".pkit/project/config.yaml"
DAY = 24 * 3600


@pytest.fixture(autouse=True)
def no_running_programs(monkeypatch: pytest.MonkeyPatch) -> None:
    """No running program works in any test worktree; the machine's own are not read."""
    monkeypatch.setattr(usage, "running_folders", lambda: frozenset())


def _run(cwd: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def _clone(tmp_path: Path, config: str = "") -> GitRepo:
    """A clone of a bare remote whose default branch `main` holds `config`."""
    seed = GitRepo.init(tmp_path / "seed")
    seed.commit("first", {"README.md": "one\n", CONFIG: config or "repository: {}\n"})
    remote = tmp_path / "origin.git"
    _run(tmp_path, "clone", "-q", "--bare", str(seed.root), str(remote))
    _run(tmp_path, "clone", "-q", str(remote), str(tmp_path / "main"))
    clone = GitRepo(tmp_path / "main")
    clone.git("config", "user.name", "Tester")
    clone.git("config", "user.email", "tester@example.com")
    clone.git("config", "commit.gpgsign", "false")
    clone.git("config", "gc.auto", "0")
    return clone


def _worktree(clone: GitRepo, name: str, branch: str | None = None) -> GitRepo:
    path = clone.root.parent / name
    if branch is None:
        clone.git("worktree", "add", "-q", "--detach", str(path))
    else:
        clone.git("worktree", "add", "-q", "-b", branch, str(path))
    return GitRepo(path)


def _read(clone: GitRepo, *, now: float | None = None) -> usage.Reading:
    commit = clone.git("rev-parse", "refs/remotes/origin/main").stdout.strip()
    return usage.read(clone.root, default_branch="main", default_commit=commit, now=now)


def _later(days: float = 15) -> float:
    return time.time() + days * DAY


# ---- the reading (points 1 to 4, 13) --------------------------------------------------------


def test_a_worktree_is_finished_by_its_own_commits_in_the_default_branch(tmp_path: Path) -> None:
    clone = _clone(tmp_path)
    tree = _worktree(clone, "wt-done", "feat/done")
    tree.commit("work", {"a.txt": "a\n"})
    clone.git("merge", "-q", "--ff-only", "feat/done")
    clone.git("push", "-q", "origin", "main")
    reading = _read(clone, now=_later())
    found = reading.worktree("wt-done")
    assert found is not None
    assert found.finished == usage.OWN_COMMITS
    assert found.branch == "feat/done"
    assert not found.keeps


def test_a_recorded_merged_head_finishes_a_worktree_whose_commits_were_squashed(
    tmp_path: Path,
) -> None:
    clone = _clone(tmp_path)
    tree = _worktree(clone, "wt-squash", "feat/squash")
    head = tree.commit("work", {"a.txt": "a\n"})
    reading = _read(clone, now=_later())
    before = reading.worktree("wt-squash")
    assert before is not None and before.finished is None
    assert merged_heads.record(clone.root, "feat/squash", head) is None
    after = _read(clone, now=_later()).worktree("wt-squash")
    assert after is not None and after.finished == usage.RECORDED
    assert after.state.startswith("merged")


def test_neither_the_default_branch_nor_no_branch_is_ever_finished(tmp_path: Path) -> None:
    clone = _clone(tmp_path)
    _worktree(clone, "wt-detached")
    reading = _read(clone, now=_later())
    detached = reading.worktree("wt-detached")
    assert detached is not None
    assert detached.finished is None and detached.unfinished == "no branch checked out"
    assert detached.untouched(reading.now)


def test_ignored_files_no_tool_rebuilds_keep_a_worktree_and_tagged_caches_do_not(
    tmp_path: Path,
) -> None:
    clone = _clone(tmp_path)
    tree = _worktree(clone, "wt-ignored", "feat/ignored")
    tree.commit("ignore", {".gitignore": "secret.env\ncache/\n"})
    tree.write(
        {
            "cache/CACHEDIR.TAG": "Signature: 8a477f597d28d172789f06886806bc55\n",
            "cache/blob": "x" * 5000,
        }
    )
    reading = _read(clone, now=_later())
    found = reading.worktree("wt-ignored")
    assert found is not None
    assert usage.IGNORED not in found.keep_kinds()
    assert [rel for rel, _ in found.disposed.rebuilt] == ["cache"]
    tree.write({"secret.env": "TOKEN=1\n"})
    kept = _read(clone, now=_later()).worktree("wt-ignored")
    assert kept is not None
    keep = next(k for k in kept.keeps if k.kind == usage.IGNORED)
    assert keep.settable
    assert [path for path, _ in keep.files] == ["secret.env"]


def test_a_nested_checkout_a_lock_and_a_recent_change_each_keep_a_worktree(
    tmp_path: Path,
) -> None:
    clone = _clone(tmp_path)
    tree = _worktree(clone, "wt-held", "feat/held")
    GitRepo.init(tree.root / "inner")
    clone.git("worktree", "lock", str(tree.root))
    found = _read(clone).worktree("wt-held")
    assert found is not None
    kinds = found.keep_kinds()
    assert {usage.NESTED, usage.LOCKED, usage.RECENT} <= kinds
    assert not next(k for k in found.keeps if k.kind == usage.NESTED).settable
    assert next(k for k in found.keeps if k.kind == usage.LOCKED).settable


def test_a_workspace_entry_is_kept_by_its_marker_and_goes_when_old(tmp_path: Path) -> None:
    clone = _clone(tmp_path)
    clone.write({".agent-workspace/old.txt": "x\n", ".agent-workspace/kept/.pkit-keep": ""})
    reading = _read(clone, now=_later())
    entries = {e.item: e for e in reading.entries}
    old = entries["entry:./old.txt"]
    kept = entries["entry:./kept"]
    assert old.old(reading.now) and not old.keeps(reading.now)
    assert [k.kind for k in kept.keeps(reading.now)] == [usage.MARKED]


def test_a_registered_worktree_whose_folder_is_gone_is_listed_as_its_record(
    tmp_path: Path,
) -> None:
    clone = _clone(tmp_path)
    tree = _worktree(clone, "wt-gone", "feat/gone")
    shutil.rmtree(tree.root)
    reading = _read(clone, now=_later())
    found = reading.worktree("wt-gone")
    assert found is not None and not found.exists
    assert "record:wt-gone" in cleanup.listing_items(reading)


def test_the_branch_state_says_never_pushed_as_of_the_last_fetch(tmp_path: Path) -> None:
    clone = _clone(tmp_path)
    tree = _worktree(clone, "wt-local", "feat/local")
    tree.commit("work", {"a.txt": "a\n"})
    found = _read(clone, now=_later()).worktree("wt-local")
    assert found is not None
    assert found.state.startswith("never pushed, as of the last fetch")


# ---- parking and restoring (point 11) ------------------------------------------------------


def test_a_worktree_parked_and_restored_keeps_staged_unstaged_and_untracked_work(
    tmp_path: Path,
) -> None:
    clone = _clone(tmp_path)
    tree = _worktree(clone, "wt-park", "feat/park")
    tree.commit("base", {"tracked.txt": "one\n", "gone.txt": "bye\n"})
    tree.write({"staged.txt": "staged\n"})
    tree.git("add", "staged.txt")
    tree.write({"tracked.txt": "two\n", "untracked.txt": "new\n", "gone.txt": None})
    reading = _read(clone, now=_later())
    found = reading.worktree("wt-park")
    assert found is not None
    copy = parking.park(found, [], reading.now)
    assert copy.ref.startswith("refs/pkit/parked/wt-park/")
    assert parking.matches(found, [], copy)
    # The index commit holds the staged file and not the unstaged change.
    assert "staged.txt" in _run(clone.root, "ls-tree", "--name-only", copy.index_tree)
    assert _run(clone.root, "show", f"{copy.index_tree}:tracked.txt") == "one"
    assert _run(clone.root, "show", f"{copy.parked_tree}:tracked.txt") == "two"
    assert "gone.txt" not in _run(clone.root, "ls-tree", "--name-only", copy.parked_tree)
    clone.git("worktree", "remove", "--force", str(tree.root))
    restored = parking.restore(clone.root, "wt-park", None, None)
    assert restored.path == tree.root
    assert (tree.root / "tracked.txt").read_text() == "two\n"
    assert (tree.root / "untracked.txt").read_text() == "new\n"
    assert not (tree.root / "gone.txt").exists()
    status = _run(tree.root, "status", "--porcelain=v1")
    assert "A  staged.txt" in status
    assert " M tracked.txt" in status
    assert "?? untracked.txt" in status
    assert tree.current_branch() == "feat/park"


def test_a_worktree_that_changed_after_it_was_parked_does_not_match_its_copy(
    tmp_path: Path,
) -> None:
    clone = _clone(tmp_path)
    tree = _worktree(clone, "wt-moving", "feat/moving")
    tree.write({"a.txt": "a\n"})
    reading = _read(clone, now=_later())
    found = reading.worktree("wt-moving")
    assert found is not None
    copy = parking.park(found, [], reading.now)
    tree.write({"a.txt": "changed\n"})
    assert not parking.matches(found, [], copy)


def test_an_edit_of_the_same_size_and_time_as_the_index_is_parked_and_comes_back(
    tmp_path: Path,
) -> None:
    clone = _clone(tmp_path)
    # A test can set a file's modification time and not its status-change time, so git
    # goes by the first alone here, as it does where both fall in one second.
    clone.git("config", "core.trustctime", "false")
    tree = _worktree(clone, "wt-same", "feat/same")
    held = int(time.time()) - DAY
    tracked = tree.root / "tracked.txt"
    tree.write({"tracked.txt": "one\n"})
    os.utime(tracked, (held, held))
    tree.git("add", "tracked.txt")
    tree.git("commit", "-q", "-m", "base")
    tree.write({"tracked.txt": "two\n"})
    os.utime(tracked, (held, held))
    index = Path(_run(tree.root, "rev-parse", "--path-format=absolute", "--git-path", "index"))
    os.utime(index, (held, held))
    later = _later()
    cleanup.record_listing(_read(clone, now=later))
    named = cleanup.run_named(
        clone.root,
        ["wt-same"],
        set_aside={},
        delete_branches=(),
        clearance=_clearance(clone),
        now=later,
    )
    assert [r.item for r in named.removed] == ["wt-same"]
    parking.restore(clone.root, "wt-same", None, None)
    assert tracked.read_text() == "two\n"


def test_a_worktree_git_cannot_check_against_its_copy_is_kept_with_gits_reason(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _clone(tmp_path)
    tree = _worktree(clone, "wt-unread", "feat/unread")
    tree.write({"draft.txt": "draft\n"})
    later = _later()
    cleanup.record_listing(_read(clone, now=later))
    _git_that_builds_no_tree_once_a_copy_is_parked(tmp_path / "bin", monkeypatch)
    named = cleanup.run_named(
        clone.root,
        ["wt-unread"],
        set_aside={},
        delete_branches=(),
        clearance=_clearance(clone),
        now=later,
    )
    assert [r.item for r in named.kept] == ["wt-unread"]
    assert named.kept[0].parked is not None
    assert "disk is full" in named.kept[0].why
    assert "changed" not in named.kept[0].why
    assert (tree.root / "draft.txt").read_text() == "draft\n"


def _git_that_builds_no_tree_once_a_copy_is_parked(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Put first on PATH a git that fails `write-tree` once a parked copy exists, so
    parking a worktree succeeds and checking it against its copy does not."""
    real = shutil.which("git")
    assert real is not None
    folder.mkdir()
    stand_in = folder / "git"
    stand_in.write_text(
        "#!/bin/sh\n"
        'case " $* " in\n'
        '*" write-tree "*)\n'
        f"  if [ -n \"$('{real}' for-each-ref refs/pkit/parked)\" ]; then\n"
        '    echo "fatal: the disk is full" >&2\n'
        "    exit 128\n"
        "  fi ;;\n"
        "esac\n"
        f"exec '{real}' \"$@\"\n"
    )
    stand_in.chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ.get('PATH', '')}")


def test_restore_refuses_a_taken_path_and_a_copy_it_cannot_find(tmp_path: Path) -> None:
    clone = _clone(tmp_path)
    with pytest.raises(parking.RestoreRefused, match="no parked copy"):
        parking.restore(clone.root, "nothing", None, None)


# ---- on the person's word (point 5) --------------------------------------------------------


def _clearance(clone: GitRepo) -> session_guard.Clearance:
    passage = session_guard.clear(clone.root, confirmed=False, interactive=False)
    assert isinstance(passage, session_guard.Clearance)
    return passage


def test_a_named_item_is_refused_without_a_listing_that_showed_it(tmp_path: Path) -> None:
    clone = _clone(tmp_path)
    _worktree(clone, "wt-named", "feat/named")
    named = cleanup.run_named(
        clone.root, ["wt-named"], set_aside={}, delete_branches=(), clearance=_clearance(clone)
    )
    assert named.refused and "no listing" in named.refused[0]
    assert (clone.root.parent / "wt-named").is_dir()


def test_a_named_worktree_is_parked_and_removed_and_its_branch_kept_unless_named(
    tmp_path: Path,
) -> None:
    clone = _clone(tmp_path)
    tree = _worktree(clone, "wt-word", "feat/word")
    tree.write({"draft.txt": "draft\n"})
    later = _later()
    cleanup.record_listing(_read(clone, now=later))
    named = cleanup.run_named(
        clone.root,
        ["wt-word"],
        set_aside={},
        delete_branches=(),
        clearance=_clearance(clone),
        now=later,
    )
    assert not named.refused and not named.kept
    assert not tree.root.exists()
    assert clone.git("rev-parse", "--verify", "refs/heads/feat/word").returncode == 0
    assert named.removed[0].parked is not None
    log = Path(_run(clone.root, "rev-parse", "--git-common-dir")) / cleanup.LOG
    assert '"route": "named"' in (clone.root / log).read_text()


def test_a_keep_holds_unless_set_aside_by_name_and_a_branch_goes_only_where_named(
    tmp_path: Path,
) -> None:
    clone = _clone(tmp_path)
    _worktree(clone, "wt-locked", "feat/locked")
    clone.git("worktree", "lock", str(clone.root.parent / "wt-locked"))
    later = _later()
    cleanup.record_listing(_read(clone, now=later))
    kept = cleanup.run_named(
        clone.root,
        ["wt-locked"],
        set_aside={},
        delete_branches=(),
        clearance=_clearance(clone),
        now=later,
    )
    assert kept.kept and kept.kept[0].why.startswith(usage.LOCKED)
    cleanup.record_listing(_read(clone, now=later))
    removed = cleanup.run_named(
        clone.root,
        ["wt-locked"],
        set_aside={"wt-locked": [usage.LOCKED]},
        delete_branches=("feat/locked",),
        clearance=_clearance(clone),
        now=later,
    )
    assert [r.item for r in removed.removed] == ["wt-locked"]
    assert removed.branches == ["feat/locked"]
    assert clone.git("rev-parse", "--verify", "refs/heads/feat/locked", check=False).returncode != 0


def test_a_keep_that_is_never_set_aside_is_refused(tmp_path: Path) -> None:
    clone = _clone(tmp_path)
    _worktree(clone, "wt-nested", "feat/nested")
    later = _later()
    cleanup.record_listing(_read(clone, now=later))
    named = cleanup.run_named(
        clone.root,
        ["wt-nested"],
        set_aside={"wt-nested": [usage.NESTED]},
        delete_branches=(),
        clearance=_clearance(clone),
        now=later,
    )
    assert named.refused and "never set aside" in named.refused[0]


def test_workspace_clean_binds_each_set_aside_to_the_item_before_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _clone(tmp_path)
    monkeypatch.chdir(clone.root)
    called: dict[str, object] = {}

    def run_named(
        start: Path, items: list[str], *, set_aside: dict[str, list[str]], **_: object
    ) -> cleanup.Named:
        called.update(items=items, set_aside=set_aside)
        return cleanup.Named()

    monkeypatch.setattr(cleanup, "run_named", run_named)
    runner = CliRunner()
    done = runner.invoke(
        main, ["workspace", "clean", "a", "--set-aside", "locked", "b", "--set-aside=large"]
    )
    assert done.exit_code == 0, done.output
    assert called == {"items": ["a", "b"], "set_aside": {"a": ["locked"], "b": ["large"]}}
    refused = runner.invoke(main, ["workspace", "clean", "--set-aside", "locked"])
    assert refused.exit_code == 2


# ---- unattended, on the standing consent (points 8 and 9) ---------------------------------

CONSENTING = "cleanup:\n  standing-consents:\n    finished-worktrees: true\n"


def _move_remote(clone: GitRepo, name: str) -> None:
    clone.commit(name, {f"{name}.txt": name})
    clone.git("push", "-q", "origin", "main")


def test_the_first_unattended_run_shows_the_words_and_removes_nothing(tmp_path: Path) -> None:
    clone = _clone(tmp_path, CONSENTING)
    tree = _worktree(clone, "wt-merged", "feat/merged")
    tree.commit("work", {"a.txt": "a\n"})
    clone.git("merge", "-q", "--ff-only", "feat/merged")
    clone.git("push", "-q", "origin", "main")
    first = cleanup.run_unattended(clone.root, now=_later())
    assert first.words and "Finished worktrees" in first.words[0]
    assert not first.removed_worktrees
    assert tree.root.is_dir()
    # The same commit read again arms nothing; a landing moves it, and the next run removes.
    again = cleanup.run_unattended(clone.root, now=_later())
    assert not again.removed_worktrees and not again.words
    _move_remote(clone, "landing")
    third = cleanup.run_unattended(clone.root, now=_later())
    assert [r.item for r in third.removed_worktrees] == ["wt-merged"]
    assert not tree.root.exists()
    assert clone.git("rev-parse", "--verify", "refs/heads/feat/merged").returncode == 0
    assert third.line().startswith("cleanup: removed 1 worktree")


def test_a_pause_stops_the_kind_and_a_resume_starts_it_again(tmp_path: Path) -> None:
    clone = _clone(tmp_path, CONSENTING)
    tree = _worktree(clone, "wt-paused", "feat/paused")
    tree.commit("work", {"a.txt": "a\n"})
    clone.git("merge", "-q", "--ff-only", "feat/paused")
    clone.git("push", "-q", "origin", "main")
    cleanup.run_unattended(clone.root, now=_later())
    _move_remote(clone, "landing")
    cleanup.pause(clone.root, [cleanup.FINISHED])
    stopped = cleanup.run_unattended(clone.root, now=_later())
    assert not stopped.removed_worktrees
    assert any("stopped" in line for line in stopped.said)
    cleanup.resume(clone.root, [cleanup.FINISHED])
    resumed = cleanup.run_unattended(clone.root, now=_later())
    assert [r.item for r in resumed.removed_worktrees] == ["wt-paused"]


def test_a_worktree_judged_past_the_bound_is_not_removed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _clone(tmp_path, CONSENTING)
    tree = _worktree(clone, "wt-slow", "feat/slow")
    tree.commit("work", {"a.txt": "a\n"})
    clone.git("merge", "-q", "--ff-only", "feat/slow")
    clone.git("push", "-q", "origin", "main")
    cleanup.run_unattended(clone.root, now=_later())
    _move_remote(clone, "landing")
    seconds = [0.0]
    judged = usage.Judge.worktree

    def slow(self: usage.Judge, judging: usage.Worktree) -> None:
        judged(self, judging)
        seconds[0] += cleanup.RUN_SECONDS + 1

    monkeypatch.setattr(usage.Judge, "worktree", slow)
    run = cleanup.run_unattended(clone.root, now=_later(), clock=lambda: seconds[0])
    assert not run.removed_worktrees
    assert tree.root.is_dir()


def test_without_a_consent_nothing_is_removed_and_the_run_still_measures(tmp_path: Path) -> None:
    clone = _clone(tmp_path)
    _worktree(clone, "wt-idle", "feat/idle")
    run = cleanup.run_unattended(clone.root, now=_later())
    assert not run.removed_worktrees and not run.words
    common = Path(_run(clone.root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    assert cleanup.read_usage(common) is not None


def test_a_mark_of_an_unknown_version_is_never_rewritten(tmp_path: Path) -> None:
    clone = _clone(tmp_path, CONSENTING)
    common = Path(_run(clone.root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    (common / cleanup.MARK).write_text('{"schema_version": 99}\n')
    run = cleanup.run_unattended(clone.root, now=_later())
    assert not run.words
    assert (common / cleanup.MARK).read_text() == '{"schema_version": 99}\n'


def test_a_held_lock_makes_the_run_remove_nothing(tmp_path: Path) -> None:
    clone = _clone(tmp_path, CONSENTING)
    common = Path(_run(clone.root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    (common / cleanup.LOCK).write_text(
        json.dumps({"pid": os.getpid(), "host": socket.gethostname(), "started": time.time()})
    )
    run = cleanup.run_unattended(clone.root, now=time.time())
    assert run.nothing_because == "another cleanup holds the clone's lock"


# ---- the warning (point 12) ----------------------------------------------------------------


def test_the_warning_lists_the_largest_items_past_the_limit() -> None:
    document = {
        "checkouts": {"wt-a": {"size": 3_000_000, "rebuildable": 1_000_000}},
        "lines": {
            "wt-a": {
                "name": "wt-a",
                "branch": "feat/a",
                "size": 3_000_000,
                "age_days": 20,
                "state": "pushed, up to date",
                "safe": True,
                "keeps": [],
            }
        },
        "entries": {},
    }
    lines = cleanup.warning_lines(document, 1_000_000, "1MB")
    assert "past the limit of 1MB" in lines[0]
    assert any("worktree 'wt-a' (branch 'feat/a', pushed, up to date)" in line for line in lines)
    assert cleanup.warning_lines(document, 10_000_000, "10MB") == []


def test_parse_size_reads_the_limit_in_powers_of_a_thousand() -> None:
    assert usage.parse_size("5GB") == 5 * 10**9
    assert usage.parse_size("1.5 MB") == 1_500_000
    assert usage.parse_size("five") is None


# ---- the commands ----------------------------------------------------------------------------


def test_workspace_usage_and_clean_with_no_items_remove_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _clone(tmp_path)
    tree = _worktree(clone, "wt-cli", "feat/cli")
    monkeypatch.chdir(clone.root)
    runner = CliRunner()
    shown = runner.invoke(main, ["workspace", "usage", "--json"])
    assert shown.exit_code == 0, shown.output
    document = json.loads(shown.output)
    assert [w["item"] for w in document["worktrees"]] == ["wt-cli"]
    listed = runner.invoke(main, ["workspace", "clean"])
    assert listed.exit_code == 0, listed.output
    assert "Nothing was removed" in listed.output
    assert tree.root.is_dir()


def test_workspace_pause_refuses_a_kind_it_does_not_know(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _clone(tmp_path)
    monkeypatch.chdir(clone.root)
    done = CliRunner().invoke(main, ["workspace", "pause", "everything"])
    assert done.exit_code == 2
