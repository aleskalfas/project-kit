"""A `pkit` of the running backbone's own, first on the path of a process it starts
(ADR-065 point 14, ADR-124 point 1).

A bare `pkit` in a process the backbone starts may be any release: the one on the
person's path, or the one the project's pin names, which in the middle of a transition
is the release the project is leaving. Where that process must reach the backbone that
started it, the backbone makes a `pkit` for it. It runs this backbone's code under this
interpreter, with `-P`, so the project's root never shadows the package, and never
enters the router.

It lies in a fresh folder of its own, inside the project where that works, else in the
temporary folder, and counts only once a bare `pkit` in the process's environment
reaches it and answers with this backbone's version. The folder is removed on every
exit. The caller says where it lies and what else the environment holds (`Home`, the
variables), and what a failure means: `NotMade` is handed back, never raised.
"""

from __future__ import annotations

import contextlib
import os
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from collections.abc import Collection, Generator, Mapping
from dataclasses import dataclass
from pathlib import Path

from project_kit import __version__

# How long the probe of the `pkit` may take before it counts as failed.
_PROBE_TIMEOUT_SECONDS = 120


@dataclass(frozen=True)
class Home:
    """Where one kind of these `pkit`s lies: `parent`, a folder relative to the
    project's root, and the `prefix` of each one's own folder, there or in the temporary
    folder. `parent_stays` keeps the parent once it is empty, for a kind whose processes
    run side by side: one that ends would remove it while another makes its folder."""

    parent: str
    prefix: str
    parent_stays: bool = False


@dataclass(frozen=True)
class NotMade:
    """No `pkit` could be made that answers: what failed in the project's folder, and in
    the temporary one, each opening with the folder."""

    in_project: str
    in_temporary: str


@contextlib.contextmanager
def first_on_path(
    target_root: Path,
    home: Home,
    variables: Mapping[str, str] | None = None,
    drop: Collection[str] = (),
) -> Generator[dict[str, str] | NotMade]:
    """The environment of a process the backbone starts in the project at *target_root*:
    the inherited one, less *drop*, with *variables* and with a `pkit` of the backbone's
    own first on its `PATH`, for the length of the block. `NotMade` in its place where
    neither the project's folder nor the temporary one gives a `pkit` that answers.

    The project's folder is used only where it is a folder, not a link, that this user
    owns and no one else can write."""
    project_parent = target_root / home.parent
    failures: list[str] = []
    for parent in (project_parent, None):
        try:
            folder = _make_folder(parent, home)
        except OSError as exc:
            failures.append(f"{_display(parent, target_root)}: {exc.strerror or exc}")
            continue
        try:
            env = _environment(folder, variables or {}, drop)
            failed = _probe(env, target_root, folder)
            if failed is None:
                yield env
                return
        finally:
            _remove_folder(folder, None if home.parent_stays else parent)
        failures.append(f"{_display(folder, target_root)}: {failed}")
    yield NotMade(failures[0], failures[-1])


def _make_folder(parent: Path | None, home: Home) -> Path:
    """A fresh folder holding the `pkit`, in *parent*, or in the temporary folder when it
    is None. The parent is made only inside an existing `.pkit/`."""
    if parent is not None:
        with contextlib.suppress(FileExistsError):
            parent.mkdir(mode=0o700)
        held = os.lstat(parent)
        if (
            not stat.S_ISDIR(held.st_mode)
            or held.st_uid != os.getuid()
            or held.st_mode & (stat.S_IWGRP | stat.S_IWOTH)
        ):
            raise OSError(f"not a folder that only this user owns and can write: {parent}")
    folder = Path(tempfile.mkdtemp(prefix=home.prefix, dir=parent))
    try:
        shim = folder / "pkit"
        shim.write_text(
            f'#!/bin/sh\nexec {shlex.quote(sys.executable)} -P -m project_kit "$@"\n',
            encoding="utf-8",
        )
        shim.chmod(0o755)
    except OSError:
        _remove_folder(folder, None if home.parent_stays else parent)
        raise
    return folder


def _environment(
    folder: Path, variables: Mapping[str, str], drop: Collection[str]
) -> dict[str, str]:
    env = {key: value for key, value in os.environ.items() if key not in drop}
    inherited = env.get("PATH") or os.defpath
    env["PATH"] = f"{folder}{os.pathsep}{inherited}"
    env.update(variables)
    return env


def _probe(env: dict[str, str], target_root: Path, folder: Path) -> str | None:
    """None when a bare `pkit`, run as a script runs it, is the one in *folder* and
    answers with this pkit's version; otherwise what it found or answered, or why it
    could not run. A folder whose path holds the `PATH` separator splits on `PATH`, so it
    never counts. Another `pkit` found first is never run."""
    shim = str(folder / "pkit")
    if os.pathsep in str(folder):
        return f"its path holds {os.pathsep!r}, which splits it on PATH"
    try:
        found = _bash(env, target_root, "command -v pkit").stdout.strip()
        if found != shim:
            return f"a bare `pkit` is {found or 'not found'}, not the one made here, {shim}"
        probe = _bash(env, target_root, "pkit --version")
    except (OSError, subprocess.TimeoutExpired) as exc:
        return str(exc)
    answer = probe.stdout.strip()
    if probe.returncode == 0 and answer.split()[-1:] == [__version__]:
        return None
    errors = probe.stderr.strip().splitlines()
    said = answer or (errors[-1] if errors else "nothing")
    return f"`pkit --version` exited {probe.returncode} and said {said!r}, not {__version__}"


def _bash(env: dict[str, str], target_root: Path, command: str) -> subprocess.CompletedProcess[str]:
    """Run one probe command as a script's shell would: bash, the process's environment,
    the project's root as the working folder."""
    return subprocess.run(
        ["bash", "-c", command],
        env=env,
        cwd=target_root,
        capture_output=True,
        text=True,
        timeout=_PROBE_TIMEOUT_SECONDS,
        check=False,
    )


def _remove_folder(folder: Path, parent: Path | None) -> None:
    """Remove the `pkit`'s folder, and *parent*, where given, once it is empty."""
    shutil.rmtree(folder, ignore_errors=True)
    if parent is not None:
        with contextlib.suppress(OSError):
            parent.rmdir()


def _display(path: Path | None, target_root: Path) -> str:
    """A folder as a failure names it: relative to the project where it lies inside it,
    and the temporary folder itself where none could be made there."""
    if path is None:
        try:
            return tempfile.gettempdir()
        except OSError:
            return "the temporary folder, which cannot be found"
    try:
        return str(path.relative_to(target_root))
    except ValueError:
        return str(path)
