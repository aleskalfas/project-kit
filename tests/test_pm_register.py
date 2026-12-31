"""The register of a clone's runs (`_lib/register`; ADR-100 points 5 to 8, ADR-106,
ADR-125 points 1 to 3; #4107): what it counts, what it holds, and its files."""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.fake_register import BOOT, Backbone, capability, files

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from _lib import processes, register, register_entries, register_files  # noqa: E402

OWN = os.getpid()
R1, R2 = 1001, 1002
ENDED, CANNOT_TELL = "ended", "cannot-tell"


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    return register.folder_of(capability(tmp_path / "clone"))


@pytest.fixture
def backbone() -> Backbone:
    return Backbone()


def _enter(folder: Path, backbone: Backbone, wanted: int = 2, **options: Any) -> Any:
    given = {"cap": None, "pace": 4, **options}
    return register.enter_run(folder, "the review of #1", wanted=wanted, run=backbone, **given)


def _helper(folder: Path, backbone: Backbone, share: int = 1, pace: int | None = 4) -> Any:
    session = processes.session(run=backbone)
    entry, _ = register.enter_helper(
        folder, "the lead's helper", share=share, pace=pace, session=session, run=backbone
    )
    return entry


def _killed(entered: Any) -> None:
    """The run ends with its entry left as it stands, as a killed command leaves it: the
    system lets its lock go, and it removes nothing."""
    os.close(entered.run.lock)


def _count(folder: Path, backbone: Backbone) -> Any:
    return register.count(folder, run=backbone)


# ---- entries while a run runs ----------------------------------------------------------


def test_a_run_holds_the_slots_it_has_going_and_leaves_no_entry(
    folder: Path, backbone: Backbone
) -> None:
    with _enter(folder, backbone, wanted=3, cap=2).run as run:
        assert _count(folder, backbone).taken == 2
        run.started("critic", R1)
        run.started("architect", R2)
        run.ended(R1)
        run.done()
        assert _count(folder, backbone).taken == 2, "a third reviewer waits to start"
        run.started("critic", 1003)
        run.ended(R2)
        run.done()
        assert _count(folder, backbone).taken == 1
        run.ended(1003)
        run.done()
        assert _count(folder, backbone).taken == 0
    assert files(folder) == []


def test_a_retried_start_lowers_no_slot(folder: Path, backbone: Backbone) -> None:
    with _enter(folder, backbone, wanted=1).run as run:
        run.started("fixer", R1)
        run.ended(R1)
        run.started("fixer", R2)
        assert _count(folder, backbone).taken == 1
        run.ended(R2)


def test_a_run_takes_no_more_than_the_pace_leaves_free_nor_than_its_cap(
    folder: Path, backbone: Backbone
) -> None:
    with _enter(folder, backbone, wanted=3, pace=4).run as first:
        assert first.slots == 3
        with _enter(folder, backbone, wanted=3, pace=4).run as second:
            assert second.slots == 1
            with pytest.raises(register.Full) as full:
                _enter(folder, backbone, pace=4)
            assert full.value.count.taken == 4
        with _enter(folder, backbone, wanted=3, pace=None).run as unbound:
            assert unbound.slots == 3


def test_an_entry_whose_processes_ended_counts_nothing_and_is_removed(
    folder: Path, backbone: Backbone
) -> None:
    entered = _enter(folder, backbone)
    _killed(entered)
    backbone.states[OWN] = ENDED
    assert _count(folder, backbone).taken == 0
    assert files(folder) == []


def test_a_killed_commands_entry_holds_a_slot_for_each_reviewer_still_running(
    folder: Path, backbone: Backbone
) -> None:
    entered = _enter(folder, backbone, wanted=3)
    entered.run.started("critic", R1)
    entered.run.started("architect", R2)
    _killed(entered)
    backbone.states |= {OWN: ENDED, R1: ENDED}
    counted = _count(folder, backbone)
    assert (counted.taken, counted.holds) == (1, ())


