"""The command's interpreter: the configuration pyright reads in the tree under check, and the
configurations it extends, read as pyright 1.1.409 reads them
([software-engineering-python:DEC-001-python-floor] points 8 and 9).

- **The configuration it reads** (`configuration`). Run with the tree under check as its
  project, pyright reads the tree's `pyrightconfig.json`, else the `[tool.pyright]` table of
  its `pyproject.toml`. With neither, pyright would look for one in the folders above the
  tree, which lie outside it, such as the repository holding a copy of a commit, so the tree
  is read as having none.
- **What it extends** (`chain`): each configuration's `extends`, a path from its own
  folder, followed until a file is missing or read twice, the extended first.
- **How each is read** (`read`): a `pyrightconfig.json` as JSON with comments and trailing
  commas, as pyright reads it; a `pyproject.toml`'s table with `tomllib` where the command's
  Python has it, from 3.11, and in the plain form elsewhere (`_lib.plain_toml`), which reads
  no value spread over several lines.

A configuration that cannot be read is no answer, as pyright fails on it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from _lib import plain_toml, tools

try:  # the command runs on Python 3.9, which has no tomllib
    import tomllib
except ImportError:  # pragma: no cover - read on Python 3.9 and 3.10 alone
    tomllib = None

#: The files pyright reads its configuration from, in the order it looks for them.
PYRIGHTCONFIG = "pyrightconfig.json"
PYPROJECT = "pyproject.toml"

#: The table of a `pyproject.toml` that holds pyright's configuration.
TABLE = "tool.pyright"

#: One configuration as read: its path, and its values.
Layer = tuple[Path, dict[str, Any]]


def configuration(tree: Path) -> Path | None:
    """The configuration pyright reads in `tree`, or None (module docstring)."""
    json_path = tree / PYRIGHTCONFIG
    if json_path.is_file():
        return json_path
    toml_path = tree / PYPROJECT
    if toml_path.is_file() and read(toml_path) is not None:
        return toml_path
    return None


def chain(configuration: Path) -> list[Layer]:
    """`configuration` and the configurations it extends, the extended first."""
    layers: list[Layer] = []
    seen: set[Path] = set()
    current: Path | None = configuration.resolve()
    while current is not None and current not in seen and current.is_file():
        seen.add(current)
        values = read(current)
        if values is None:
            break
        layers.append((current, values))
        extends = values.get("extends")
        current = (current.parent / extends).resolve() if isinstance(extends, str) else None
    return list(reversed(layers))


def read(path: Path) -> dict[str, Any] | None:
    """pyright's values in the file at `path`; None for a `pyproject.toml` with no table of
    pyright's."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise tools.NoAnswer(f"pyright's configuration {path} cannot be read: {exc}") from exc
    if path.suffix == ".toml":
        return _toml_table(text, path)
    try:
        values = json.loads(without_comments(text))
    except ValueError as exc:
        raise tools.NoAnswer(f"pyright's configuration {path} is not JSON: {exc}") from exc
    if not isinstance(values, dict):
        raise tools.NoAnswer(f"pyright's configuration {path} is not a JSON object")
    return values


def _toml_table(text: str, path: Path) -> dict[str, Any] | None:
    if tomllib is None:
        table = plain_toml.read_table(text, TABLE)
        return None if table is None else {key: value for key, (value, _) in table.items()}
    try:
        document = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise tools.NoAnswer(f"{path} is not TOML: {exc}") from exc
    found: Any = document
    for key in TABLE.split("."):
        found = found.get(key) if isinstance(found, dict) else None
    return found if isinstance(found, dict) else None


def without_comments(text: str) -> str:
    """JSON text with its `//` and `/* */` comments, and a comma before a closing bracket,
    taken out, outside its strings."""
    out: list[str] = []
    index, length, in_string = 0, len(text), False
    while index < length:
        char = text[index]
        if in_string:
            if char == "\\":
                out.append(text[index : index + 2])
                index += 2
                continue
            in_string = char != '"'
            out.append(char)
            index += 1
            continue
        if text.startswith("//", index):
            end = text.find("\n", index)
            index = length if end < 0 else end
            continue
        if text.startswith("/*", index):
            end = text.find("*/", index + 2)
            index = length if end < 0 else end + 2
            continue
        if char in "}]":
            _drop_trailing_comma(out)
        in_string = char == '"'
        out.append(char)
        index += 1
    return "".join(out)


def _drop_trailing_comma(out: list[str]) -> None:
    position = len(out) - 1
    while position >= 0 and out[position].isspace():
        position -= 1
    if position >= 0 and out[position] == ",":
        del out[position]
