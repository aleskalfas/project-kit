"""The body rules an issue body is checked against (DEC-010), as `body-format.yaml` carries them.

The one reader of these rules for every command that writes or checks an issue
body: `create-issue` before it files, `edit-issue` on a body edit, and
`validate-issue`, the command the `validate-body` procedure runs. Two parts:

- **The required sections** (`required_sections`): each section the type's entry
  under `bodies` lists and the body lacks, at the severity that entry gives it.
- **The universal rules** (`universal`): a heading of the first level, a
  `file:line` reference, and a `## Implementation` or `## How` section. Each is
  reported under its label, at the severity of the `universal_body_rules` entry
  whose `id` is that label. A schema with no such entry gives the rule's
  default. A line inside a fenced code block is no heading.

`check` gives both. `blocking` picks the findings that refuse: a command refuses
on any of them, and reports the rest.

What this module does not check is checked elsewhere: each command checks the
parent-ref first line itself, `placeholder_detection` checks the template's
leftovers, `use_case_citations` checks the use cases a body cites, and
`decision_ids` checks the decision ids it cites, through the backbone. Each of
those that reads a universal rule's severity reads it through `rule_severity`.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from typing import Any

#: One finding: its severity, its label, and what is wrong.
Finding = tuple[str, str, str]

REQUIRED_SECTION = "body.required-section"
H1 = "body.h1"
FILE_LINE = "body.file-line-refs"
RECIPE = "body.implementation-recipe"

#: The severities that refuse, as `validation-severity.yaml` names them.
BLOCKING = ("hard-reject", "bypassable-with-audit")

#: The severity of a universal rule the schema carries no entry for.
_DEFAULTS = {H1: "hard-reject", FILE_LINE: "warning", RECIPE: "warning"}

_SEVERITY = re.compile(r"\[validation-severity:([a-z-]+)\]")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
#: A list item's marker, a bullet or a number, ending the line or before a space.
_LIST_MARKER = re.compile(r"^ {0,3}(?:[-+*]|\d{1,9}[.)])(?= |$)")
#: A thematic break, such as `* * *`, which opens no list item.
_THEMATIC_BREAK = re.compile(r"^ {0,3}([-*_])(?: *\1){2,} *$")
#: The columns a tab advances to the next multiple of, as CommonMark reads it.
_TAB_STOP = 4
_H1 = re.compile(r"^# [^#]")
#: A match starts where no character of a path does, so a long run of them with
#: no `:digits` after it is read once rather than from each of its characters.
_FILE_LINE = re.compile(r"(?<![A-Za-z0-9_/.\-])[A-Za-z0-9_/.\-]+\.[a-z]+:\d+\b")
_RECIPE = re.compile(r"^## (Implementation|How)\s*$")


def check(body: str, structural_type: str | None, body_format: Mapping[str, Any]) -> list[Finding]:
    """Every finding on *body*: its required sections, then the universal rules."""
    return required_sections(body, structural_type, body_format) + universal(body, body_format)


def blocking(findings: list[Finding]) -> list[Finding]:
    """The findings that refuse."""
    return [finding for finding in findings if finding[0] in BLOCKING]


def required_sections(
    body: str, structural_type: str | None, body_format: Mapping[str, Any]
) -> list[Finding]:
    """Each section *structural_type*'s entry under `bodies` requires and *body* lacks."""
    if structural_type is None:
        return []
    bodies = body_format.get("bodies") or {}
    type_body = bodies.get(structural_type) if isinstance(bodies, Mapping) else None
    if not isinstance(type_body, Mapping):
        return []
    findings: list[Finding] = []
    for section in type_body.get("required_sections") or []:
        if not isinstance(section, Mapping):
            continue
        heading = str(section.get("heading", ""))
        if heading and heading not in body:
            findings.append(
                (
                    _severity(section.get("severity")) or "warning",
                    REQUIRED_SECTION,
                    f"missing required section {heading!r} ({structural_type} body).",
                )
            )
    return findings


def universal(body: str, body_format: Mapping[str, Any]) -> list[Finding]:
    """The universal rules *body* breaks, each at its severity in *body_format*."""
    findings: list[Finding] = []
    headings = list(lines_outside_fences(body))
    if any(_H1.match(line) for line in headings):
        findings.append(
            (
                rule_severity(body_format, H1),
                H1,
                "body contains an h1 (`# ...`) heading; the issue title "
                "is the h1. Use `## Title` for sections.",
            )
        )
    if _FILE_LINE.search(body):
        findings.append(
            (
                rule_severity(body_format, FILE_LINE),
                FILE_LINE,
                "body contains file:line references; line numbers go stale.",
            )
        )
    recipes = [line.strip() for line in headings if _RECIPE.match(line)]
    if recipes:
        findings.append(
            (
                rule_severity(body_format, RECIPE),
                RECIPE,
                f"body holds a {recipes[0]!r} section: a body describes the outcome, "
                "and how to build it belongs in the PR or a design doc.",
            )
        )
    return findings