# ---- a run's lock (ADR-125 points 1 and 2) ----------------------------------------------


def test_a_run_no_reading_tells_of_goes_on_by_its_lock(folder: Path, backbone: Backbone) -> None:
    with _enter(folder, backbone, wanted=3).run as run:
        run.started("critic", R1)
        backbone.states |= {OWN: CANNOT_TELL, R1: CANNOT_TELL}
        counted = _count(folder, backbone)
        assert (counted.taken, counted.holds) == (3, ())


def test_a_killed_run_no_reading_tells_of_is_removed_by_its_free_lock(
    folder: Path, backbone: Backbone
) -> None:
    entered = _enter(folder, backbone)
    entered.run.started("critic", R1)
    _killed(entered)
    backbone.states |= {OWN: CANNOT_TELL, R1: CANNOT_TELL}
    assert _count(folder, backbone).taken == 0
    assert files(folder) == []


def test_an_entry_with_no_names_is_told_by_its_lock_alone(folder: Path, backbone: Backbone) -> None:
    backbone.all_nameless = True
    entered = _enter(folder, backbone)
    entered.run.started("critic", R1)
    assert _count(folder, backbone).holds == ()
    assert _count(folder, backbone).taken == 2
    _killed(entered)
    assert _count(folder, backbone).taken == 0


def test_a_process_seen_running_beside_a_free_lock_keeps_its_slot(
    folder: Path, backbone: Backbone
) -> None:
    entered = _enter(folder, backbone, wanted=3)
    entered.run.started("critic", R1)
    entered.run.started("architect", R2)
    _killed(entered)
    backbone.states |= {OWN: CANNOT_TELL, R2: CANNOT_TELL}
    counted = _count(folder, backbone)
    assert (counted.taken, counted.holds) == (1, ())


@pytest.mark.parametrize("case", ["missing", "another boot", "no boot", "a folder in its place"])
def test_a_lock_that_does_not_tell_makes_a_hold(
    folder: Path, backbone: Backbone, case: str
) -> None:
    entered = _enter(folder, backbone)
    entered.run.started("critic", R1)
    _killed(entered)
    backbone.states |= {OWN: CANNOT_TELL, R1: CANNOT_TELL}
    (lock,) = folder.glob("run-*-lock.json")
    if case in ("missing", "a folder in its place"):
        lock.unlink()
    if case == "a folder in its place":
        lock.mkdir()
    backbone.boot = {"another boot": "test-boot:2", "no boot": None}.get(case, BOOT)
    counted = _count(folder, backbone)
    (hold,) = counted.holds
    assert (hold.slots, counted.taken) == (2, 2)
    assert [process.pid for process, _ in hold.untold] == [OWN, R1]
    assert all("cannot-tell" in why for _, why in hold.untold)
    if case == "missing":
        assert not lock.exists(), "a count makes no lock"


def test_a_lock_with_no_entry_is_removed_once_it_is_free(folder: Path, backbone: Backbone) -> None:
    entered = _enter(folder, backbone)
    (entry,) = [p for p in folder.glob("run-*.json") if "lock" not in p.name]
    entry.unlink()
    assert _count(folder, backbone).taken == 0
    assert len(files(folder)) == 1, "a run still holds it"
    _killed(entered)
    _count(folder, backbone)
    assert files(folder) == []


# ---- holds (ADR-106) -------------------------------------------------------------------


def _hold(folder: Path, backbone: Backbone) -> None:
    entered = _enter(folder, backbone, wanted=2)
    _killed(entered)
    backbone.states[OWN] = CANNOT_TELL
    backbone.boot = "test-boot:2"


def test_a_hold_comes_free_by_a_later_reading(folder: Path, backbone: Backbone) -> None:
    _hold(folder, backbone)
    assert len(_count(folder, backbone).holds) == 1
    backbone.states[OWN] = ENDED
    assert _count(folder, backbone).taken == 0


