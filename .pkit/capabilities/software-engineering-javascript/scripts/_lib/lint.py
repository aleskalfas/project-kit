"""Biome's lint, under the project's settings and under the bundle's patterns
([software-engineering-javascript:DEC-001-javascript-typescript-floor] points 2 to 4).

- **Two runs.** Biome looks for a pattern named in settings a project extends beside the
  project's configuration, not beside the bundle's, so the bundle's settings cannot carry
  their patterns. They run apart, under settings of the bundle's own, which no project's
  configuration turns off.
- **A size is a measure.** Each finding of a rule of `answer.SIZE_RULES` is given apart, with
  the value and the limit its message states.
- **What each run says of a suppression.** Neither run applies the other's rules, so each
  calls a suppression of the other's unused. The patterns' run answers for a comment that
  names a pattern, and the project's for every other.
- **No file passes in silence.** A file the project's settings leave out of Biome's lint is a
  finding, and so is one a pattern failed on. A file Biome cannot read, such as one that does
  not parse, gives one finding, Biome's first, and nothing else reports on it.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from _lib import answer, tools
from _lib.projects import PATTERNS, Biome, in_tree

#: The rule of a file that does not parse, of one the project's settings leave out, and of
#: one a pattern failed on.
PARSE = "parse"
LEFT_OUT = "left-out"
PATTERN_FAILED = "pattern-failed"

#: Biome's categories on a suppression start so.
SUPPRESSIONS = "suppressions/"

#: How many files one run names, so no system refuses its arguments.
_AT_ONCE = 400

#: The bundle's patterns start each message with their own name, the one a suppression takes.
_PATTERN_RULE = re.compile(r"(?P<name>page-writes|style-colours|element-colours): ")
_NAMES_A_PATTERN = re.compile(r"biome-ignore(?:-all|-start|-end)?\s+lint/plugin\b")
_SIZE = {
    answer.STATEMENTS: re.compile(r"\((?P<value>\d+)\)\D*(?P<limit>\d+)"),
    answer.COMPLEXITY: re.compile(r"of (?P<value>\d+) \D*(?P<limit>\d+)"),
    answer.PARAMETERS: re.compile(r"has (?P<value>\d+) \D*(?P<limit>\d+)"),
}


@dataclass(frozen=True)
class Diagnostic:
    """One thing Biome reported: its category, its message, and where, `line` and `column`
    from 1, or None where it names no line; `until` is the line and the column it ends at."""

    category: str
    message: str
    file: str
    line: int | None = None
    column: int = 1
    until: tuple[int, int] = (1, 1)


@dataclass(frozen=True)
class Size:
    """One size over its limit, and the point in the function Biome names it at."""

    measure: str
    value: int
    limit: int
    at: Diagnostic


@dataclass
class Linted:
    """What both runs found: the findings and the sizes, and the files Biome cannot read."""

    findings: list[Diagnostic] = field(default_factory=list)
    sizes: list[Size] = field(default_factory=list)
    unparsed: set[str] = field(default_factory=set)


def part(biome: Biome, files: Sequence[str]) -> Linted:
    """What Biome finds in `files` under the project's settings and the patterns."""
    linted = Linted()
    for found in _broken_once(diagnose(biome, "lint", files)):
        if _breaks(found):
            linted.unparsed.add(found.file)
        size = answer.SIZE_RULES.get(found.category)
        if size is not None:
            linted.sizes.append(_size(size.measure, found))
        elif not _answered_by_the_other(biome, found, patterns=False):
            linted.findings.append(found)
    parsed = [f for f in files if f not in linted.unparsed]
    for found in _broken_once(diagnose(biome, "lint", parsed, patterns=True)):
        rule = _PATTERN_RULE.match(found.message) if found.category == "plugin" else None
        if rule is not None:
            linted.findings.append(replace(found, category=f"plugin/{rule.group('name')}"))
        elif found.category == "plugin" or _breaks(found):
            message = f"the bundle's patterns could not read this file: {found.message}"
            linted.findings.append(replace(found, category=PATTERN_FAILED, message=message))
        elif not _answered_by_the_other(biome, found, patterns=True):
            linted.findings.append(found)
    return linted


