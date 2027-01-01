#!/usr/bin/env python3
"""software-engineering-javascript capability — check: the bundle of the floor of checks for
JavaScript, TypeScript and style sheets
([software-engineering-javascript:DEC-001-javascript-typescript-floor];
[software-engineering:DEC-005-floor-of-checks] points 4 to 10).

The command the bundle's entry names in `pkit::code-checks:bundles`. The floor's check runs it
through the backbone's means, one call for one side of the comparison, with the input document
of the point's companion schema on standard input, and reads one JSON document from its
standard output.

- **The full run,** where the input asks nothing: for each project the files lie in
  (`_lib.projects`), what its tools find (`_lib.gathered`), or how to install the Biome it
  lacks (`_lib.installed`); and what TypeScript's checker finds over each program of the tree
  (`_lib.checker`), which reads a file the base lacks by the side the input names.
- **`ask: "formatted"`:** the files asked, as Biome's formatter writes them.

It installs nothing, reaches no network and writes no file. Standard library only, on Python
3.9; it reaches `_lib` from its own folder, which Python puts first on the import path.

Exit codes:
  0  answered
  1  a tool ran and failed, such as on a configuration it cannot read: no answer
  2  the input is not the document the schema gives, or asks what the command does not answer
"""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from _lib import answer, checker, formatting, gathered, installed, projects, tools
from _lib.projects import Biome

#: The rule of a path the commit holds that leads to no file.
NO_FILE = "no-file"

#: The sides a call may check, and the one that is the base.
SIDES = ("head", "base")
BASE = "base"


def main() -> int:
    try:
        data = json.loads(sys.stdin.read())
    except ValueError as exc:
        print(f"error: the input is not one JSON document: {exc}", file=sys.stderr)
        return 2
    problem = _problem(data)
    if problem is not None:
        print(f"error: the input {problem}", file=sys.stderr)
        return 2
    try:
        request = Request(
            data["side"], Path(data["tree"]), list(data["files"]), list(data["checkouts"])
        )
        printed = ANSWERS[data.get("ask")](request)
    except tools.NoAnswer as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(printed, indent=2))
    return 0


def _problem(data: Any) -> str | None:
    if not isinstance(data, Mapping):
        return "is not an object"
    if data.get("side") not in SIDES:
        return f"names the side {data.get('side')!r}, not one of {', '.join(SIDES)}"
    if not isinstance(data.get("tree"), str) or not data["tree"]:
        return "names no tree under check"
    files = data.get("files")
    if not isinstance(files, list) or not all(isinstance(f, str) and f for f in files):
        return "names no list of files"
    checkouts = data.get("checkouts")
    if not isinstance(checkouts, list) or not all(isinstance(c, str) for c in checkouts):
        return "names no list of the repository's checkouts"
    if data.get("ask") not in ANSWERS:
        return f"asks for {data.get('ask')!r}, which the command does not answer"
    return None


@dataclass(frozen=True)
class Request:
    """What the input asks of: the side it checks, the tree under check, the files to check
    in it, and the repository's checkouts."""

    side: str
    tree: Path
    files: list[str]
    checkouts: list[str]


def check(request: Request) -> dict[str, Any]:
    """The full answer for one side: what each project's tools find in its files, and what
    TypeScript's checker finds over each program."""
    tree, files = request.tree, request.files
    found = answer.Answer()
    held = [f for f in files if (tree / f).is_file()]
    for file in sorted(set(files) - set(held)):
        why = "it leads to no file, as a link to nowhere does, so nothing checked it"
        found.findings.append(answer.finding(answer.ADAPTER, NO_FILE, file, None, why))
    for project in projects.grouped(tree, held):
        program = installed.program(Path.cwd(), project.folder)
        if program is None:
            install = installed.missing(tree, project.folder, root=Path.cwd())
            entry = {"tool": answer.BIOME, "install": install}
            if entry not in found.missing:
                found.missing.append(entry)
            continue
        gathered.add(found, Biome(program, tree, project))
    checker.add(found, tree, held, request.checkouts, base=request.side == BASE)
    return found.document()


def formatted(request: Request) -> dict[str, Any]:
    """The files asked, as Biome's formatter writes them, in their order, one that leads to no
    file as empty."""
    tree, files = request.tree, request.files
    texts = dict.fromkeys(files, "")
    for project in projects.grouped(tree, [f for f in files if (tree / f).is_file()]):
        program = installed.program(Path.cwd(), project.folder)
        if program is None:
            raise tools.NoAnswer("Biome is not installed, so no file is formatted")
        texts.update(formatting.part(Biome(program, tree, project), project.files)[1])
    return {"formatted": [{"file": file, "text": texts[file]} for file in files]}


#: What the command answers, by the request the input makes: `None` asks for the full run.
ANSWERS: dict[str | None, Callable[[Request], dict[str, Any]]] = {
    None: check,
    "formatted": formatted,
}


if __name__ == "__main__":
    sys.exit(main())
