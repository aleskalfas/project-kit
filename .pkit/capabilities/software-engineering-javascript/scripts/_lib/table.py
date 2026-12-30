"""What a project sets for the bundle in its `package.json`, under the capability's name: the
limit on a file's lines, and the files that hold its colours
([software-engineering-javascript:DEC-001-javascript-typescript-floor] points 2 and 4).

    "software-engineering-javascript": {
      "file-lines": 400,
      "colours": ["src/tokens.css"]
    }

It is read from the folder of the project's Biome settings, and the paths are relative to that
folder. A key the table does not take, a limit that is not a whole number from 1, and a colour
file that is a pattern or no file are findings, `unknown-setting`, and set nothing.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

from _lib import answer, projects

NAME = "software-engineering-javascript"
COLOURS = "colours"
UNKNOWN = "unknown-setting"

_LIMITS = projects.SETTINGS / "limits.json"
_PATTERN = re.compile(r"[*?\[\]{}!]")


@dataclass
class Table:
    """The project's table: its `package.json`, the limit on a file's lines in force, whether
    the project set it, the colour files from the tree's root, and the findings on it."""

    path: str
    file_lines: int
    bundle_lines: int
    set_here: bool = False
    colours: list[str] = field(default_factory=list)
    findings: list[dict[str, Any]] = field(default_factory=list)

    def number(self) -> dict[str, Any]:
        """The answer's entry on the limit."""
        return {
            "tool": answer.ADAPTER,
            "measure": answer.FILE_LINES,
            "value": self.file_lines,
            "bundle": self.bundle_lines,
            "configuration": self.path if self.set_here else None,
        }


def read(tree: Path, folder: str) -> Table:
    """The table of the project in `folder` of `tree`."""
    lines = json.loads(_LIMITS.read_text(encoding="utf-8"))[answer.FILE_LINES]
    path = (PurePosixPath(folder) / "package.json").as_posix()
    table = Table(path, lines, lines)
    if not (tree / path).is_file():
        return table
    text = (tree / path).read_text(encoding="utf-8", errors="replace")
    try:
        held = json.loads(text)
        own = held.get(NAME, {})
    except (ValueError, AttributeError):
        _wrong(
            table,
            text,
            "",
            "this file holds no JSON object, so the floor reads none of its numbers",
        )
        return table
    if not isinstance(own, Mapping):
        _wrong(table, text, NAME, f"`{NAME}` is not an object")
        return table
    for key, value in own.items():
        if key == answer.FILE_LINES:
            if type(value) is int and value >= 1:
                table.file_lines, table.set_here = value, True
            else:
                _wrong(table, text, key, f"`{key}` is not a whole number from 1")
        elif key == COLOURS:
            _colours(table, text, tree, folder, value)
        else:
            taken = f"it takes `{answer.FILE_LINES}` and `{COLOURS}`"
            _wrong(table, text, key, f"`{key}` is nothing `{NAME}` sets: {taken}")
    return table


def _colours(table: Table, text: str, tree: Path, folder: str, value: Any) -> None:
    named = value if isinstance(value, list) else [value]
    for path in named:
        if not isinstance(path, str) or not path or _PATTERN.search(path) or ".." in path:
            why = "is not the path of one file: name each file by its own path, never by a pattern"
            _wrong(table, text, COLOURS, f"`{COLOURS}`: {json.dumps(path)} {why}")
            continue
        file = (PurePosixPath(folder) / path).as_posix()
        if (tree / file).is_file():
            table.colours.append(file)
        else:
            _wrong(table, text, COLOURS, f"`{COLOURS}`: there is no file `{file}`")


def _wrong(table: Table, text: str, key: str, message: str) -> None:
    lines = text.split("\n")
    at = next((n for n, line in enumerate(lines, 1) if key and f'"{key}"' in line), 1)
    table.findings.append(answer.finding(answer.ADAPTER, UNKNOWN, table.path, at, message))
