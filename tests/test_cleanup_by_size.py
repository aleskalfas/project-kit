"""What the clone's cleanup removes past the project's size limit (COR-084 point 3; ADR-127
point 3).

Each test builds a clone as `tests/test_cleanup_by_default.py` does, with a small limit on
its default branch, and worktrees whose files pass it. What was made first is what was
untouched longest, and a run's `now` ages everything alike.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from project_kit import merged_heads
from project_kit import workspace_cleanup as cleanup
from project_kit import workspace_usage as usage
from project_kit import worktree_parking as parking
from tests.adopter_repo import GitRepo
from tests.test_cleanup_by_default import _arm, _project, _tree
from tests.test_workspace_cleanup import CONFIG, DAY, _move_remote, _read

HOUR = 3600
KB = 1000
TAG = "Signature: 8a477f597d28d172789f06886806bc55\n"


@pytest.fixture(autouse=True)
def no_running_programs(monkeypatch: pytest.MonkeyPatch) -> None:
    """No running program works in any test worktree; the machine's own are not read."""
    monkeypatch.setattr(usage, "running_folders", lambda: frozenset())


def _limit(size: str, *consents: str) -> str:
    """A configuration whose size limit is `size`, with an entry for each consent given."""
    entries = "".join(f"    {entry}\n" for entry in consents)
    held = f"  standing-consents:\n{entries}" if entries else ""
    return f"cleanup:\n  space-limit: {size}\n{held}"


def _sized(
    clone: GitRepo, name: str, *, work: int = 0, rebuilt: int = 0, at: Path | None = None
) -> GitRepo:
    """An unfinished worktree with `work` kB of uncommitted files, and `rebuilt` kB in a
    Python environment, tagged and ignored as uv makes one."""
    tree = _tree(clone, name, f"feat/{name or 'elsewhere'}", at=at)
    if work:
        tree.write({"draft.bin": "x" * work * KB})
    if rebuilt:
        tree.write(
            {
                ".venv/.gitignore": "*\n",
                ".venv/CACHEDIR.TAG": TAG,
                ".venv/lib/big.bin": "x" * rebuilt * KB,
            }
        )
    return tree


def _armed(tmp_path: Path, config: str) -> GitRepo:
    """A clone with `config`, its words shown and a change landed since."""
    clone = _project(tmp_path, config)
    _arm(clone)
    return clone


def _run_after(clone: GitRepo, seconds: float) -> cleanup.Run:
    """An unattended run `seconds` from now."""
    return cleanup.run_unattended(clone.root, now=time.time() + seconds)


def _gone(run: cleanup.Run) -> list[str]:
    return [removed.item for removed in run.removed_worktrees]


def _environment(tree: GitRepo) -> bool:
    """Whether the worktree still holds its Python environment."""
    return (tree.root / ".venv" / "lib").exists()


# ---- what goes, and in which order ---------------------------------------------------------


def test_past_the_limit_the_rebuilt_folders_go_and_no_worktree_where_that_is_enough(
    tmp_path: Path,
) -> None:
    clone = _armed(tmp_path, _limit("900KB"))
    trees = [_sized(clone, name, work=200, rebuilt=400) for name in ("wt-a", "wt-b")]
    run = _run_after(clone, 2 * DAY)
    assert [_environment(tree) for tree in trees] == [False, False]
    assert _gone(run) == []
    assert (trees[0].root / "draft.bin").is_file()
    assert "deleted rebuilt folders of 2 worktrees" in run.line()


def test_then_the_longest_untouched_worktrees_go_parked_until_the_clone_is_under_the_limit(
    tmp_path: Path,
) -> None:
    clone = _armed(tmp_path, _limit("700KB"))
    trees = [_sized(clone, f"wt-{n}", work=300, rebuilt=100) for n in (1, 2, 3, 4)]
    run = _run_after(clone, 2 * DAY)
    assert _gone(run) == ["wt-1", "wt-2"]
    assert "went sooner, past the size limit of 700KB: wt-1, wt-2" in run.said
    assert not any(_environment(tree) for tree in trees)
    parking.restore(clone.root, "wt-1", None, None)
    assert (trees[0].root / "draft.bin").stat().st_size == 300 * KB


