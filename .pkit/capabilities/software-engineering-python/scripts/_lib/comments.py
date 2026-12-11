"""The project's interpreter: the comments one file holds, and the counter's caps on its
comment blocks and docstrings ([software-engineering-python:DEC-001-python-floor] point 12).

- **A comment block** is the lines in a row that each hold a comment alone on its line; a
  blank line or a line of code ends it. Its length is its lines but those that hold a form of
  suppression, or the reason of a form read only alone on its line: they neither count nor
  end the block. The comments in a row from a file's first line, such as a shebang, an
  encoding or a licence, are no block.
- **A docstring's paragraphs** are its runs of lines that a blank line separates, as many
  as once cleaned as `inspect.cleandoc` cleans them, since cleaning changes no blank line.

A block over its cap gives one finding of the counter for each line it counts past the cap,
on that line, and a docstring one for each paragraph past it, on the paragraph's first line,
so a block or a docstring that grows gives more. Each is under the rule that names the cap,
with the measure, the limit and the block's lines or the docstring's paragraphs as the value
a finding on a limit gives, and a docstring's names its owner as the item.

It reads no file and runs nothing: it is given the file's text and its docstrings.
"""

from __future__ import annotations

import io
import tokenize
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from _lib import answer


@dataclass(frozen=True)
class Comment:
    """One comment: its line, its text, and whether it stands alone on its line."""

    line: int
    text: str
    alone: bool


@dataclass(frozen=True)
class Block:
    """One comment block: the lines it counts, in order."""

    rows: tuple[int, ...]


@dataclass(frozen=True)
class Docstring:
    """One docstring: its owner's name, its first and last lines, and its text."""

    owner: str
    first: int
    last: int
    text: str


def read(source: str) -> list[Comment]:
    """Each comment of `source`, in order; none past a point it cannot tokenize."""
    found: list[Comment] = []
    lines = source.splitlines()
    try:
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type == tokenize.COMMENT:
                row, col = token.start
                found.append(Comment(row, token.string, not lines[row - 1][:col].strip()))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return found


def blocks(found: Iterable[Comment], uncounted: set[int]) -> list[Block]:
    """The comment blocks of a file's comments `found`, `uncounted` the lines that hold a
    form of suppression or its reason (module docstring)."""
    rows = sorted({c.line for c in found if c.alone})
    runs: list[list[int]] = []
    for row in rows:
        if runs and row == runs[-1][-1] + 1:
            runs[-1].append(row)
        else:
            runs.append([row])
    if runs and runs[0][0] == 1:
        runs = runs[1:]
    counted = [tuple(row for row in run if row not in uncounted) for run in runs]
    return [Block(rows) for rows in counted if rows]


def paragraphs(docstring: Docstring) -> list[int]:
    """The first line of each of `docstring`'s paragraphs, its runs of lines a blank line
    separates: its first line and the line's place in its text, and never past its last
    line, which an escaped line break in the text could reach."""
    starts: list[int] = []
    blank = True
    for offset, line in enumerate(docstring.text.splitlines()):
        if line.strip() and blank:
            starts.append(min(docstring.first + offset, docstring.last))
        blank = not line.strip()
    return starts


def over(
    path: str, found: Iterable[Block], docstrings: Iterable[Docstring], caps: Mapping[str, int]
) -> list[dict[str, Any]]:
    """A finding for each line a comment block `found` counts past its cap, and for each
    paragraph of a docstring past its cap (module docstring); a cap `caps` does not give is
    not held."""
    findings: list[dict[str, Any]] = []
    lines = caps.get(answer.COMMENT_LINES)
    for block in found if lines is not None else ():
        value = len(block.rows)
        for place, row in enumerate(block.rows[lines:], start=lines + 1):
            message = (
                f"line {place} of a comment block of {value} lines in a row, "
                f"over its limit of {lines}"
            )
            finding = answer.finding(answer.COUNTER, answer.COMMENT_LINES, path, row, message)
            findings.append(_on_limit(finding, lines, value))
    cap = caps.get(answer.DOCSTRING_PARAGRAPHS)
    for docstring in docstrings if cap is not None else ():
        starts = paragraphs(docstring)
        for place, line in enumerate(starts[cap:], start=cap + 1):
            message = (
                f"`{docstring.owner}`: paragraph {place} of a docstring of {len(starts)} "
                f"paragraphs, over its limit of {cap}"
            )
            finding = answer.finding(
                answer.COUNTER, answer.DOCSTRING_PARAGRAPHS, path, line, message
            )
            findings.append({**_on_limit(finding, cap, len(starts)), "item": docstring.owner})
    return findings


def _on_limit(finding: dict[str, Any], limit: int, value: int) -> dict[str, Any]:
    """`finding` with the measure, the limit and the value a finding on a limit gives."""
    return {**finding, "measure": finding["rule"], "limit": limit, "value": value}