def test_a_hold_comes_free_once_its_entry_is_removed(folder: Path, backbone: Backbone) -> None:
    _hold(folder, backbone)
    (entry,) = [p for p in folder.glob("run-*.json") if "lock" not in p.name]
    entry.unlink()
    assert _count(folder, backbone).taken == 0
    assert files(folder) == []


# ---- a helper's entry (ADR-100 point 8, ADR-125 point 3) ---------------------------------


def test_a_helpers_share_is_held_whole_and_its_runs_count_within_it(
    folder: Path, backbone: Backbone
) -> None:
    backbone.found = True
    helper = _helper(folder, backbone, share=1, pace=1)
    assert _count(folder, backbone).taken == 1
    with pytest.raises(register.Full):
        _helper(folder, backbone, share=1, pace=1)
    entered = _enter(folder, backbone, pace=1, helper=helper.name)
    with entered.run as run:
        assert (run.slots, entered.helper) == (1, helper)
        assert _count(folder, backbone).taken == 1
        with pytest.raises(register.Full) as full:
            _enter(folder, backbone, pace=4, helper=helper.name)
        assert full.value.helper == helper


def test_a_run_that_outlives_its_helpers_entry_counts_against_the_pace(
    folder: Path, backbone: Backbone
) -> None:
    helper = _helper(folder, backbone, share=2)
    with _enter(folder, backbone, helper=helper.name).run:
        assert register.end_helper(folder, helper.name)
        assert _count(folder, backbone).taken == 2
    assert not register.end_helper(folder, helper.name)


def test_a_run_passed_a_dead_helpers_entry_counts_against_the_pace(
    folder: Path, backbone: Backbone
) -> None:
    backbone.found = True
    helper = _helper(folder, backbone, share=1)
    backbone.states[7] = ENDED
    entered = _enter(folder, backbone, pace=2, helper=helper.name)
    with entered.run:
        assert entered.helper is None
        assert _count(folder, backbone).taken == 2


def test_a_helper_with_no_name_for_its_session_is_a_hold_a_review_runs_within(
    folder: Path, backbone: Backbone
) -> None:
    backbone.found, backbone.process = True, None
    backbone.process_why = "the command does not descend from it"
    helper = _helper(folder, backbone, share=2)
    (hold,) = _count(folder, backbone).holds
    assert (hold.entry, hold.slots) == (helper, 2)
    assert "does not descend" in hold.untold[0][1]
    with _enter(folder, backbone, wanted=3, helper=helper.name).run as run:
        assert run.slots == 2
        assert _count(folder, backbone).taken == 2


# ---- two commands at once ---------------------------------------------------------------


def test_of_two_commands_at_the_last_slot_one_starts(folder: Path, backbone: Backbone) -> None:
    started: list[Any] = []
    refused: list[register.Full] = []
    together = threading.Barrier(2)

    def one() -> None:
        together.wait()
        try:
            started.append(_enter(folder, backbone, wanted=1, pace=1))
        except register.Full as full:
            refused.append(full)

    threads = [threading.Thread(target=one) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert (len(started), len(refused)) == (1, 1)
    started[0].run.leave()


def test_the_drift_commands_entry_counts_nothing_and_is_refused_nothing(
    folder: Path, backbone: Backbone
) -> None:
    with _enter(folder, backbone, wanted=1, pace=1).run:
        entered = register.enter_uncounted(folder, "a drift run", wanted=3, cap=2, run=backbone)
        with entered.run as run:
            assert run.slots == 2
            assert ("recorded-process", "read") not in backbone.calls
            assert _count(folder, backbone).taken == 3


# ---- the files (ADR-100 point 5) --------------------------------------------------------


def _outside(tmp_path: Path) -> Path:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "kept.txt").write_text("a person's", encoding="utf-8")
    return outside


@contextlib.contextmanager
def _unchanged(outside: Path) -> Iterator[None]:
    before = {p.name: p.read_bytes() for p in outside.iterdir()}
    yield
    assert {p.name: p.read_bytes() for p in outside.iterdir()} == before


