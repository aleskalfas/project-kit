#!/usr/bin/env python3
"""software-engineering capability — landing-check: the floor's check at
project-management's landing ([software-engineering:DEC-005-floor-of-checks] point 2;
[project-management:DEC-089-landing-checks-slot] point 2).

The command software-engineering's entry of project-management's point for checks at
the landing, `pkit::work-tracking:landing-checks`, names. The backbone's means runs it
from the root of the tree the landing command runs in, with the point's input on
standard input: `{"base": <commit>, "head": <commit>}`, the tip of the branch the pull
request targets and its head. It runs the floor's check (`check.run_check`) on the head
as a commit, against that tip as the base, so the head is compared with where it left
the tip, read from git objects, and copied into the agent workspace as the floor's check
copies a commit (DEC-005 point 2). The bundles, a project's own among them, and the tools
they run are the tree's, as installed there (DEC-089 point 3).

It prints the point's answer, `{"findings": [...]}`: each of the floor's findings in the
point's form, the floor's own field for field, its bundle as the finding's part. It exits
zero whenever it ran the check, whatever it found: a finding that fails is one of standing
`new`, and the base or the head it could not read is such a finding, as in the floor's
check. Input it cannot read is a usage error (exit 2), which the landing reads as no
answer.

Standard library only, on Python 3.9, as the floor's check is.

Usage:
  pkit software-engineering landing-check [--json] < input.json
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from collections.abc import Mapping
from pathlib import Path
from types import ModuleType
from typing import Any

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))


def _load_floor() -> ModuleType:
    """The floor's check, `check.py` beside this script, loaded as a module so this
    command runs its own `run_check` rather than a copy of it."""
    spec = importlib.util.spec_from_file_location("software_engineering_check", _HERE / "check.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


floor = _load_floor()

#: A commit's full id, as the point's input gives it.
_COMMIT = re.compile(r"[0-9a-f]{40}([0-9a-f]{24})?")
#: The keys of a finding on a limit, carried over as they are.
_LIMIT_KEYS = ("measure", "limit", "value", "item")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pkit software-engineering landing-check",
        description=(
            "Run the floor of checks on a pull request's head against its base's tip, both "
            "commits given on standard input, and print the findings in the form of "
            "project-management's point for checks at the landing (DEC-089)."
        ),
    )
    parser.add_argument(
        "--json", action="store_true", help="Accepted: the answer is always one JSON document."
    )
    parser.parse_args(argv)
    commits = read_input(sys.stdin.read())
    if isinstance(commits, str):
        print(f"landing-check: {commits}", file=sys.stderr)
        return 2
    base, head = commits
    report = floor.run_check(Path.cwd(), base, head)
    print(json.dumps(answer(report.document()), sort_keys=True))
    return 0


def read_input(text: str) -> tuple[str, str] | str:
    """The base and the head the input names, or why it names none."""
    try:
        document = json.loads(text)
    except ValueError:
        return "the input is not one JSON document"
    if not isinstance(document, Mapping):
        return "the input is not an object"
    found: list[str] = []
    for key in ("base", "head"):
        value = document.get(key)
        if not isinstance(value, str) or not _COMMIT.fullmatch(value):
            return f"the input's `{key}` is not a commit's full id"
        found.append(value)
    return found[0], found[1]


def answer(document: Mapping[str, Any]) -> dict[str, Any]:
    """The floor's check's document as the point's answer."""
    return {"findings": [finding(f) for f in document.get("findings", [])]}


def finding(found: Mapping[str, Any]) -> dict[str, Any]:
    """One of the floor's findings in the point's form: its bundle as its part."""
    rule = str(found.get("rule") or "")
    mapped: dict[str, Any] = {
        "part": found.get("bundle") or None,
        "tool": found.get("tool") or None,
        "rule": rule,
        "file": found.get("file") or None,
        "line": found.get("line"),
        "message": str(found.get("message") or rule),
        "standing": found.get("standing"),
    }
    mapped.update({key: found[key] for key in _LIMIT_KEYS if key in found})
    return mapped


if __name__ == "__main__":
    sys.exit(main())
