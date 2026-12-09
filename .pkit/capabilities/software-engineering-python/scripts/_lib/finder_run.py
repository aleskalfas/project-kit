"""The command's interpreter: the finder's side of the command, its run and its part of the
answer ([software-engineering-python:DEC-002-duplicate-code-check] points 1, 4 and 5;
[software-engineering:DEC-012-copy-findings-by-origin] points 1 and 3).

The finder (`finder.py`), run by the project's interpreter, reads the whole program
(`_lib.program`), whatever files the input names to check: the floor runs the base with the
files it touched, none where a change only adds files, and the base's copies must be
reported then too. It reports each block of code alike other code as a copy finding, and
the forms that except such a block, wherever they lie.

- **In the full answer,** its copy findings go with the rest, and its forms, and the
  findings on them, only for a file the counter did not read, since the counter reports
  every form in the files it reads. So each form is reported once.
- **Asked for its copy findings alone,** it gives them, each with `excepted` as the finder
  gave it, and nothing else.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from _lib import limits, program, tools
from _lib.answer import FINDER, NUMBERS, Part

#: The bundle's entry that runs the finder on the project's interpreter.
ENTRY = "find"


def part(
    python: Path | None,
    environment: Path | None,
    tree: Path,
    checkouts: list[str],
    values: dict[str, int],
    read: list[str],
) -> Part:
    """The finder's part of the full answer, `values` the numbers in force and `read` the
    files whose forms the counter reported (module docstring)."""
    if python is None:
        install = tools.NO_INTERPRETER.format(tool=FINDER)
        return Part(missing=[tools.missing(environment, FINDER, install)])
    found = _found(python, tree, checkouts, values)
    counted = set(read)
    forms = [f for f in found["findings"] if f["file"] not in counted]
    exceptions = [e for e in found["exceptions"] if e["file"] not in counted]
    return Part([*found["copies"], *forms], exceptions)


def answer(data: Mapping[str, Any], located: tools.Located) -> dict[str, Any]:
    """The copy findings alone, in the tree the input names (module docstring)."""
    if located.python is None:
        raise tools.NoAnswer("the project's environment has no interpreter to run the finder")
    tree = Path(str(data["tree"]))
    checkouts = [str(c) for c in data.get("checkouts") or []]
    _, values = limits.part(tree)
    return {"findings": _found(located.python, tree, checkouts, values)["copies"]}


def _found(python: Path, tree: Path, checkouts: list[str], values: dict[str, int]) -> Any:
    document = {
        "tree": str(tree),
        "files": program.files(tree, checkouts),
        "numbers": {name: values[name] for name in NUMBERS[FINDER]},
    }
    return {
        "copies": [],
        "exceptions": [],
        "findings": [],
        **tools.run_python(python, tree, ENTRY, document),
    }
