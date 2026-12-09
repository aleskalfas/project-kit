"""The waits seam's section writer — `_lib/wait_lines` ([pkit:ADR-109] points 8 and 9).

It writes and removes the `## Dependencies` section's typed lines, the declaration
and its own lines of prose, in one rewrite. It reads each line through the section
reader, rewrites only the lines it writes, and leaves the rest of the body, its
provenance footer among it, as it read it. It writes each line plain, and reads one
that opens with a list marker the same.
"""

from __future__ import annotations

import pytest

from tests.in_process import load

(wait_lines, waits, body_sections, provenance) = load(
    "project-management", "wait_lines", "waits", "body_sections", "provenance"
)

FOOTER = (
    "\n\n<!-- pkit-provenance:start -->\n\n---\n<sub>pkit</sub>\n<!-- pkit-provenance:end -->\n"
)
BODY = (
    "Feature: #5\n\n## What\n\nIt waits.\n\n## Dependencies\n\n"
    "- Blocked by: nothing\n- #12, given for context\n\n## Related\n\n- #3"
)


def _change(**kw):
    return wait_lines.Change(**kw)


def _section(body: str):
    return waits.section(body, own=10)


def test_each_line_the_writer_writes_is_read_back_as_it_means() -> None:
    body = wait_lines.write(BODY, _change(add_typed=(20,), add_prose=(21,), undeclare=True))
    section = _section(body)
    assert [line.issue for line in section.typed] == [20]
    assert section.declarations == ()
    # The line of prose names its issue, and is no typed line.
    assert section.named == (12, 20, 21)
    assert wait_lines.prose_line(21) in body
    assert len(_section(wait_lines.write(BODY, _change(declare=True))).declarations) == 1


def test_the_rest_of_the_body_and_its_footer_are_left_as_they_were() -> None:
    body = wait_lines.write(BODY + FOOTER, _change(add_typed=(20,)))
    assert (
        body
        == BODY.replace(
            "- #12, given for context\n", "- #12, given for context\n\nBlocked by: #20\n"
        )
        + FOOTER
    )


def test_a_change_that_changes_nothing_gives_the_body_back() -> None:
    assert wait_lines.write(BODY, _change()) is BODY
    # The declaration is there already, and a wait is not removed that is not there.
    assert wait_lines.write(BODY, _change(declare=True, remove_typed=(30,))) is BODY


def test_a_line_already_there_is_not_written_again() -> None:
    once = wait_lines.write(BODY, _change(add_typed=(20,), add_prose=(21,)))
    assert wait_lines.write(once, _change(add_typed=(20,), add_prose=(21,))) is once


def test_removal_takes_every_typed_line_of_the_issue_and_only_the_writers_own_prose() -> None:
    body = BODY.replace(
        "- #12, given for context",
        "- Blocked by: #20, which decides\n* blocked by: #20\n"
        + wait_lines.prose_line(21)
        + "\n- #21 lands first",
    )
    removed = wait_lines.write(body, _change(remove_typed=(20,), remove_prose=(21,)))
    section = _section(removed)
    assert section.typed == ()
    assert "- #21 lands first" in removed
    assert wait_lines.prose_line(21) not in removed


def test_lines_in_a_comment_or_a_fence_are_never_rewritten() -> None:
    body = BODY.replace(
        "- #12, given for context", "<!--\n- Blocked by: #20\n-->\n```\n- Blocked by: #20\n```"
    )
    assert wait_lines.write(body, _change(remove_typed=(20,))) is body


def test_a_body_with_no_section_gains_one_at_its_end_before_the_footer() -> None:
    body = "Feature: #5\n\n## What\n\nx\n"
    assert wait_lines.write(body, _change(declare=True)) == (
        "Feature: #5\n\n## What\n\nx\n\n## Dependencies\n\nBlocked by: nothing\n"
    )
    footed = wait_lines.write("Feature: #5\n\n## What\n\nx" + FOOTER, _change(add_typed=(20,)))
    assert footed.endswith("## Dependencies\n\nBlocked by: #20" + FOOTER)


@pytest.mark.parametrize(
    ("change", "line"),
    [
        ({"add_typed": (20,)}, wait_lines.typed_line(20)),
        ({"declare": True}, wait_lines.declaration_line()),
        ({"add_prose": (20,)}, wait_lines.prose_line(20)),
    ],
    ids=["typed", "declaration", "prose"],
)
def test_a_body_whose_lines_end_in_crlf_keeps_the_line_written_before_its_footer(
    change, line: str
) -> None:
    # A body edited in GitHub's web editor ends its lines in `\r\n`: the footer is
    # still found, so the section goes before it, and the stamp keeps the section.
    body = ("Feature: #5\n\n## What\n\nx" + FOOTER).replace("\n", "\r\n")
    written = wait_lines.write(body, _change(**change))
    head, footer = written.split(provenance.MARKER_START)
    assert line in head.splitlines() and "Dependencies" not in footer
    stamped = provenance.stamp(written, provenance.Versions("1", "2", None))
    assert line in stamped.splitlines()
    assert stamped.count(provenance.MARKER_START) == 1


def test_an_empty_section_takes_the_lines_apart_from_the_next_heading() -> None:
    body = "Feature: #5\n\n## Dependencies\n## What\n"
    assert wait_lines.write(body, _change(add_typed=(4,))) == (
        "Feature: #5\n\n## Dependencies\n\nBlocked by: #4\n\n## What\n"
    )


def test_the_words_given_for_a_message_are_the_lines_the_writer_writes() -> None:
    assert wait_lines.typed_line(20) == wait_lines.typed_text("#20") == "Blocked by: #20"
    assert wait_lines.declaration_line() == wait_lines.declaration_text() == "Blocked by: nothing"
    assert isinstance(
        body_sections.kind_of(wait_lines.typed_line(20), label=wait_lines.LABEL),
        body_sections.TypedLine,
    )
    assert body_sections.kind_of(wait_lines.prose_line(20), label=wait_lines.LABEL) is None


def test_a_plain_line_follows_a_plain_line_directly() -> None:
    body = "Feature: #5\n\n## Dependencies\n\nBlocked by: #4\n"
    assert wait_lines.write(body, _change(add_typed=(20,))) == (
        "Feature: #5\n\n## Dependencies\n\nBlocked by: #4\nBlocked by: #20\n"
    )


@pytest.mark.parametrize("marker", ["", "- ", "* ", "1. "], ids=["plain", "-", "*", "1."])
def test_a_line_typed_with_or_without_a_list_marker_is_read_kept_and_removed_alike(
    marker: str,
) -> None:
    body = (
        f"Feature: #5\n\n## Dependencies\n\n{marker}Blocked by: #20\n{marker}Blocked by: nothing\n"
    )
    assert [line.issue for line in _section(body).typed] == [20]
    assert len(_section(body).declarations) == 1
    # Each is there already, so nothing is written again.
    assert wait_lines.write(body, _change(add_typed=(20,), declare=True)) is body
    removed = wait_lines.write(body, _change(remove_typed=(20,), undeclare=True))
    assert _section(removed).typed == () and _section(removed).declarations == ()
