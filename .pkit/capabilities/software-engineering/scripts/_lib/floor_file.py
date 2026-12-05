"""The floor's project file: the project's exclusions, the reasons for its loosenings, and
any longer time bound for a bundle ([software-engineering:DEC-005-floor-of-checks] points 5,
8 and 10).

It lies in software-engineering's project tier, which sync never touches, at
`.pkit/capabilities/software-engineering/project/floor.yaml`, in the shape of the
companion schema `schemas/floor.schema.json`. No file is a floor with nothing in it.

The file is YAML, which the standard library does not read. So the floor's check, which
runs under the bare `python3` (`_lib`), hands the file's text to `pkit
software-engineering read-floor` and reads its JSON answer (`parse`); the validator, which
runs in an environment of its own, reads the YAML itself (`_lib.floor_yaml`). Both answers
are read here alike (`from_answer`).

- **An exclusion** leaves the paths it names out of a bundle, or out of one of its tools,
  with its reason (`Exclusion.leaves_out`). It is known by its bundle, its tool and its
  paths, which it names in the patterns of a bundle's entry (`_lib.patterns`).
- **A loosening's reason** names the bundle, the tool and the setting the project loosened:
  a rule of the bundle's it turned off, or a number it raised.
- **A bound** lengthens one call of a bundle's command.

An entry whose `reason` is absent or blank gives no reason (`reason` None). The check
fails on it only where the base gave one, or did not have the entry (DEC-005 point 8), so
the file is read at the head and at the base alike (`parse`).
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Callable

from _lib import backbone, patterns

#: The floor's project file, relative to the repository's root.
PATH = ".pkit/capabilities/software-engineering/project/floor.yaml"

#: The version of the file's shape this reading understands.
VERSION = 1

#: The command that reads the file's text on its standard input and answers it as JSON
#: (`scripts/read-floor.py`).
READ_COMMAND = ("pkit", "software-engineering", "read-floor", "--json")

Runner = Callable[..., "subprocess.CompletedProcess[Any]"]


@dataclass(frozen=True)
class Exclusion:
    bundle: str
    tool: str | None  # None leaves the paths out of every tool of the bundle
    paths: tuple[str, ...]
    reason: str | None

    @property
    def key(self) -> tuple[str, str | None, tuple[str, ...]]:
        return (self.bundle, self.tool, self.paths)

    def leaves_out(self, tool: str | None, path: str) -> bool:
        """Whether it leaves `path` out of the bundle's tool `tool`: one of its paths names
        it, and it leaves them out of every tool or out of that one."""
        return (self.tool is None or self.tool == tool) and patterns.matches_any(path, self.paths)


@dataclass(frozen=True)
class Loosening:
    bundle: str
    tool: str
    setting: str
    reason: str | None

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.bundle, self.tool, self.setting)


@dataclass(frozen=True)
class Bound:
    bundle: str
    seconds: float
    reason: str | None


@dataclass(frozen=True)
class Floor:
    """The file as read: its entries, or why it could not be read (`problem`)."""

    exclusions: list[Exclusion] = field(default_factory=list)
    loosenings: list[Loosening] = field(default_factory=list)
    bounds: list[Bound] = field(default_factory=list)
    problem: str | None = None

    def reason_for(self, key: tuple[str, str, str]) -> Loosening | None:
        """The entry for a loosening, by its bundle, tool and setting, or None."""
        return next((entry for entry in self.loosenings if entry.key == key), None)

    def exclusion(self, key: tuple[str, str | None, tuple[str, ...]]) -> Exclusion | None:
        return next((entry for entry in self.exclusions if entry.key == key), None)

    def bound_of(self, bundle: str) -> float | None:
        seconds = [entry.seconds for entry in self.bounds if entry.bundle == bundle]
        return max(seconds) if seconds else None


class _Unreadable(Exception):
    pass


def _reason(entry: Mapping[str, Any], where: str) -> str | None:
    reason = entry.get("reason")
    if reason is not None and not isinstance(reason, str):
        raise _Unreadable(f"{where}: `reason` is not a text")
    if isinstance(reason, str):
        return reason.strip() or None
    return None


def _text(entry: Mapping[str, Any], key: str, where: str) -> str:
    value = entry.get(key)
    if not isinstance(value, str) or not value:
        raise _Unreadable(f"{where}: `{key}` is not a text")
    return value


def _entries(document: Mapping[str, Any], key: str) -> list[Mapping[str, Any]]:
    value = document.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, Mapping) for v in value):
        raise _Unreadable(f"`{key}` is not a list of mappings")
    return list(value)


def parse(text: str | None, run: Runner = backbone.run) -> Floor:
    """The floor's project file from its text, read through `READ_COMMAND`; None is no
    file, a floor with nothing in it. A file that cannot be read says why in `problem`, and
    holds nothing; so does a command that gives no answer."""
    if text is None:
        return Floor()
    command = " ".join(READ_COMMAND)
    try:
        proc = run(list(READ_COMMAND), input=text, capture_output=True, text=True, check=False)
    except FileNotFoundError:
        return Floor(problem=f"{PATH} cannot be read: `pkit` is not on PATH")
    try:
        answer = json.loads(proc.stdout or "")
    except ValueError:
        answer = None
    if not isinstance(answer, Mapping) or not ("floor" in answer or answer.get("problem")):
        detail = (proc.stderr or "").strip().splitlines()
        return Floor(
            problem=f"{PATH} cannot be read: `{command}` exited {proc.returncode} without its "
            f"answer" + (f": {detail[-1]}" if detail else "")
        )
    return from_answer(answer)


def from_answer(answer: Mapping[str, Any]) -> Floor:
    """The floor's project file from what `_lib.floor_yaml.answer` gives: its content under
    `floor`, or why it cannot be read under `problem`."""
    if answer.get("problem"):
        return Floor(problem=f"{PATH}: {answer['problem']}")
    try:
        return _read(answer.get("floor"))
    except _Unreadable as exc:
        return Floor(problem=f"{PATH}: {exc}")


def _read(document: Any) -> Floor:
    if not isinstance(document, Mapping):
        raise _Unreadable("it is not a mapping")
    version = document.get("schema_version")
    if type(version) is not int or version != VERSION:
        raise _Unreadable(f"schema_version {version!r}; this check reads {VERSION}")
    exclusions: list[Exclusion] = []
    for index, entry in enumerate(_entries(document, "exclusions")):
        where = f"exclusions[{index}]"
        paths = entry.get("paths")
        if not isinstance(paths, list) or not paths or not all(isinstance(p, str) for p in paths):
            raise _Unreadable(f"{where}: `paths` is not a list of path patterns")
        tool = entry.get("tool")
        if tool is not None and (not isinstance(tool, str) or not tool):
            raise _Unreadable(f"{where}: `tool` is not a text")
        exclusions.append(
            Exclusion(_text(entry, "bundle", where), tool, tuple(paths), _reason(entry, where))
        )
    loosenings = [
        Loosening(
            _text(entry, "bundle", f"loosenings[{index}]"),
            _text(entry, "tool", f"loosenings[{index}]"),
            _text(entry, "setting", f"loosenings[{index}]"),
            _reason(entry, f"loosenings[{index}]"),
        )
        for index, entry in enumerate(_entries(document, "loosenings"))
    ]
    bounds: list[Bound] = []
    for index, entry in enumerate(_entries(document, "bounds")):
        where = f"bounds[{index}]"
        seconds = entry.get("seconds")
        if type(seconds) not in (int, float) or not 0 < seconds <= 3600:
            raise _Unreadable(f"{where}: `seconds` is not a number above 0, up to 3600")
        bounds.append(Bound(_text(entry, "bundle", where), float(seconds), _reason(entry, where)))
    return Floor(exclusions, loosenings, bounds)
