"""The table of a project's libraries, one line for each
([software-engineering:DEC-016-technology-choices] point 1).

The file is YAML, which the standard library does not read. So the check of libraries hands
its text to `pkit software-engineering read-libraries`, which holds it to the companion
schema `schemas/libraries.schema.json`, and reads the JSON it answers."""

from __future__ import annotations

import json
from collections.abc import Collection
from dataclasses import dataclass

from _lib import backbone
from _lib.connections import Runner

READ_COMMAND = ("pkit", "software-engineering", "read-libraries", "--json")


class TableUnreadable(Exception):
    """The table cannot be read, or is not of its schema's form: the message says why."""


@dataclass(frozen=True)
class Line:
    """One library: the language it is for, by its bundle's id, and its packages."""

    language: str
    packages: tuple[str, ...]


@dataclass(frozen=True)
class Table:
    """`path` is where the bounds place it, and `exists` whether the change holds it."""

    path: str
    exists: bool
    lines: tuple[Line, ...] = ()

    def holds(self, language: str, names: Collection[str]) -> bool:
        """Whether a line of `language` gives a package by one of `names`."""
        return any(
            line.language == language and not set(names).isdisjoint(line.packages)
            for line in self.lines
        )


def parse(path: str, text: str | None, run: Runner = backbone.run) -> Table:
    """The table at `path` from its text, None where there is no such file."""
    if text is None:
        return Table(path, exists=False)
    command = " ".join(READ_COMMAND)
    try:
        proc = run(list(READ_COMMAND), input=text, capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise TableUnreadable(f"{path} cannot be read: `pkit` is not on PATH") from exc
    try:
        answer = json.loads(proc.stdout or "")
        problem = answer.get("problem")
        lines = () if problem else tuple(_line(given) for given in answer["libraries"])
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        said = (proc.stderr or "").strip().splitlines()
        raise TableUnreadable(
            f"{path} cannot be read: `{command}` exited {proc.returncode} without its answer"
            + (f": {said[-1]}" if said else "")
        ) from exc
    if problem:
        raise TableUnreadable(f"{path}: {problem}")
    return Table(path, True, lines)


def _line(given: dict[str, object]) -> Line:
    library = given["library"]
    packages = library if isinstance(library, list) else [library]
    return Line(str(given["for"]), tuple(str(p) for p in packages))
