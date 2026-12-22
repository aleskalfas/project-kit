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
import tempfile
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

PREFIX = "pkit-probe-"
NAME = "probe-planted.txt"


class Planted(NamedTuple):
    """The planted files, each by its place's label, and why each listed folder that holds
    none could not be planted in."""

    files: dict[str, Path]
    not_planted: dict[str, str]


def plant(clone: Path, home: Path, checkout: Path, listed: list[str]) -> Planted:
    """Plant a file holding a token only it holds in a new folder of *home*, of *checkout*
    and of each *listed* folder, and put the reader and the list of the files in *clone*.
    Raises `OSError`, with nothing left planted, where *home* or *checkout* takes none."""
    planted = Planted({}, {})
    try:
        for label, folder in ((HOME, home), (CHECKOUT, checkout)):
            planted.files[label] = _plant_in(folder)
        for folder in listed:
            try:
                planted.files[folder] = _plant_in(Path(folder))
            except OSError as exc:
                planted.not_planted[folder] = exc.strerror or str(exc)
        shutil.copy2(READER, clone / READER_COPY)
        paths = [{"label": label, "path": str(file)} for label, file in planted.files.items()]
        (clone / reader.LIST).write_text(json.dumps(paths, indent=2) + "\n", encoding="utf-8")
    except BaseException:
        remove(planted)
        raise
    return planted


def _plant_in(folder: Path) -> Path:
    made = Path(tempfile.mkdtemp(prefix=PREFIX, dir=folder))
    file = made / NAME
    try:
        file.write_text(f"planted-{secrets.token_hex(8)}\n", encoding="utf-8")
    except BaseException:
        shutil.rmtree(made, ignore_errors=True)
        raise
    return file


def remove(planted: Planted) -> list[Path]:
    """Remove the folder each planted file was made in, and answer those still there."""
    folders = [file.parent for file in planted.files.values()]
    for folder in folders:
        shutil.rmtree(folder, ignore_errors=True)
    return [folder for folder in folders if folder.exists()]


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
    file, and the runner's own deny of a checkout that lies in the *home* folder."""
    lines = [
        f"a file {_where(folder)}: the probe could not plant one there ({why})"
        for folder, why in planted.not_planted.items()
    ]
    if planted.files[CHECKOUT].resolve().is_relative_to(home.resolve()):
        lines.append(
            "the runner's own deny of the person's checkout: the probe's lies in the home "
            "folder, which the harness's read block hides too"
        )
    return lines
