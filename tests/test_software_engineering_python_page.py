"""Python's page of good practice ties each line to the general page (#3738, #3988).

software-engineering DEC-007 point 5 has a language's page hold the form a line of the
general page takes in the language, ending with that general line's name in brackets,
and the language's own faults, each ending with a bracket that says the fault is the
language's own and names it. So each line of software-engineering-python's page ends
with the name of a general line of its section, or with `Python's own:` and a fault's
name. Every general line has a name (DEC-007 point 1), so a bracket quoting a general
line's opening words is refused. The page's sections are the general page's, in its
order.

These tests read both pages as they are shipped and fail where a bracket names no line
of the general page, in the section the Python line sits in.
"""

from __future__ import annotations

import pytest

from tests.good_practice_pages import GENERAL_PAGE, PYTHON_PAGE, Line, marked_lines, sections

PYTHON_S_OWN = "Python's own:"


def _unresolved(line: Line, general: list[Line]) -> str | None:
    """Why `line`'s bracket names no line of the general page in its section, or None."""
    name = line.name
    if not name:
        return "it ends with no bracket naming a line of the general page"
    if name.startswith(PYTHON_S_OWN):
        if name.removeprefix(PYTHON_S_OWN).strip():
            return None
        return f"its {PYTHON_S_OWN!r} bracket names no fault"
    if len(name) > 1 and name.startswith('"') and name.endswith('"'):
        return f"it quotes a general line's opening words, {name}, not its name"
    if any(g.name == name for g in general if g.section == line.section):
        return None
    return f"no general line of {line.section!r} is named ({name})"


_PYTHON_LINES = marked_lines(PYTHON_PAGE)


def test_the_page_s_sections_are_the_general_page_s_in_its_order() -> None:
    general = sections(GENERAL_PAGE)
    python = sections(PYTHON_PAGE)
    assert set(python) <= set(general), sorted(set(python) - set(general))
    assert python == [section for section in general if section in python]


@pytest.mark.parametrize("line", _PYTHON_LINES, ids=[line.text[:60] for line in _PYTHON_LINES])
def test_each_line_names_a_line_of_the_general_page_in_its_section(line: Line) -> None:
    assert _unresolved(line, marked_lines(GENERAL_PAGE)) is None, (line.section, line.text)


DATA = "Data and errors"
MODULES = "Modules and boundaries"
GENERAL_SAMPLE = [
    Line(DATA, "Input is checked once, where it enters.", "parse, don't validate"),
    Line(MODULES, "A module reaches another by its name.", "import by name"),
]


@pytest.mark.parametrize(
    ("section", "name"),
    [
        pytest.param(DATA, "parse, do not validate", id="a practice spelled otherwise"),
        pytest.param(MODULES, "parse, don't validate", id="a practice of another section"),
        pytest.param(MODULES, "import by path", id="a name no line has"),
        pytest.param(MODULES, '"A module reaches another"', id="a general line's opening words"),
        pytest.param(DATA, "Python's own: ", id="Python's own fault with no name"),
        pytest.param(DATA, None, id="no bracket"),
    ],
)
def test_a_bracket_that_names_no_general_line_is_refused(section: str, name: str | None) -> None:
    assert _unresolved(Line(section, "A line.", name), GENERAL_SAMPLE) is not None


@pytest.mark.parametrize(
    ("section", "name"),
    [
        pytest.param(DATA, "parse, don't validate", id="a practice of its section"),
        pytest.param(MODULES, "import by name", id="a short name of its section"),
        pytest.param(DATA, "Python's own: a fault", id="Python's own fault"),
    ],
)
def test_a_bracket_that_names_a_general_line_is_taken(section: str, name: str | None) -> None:
    assert _unresolved(Line(section, "A line.", name), GENERAL_SAMPLE) is None
