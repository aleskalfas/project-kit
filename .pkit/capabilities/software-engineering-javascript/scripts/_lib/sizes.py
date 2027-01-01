"""The bundle's measures: the lines of each file once formatted, and each function over a limit
of Biome's ([software-engineering-javascript:DEC-001-javascript-typescript-floor] point 3).

- **An exception** is a `floor: allow[<measure>]: <reason>`. For a file's lines it stands
  before the file's first code. For a function it stands on the function's head, or in the
  comments directly above it. An item one excepts is not measured, and one that excepts no
  item over its limit is a finding, `exception-unused`, as Biome's own unused ones are.
- **Functions of one name in one scope** are one item, at the largest.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from _lib import answer, functions
from _lib.forms import Allow
from _lib.lint import Size
from _lib.source import Source

UNUSED = "exception-unused"

#: The token before the first code of a script a system runs by its first line.
_SHEBANG = "JS_SHEBANG"


def of_file(
    source: Source, formatted: str, limit: int, sizes: Sequence[Size], allows: Sequence[Allow]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The measures of one file, and a finding for each exception that excepts nothing."""
    used: set[Allow] = set()
    measures: list[dict[str, Any]] = []
    lines = _count(formatted)
    file_wide = [a for a in allows if answer.FILE_LINES in a.names and _before_code(source, a)]
    if lines > limit and file_wide:
        used.update(file_wide)
    else:
        measures.append(
            {
                "tool": answer.ADAPTER,
                "measure": answer.FILE_LINES,
                "file": source.file,
                "item": None,
                "value": lines,
                "limit": limit,
                "start": 1,
                "end": max(1, _count(source.text)),
            }
        )
    largest: dict[tuple[str, str], dict[str, Any]] = {}
    for size in sizes:
        function = _function(source, size)
        excepting = [a for a in allows if size.measure in a.names and _on(source, a, function.head)]
        if excepting:
            used.update(excepting)
            continue
        held = largest.get((size.measure, function.name))
        if held is None or size.value > held["value"]:
            largest[size.measure, function.name] = {
                "tool": answer.BIOME,
                "measure": size.measure,
                "file": source.file,
                "item": function.name,
                "value": size.value,
                "limit": size.limit,
                "start": function.first,
                "end": function.last,
            }
    measures.extend(largest.values())
    return measures, [_unused(source.file, a) for a in allows if a not in used and _known(a)]


def _function(source: Source, size: Size) -> functions.Function:
    """The function `size` is of; one with no name, on the line Biome gives, where the tree
    holds none there."""
    line = size.at.line or 1
    found = functions.at(source.tree, source.offset(line, size.at.column))
    return found or functions.Function(functions.ANONYMOUS, line, line, range(line, line + 1))


def _count(text: str) -> int:
    """The lines of `text`, its last one whether or not a line break ends it."""
    return text.count("\n") + (not text.endswith("\n") and text != "")


def _before_code(source: Source, allow: Allow) -> bool:
    code = next((t for t in source.tree.root.tokens() if t.text and t.kind != _SHEBANG), None)
    return code is None or allow.start < code.start


def _on(source: Source, allow: Allow, head: range) -> bool:
    """Whether `allow` stands on a function's `head`, or in the comments directly above it."""
    if allow.line in head:
        return True
    above = head.start
    for comment in reversed(source.tree.comments):
        alone = source.lines[comment.line - 1].lstrip().startswith(("//", "/*"))
        if comment.last == above - 1 and alone:
            above = comment.line
    return above <= allow.line < head.start


def _known(allow: Allow) -> bool:
    return bool(allow.names) and all(name in answer.MEASURES for name in allow.names)


def _unused(file: str, allow: Allow) -> dict[str, Any]:
    names = ", ".join(allow.names)
    message = (
        f"`floor: allow[{names}]` excepts nothing over its limit: take it out or, for "
        f"{answer.FILE_LINES}, write it before the file's first code and, for a function, on the "
        f"line above it"
    )
    return answer.finding(answer.ADAPTER, UNUSED, file, allow.line, message)
