"""The project's interpreter: the comments one file holds, and the counter's caps on its
comment blocks and docstrings ([software-engineering-python:DEC-001-python-floor] point 12).

- **A comment block** is the lines in a row that each hold a comment alone on its line; a
  blank line or a line of code ends it. Its length is its lines but those that hold a form of
  suppression, or the reason of a form read only alone on its line: they neither count nor
  end the block. The comments in a row from a file's first line, such as a shebang, an
  encoding or a licence, are no block.
- **A docstring's paragraphs** are its runs of lines that a blank line separates, once
  cleaned as `inspect.cleandoc` cleans them.

A block or a docstring over its cap is one finding of the counter, under the rule that names
the cap, with the measure, the limit and the value a finding on a limit gives.

It reads no file and runs nothing: it is given the file's text and its docstrings.
"""

from __future__ import annotations

import inspect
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
    """One comment block: its first and last line, and the lines that count."""

    first: int
    last: int
    counted: int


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
    return [
        Block(run[0], run[-1], sum(1 for row in run if row not in uncounted))
        for run in runs
        if any(row not in uncounted for row in run)
    ]


def paragraphs(text: str) -> int:
    """The paragraphs of a docstring's `text`: its runs of lines a blank line separates."""
    count = 0
    blank = True
    for line in inspect.cleandoc(text).splitlines():
        if line.strip() and blank:
            count += 1
        blank = not line.strip()
    return count


def over(
    path: str,
    found: Iterable[Block],
    docstrings: Iterable[tuple[str, int, str]],
    caps: Mapping[str, int],
) -> list[dict[str, Any]]:
    """A finding for each comment block `found` and each docstring over its cap, a docstring
    given by its owner's name, its first line and its text; a cap `caps` does not give is not
    held."""
    findings: list[dict[str, Any]] = []
    lines = caps.get(answer.COMMENT_LINES)
    for block in found if lines is not None else ():
        if block.counted > lines:
            message = (
                f"a comment block of {block.counted} lines in a row, over its limit of {lines}"
            )
            finding = answer.finding(
                answer.COUNTER, answer.COMMENT_LINES, path, block.first, message
            )
            findings.append(_on_limit(finding, lines, block.counted))
    cap = caps.get(answer.DOCSTRING_PARAGRAPHS)
    for name, line, text in docstrings if cap is not None else ():
        value = paragraphs(text)
        if value > cap:
            message = f"`{name}`: a docstring of {value} paragraphs, over its limit of {cap}"
            finding = answer.finding(
                answer.COUNTER, answer.DOCSTRING_PARAGRAPHS, path, line, message
            )
            findings.append({**_on_limit(finding, cap, value), "item": name})
    return findings


def _on_limit(finding: dict[str, Any], limit: int, value: int) -> dict[str, Any]:
    """`finding` with the measure, the limit and the value a finding on a limit gives."""
    return {**finding, "measure": finding["rule"], "limit": limit, "value": value}
