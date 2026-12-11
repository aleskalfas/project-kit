"""Python's page of good practice ties each line to the general page (#3738).

software-engineering DEC-007 point 5 has a language's page hold the form a line of the
general page takes in the language, and the language's own faults. So each line of
software-engineering-python's page names, in its closing brackets, the general line
whose form it gives: by the practice that line names, by that line's opening words in
quotes where it names none, or as `Python's own:` a fault no general line covers. The
page's sections are the general page's, in its order.

These tests read both pages as they are shipped and fail where a bracket names no line
of the general page, in the section the Python line sits in.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import NamedTuple

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
GENERAL_PAGE = REPO_ROOT / ".pkit/capabilities/software-engineering/good-practice.md"
PYTHON_PAGE = REPO_ROOT / ".pkit/capabilities/software-engineering-python/good-practice.md"
PYTHON_S_OWN = "Python's own:"

_MARKED_LINE = re.compile(r"^- `\[(?:block|advisory)\]` (?P<text>.+)$")


class Line(NamedTuple):
    section: str
    text: str
    practice: str | None


def _closing_brackets(text: str) -> str | None:
    """The content of the brackets a line ends with, before its full stop, if any."""
    body = text.rstrip().removesuffix(".")
    if not body.endswith(")"):
        return None
    depth = 0
    for index in range(len(body) - 1, -1, -1):
        depth += {")": 1, "(": -1}.get(body[index], 0)
        if depth == 0:
            return body[index + 1 : -1]
    return None


def _lines(page: Path) -> list[Line]:
    section = ""
    lines: list[Line] = []
    for raw in page.read_text(encoding="utf-8").splitlines():
        if raw.startswith("## "):
            section = raw.removeprefix("## ").strip()
            continue
        marked = _MARKED_LINE.match(raw)
        if marked:
            text = marked["text"]
            lines.append(Line(section, text, _closing_brackets(text)))
    return lines


def _sections(page: Path) -> list[str]:
    return [
        raw.removeprefix("## ").strip()
        for raw in page.read_text(encoding="utf-8").splitlines()
        if raw.startswith("## ")
    ]


def _unresolved(line: Line, general: list[Line]) -> str | None:
    """Why `line`'s bracket names no line of the general page in its section, or None."""
    practice = line.practice
    if not practice:
        return "it ends with no bracket naming a line of the general page"
    if practice.startswith(PYTHON_S_OWN):
        if practice.removeprefix(PYTHON_S_OWN).strip():
            return None
        return f"its {PYTHON_S_OWN!r} bracket names no fault"
    in_section = [g for g in general if g.section == line.section]
    if len(practice) > 1 and practice.startswith('"') and practice.endswith('"'):
        opening = practice[1:-1]
        found = [g for g in in_section if g.text.startswith(opening)]
        if len(found) != 1:
            return f"{len(found)} general lines of {line.section!r} open with {opening!r}"
        if found[0].practice is not None:
            return f"the general line it quotes names its practice, ({found[0].practice})"
        return None
    if any(g.practice == practice for g in in_section):
        return None
    return f"no general line of {line.section!r} names the practice ({practice})"


_PYTHON_LINES = _lines(PYTHON_PAGE)


def test_the_page_s_sections_are_the_general_page_s_in_its_order() -> None:
    general = _sections(GENERAL_PAGE)
    python = _sections(PYTHON_PAGE)
    assert set(python) <= set(general), sorted(set(python) - set(general))
    assert python == [section for section in general if section in python]


@pytest.mark.parametrize("line", _PYTHON_LINES, ids=[line.text[:60] for line in _PYTHON_LINES])
def test_each_line_names_a_line_of_the_general_page_in_its_section(line: Line) -> None:
    assert _unresolved(line, _lines(GENERAL_PAGE)) is None, (line.section, line.text)


DATA = "Data and errors"
MODULES = "Modules and boundaries"
GENERAL_SAMPLE = [
    Line(DATA, "Input is checked once, where it enters.", "parse, don't validate"),
    Line(MODULES, "A module reaches another by its name.", None),
]


@pytest.mark.parametrize(
    ("section", "practice"),
    [
        pytest.param(DATA, "parse, do not validate", id="a practice spelled otherwise"),
        pytest.param(MODULES, "parse, don't validate", id="a practice of another section"),
        pytest.param(MODULES, '"A module loads another"', id="words no line opens with"),
        pytest.param(DATA, '"Input is checked once"', id="words of a line with a practice"),
        pytest.param(DATA, "Python's own: ", id="Python's own fault with no name"),
        pytest.param(DATA, None, id="no bracket"),
    ],
)
def test_a_bracket_that_names_no_general_line_is_refused(
    section: str, practice: str | None
) -> None:
    assert _unresolved(Line(section, "A line.", practice), GENERAL_SAMPLE) is not None


@pytest.mark.parametrize(
    ("section", "practice"),
    [
        pytest.param(DATA, "parse, don't validate", id="a practice of its section"),
        pytest.param(MODULES, '"A module reaches another"', id="opening words"),
        pytest.param(DATA, "Python's own: a fault", id="Python's own fault"),
    ],
)
def test_a_bracket_that_names_a_general_line_is_taken(section: str, practice: str | None) -> None:
    assert _unresolved(Line(section, "A line.", practice), GENERAL_SAMPLE) is None


def test_closing_brackets_are_read_whole_and_only_at_the_line_s_end() -> None:
    assert _closing_brackets("A (nested) line (a, b).") == "a, b"
    assert _closing_brackets("A line ([record] point 8).") == "[record] point 8"
    assert _closing_brackets("A line (aside) that goes on.") is None