def test_under_the_limit_nothing_goes_before_its_time(tmp_path: Path) -> None:
    clone = _armed(tmp_path, _limit("2MB"))
    tree = _sized(clone, "wt-a", work=300, rebuilt=300)
    assert _gone(_run_after(clone, 2 * DAY)) == [] and _environment(tree)
    # The same clone past a lower limit loses them, so size alone decided.
    clone.commit("lower", {CONFIG: _limit("200KB")})
    clone.git("push", "-q", "origin", "main")
    _run_after(clone, 2 * DAY)
    _move_remote(clone, "landing-two")
    assert _gone(_run_after(clone, 2 * DAY)) == ["wt-a"]


def test_nothing_touched_within_a_day_goes_by_size(tmp_path: Path) -> None:
    clone = _armed(tmp_path, _limit("100KB"))
    tree = _sized(clone, "wt-a", work=300, rebuilt=300)
    assert _gone(_run_after(clone, 23 * HOUR)) == [] and _environment(tree)
    assert _gone(_run_after(clone, 25 * HOUR)) == ["wt-a"]


def test_deleting_the_rebuilt_folders_resets_no_clock(tmp_path: Path) -> None:
    clone = _armed(tmp_path, _limit("400KB"))
    tree = _sized(clone, "wt-a", work=100, rebuilt=600)
    before = _read(clone).worktree("wt-a")
    assert before is not None and before.latest is not None
    time.sleep(2.1)
    _run_after(clone, 2 * DAY)
    assert not _environment(tree)
    # Seven days after its last touch, not after the deletion two seconds later.
    run = cleanup.run_unattended(clone.root, now=before.latest + 7 * DAY + 1)
    assert _gone(run) == ["wt-a"]


def test_a_change_after_the_deletion_starts_the_clock_again(tmp_path: Path) -> None:
    clone = _armed(tmp_path, _limit("400KB"))
    tree = _sized(clone, "wt-a", work=100, rebuilt=600)
    _run_after(clone, 2 * DAY)
    assert not _environment(tree)
    before = _read(clone).worktree("wt-a")
    time.sleep(1.1)
    (tree.root / "draft.bin").unlink()
    after = _read(clone).worktree("wt-a")
    assert before is not None and after is not None
    assert (after.latest or 0) - (before.latest or 0) >= 1


# ---- what stays ----------------------------------------------------------------------------


def test_a_held_worktree_loses_its_rebuilt_folders_alone_and_a_locked_one_nothing(
    tmp_path: Path,
) -> None:
    clone = _armed(tmp_path, _limit("100KB"))
    with (clone.root / ".git" / "info" / "exclude").open("a") as exclude:
        exclude.write("secret.env\n")
    held = _sized(clone, "wt-held", work=300, rebuilt=300)
    held.write({"secret.env": "TOKEN=1\n"})
    locked = _sized(clone, "wt-locked", work=300, rebuilt=300)
    clone.git("worktree", "lock", str(locked.root))
    assert _gone(_run_after(clone, 2 * DAY)) == []
    assert not _environment(held) and (held.root / "secret.env").is_file()
    assert _environment(locked)


