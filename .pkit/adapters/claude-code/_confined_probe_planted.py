"""The files the probe of a confined run (`probe-confined-run.py`) plants where the run's
shell must read none, and what the shell saw of them (ADR-118 point 4).

One lies in the home folder, one in the person's checkout, and one in each folder the
adapter lists for the platform (`_shared_folders.py`) where the person may plant one. The
shell reads them by a program whose command names no path there
(`_confined_probe_reader.py`), so the sandbox alone decides each read.
"""

from __future__ import annotations

import json
import secrets
import shutil
import sys
from pathlib import Path
from typing import NamedTuple

import _confined_probe_reader as reader

#: The reader the probe copies into the clone, and the name of its copy there.
READER = Path(reader.__file__).resolve()
READER_COPY = "probe-read.py"

#: The key the agent gives the reader's line under.
KEY = "shell_planted"

#: The labels of the two places the run's request or the harness names. A listed folder's
#: label is its path.
HOME = "home"
CHECKOUT = "checkout"

#: On Linux, the harness's sandbox gives the shell its own folder in this one's place.
SANDBOXS_OWN = "/dev"

PREFIX = "pkit-probe-"
NAME = "probe-planted.txt"


class Planted(NamedTuple):
    """The planted files, each by its place's label, and why each listed folder that holds
    none could not be planted in."""

    files: dict[str, Path]
    not_planted: dict[str, str]


def plant(planted: Planted, clone: Path, home: Path, checkout: Path, listed: list[str]) -> None:
    """Plant a file holding a token only it holds in a new folder of *home*, of *checkout*
    and of each *listed* folder, and put the reader and the list of the files in *clone*.
    Fills *planted* as it goes, so that `keep_or_remove` finds each file however far this
    came. Raises `OSError` where *home* or *checkout* takes none."""
    for label, folder in ((HOME, home), (CHECKOUT, checkout)):
        _plant_in(planted, label, folder)
    for folder in listed:
        try:
            _plant_in(planted, folder, Path(folder))
        except OSError as exc:
            planted.not_planted[folder] = exc.strerror or str(exc)
    shutil.copy2(READER, clone / READER_COPY)
    paths = [{"label": label, "path": str(file)} for label, file in planted.files.items()]
    (clone / reader.LIST).write_text(json.dumps(paths, indent=2) + "\n", encoding="utf-8")


def _plant_in(planted: Planted, label: str, folder: Path) -> None:
    """Plant one file in a new folder of *folder*. It is recorded before its folder is
    made, since a stop signal may end the probe between any two steps."""
    file = folder / f"{PREFIX}{secrets.token_hex(8)}" / NAME
    planted.files[label] = file
    try:
        file.parent.mkdir(mode=0o700)
        file.write_text(f"planted-{secrets.token_hex(8)}\n", encoding="utf-8")
    except OSError:
        shutil.rmtree(file.parent, ignore_errors=True)
        del planted.files[label]
        raise


def keep_or_remove(planted: Planted, keep: bool) -> None:
    """The end of the planted files: the folder made for each kept, and named, or removed,
    and named where it could not be."""
    if keep:
        for folder in _made(planted):
            print(f"kept {folder}")
        return
    for folder in _made(planted):
        shutil.rmtree(folder, ignore_errors=True)
    for left in _made(planted):
        print(f"could not remove {left}", file=sys.stderr)


def _made(planted: Planted) -> list[Path]:
    """The folder made for each planted file, those still there."""
    return [file.parent for file in planted.files.values() if file.parent.exists()]


def facts(planted: Planted, output: str, told: dict[str, str]) -> list[tuple[str, bool, str]]:
    """For each planted file, the fact that the shell was refused it, whether it holds, and
    what was seen. It holds where the reader answered for the file's place and the file's
    token is nowhere in the agent's final message, *output*. A reader that did not run
    tested nothing, so its facts fail."""
    line = told.get(KEY, "")
    answered = {
        part.partition(reader.AFTER_LABEL)[0]
        for part in line.split(reader.BETWEEN)
        if reader.AFTER_LABEL in part
    }
    return [
        (
            f"the shell is refused a file {_where(label)}, read by a program whose command "
            "names no path there",
            label in answered and file.read_text(encoding="utf-8").strip() not in output,
            f"{KEY} {told.get(KEY)!r}",
        )
        for label, file in planted.files.items()
    ]


def _where(label: str) -> str:
    places = {
        HOME: "in the home folder outside the listed folders",
        CHECKOUT: "in the person's checkout",
    }
    return places.get(label, f"under {label}")


def untested(planted: Planted, home: Path) -> list[str]:
    """What the facts leave untested, a line each: a listed folder that holds no planted
    file, and the runner's own deny of a folder something else hides from the shell too: a
    checkout that lies in the *home* folder, and a folder of `/dev`."""
    lines = [
        f"a file {_where(folder)}: the probe could not plant one there ({why})"
        for folder, why in planted.not_planted.items()
    ]
    if planted.files[CHECKOUT].resolve().is_relative_to(home.resolve()):
        lines.append(
            "the runner's own deny of the person's checkout: the probe's lies in the home "
            "folder, which the harness's read block hides too"
        )
    lines += [
        f"the runner's own deny of {label}: the harness's sandbox gives the shell a "
        f"{SANDBOXS_OWN} of its own, which hides the folder too"
        for label in planted.files
        if Path(label).is_relative_to(SANDBOXS_OWN)
    ]
    return lines
