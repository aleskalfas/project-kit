"""Ending what is left of a working run, and saying whether nothing is
(`_sandbox_processes.py`, ADR-073 point 1).

The system's processes are made up, as files laid out as Linux shows them, so the reading
is tested on every platform. One test ends a real process, where the system is Linux.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from tests.adapter_modules import adapter_module

processes = adapter_module("_sandbox_processes")

RUN = "20260101-abc"
STARTED = 500


@dataclass
class Machine:
    """A made-up `/proc`, and the processes ended in it."""

    proc: Path
    folder: Path
    clone: Path
    ended: list[int] = field(default_factory=list[int])
    immortal: set[int] = field(default_factory=set[int])

    def process(
        self,
        pid: int,
        parent: int = 1,
        *,
        start: int = STARTED + 1,
        env: str = "",
        words: str = "a-program",
        mounts: str = "",
        nested: bool = False,
        state: str = "S",
    ) -> Path:
        folder = self.proc / str(pid)
        folder.mkdir()
        fields = [state, str(parent), *["0"] * 17, str(start), "0"]
        (folder / "stat").write_text(f"{pid} (a) name) {' '.join(fields)}\n")
        ids = f"{pid}\t7" if nested else f"{pid}"
        (folder / "status").write_text(f"Name:\ta\nNSpid:\t{ids}\n")
        (folder / "environ").write_bytes(env.replace(" ", "\0").encode())
        (folder / "cmdline").write_bytes(words.replace(" ", "\0").encode())
        line = f"36 35 98:0 / {mounts} rw - ext4 /dev/sda rw\n" if mounts else ""
        (folder / "mountinfo").write_text(line)
        return folder

    def kill(self, pid: int, _signal: int) -> None:
        self.ended.append(pid)
        if pid not in self.immortal:
            for file in (self.proc / str(pid)).iterdir():
                file.unlink()
            (self.proc / str(pid)).rmdir()

    def end_all(self) -> bool:
        return processes.end_all(self.folder, self.proc, "linux", self.kill)


@pytest.fixture(name="machine")
def _machine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Machine:
    proc = tmp_path / "proc"
    (proc / "self" / "ns").mkdir(parents=True)
    (proc / "self" / "ns" / "pid").symlink_to("pid:[1]")
    fields = ["S", "1", *["0"] * 17, str(STARTED), "0"]
    (proc / "self" / "stat").write_text(f"9 (python3) {' '.join(fields)}\n")
    (proc / "sys/kernel/random").mkdir(parents=True)
    (proc / "sys/kernel/random/boot_id").write_text("a-boot\n")
    folder, clone = tmp_path / "record", tmp_path / "a clone"
    folder.mkdir()
    clone.mkdir()
    monkeypatch.setattr(processes, "PAUSE_SECONDS", 0)
    monkeypatch.setattr(processes, "ROUNDS", 3)
    processes.remember(folder, RUN, str(clone), proc)
    return Machine(proc, folder, clone)


def test_every_process_of_the_run_is_ended_and_no_other(machine: Machine) -> None:
    clone = os.path.realpath(machine.clone).replace(" ", "\\040")
    machine.process(10, env=f"A=1 PKIT_AGENT_RUN={RUN}")
    machine.process(11, words=f"bwrap --args {machine.folder}/settings.json")
    machine.process(12, mounts=clone, nested=True)
    machine.process(13, parent=12)
    machine.process(20, env="PKIT_AGENT_RUN=another")
    machine.process(21, mounts="/another/clone", nested=True)
    machine.process(22, env=f"PKIT_AGENT_RUN={RUN}", start=STARTED - 1)
    assert machine.end_all()
    assert sorted(machine.ended) == [10, 11, 12, 13]


def test_one_that_does_not_end_is_never_said_to_be_gone(machine: Machine) -> None:
    machine.process(10, env=f"PKIT_AGENT_RUN={RUN}")
    machine.immortal.add(10)
    assert not machine.end_all()


def test_a_process_that_exited_and_waits_to_be_read_is_gone(machine: Machine) -> None:
    machine.process(10, env=f"PKIT_AGENT_RUN={RUN}", state="Z")
    assert machine.end_all()
    assert machine.ended == []


def test_a_sandboxed_process_that_hides_what_it_is_cannot_be_told(
    machine: Machine, monkeypatch: pytest.MonkeyPatch
) -> None:
    hidden = machine.process(10, nested=True)
    read = Path.read_bytes

    def refused(path: Path) -> bytes:
        if path.parent == hidden:
            raise PermissionError
        return read(path)

    monkeypatch.setattr(Path, "read_bytes", refused)
    assert not machine.end_all()
    assert machine.ended == []


def test_another_programs_sandbox_is_told_by_its_readable_parent(
    machine: Machine, monkeypatch: pytest.MonkeyPatch
) -> None:
    machine.process(9, nested=True)
    hidden = machine.process(10, parent=9, nested=True)
    read = Path.read_bytes

    def refused(path: Path) -> bytes:
        if path.parent == hidden:
            raise PermissionError
        return read(path)

    monkeypatch.setattr(Path, "read_bytes", refused)
    assert machine.end_all()


def test_it_cannot_tell_from_elsewhere(machine: Machine) -> None:
    assert not processes.end_all(machine.folder, machine.proc, "darwin", machine.kill)
    (machine.proc / "self" / "ns" / "pid").unlink()
    (machine.proc / "self" / "ns" / "pid").symlink_to("pid:[2]")
    assert not machine.end_all()


def test_a_machine_started_again_ended_them_all(machine: Machine) -> None:
    machine.process(10, env=f"PKIT_AGENT_RUN={RUN}")
    (machine.proc / "sys/kernel/random/boot_id").write_text("another\n")
    assert machine.end_all()
    assert machine.ended == []


def test_a_folder_that_names_no_run_had_nothing_started(machine: Machine) -> None:
    (machine.folder / processes.IDENTITY).unlink()
    assert machine.end_all()
    (machine.folder / processes.IDENTITY).write_text("{}")
    assert not machine.end_all()


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="reads the real /proc")
def test_a_real_process_of_the_run_is_ended(tmp_path: Path) -> None:
    processes.remember(tmp_path, RUN, str(tmp_path / "clone"))
    sleeping = subprocess.Popen(
        ["sleep", "60"], env={**os.environ, "PKIT_AGENT_RUN": RUN}, start_new_session=True
    )
    try:
        assert processes.end_all(tmp_path)
        assert sleeping.wait(timeout=5) == -signal.SIGKILL
    finally:
        sleeping.kill()
