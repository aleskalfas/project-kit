#!/usr/bin/env python3
"""software-engineering-python capability — check, on the command's interpreter: Python's
bundle of the floor of checks ([software-engineering-python:DEC-001-python-floor];
[software-engineering-python:DEC-002-duplicate-code-check];
[software-engineering:DEC-005-floor-of-checks] points 4 to 8, 9 and 10;
[software-engineering:DEC-012-copy-findings-by-origin] point 3;
[software-engineering:DEC-016-technology-choices] point 3).

The command the bundle's entry names in `pkit::code-checks:bundles`. The floor's check runs
it through the backbone's means, one call for one side of the comparison, with the input
document of the point's companion schema on standard input, and reads one JSON document
from its standard output. Its one job is the entry: it reads and checks the input, answers
the request it makes, and joins the parts of the full answer that each tool's module gives.

- **The full run,** where the input asks nothing: the numbers in force (`_lib.limits`),
  ruff's lint, format check and settings (`_lib.ruff_run`), pyright over the whole program
  and its settings (`_lib.pyright_run`), the counter (`_lib.counter_run`) and the finder of
  copies (`_lib.finder_run`), each tool run from the project's environment (`_lib.tools`),
  joined as `_lib.answer.Part` says, less ruff's findings of commented-out code on a line
  that holds a form of suppression the counter reports.
- **`ask: "formatted"`:** the files asked, as ruff's formatter writes them
  (`_lib.formatting`).
- **`ask: "copies"`:** the finder alone, and its copy findings (`_lib.finder_run`).
- **`ask: "dependencies"`:** the packages the project's files name and lock, the locks that no
  longer fit those files, and the plugins its check tools would load (`_lib.dependencies`),
  which the check of libraries asks.

It installs nothing, never runs a tool through `uv run`, reaches no network and writes no
cache. Standard library only, on Python 3.9; it reaches `_lib` from its own folder, which
Python puts first on the import path.

Exit codes:
  0  answered
  1  a tool ran and failed, such as on a configuration it cannot read: no answer
  2  the input is not the document the schema gives
"""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Callable

from _lib import (
    answer,
    counter_run,
    dependencies,
    finder_run,
    formatting,
    limits,
    pyright_run,
    ruff_run,
    tools,
)


def main() -> int:
    try:
        data = json.loads(sys.stdin.read())
    except ValueError as exc:
        print(f"error: the input is not one JSON document: {exc}", file=sys.stderr)
        return 2
    problem = _input_problem(data)
    if problem is not None:
        print(f"error: the input {problem}", file=sys.stderr)
        return 2
    located = tools.located(data, Path.cwd())
    try:
        printed = ANSWERS[data.get("ask")](data, located)
    except tools.NoAnswer as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(printed, indent=2))
    return 0


def _input_problem(data: Any) -> str | None:
    if not isinstance(data, Mapping):
        return "is not an object"
    if not isinstance(data.get("tree"), str) or not data["tree"]:
        return "names no tree under check"
    files = data.get("files")
    if not isinstance(files, list) or not all(isinstance(f, str) for f in files):
        return "names no list of files"
    names = data.get("names", [])
    if not isinstance(names, list) or not all(isinstance(n, str) and n for n in names):
        return "names no list of names to give in Python's form"
    if data.get("ask") not in ANSWERS:
        return f"asks for {data.get('ask')!r}, which the command does not answer"
    return None


def check(data: Mapping[str, Any], located: tools.Located) -> dict[str, Any]:
    """The full answer for one side: each tool's part, in order, each part's output feeding
    the next, joined in one answer (module docstring)."""
    root = Path.cwd()
    tree = Path(str(data["tree"]))
    files = [str(f) for f in data["files"]]
    checkouts = [str(c) for c in data.get("checkouts") or []]
    numbers, values = limits.part(tree)
    ruff, parsed = ruff_run.part(located.ruff, located.environment, tree, files, root)
    unparsed = set(files) - set(parsed)
    pyright = pyright_run.part(located, tree, files, checkouts, root, unparsed)
    counter, read = counter_run.part(located.python, located.environment, tree, parsed, values)
    ruff = ruff_run.forms_are_no_code(ruff, counter.exceptions)
    finder = finder_run.part(located.python, located.environment, tree, checkouts, values, read)
    return _joined([numbers, ruff, pyright, counter, finder], located.environment)


def _joined(parts: list[answer.Part], environment: Path | None) -> dict[str, Any]:
    """The parts joined as `answer.Part` says, beside the environment the tools ran from."""
    joined: dict[str, Any] = {
        "findings": [f for p in parts for f in p.findings],
        "environment": str(environment) if environment else None,
    }
    missing = [m for p in parts for m in p.missing]
    if missing:
        joined["missing"] = missing
    settings = [s for p in parts for s in p.settings]
    if settings:
        joined["settings"] = settings
    bundle_settings = [s for p in parts for s in p.bundle_settings]
    if bundle_settings:
        joined["bundle_settings"] = bundle_settings
    for part in parts:
        joined.update(part.fields)
    exceptions = [p.exceptions for p in parts if p.exceptions is not None]
    if exceptions:
        joined["exceptions"] = [e for listed in exceptions for e in listed]
    return joined


#: What the command answers, by the request the input makes: `None` asks for the full run.
ANSWERS: dict[str | None, Callable[[Mapping[str, Any], tools.Located], dict[str, Any]]] = {
    None: check,
    "formatted": formatting.answer,
    "copies": finder_run.answer,
    "dependencies": dependencies.answer,
}


if __name__ == "__main__":
    sys.exit(main())