@pytest.mark.parametrize("above", [0, 1, 2, 3, 4])
def test_a_link_at_the_folder_or_above_it_leads_nothing_outside(
    folder: Path, backbone: Backbone, tmp_path: Path, above: int
) -> None:
    outside = _outside(tmp_path)
    at = folder if above == 0 else folder.parents[above - 1]
    if at.is_dir():
        at.rename(tmp_path / "moved")
    at.parent.mkdir(parents=True, exist_ok=True)
    at.symlink_to(outside)
    with _unchanged(outside):
        for act in (
            lambda: _enter(folder, backbone),
            lambda: _helper(folder, backbone),
            lambda: _count(folder, backbone),
            lambda: register.end_helper(folder, "helper-000000000000"),
        ):
            with pytest.raises(register_files.Unsafe):
                act()


def test_a_link_at_the_registers_lock_is_neither_made_nor_taken(
    folder: Path, backbone: Backbone, tmp_path: Path
) -> None:
    outside = _outside(tmp_path)
    folder.mkdir(parents=True)
    for target in (outside / "kept.txt", outside / "made.txt"):
        link = folder / "register-lock.json"
        link.unlink(missing_ok=True)
        link.symlink_to(target)
        with _unchanged(outside), pytest.raises(register_files.Unsafe):
            _enter(folder, backbone)


def test_a_write_replaces_an_entry_and_follows_no_link_at_its_place(
    folder: Path, backbone: Backbone, tmp_path: Path
) -> None:
    outside = _outside(tmp_path)
    entered = _enter(folder, backbone)
    (entry,) = [p for p in folder.glob("run-*.json") if "lock" not in p.name]
    os.link(entry, outside / "hard.json")
    with _unchanged(outside):
        entered.run.started("critic", R1)
    entry.unlink()
    entry.symlink_to(outside / "kept.txt")
    with _unchanged(outside):
        entered.run.ended(R1)
        assert not entry.is_symlink()
        entered.run.leave()


def test_a_link_at_a_helpers_entry_is_not_removed_and_leads_nothing_outside(
    folder: Path, backbone: Backbone, tmp_path: Path
) -> None:
    outside = _outside(tmp_path)
    helper = _helper(folder, backbone)
    entry = folder / f"{helper.name}.json"
    entry.unlink()
    entry.symlink_to(outside / "kept.txt")
    with _unchanged(outside), pytest.raises(register_files.Unsafe, match=helper.name):
        register.end_helper(folder, helper.name)
    assert entry.is_symlink()


def test_a_named_pipe_at_the_registers_lock_hangs_nothing(folder: Path, backbone: Backbone) -> None:
    folder.mkdir(parents=True)
    os.mkfifo(folder / "register-lock.json")
    with pytest.raises(register_files.Unsafe, match="register-lock"):
        _enter(folder, backbone)


@pytest.mark.parametrize("kind", ["pipe", "link", "folder", "text", "another version"])
def test_an_entry_that_cannot_be_read_holds_every_slot_and_says_nothing_of_it(
    folder: Path, backbone: Backbone, tmp_path: Path, kind: str
) -> None:
    folder.mkdir(parents=True)
    entry = folder / "run-0123456789ab.json"
    if kind == "pipe":
        os.mkfifo(entry)
    elif kind == "link":
        entry.symlink_to(_outside(tmp_path) / "kept.txt")
    elif kind == "folder":
        entry.mkdir()
    else:
        held = "a secret" if kind == "text" else '{"schema_version": 2, "what": "a secret"}'
        entry.write_text(held, encoding="utf-8")
    counted = _count(folder, backbone)
    assert (counted.free(4), counted.free(None)) == (0, 0)
    (said,) = counted.unreadable
    assert str(entry) in said
    assert "secret" not in said and "person" not in said
    with pytest.raises(register.Full):
        _enter(folder, backbone, pace=None)