def rule_severity(body_format: Mapping[str, Any], rule_id: str, default: str | None = None) -> str:
    """The severity of the universal rule whose `id` is *rule_id*, as its entry in
    *body_format* gives it; else *default*, else this module's default for the rule."""
    for rule in body_format.get("universal_body_rules") or []:
        if isinstance(rule, Mapping) and rule.get("id") == rule_id:
            severity = _severity(rule.get("severity"))
            if severity is not None:
                return severity
    return default if default is not None else _DEFAULTS[rule_id]


def _severity(token: Any) -> str | None:
    """The severity a `[validation-severity:<sev>]` token names, or None."""
    match = _SEVERITY.match(token) if isinstance(token, str) else None
    return match.group(1) if match else None


def lines_outside_fences(body: str) -> Iterator[str]:
    """The lines of *body* outside fenced code blocks, fences' own lines left out.

    A fence closes on a line of the same character, at least as long, with
    nothing after it. A backtick fence's opening line holds no other backtick.
    The lines of a fence never closed are read, so a fence this reader takes
    wrongly, such as one opened in a list item, hides no heading.
    """
    for _index, line in numbered_lines_outside_fences(body):
        yield line


def numbered_lines_outside_fences(
    body: str, *, in_list_items: bool = False
) -> Iterator[tuple[int, str]]:
    """The lines :func:`lines_outside_fences` gives, each with its index among
    ``body.splitlines()``, in the same order: the lines of a fence never closed
    come last.

    With ``in_list_items``, a fence nested in a list item, as CommonMark nests it,
    is left out too: one indented at most three columns past the start of the
    item's text, a tab advancing to the next fourth column. It closes on a line
    indented as far, and ends unclosed, its lines read where they stand, at the
    first line that is not blank and starts left of the item's text, where the
    item ends. A fence on the marker's own line, ``- ```yaml``, is one too. A line
    that only continues a paragraph lazily, left of its item's text, is read as
    ending the item.
    """
    fence = ""
    base = 0
    items: list[int] = []
    held: list[tuple[int, str]] = []
    for index, line in enumerate(body.splitlines()):
        spread = line.expandtabs(_TAB_STOP)
        indent = len(spread) - len(spread.lstrip(" "))
        if fence and in_list_items and spread.strip() and indent < base:
            fence = ""
            yield from held
            held = []
        if fence:
            rest = spread[base:]
            match = _FENCE.match(rest)
            if (
                match
                and match.group(1)[0] == fence[0]
                and len(match.group(1)) >= len(fence)
                and not rest[match.end() :].strip()
            ):
                fence, held = "", []
            else:
                held.append((index, line))
            continue
        base, rest = _in_list_items(spread, indent, items) if in_list_items else (0, spread)
        match = _FENCE.match(rest)
        if match and not (match.group(1)[0] == "`" and "`" in rest[match.end() :]):
            fence = match.group(1)
            continue
        yield index, line
    yield from held


def _in_list_items(spread: str, indent: int, items: list[int]) -> tuple[int, str]:
    """The column the text of the innermost list item ``spread`` lies in starts at,
    0 outside every item, and ``spread`` from that column on. ``spread`` is a line
    with its tabs expanded and ``indent`` leading spaces; ``items`` holds the column
    of each list item open before it, the innermost last, and is brought up to the
    line: a line that is not blank closes each item whose text starts right of it,
    and each marker it opens with opens an item. A blank line closes none, and
    gives no text."""
    if not spread.strip():
        return 0, ""
    while items and items[-1] > indent:
        items.pop()
    base = items[-1] if items else 0
    rest = spread[base:]
    while not _THEMATIC_BREAK.match(rest) and (marker := _LIST_MARKER.match(rest)):
        after = rest[marker.end() :]
        spaces = len(after) - len(after.lstrip(" "))
        # Text five or more spaces past the marker is code that starts one column after it.
        width = marker.end() + (spaces if after.strip() and spaces <= 4 else 1)
        base += width
        items.append(base)
        rest = rest[width:]
    return base, rest
