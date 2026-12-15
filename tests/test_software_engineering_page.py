"""Each line of software-engineering's page of good practice ends with its name (#3988).

software-engineering DEC-007 point 1 has each line of a page end with its name in
brackets: the common name of the practice it states where it has one, and otherwise a
short name no other line of the page uses. A language's page names a line of the
general page by that name alone, so these tests read the general page as it is shipped
and fail on a line that ends with no name, on one whose last brackets hold a citation
rather than a name, and on two lines that share a name.
"""

from __future__ import annotations

from collections import Counter

import pytest

from tests.good_practice_pages import GENERAL_PAGE, Line, closing_brackets, marked_lines


def _nameless(line: Line) -> str | None:
    """Why `line` ends with no name, or None where it ends with one."""
    if line.name is None:
        return "it ends with no brackets"
    if not line.name.strip():
        return "its last brackets are empty"
    if "[" in line.name:
        return f"its last brackets hold a citation, not a name: ({line.name})"
    return None


_LINES = marked_lines(GENERAL_PAGE)


def test_the_page_has_marked_lines() -> None:
    assert _LINES


@pytest.mark.parametrize("line", _LINES, ids=[line.text[:60] for line in _LINES])
def test_each_line_ends_with_its_name(line: Line) -> None:
    assert _nameless(line) is None, (line.section, line.text)


def test_no_two_lines_share_a_name() -> None:
    counts = Counter(line.name for line in _LINES)
    assert [name for name, count in counts.items() if count > 1] == []


SECTION = "Tests"


@pytest.mark.parametrize(
    "name",
    [
        pytest.param(None, id="no brackets"),
        pytest.param(" ", id="empty brackets"),
        pytest.param("[software-engineering:DEC-006-development-process] point 8", id="a citation"),
    ],
)
def test_a_line_without_a_name_is_refused(name: str | None) -> None:
    assert _nameless(Line(SECTION, "A line.", name)) is not None


@pytest.mark.parametrize(
    "name",
    [
        pytest.param("hermetic tests", id="a name"),
        pytest.param("test isolation, deterministic tests", id="two common names"),
    ],
)
def test_a_line_with_a_name_is_taken(name: str) -> None:
    assert _nameless(Line(SECTION, "A line.", name)) is None


def test_closing_brackets_are_read_whole_and_only_at_the_line_s_end() -> None:
    assert closing_brackets("A (nested) line (a, b).") == "a, b"
    assert closing_brackets("A line ([record] point 8).") == "[record] point 8"
    assert closing_brackets("A line (aside) that goes on.") is None
