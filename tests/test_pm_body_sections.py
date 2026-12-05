"""The capability's one section reader — `_lib/body_sections` (ADR-109 point 7).

It reads every second-level section of a title, outside HTML comments, fenced
code blocks, code spans and the provenance footer, and gives the section's
lines, its typed lines of a label, its declarations that a Task waits for
nothing, its lines of the label that name neither, and every issue it names
(DEC-085 points 1 and 6).
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts"

LABEL = "Blocked by"


@pytest.fixture(scope="module")
def bs():
    sys.path.insert(0, str(SCRIPTS))
    try:
        yield importlib.import_module("_lib.body_sections")
    finally:
        sys.path.remove(str(SCRIPTS))


def _read(bs, body: str, *, own: int | None = None):
    return bs.read(body, "Dependencies", label=LABEL, own=own)


# ---- the section -------------------------------------------------------------


def test_every_section_of_the_title_is_read_up_to_the_next_heading_of_level_two(bs) -> None:
    body = (
        "Feature: #1\n\n## What\n\nSee #5.\n\n## Dependencies\n\n"
        "- #12 lands first\n\n### Notes\n\nalso #14\n\n"
        "## Doc impact\n\n- #15\n\n## dependencies\n\n- #16\n\n# Top\n\n#17\n"
    )
    section = _read(bs, body)
    assert section.lines == ("- #12 lands first", "### Notes", "also #14", "- #16")
    assert section.named == (12, 14, 16)


def test_a_body_with_no_section_of_the_title_gives_every_part_empty(bs) -> None:
    assert _read(bs, "## What\n\n#3\nBlocked by: #4\n") == bs.Section()
    assert _read(bs, "") == bs.Section()


def test_comments_fences_code_spans_and_the_footer_are_not_read(bs) -> None:
    body = (
        "## Dependencies\n\n"
        "<!-- Blocked by: #90 -->\n"
        "```\nBlocked by: #91\n```\n"
        "`Blocked by: #92`\n"
        "- Blocked by: #7\n\n"
        "<!-- pkit-provenance:start -->\n\n---\nBlocked by: #8\n"
    )
    section = _read(bs, body)
    assert [t.issue for t in section.typed] == [7]
    assert section.named == (7,)


# ---- the issues a section names --------------------------------------------------


def test_the_issues_named_leave_out_other_repositories_urls_entities_and_the_issue_itself(
    bs,
) -> None:
    body = (
        "## Dependencies\n\n"
        "- other/repo#91 and &#93;\n"
        "- https://github.com/o/r/issues/94\n"
        "- this Task, #42, and #96, then #96 again\n"
    )
    assert _read(bs, body, own=42).named == (96,)


def test_the_declaration_still_names_the_issues_its_words_name(bs) -> None:
    section = _read(bs, "## Dependencies\n\nBlocked by: nothing, though #12 relates\n")
    assert section.declarations == ("Blocked by: nothing, though #12 relates",)
    assert section.typed == ()
    assert section.named == (12,)


# ---- typed lines, declarations and lines that name neither ------------------------


def test_a_typed_line_records_the_first_issue_it_names(bs) -> None:
    body = (
        "## Dependencies\n\n"
        "- Blocked by: #42, whose record decides the form, and #43\n"
        "* Blocked by:#44\n"
        "1. blocked  BY: #45\n"
        "Blocked by: #46\n"
    )
    section = _read(bs, body)
    assert [(t.reference, t.issue) for t in section.typed] == [
        ("#42", 42),
        ("#44", 44),
        ("#45", 45),
        ("#46", 46),
    ]
    assert section.typed[0].line == "- Blocked by: #42, whose record decides the form, and #43"
    assert section.named == (42, 43, 44, 45, 46)


def test_a_typed_line_on_the_issue_itself_is_still_a_typed_line(bs) -> None:
    section = _read(bs, "## Dependencies\n\nBlocked by: #9\n", own=9)
    assert [t.issue for t in section.typed] == [9]
    assert section.named == ()


def test_a_first_reference_elsewhere_makes_a_typed_line_naming_no_issue_here(bs) -> None:
    body = (
        "## Dependencies\n\n"
        "- Blocked by: other/repo#3, then #4\n"
        "- Blocked by: https://github.com/o/r/issues/5\n"
        "- Blocked by: https://github.com/o/r/pull/6\n"
    )
    section = _read(bs, body)
    assert [(t.reference, t.issue) for t in section.typed] == [
        ("other/repo#3", None),
        ("https://github.com/o/r/issues/5", None),
        ("https://github.com/o/r/pull/6", None),
    ]
    assert section.named == (4,)


def test_the_declaration_is_no_typed_line(bs) -> None:
    body = (
        "## Dependencies\n\n- Blocked by: nothing\nBlocked by: Nothing.\nBlocked by: nothingness\n"
    )
    section = _read(bs, body)
    assert section.declarations == ("- Blocked by: nothing", "Blocked by: Nothing.")
    assert section.typed == ()
    assert section.neither == ("Blocked by: nothingness",)


def test_a_line_of_the_label_that_names_neither_is_given_apart(bs) -> None:
    body = (
        "## Dependencies\n\n"
        "- Blocked by: the auth work, #12\n"
        "- Blocked by:\n"
        "- Blocked by: `#13`\n"
        "- Blocked by: https://example.com/notes\n"
    )
    section = _read(bs, body)
    assert section.neither == (
        "- Blocked by: the auth work, #12",
        "- Blocked by:",
        "- Blocked by: ",
        "- Blocked by: https://example.com/notes",
    )
    assert section.typed == () and section.declarations == ()
    assert section.named == (12,)


def test_prose_that_mentions_the_label_mid_line_is_no_line_of_it(bs) -> None:
    body = "## Dependencies\n\nThis was Blocked by: #3 once.\n- Waits on #4\n"
    section = _read(bs, body)
    assert section.typed == () and section.neither == () and section.declarations == ()
    assert section.named == (3, 4)


def test_the_label_is_the_callers(bs) -> None:
    section = bs.read("## Related\n\nSee also: #8\n", "Related", label="See also")
    assert [t.issue for t in section.typed] == [8]


# ---- the first-line reader never takes a typed line ---------------------------------


def test_the_first_line_reader_takes_no_typed_line_for_a_parent(bs) -> None:
    """The parent-reading guard excepts the section reader since a typed line's
    label holds a space, which no label the first-line reader takes holds
    (ADR-109 point 7)."""
    parent_ref = importlib.import_module("_lib.body_parent_ref")
    assert parent_ref.named_issue("Blocked by: #3\n\n## What\n") is None
    assert parent_ref.named_issue("Feature: #3\n\n## What\n") == 3


# ---- one line, and where the sections lie ------------------------------------------


def test_kind_of_reads_one_line_as_read_reads_it(bs) -> None:
    typed = bs.kind_of("- Blocked by: #42, whose record decides", label=LABEL)
    assert typed == bs.TypedLine("- Blocked by: #42, whose record decides", "#42", 42)
    assert bs.kind_of("Blocked by: nothing", label=LABEL) == bs.DECLARATION
    assert bs.kind_of("- Blocked by: the review", label=LABEL) == bs.NEITHER
    assert bs.kind_of("- #42 lands first", label=LABEL) is None
    # A code span or a comment on the line is not read.
    assert bs.kind_of("`Blocked by: #42`", label=LABEL) is None
    assert bs.kind_of("<!-- Blocked by: #42 -->", label=LABEL) is None


def test_locate_finds_each_section_and_the_lines_read_finds_in_it(bs) -> None:
    body = (
        "## Dependencies\n"  # 0
        "a\n"  # 1
        "<!--\n## Hidden\n-->\n"  # 2-4
        "```\n## Fenced\n```\n"  # 5-7
        "b\n"  # 8
        "## What\n"  # 9
        "c\n"  # 10
        "## dependencies\n"  # 11
        "d\n"  # 12
    )
    places = bs.locate(body, "Dependencies")
    assert places == (bs.Place(0, 9, (1, 8)), bs.Place(11, 13, (12,)))
    assert bs.locate("## What\n\nx\n", "Dependencies") == ()
