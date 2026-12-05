"""The command's interpreter: the numbers in force, each under the tool it sets
([software-engineering-python:DEC-001-python-floor] point 9;
[software-engineering-python:DEC-002-duplicate-code-check] point 5).

Each number of `answer.NUMBERS` is read from the bundle's `settings/limits.toml`, with the
number the project sets in the `[tool.software-engineering-python]` table of its
`pyproject.toml` over it. A key of that table that names no number, or a value that is not a
whole number from 0, is a finding of the rule `unknown-number`, under the counter, whose
findings of that rule a project already has. The finder needs a smallest stretch, so a
`duplicate-*` number below 1 is read as 1.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from _lib import answer, plain_toml

#: The bundle's numbers.
LIMITS = Path(__file__).resolve().parents[2] / "settings" / "limits.toml"

#: The table of the project's `pyproject.toml` that holds its numbers (DEC-001 point 9).
NUMBERS_TABLE = "tool.software-engineering-python"

#: The rule of a key of the project's table that names no number.
UNKNOWN_NUMBER = "unknown-number"

#: The finder's numbers, which count at least one statement.
_AT_LEAST_ONE = (answer.DUPLICATE_RUN, answer.DUPLICATE_FUNCTION)

#: Every number, in the order its tools come, and the tool each sets.
_EVERY = tuple(name for names in answer.NUMBERS.values() for name in names)
_TOOL_OF = {name: tool for tool, names in answer.NUMBERS.items() for name in names}


def part(tree: Path) -> tuple[answer.Part, dict[str, int]]:
    """The answer's `numbers` and the findings on the project's table, and each number's
    value in force (module docstring)."""
    numbers, findings = read_numbers(tree)
    rows = [
        {"tool": _TOOL_OF[name], "measure": name, "value": v, "bundle": b, "configuration": c}
        for name, (v, b, c) in sorted(numbers.items())
    ]
    values = {name: value for name, (value, _, _) in numbers.items()}
    return answer.Part(findings=findings, fields={"numbers": rows}), values


def read_numbers(
    tree: Path,
) -> tuple[dict[str, tuple[int, int, str | None]], list[dict[str, Any]]]:
    """Each number in force, with the bundle's and the configuration that set it, and a
    finding for each key of the project's table that names no number or holds no whole
    number from 0."""
    own = plain_toml.read_table(LIMITS.read_text(encoding="utf-8"), None) or {}
    numbers: dict[str, tuple[int, int, str | None]] = {}
    for name in _EVERY:
        value = own[name][0]
        numbers[name] = (value, value, None)
    findings: list[dict[str, Any]] = []
    project = tree / "pyproject.toml"
    if not project.is_file():
        return numbers, findings
    table = plain_toml.read_table(project.read_text(encoding="utf-8"), NUMBERS_TABLE) or {}
    for key, (value, line) in sorted(table.items()):
        if key not in numbers:
            message = (
                f"`{key}` in [{NUMBERS_TABLE}] names no number; the numbers are {', '.join(_EVERY)}"
            )
        elif type(value) is not int or value < 0:
            message = f"`{key}` in [{NUMBERS_TABLE}] is not a whole number from 0"
        else:
            read = max(value, 1) if key in _AT_LEAST_ONE else value
            numbers[key] = (read, numbers[key][1], "pyproject.toml")
            continue
        findings.append(
            answer.finding(answer.COUNTER, UNKNOWN_NUMBER, "pyproject.toml", line, message)
        )
    return numbers, findings
