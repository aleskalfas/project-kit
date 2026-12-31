"""Each line of software-engineering's pages of good practice ends with its name (#3988).

software-engineering DEC-007 point 1 has each line of a page end with its name in
brackets: the common name of the practice it states where it has one, and otherwise a
short name no other line of the page uses. A language's page names a line of the
general page by that name alone, so these tests read the general page, and the page of
each kind of software (DEC-013), as they are shipped, and fail on a line that ends with no
name, on one whose last brackets hold a citation rather than a name, and on two lines that
share a name. A kind's page is read beside the general page, so the two share none either.
Each kind's page marks every line of its Security section `[block]`, as DEC-013 point 12 has
it, with no evidence asked.

A page may also ask questions, which a piece's short design answers (DEC-007 point 1). A
question is no rule, so it carries no mark and no name.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest

from tests.good_practice_pages import (
    GENERAL_PAGE,
    KIND_PAGES,
    QUESTIONS,
    Line,
    closing_brackets,
    items_under,
    marked_lines,
)


def _nameless(line: Line) -> str | None:
    """Why `line` ends with no name, or None where it ends with one."""
    if line.name is None:
        return "it ends with no brackets"
    if not line.name.strip():
        return "its last brackets are empty"
    if "[" in line.name:
        return f"its last brackets hold a citation, not a name: ({line.name})"
    return None


_OF_KINDS = sorted(KIND_PAGES.glob("*.md"))
_PAGES = [GENERAL_PAGE, *_OF_KINDS]
_LINES = [line for page in _PAGES for line in marked_lines(page)]


@pytest.mark.parametrize("page", _PAGES, ids=lambda page: page.name)
def test_a_page_has_marked_lines_and_leaves_no_item_unmarked(page: Path) -> None:
    items = [raw for raw in page.read_text(encoding="utf-8").splitlines() if raw.startswith("- ")]
    assert items
    assert len(marked_lines(page)) + len(items_under(page, QUESTIONS)) == len(items)


@pytest.mark.parametrize("page", _PAGES, ids=lambda page: page.name)
def test_a_page_s_questions_are_questions_with_no_mark_and_no_name(page: Path) -> None:
    questions = items_under(page, QUESTIONS)
    assert [raw for raw in questions if not raw.endswith("?") or "`[" in raw] == []


def test_the_web_frontend_s_page_asks_its_questions() -> None:
    assert items_under(KIND_PAGES / "web-frontend.md", QUESTIONS)


@pytest.mark.parametrize("line", _LINES, ids=[line.text[:60] for line in _LINES])
def test_each_line_ends_with_its_name(line: Line) -> None:
    assert _nameless(line) is None, (line.section, line.text)


@pytest.mark.parametrize("page", _OF_KINDS, ids=lambda page: page.name)
def test_no_two_lines_read_together_share_a_name(page: Path) -> None:
    counts = Counter(line.name for line in [*marked_lines(GENERAL_PAGE), *marked_lines(page)])
    assert [name for name, count in counts.items() if count > 1] == []


@pytest.mark.parametrize("page", _OF_KINDS, ids=lambda page: page.name)
def test_a_kind_s_page_marks_each_of_its_security_lines_block(page: Path) -> None:
    security = items_under(page, "Security")
    assert security
    assert [raw for raw in security if not raw.startswith("- `[block]` ")] == []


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