def diagnose(
    biome: Biome, command: str, files: Sequence[str], *, patterns: bool = False
) -> list[Diagnostic]:
    """Everything Biome's `command` reports on `files`, and one `left-out` for each file the
    settings leave out of it."""
    found: list[Diagnostic] = []
    for first in range(0, len(files), _AT_ONCE):
        named = files[first : first + _AT_ONCE]
        read, reported = _run(biome, command, named, patterns=patterns)
        found.extend(reported)
        if read < len(named):
            asked = [f for f in named if f not in {d.file for d in reported}]
            found.extend(_left_out(biome, command, asked, patterns=patterns))
    return found


def _run(
    biome: Biome, command: str, files: Sequence[str], *, patterns: bool
) -> tuple[int, list[Diagnostic]]:
    """How many of `files` Biome read, and what it reported on them."""
    proc = biome.run(
        command,
        "--reporter=json",
        "--max-diagnostics=none",
        files=files,
        settings=in_tree(PATTERNS, biome.tree) if patterns else None,
    )
    try:
        printed = json.loads(proc.stdout)
        summary, reported = printed["summary"], printed["diagnostics"]
        read = summary["unchanged"] + summary["changed"]
        return read, [_diagnostic(biome, item) for item in reported]
    except (ValueError, KeyError, TypeError) as exc:
        raise biome.failed(command, proc) from exc


def _diagnostic(biome: Biome, item: dict[str, Any]) -> Diagnostic:
    location = item.get("location") or {}
    start = location.get("start") or {}
    end = location.get("end") or start
    line = start.get("line")
    return Diagnostic(
        str(item["category"]).removeprefix("lint/"),
        str(item["message"]),
        biome.outside(str(location.get("path") or "")),
        line if isinstance(line, int) and line >= 1 else None,
        int(start.get("column") or 1),
        (int(end.get("line") or 1), int(end.get("column") or 1)),
    )


def _left_out(
    biome: Biome, command: str, files: Sequence[str], *, patterns: bool
) -> list[Diagnostic]:
    """A finding for each of `files`, those Biome reported nothing on, that it does not read
    when it is given the file alone."""
    alone = tools.for_each(lambda f: (f, _run(biome, command, [f], patterns=patterns)[0]), files)
    why = (
        f"the project's settings leave this file out of `biome {command}`, so Biome did not "
        f"check it: take it back in, or leave it out of the tool in the floor's project file "
        f"with a reason"
    )
    return [Diagnostic(LEFT_OUT, why, file) for file, read in alone if read == 0]


def _breaks(found: Diagnostic) -> bool:
    """Whether Biome could not read the file: it does not parse, or it is not UTF-8 text."""
    return found.category == PARSE or found.category.startswith(("fs/", "internalError"))


def _broken_once(reported: list[Diagnostic]) -> list[Diagnostic]:
    """What was reported, less all but the first on a file that does not parse."""
    first: dict[str, Diagnostic] = {}
    for found in reported:
        if _breaks(found):
            first.setdefault(found.file, found)
    return [d for d in reported if first.get(d.file, d) is d]


def _answered_by_the_other(biome: Biome, found: Diagnostic, *, patterns: bool) -> bool:
    """Whether the other run answers for the suppression `found` is on."""
    if not found.category.startswith(SUPPRESSIONS) or found.line is None:
        return False
    text = (biome.tree / found.file).read_text(encoding="utf-8", errors="replace")
    line = text.split("\n")[found.line - 1]
    return (_NAMES_A_PATTERN.search(line) is not None) is not patterns


def _size(measure: str, found: Diagnostic) -> Size:
    """The size a finding's message states."""
    stated = _SIZE[measure].search(found.message)
    if stated is None:
        raise tools.NoAnswer(f"Biome words a finding of {found.category} anew: {found.message}")
    return Size(measure, int(stated.group("value")), int(stated.group("limit")), found)