def test_a_worktree_a_program_runs_in_keeps_its_rebuilt_folders(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _armed(tmp_path, _limit("100KB"))
    used = _sized(clone, "wt-used", work=300, rebuilt=300)
    idle = _sized(clone, "wt-idle", rebuilt=300)
    working = frozenset({str(used.root.resolve())})
    monkeypatch.setattr(usage, "running_folders", lambda: working)
    _run_after(clone, 2 * DAY)
    assert _environment(used) and not _environment(idle)


def test_a_rebuilt_folder_keeps_what_no_tool_rebuilds(tmp_path: Path) -> None:
    clone = _armed(tmp_path, _limit("100KB"))
    clone.commit("a tracked file", {"cache/kept.txt": "kept\n"})
    clone.commit("ignored since", {".gitignore": "cache/\n"})
    tree = _sized(clone, "wt-a", rebuilt=300)
    tree.write({"cache/CACHEDIR.TAG": TAG, "cache/blob.bin": "x" * 300 * KB})
    tree.write({"tool/CACHEDIR.TAG": TAG, "tool/.gitignore": "*\n"})
    GitRepo.init(tree.root / "tool" / "src").commit("made here", {"t.txt": "t\n"})
    _run_after(clone, 2 * DAY)
    assert not _environment(tree) and not (tree.root / "cache" / "blob.bin").exists()
    assert (tree.root / "cache" / "kept.txt").is_file()
    assert (tree.root / "tool" / "src" / "t.txt").is_file()
    assert tree.git("status", "--porcelain").stdout == ""


def test_where_removing_every_worktree_would_not_be_enough_none_goes_and_the_run_warns(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _armed(tmp_path, _limit("400KB"))
    _sized(clone, "wt-old", work=300, rebuilt=200)
    busy = _sized(clone, "wt-busy", work=600)
    # Touched five hours before the run, where the other was untouched for two days.
    judged = usage.Judge.worktree

    def touched(self: usage.Judge, tree: usage.Worktree) -> None:
        judged(self, tree)
        if tree.name == "wt-busy":
            tree.latest = self.reading.now - 5 * HOUR

    monkeypatch.setattr(usage.Judge, "worktree", touched)
    run = _run_after(clone, 2 * DAY)
    assert any("so none of them was removed" in line for line in run.warning)
    assert _gone(run) == [] and busy.root.is_dir()


def test_the_count_leaves_out_what_size_can_never_remove(tmp_path: Path) -> None:
    clone = _armed(tmp_path, _limit("700KB", "finished-worktrees: false"))
    clone.write({".agent-workspace/output.bin": "x" * 900 * KB})
    _sized(clone, "", work=900, at=tmp_path / "release-1.x")
    done = _sized(clone, "wt-done", work=900)
    assert merged_heads.record(clone.root, "feat/wt-done", done.head()) is None
    locked = _sized(clone, "wt-locked", work=900)
    clone.git("worktree", "lock", str(locked.root))
    _sized(clone, "wt-a", work=400)
    assert _gone(_run_after(clone, 2 * DAY)) == []
    # What may go passes the limit once a second such worktree stands.
    _sized(clone, "wt-b", work=400)
    assert _gone(_run_after(clone, 2 * DAY)) == ["wt-a"]


# ---- the limit that removes ----------------------------------------------------------------


def test_the_limit_that_removes_is_the_default_branchs(tmp_path: Path) -> None:
    clone = _armed(tmp_path, _limit("400KB"))
    _sized(clone, "wt-a", work=600)
    # A working tree's higher limit spares nothing, and its lower one takes nothing.
    clone.write({CONFIG: _limit("9GB")})
    assert _gone(_run_after(clone, 2 * DAY)) == ["wt-a"]
    _sized(clone, "wt-b", work=300)
    clone.write({CONFIG: _limit("1KB")})
    run = _run_after(clone, 2 * DAY)
    assert _gone(run) == [] and any("past the limit of 1KB" in line for line in run.warning)


def test_a_limit_that_cannot_be_read_removes_nothing_by_size(tmp_path: Path) -> None:
    clone = _armed(tmp_path, _limit("lots"))
    tree = _sized(clone, "wt-a", work=300, rebuilt=300)
    run = _run_after(clone, 2 * DAY)
    assert any("nothing goes by size" in line for line in run.said)
    assert _gone(run) == [] and _environment(tree)
    # Its age still takes it.
    assert _gone(_run_after(clone, 8 * DAY)) == ["wt-a"]


def test_the_words_state_the_limit_and_show_again_for_a_lower_one(tmp_path: Path) -> None:
    clone = _project(tmp_path, _limit("800KB"))
    shown = " ".join(cleanup.run_unattended(clone.root).words)
    assert "800KB" in shown
    _sized(clone, "wt-a", work=600)

    def land(limit: str) -> cleanup.Run:
        clone.commit(f"limit {limit}", {CONFIG: _limit(limit)})
        clone.git("push", "-q", "origin", "main")
        return _run_after(clone, 2 * DAY)

    assert land("900KB").words == []
    lowered = land("300KB")
    assert len(lowered.words) == 1 and "300KB" in lowered.words[0]
    assert _gone(lowered) == []
    _move_remote(clone, "landing-two")
    assert _gone(_run_after(clone, 2 * DAY)) == ["wt-a"]


# ---- measured within the last hour ---------------------------------------------------------


def _slow_clock(monkeypatch: pytest.MonkeyPatch, seconds_for: dict[str, float]) -> list[float]:
    """A run's clock, moved only by judging a worktree, by the seconds given for it."""
    seconds = [0.0]
    judged = usage.Judge.worktree

    def slow(self: usage.Judge, tree: usage.Worktree) -> None:
        known = tree.name in self.reading.measured
        judged(self, tree)
        if not known:
            seconds[0] += seconds_for.get(tree.name, 0.0)

    monkeypatch.setattr(usage.Judge, "worktree", slow)
    return seconds


def test_nothing_goes_by_size_before_each_worktree_was_measured_within_the_hour(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _armed(tmp_path, _limit("500KB"))
    trees = [_sized(clone, f"wt-{n}", work=300, rebuilt=300) for n in (1, 2, 3)]
    start = time.time() + 2 * DAY
    seconds = _slow_clock(monkeypatch, {"wt-1": 20.0, "wt-2": 41.0, "wt-3": 31.0})

    def run_at(moment: float) -> cleanup.Run:
        seconds[0] = 0.0
        return cleanup.run_unattended(clone.root, now=moment, clock=lambda: seconds[0])

    # The first run's time ends before the third worktree is measured.
    first = run_at(start)
    assert all(_environment(tree) for tree in trees)
    assert any("not measured within the last hour" in line for line in first.said)
    # The second measures the third, and by then the others' measures are too old.
    run_at(start + 2 * HOUR)
    assert all(_environment(tree) for tree in trees[:2])
    # Within the hour, a run rests on what the run before it measured.
    run_at(start + 2 * HOUR + 60)
    assert not all(_environment(tree) for tree in trees)


def test_a_worktree_that_merged_since_it_was_measured_costs_no_other_its_place(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _armed(tmp_path, _limit("500KB", "finished-worktrees: false"))
    _sized(clone, "wt-old", work=300)
    landed = _sized(clone, "wt-landed", work=400)
    common = clone.root / ".git"
    start = time.time() + 2 * DAY
    reading = _read(clone, now=start - 60)
    cleanup.measure(reading)
    assert merged_heads.record(clone.root, "feat/wt-landed", landed.head()) is None
    # Judging the first takes the run past its half, so the second is still to be judged.
    takes = {"wt-old": 31.0}
    seconds = _slow_clock(monkeypatch, takes)
    run = cleanup.run_unattended(clone.root, now=start, clock=lambda: seconds[0])
    assert _gone(run) == []
    measured = json.loads((common / cleanup.USAGE).read_text())["checkouts"]
    assert sorted(measured) == [".", "wt-landed", "wt-old"]
    # With no merge recorded, the two pass the limit together, and the older one goes.
    merged_heads.delete(clone.root, "feat/wt-landed", landed.head())
    takes.clear()
    seconds[0] = 0.0
    run = cleanup.run_unattended(clone.root, now=start + 60, clock=lambda: seconds[0])
    assert _gone(run) == ["wt-old"]
