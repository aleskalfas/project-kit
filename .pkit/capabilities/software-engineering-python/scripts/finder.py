"""software-engineering-python capability — the finder of copies, on the project's
interpreter ([software-engineering-python:DEC-002-duplicate-code-check];
[software-engineering:DEC-012-copy-findings-by-origin] point 1).

The bundle's command runs it with the project's own interpreter, as
`python -I <scripts> find`, so it reads the syntax of the Python the project writes. It
takes one JSON document on standard input, `{"tree", "files", "numbers"}`, where `files` is
the whole program, and prints one: `{"copies", "exceptions", "findings"}`.

- **It reads** each `.py` file the input names, never a stub (`.pyi`), and parses it. A
  file it cannot read or parse it skips, so such a file is no original (DEC-002 point 1).
- **It finds** each block of code alike other code (`_lib.stretches`), and reports it as a
  copy finding of the rule `duplicate-code`, on the block's first line, naming its lines of
  code and each stretch alike a part of it.
- **It marks** a block excepted where a `# floor: allow[duplicate-code]` of its file excepts
  it (`_lib.forms.excepts`), and reports the entry of each form that excepts a block, with
  the findings on that form.

It takes nothing from the change, so its answer depends on the code alone (DEC-012 point 1).
Standard library only, on every Python from 3.9.
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path
from typing import Any

from _lib import forms, stretches, syntax
from _lib.answer import DUPLICATE_CODE, DUPLICATE_FUNCTION, DUPLICATE_RUN, FINDER, finding

#: The files the finder reads.
READ = ".py"


def answer(document: dict[str, Any]) -> dict[str, Any]:
    """The finder's answer to one input document (module docstring)."""
    tree = Path(str(document["tree"]))
    numbers = document["numbers"]
    sources = dict(_parsed(tree, document["files"]))
    found = stretches.blocks(sources, numbers[DUPLICATE_RUN], numbers[DUPLICATE_FUNCTION])
    read: dict[str, tuple[forms.Forms, int | None]] = {}
    copies: list[dict[str, Any]] = []
    excepting: set[tuple[str, int]] = set()
    for block in found:
        if block.file not in read:
            text, parsed = sources[block.file]
            first = syntax.first_statement(parsed)
            # Only a form that names the rule excepts a copy, so a file whose text never
            # names it is not read for its forms.
            held = forms.read(block.file, text, first) if DUPLICATE_CODE in text else None
            read[block.file] = held or forms.Forms(block.file), first
        held, first = read[block.file]
        lines = [a.line for a in held.allows if forms.excepts(a, block.first, block.last, first)]
        excepting.update((block.file, line) for line in lines)
        copies.append(_copy(block, excepted=bool(lines)))
    exceptions: list[dict[str, Any]] = []
    on_forms: list[dict[str, Any]] = []
    for file, line in sorted(excepting):
        held = read[file][0]
        exceptions.extend(e for e in held.reported if e["line"] == line and e["tool"] == FINDER)
        on_forms.extend(f for f in held.findings if f["line"] == line)
    return {"copies": copies, "exceptions": exceptions, "findings": on_forms}


def _parsed(tree: Path, files: list[str]) -> list[tuple[str, tuple[str, ast.Module]]]:
    """Each `.py` file of `files` that can be read and parsed, with its text and tree."""
    parsed: list[tuple[str, tuple[str, ast.Module]]] = []
    for path in files:
        if not path.endswith(READ):
            continue
        try:
            with open(tree / path, encoding="utf-8") as handle:
                text = handle.read()
            parsed.append((path, (text, ast.parse(text, filename=path))))
        except (OSError, UnicodeDecodeError, SyntaxError, ValueError):
            continue
    return parsed


def _copy(block: stretches.Block, *, excepted: bool) -> dict[str, Any]:
    """The copy finding of `block`, its message naming each stretch alike a part of it."""
    places = "; ".join(f"{file} lines {start} to {end}" for file, start, end in block.alike)
    message = (
        f"lines {block.first} to {block.last} are alike other code, at {places}: share the "
        "code, by importing it or by moving both into a module they share"
    )
    return {
        **finding(FINDER, DUPLICATE_CODE, block.file, block.first, message),
        "copy": {
            "lines": list(block.lines),
            "alike": [{"file": f, "start": s, "end": e} for f, s, e in block.alike],
            "excepted": excepted,
        },
    }


def main() -> int:
    print(json.dumps(answer(json.loads(sys.stdin.read()))))
    return 0