def test_two_commands_that_make_the_registers_lock_hold_one(folder: Path) -> None:
    held: list[int] = []
    most: list[int] = []
    together = threading.Barrier(4)

    def one() -> None:
        together.wait()
        with register_files.locked(folder, register_entries.REGISTER_LOCK, create=True):
            held.append(1)
            most.append(len(held))
            time.sleep(0.02)
            held.pop()

    threads = [threading.Thread(target=one) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert most == [1, 1, 1, 1]


def test_a_count_where_there_is_no_folder_makes_none(folder: Path, backbone: Backbone) -> None:
    assert _count(folder, backbone).taken == 0
    assert not folder.exists()


def test_every_file_of_the_register_is_kept_out_of_version_control(
    folder: Path, backbone: Backbone
) -> None:
    """`runtime_ignore` names the folder's `.json` files."""
    helper = _helper(folder, backbone)
    with _enter(folder, backbone).run as run:
        run.started("critic", R1)
        there = [p.name for p in folder.iterdir()]
        assert len(there) == 4 and helper.name + ".json" in there
        assert all(name.endswith(".json") for name in there)


# ---- with the backbone's own readings, and processes that are killed --------------------

RUN = """
import subprocess, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from _lib import register
entered = register.enter_run(Path(sys.argv[2]), "a review", wanted=2, cap=None, pace=4)
reviewers = [
    subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(120)"], pass_fds=(entered.run.lock,)
    )
    for _ in range(2)
]
for reviewer in reviewers:
    entered.run.started("a reviewer", reviewer.pid)
print(*(r.pid for r in reviewers), flush=True)
time.sleep(120)
"""


@pytest.fixture
def clone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The register's folder in a project of the test's own, which a real `pkit` reads."""
    root = tmp_path / "clone"
    folder = register.folder_of(capability(root))
    (root / ".pkit" / "manifest.yaml").write_text(
        "backbone_version: 0.0.0\ncomponents: []\n", encoding="utf-8"
    )
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(
        ["git", "-C", str(root), "remote", "add", "origin", "https://github.com/o/r"], check=True
    )
    monkeypatch.chdir(root)
    return folder


@pytest.mark.process("a killed process, its reviewers and its lock are what the test is about")
def test_a_killed_command_leaves_a_slot_for_each_reviewer_that_goes_on(clone: Path) -> None:
    """The whole path: the backbone names and reads the processes, and the run's lock is
    passed to what it starts."""
    argv = [sys.executable, "-c", RUN, str(SCRIPTS), str(clone)]
    with subprocess.Popen(argv, stdout=subprocess.PIPE, text=True) as command:
        assert command.stdout is not None
        reviewers = [int(pid) for pid in command.stdout.readline().split()]
        try:
            assert len(reviewers) == 2
            assert register.count(clone).taken == 2
            os.kill(reviewers.pop(), signal.SIGKILL)
            command.kill()
            command.wait()
            counted = register.count(clone)
            readable = json.loads(_entry(clone))["command"]["name"] is not None
            # Where no process has a name, as in a plain Linux container, the run's lock
            # tells of the run as a whole.
            assert (counted.taken, counted.holds) == (1 if readable else 2, ())
            (lock,) = clone.glob("run-*-lock.json")
            with lock.open("rb") as tried, pytest.raises(BlockingIOError):
                fcntl.flock(tried, fcntl.LOCK_EX | fcntl.LOCK_NB)
            os.kill(reviewers.pop(), signal.SIGKILL)
            deadline = time.monotonic() + 10
            while register.count(clone).taken and time.monotonic() < deadline:
                time.sleep(0.1)
        finally:
            command.kill()
            for pid in reviewers:
                os.kill(pid, signal.SIGKILL)
    assert files(clone) == []


def _entry(folder: Path) -> str:
    (entry,) = [p for p in folder.glob("run-*.json") if "lock" not in p.name]
    return entry.read_text(encoding="utf-8")
