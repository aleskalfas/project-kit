"""What the probe of starting agents (`probe-agent-start.py`) leaves on the person's
computer while it runs, and how it takes each away again.

- **In the person's own agents folder,** for the sessions that ask whether a text there
  wins over a deployed copy: files of the probe's own names, removed after each.
- **In the harness's own folder,** what it records of each session, which the probe reads:
  removed through the harness's `purge` command, and then by the probe's own names for
  whatever that leaves.
- **In the harness's cache folder,** outside its own, the logs it keeps for each project's
  folder, which its `purge` does not reach: removed by the probe's own names.
"""

from __future__ import annotations

import contextlib
import os
import re
import shutil
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from _start_probe_plan import Names

PURGE_SECONDS = 60

#: How the harness's purge names each project whose entry it would delete.
PURGED_PROJECT = re.compile(r'projects\["(.+?)"\]')


def config_folder(env: dict[str, str]) -> Path:
    """The harness's own folder, where it keeps its records and the person's agents."""
    given = env.get("CLAUDE_CONFIG_DIR")
    return Path(given).expanduser() if given else Path(env.get("HOME") or Path.home()) / ".claude"


def cache_folders(env: dict[str, str]) -> list[Path]:
    """Where the harness may keep a folder of logs for each project: macOS's place, and
    the one other systems use."""
    home = Path(env.get("HOME") or Path.home())
    other = Path(env.get("XDG_CACHE_HOME") or home / ".cache")
    return [caches / "claude-cli-nodejs" for caches in (home / "Library" / "Caches", other)]


@contextlib.contextmanager
def planted_agents(config: Path, files: dict[str, str]) -> Iterator[None]:
    """Hold `files` in the person's agents folder for the body, and remove them after it,
    with the folder where the probe made it. It never writes over a file."""
    folder = config / "agents"
    made = files and not folder.is_dir()
    written: list[Path] = []
    try:
        if files:
            folder.mkdir(parents=True, exist_ok=True)
        for name, text in files.items():
            path = folder / name
            with path.open("x", encoding="utf-8") as file:
                written.append(path)
                file.write(text)
        yield
    finally:
        for path in written:
            path.unlink(missing_ok=True)
        if made:
            with contextlib.suppress(OSError):
                folder.rmdir()


@dataclass(frozen=True)
class Traces:
    """Where the harness may keep something of the probe's sessions: its folder `config`,
    the scratch `project` they ran in, whose path holds `token`, and their ids."""

    harness: str
    env: dict[str, str]
    config: Path
    project: Path
    token: str
    session_ids: list[str]

    def remove(self) -> list[str]:
        """Remove what the harness kept, and name what is still there."""
        if self.session_ids:
            self._purge()
        for path in [*self._planted(), *self._recorded()]:
            _delete(path)
        return self._there()

    def keep(self) -> list[str]:
        """Remove only the agents in the person's own folder, which the harness would go on
        offering them, and name everything else, for the person to read."""
        for path in self._planted():
            _delete(path)
        return self._there()

    def _there(self) -> list[str]:
        found = [str(path) for path in [*self._planted(), *self._recorded()]]
        return found + [f"the scratch folder's entry in {path}" for path in self._entries()]

    def _purge(self) -> None:
        """Have the harness delete what it kept of the scratch project. It is asked first
        what it would delete, and asked no further unless it names the scratch project and
        no other, since a purge reaches the project the harness takes a folder to belong
        to."""
        plan = self._harness("purge", "--dry-run", str(self.project))
        if set(PURGED_PROJECT.findall(plan)) == {str(self.project)}:
            self._harness("purge", "--yes", str(self.project))

    def _harness(self, *args: str) -> str:
        """What a command of the harness prints, or '' where it fails."""
        try:
            done = subprocess.run(
                [self.harness, *args],
                cwd=self.project,
                env=self.env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=PURGE_SECONDS,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return ""
        return done.stdout.decode("utf-8", errors="replace") if done.returncode == 0 else ""

    def _planted(self) -> list[Path]:
        """This run's agents in the person's folder, where a stop kept a session from
        removing its own."""
        return sorted(self.config.glob(f"agents/{Names(self.token).of('')}*"))

    def _recorded(self) -> list[Path]:
        """Each path in the harness's folders that bears a session's id or this run's
        token."""
        patterns = [f"projects/*{self.token}*"]
        for session_id in self.session_ids:
            patterns += [f"projects/*/{session_id}*", f"*/{session_id}*"]
        found = {path for pattern in patterns for path in self.config.glob(pattern)}
        for folder in cache_folders(self.env):
            found.update(folder.glob(f"*{Names(self.token).of('')}*"))
        return sorted(found)

    def _entries(self) -> list[Path]:
        """The harness's list of projects, where it still names the scratch project."""
        lists = [folder / ".claude.json" for folder in (self.config, self.config.parent)]
        return [path for path in lists if _names(path, self.project)]


def _delete(path: Path) -> None:
    """Remove what lies at `path`, where that can be done."""
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path, ignore_errors=True)
    else:
        with contextlib.suppress(OSError):
            path.unlink()


def _names(path: Path, project: Path) -> bool:
    """Whether the file at `path`, where there is one, names the project."""
    if not path.is_file():
        return False
    return str(project) in path.read_text(encoding="utf-8", errors="replace")


def make_project(root: Path) -> Path:
    """The scratch project the sessions run in: a repository of its own, so the harness
    looks for agents no higher, and takes the folder for no other project's."""
    project = root / "project"
    (project / ".claude" / "agents").mkdir(parents=True)
    subprocess.run(
        ["git", "init", "-q", "--template=", str(project)],
        check=True,
        stdin=subprocess.DEVNULL,
        capture_output=True,
    )
    return Path(os.path.realpath(project))


def write_agents(project: Path, files: dict[str, str]) -> None:
    """Have the project's agents folder hold `files`, and nothing else."""
    folder = project / ".claude" / "agents"
    for path in folder.iterdir():
        path.unlink()
    for name, text in files.items():
        (folder / name).write_text(text, encoding="utf-8")
