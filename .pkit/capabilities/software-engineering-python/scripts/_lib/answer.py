"""Both interpreters: the words and shapes of the bundle's answer, the vocabulary the
command's side and the project interpreter's side share
([software-engineering-python:DEC-001-python-floor] points 4, 7, 9 and 12;
[software-engineering-python:DEC-002-duplicate-code-check] points 3 and 5).

Data alone: the tools' names, the rule of a file that does not parse, the counter's
measures and its caps on comments, the finder's rule, the names a `# floor: allow[...]`
takes and the numbers of `settings/limits.toml`, each by the tool it belongs to, a finding's
form, and one part of the full answer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

#: The tools, as the bundle's entry and its findings name them.
RUFF = "ruff"
PYRIGHT = "pyright"
COUNTER = "counter"
FINDER = "finder"
#: The project's interpreter, which runs the counter and the finder.
PYTHON = "python"

#: The rule of a file that does not parse, as ruff names it and the counter names it too.
INVALID_SYNTAX = "invalid-syntax"

#: The counter's measures (DEC-001 point 4).
FILE_LINES = "file-lines"
STATEMENTS = "function-statements"
COMPLEXITY = "complexity"
PARAMETERS = "parameters"
MEASURES = (FILE_LINES, STATEMENTS, COMPLEXITY, PARAMETERS)

#: The counter's caps on comments, each the rule of its findings (DEC-001 point 12).
COMMENT_LINES = "comment-lines"
DOCSTRING_PARAGRAPHS = "docstring-paragraphs"
CAPS = (COMMENT_LINES, DOCSTRING_PARAGRAPHS)

#: The finder's rule, and its two numbers (DEC-002 points 3 and 5).
DUPLICATE_CODE = "duplicate-code"
DUPLICATE_RUN = "duplicate-run"
DUPLICATE_FUNCTION = "duplicate-function"

#: The names a `# floor: allow[...]` takes, by the tool that owns them.
ALLOW_NAMES = {COUNTER: MEASURES, FINDER: (DUPLICATE_CODE,)}

#: Each number of the bundle's `settings/limits.toml`, by the tool it sets.
NUMBERS = {COUNTER: MEASURES + CAPS, FINDER: (DUPLICATE_RUN, DUPLICATE_FUNCTION)}


def finding(tool: str, rule: str, file: str, line: int | None, message: str) -> dict[str, Any]:
    """A finding in the form of the floor's companion schema."""
    return {"tool": tool, "rule": rule, "file": file, "line": line, "message": message}


@dataclass(frozen=True)
class Part:
    """One tool's whole contribution to the full answer, which the command joins with the
    others in one way for every part: `findings`, `missing`, `settings` and
    `bundle_settings` are added in the parts' order; `exceptions` too, and the answer holds
    the key where any part gives a list, `None` being a part that read no forms; and each
    key of `fields`, such as `numbers` or `measures`, is given by one part alone."""

    findings: list[dict[str, Any]] = field(default_factory=list)
    exceptions: list[dict[str, Any]] | None = None
    fields: dict[str, Any] = field(default_factory=dict)
    missing: list[dict[str, str]] = field(default_factory=list)
    settings: list[dict[str, Any]] = field(default_factory=list)
    bundle_settings: list[dict[str, Any]] = field(default_factory=list)
