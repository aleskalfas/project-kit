"""The two questions a review asks where the person's setting hands merges on, and the
answers read back ([project-management:DEC-109-merges-on-the-setting] point 4)."""

from __future__ import annotations

import pytest

from tests.in_process import REPO, load

(ta, joined_verdict) = load("project-management", "two_answers", "joined_verdict")

NO = ta.Answer("no", missing=False)
MISSING = ta.Answer()


def _yes(*what: str) -> object:
    return ta.Answer("yes", what, missing=False)


def _unsure(*what: str) -> object:
    return ta.Answer("unsure", what, missing=False)


@pytest.mark.parametrize(
    ("line", "answer"),
    [
        ("Loosens: no", NO),
        ("Loosens: No.", NO),
        ("Loosens: no: only wording changes", NO),
        ("Loosens: yes: deletes the refund test.", _yes("deletes the refund test")),
        ("Loosens: yes — deletes `tests/a_b.py`", _yes("deletes `tests/a_b.py`")),
        ("Loosens: yes", _yes()),
        ("Loosens: unsure: may skip a check", _unsure("may skip a check")),
        ("**Loosens:** **yes**: drops a check", _yes("drops a check")),
        ("**Loosens: yes: drops a check**", _yes("drops a check")),
        ("- `loosens`: [Unsure] may skip a check", _unsure("may skip a check")),
        ("Loosens: no, but drops a lint rule", _unsure("drops a lint rule")),
        ("Loosens: no: nothing, except a lint rule", _unsure("nothing, except a lint rule")),
        ("Loosens: none that I found", MISSING),
        ("Loosens: probably not", MISSING),
        ("Loosens:", MISSING),
    ],
)
def test_an_answer_is_read_leniently_and_never_guessed(line: str, answer: object) -> None:
    assert ta.read(f"- [advisory] A point.\n\n{line}\nAlways waits: no").loosens == answer


def test_the_answers_are_the_lines_the_text_ends_with() -> None:
    ends = "Loosens: no\nAlways waits: yes: publishes a release"
    expected = ta.Answers(NO, _yes("publishes a release"))
    assert ta.read(f"Fine.\n\n{ends}") == expected
    assert ta.read(f"Fine.\n\n```\n{ends}\n```\n\n<!-- pkit-verdict -->\n") == expected


def test_a_line_a_finding_quotes_is_no_answer() -> None:
    quoted = "- [block] The brief is wrong:\n\nLoosens: no\nAlways waits: no\n\nMend that."
    assert ta.read(quoted) == ta.Answers(MISSING, MISSING)


def test_an_answer_given_twice_counts_as_the_stronger() -> None:
    assert ta.read("Loosens: yes: drops a check\nLoosens: no").loosens == _yes("drops a check")


def test_the_readings_join_as_the_strongest_with_its_words() -> None:
    def joined(*lines: str) -> object:
        return ta.join([ta.read(f"{line}\nAlways waits: no") for line in lines]).loosens

    unsure = "Loosens: unsure: may skip a check"
    assert joined("Loosens: no", "Loosens: no") == NO
    assert joined("Loosens: no", unsure) == _unsure("may skip a check")
    assert joined(unsure, "Loosens: yes: deletes a test", "Loosens: yes: drops a rule") == _yes(
        "deletes a test", "drops a rule"
    )


def test_a_missing_answer_stays_missing_beside_the_others() -> None:
    answers = ta.by_reviewer(
        [
            ("code-reviewer", "APPROVED", "Loosens: yes: deletes a test\nAlways waits: no"),
            ("code-reviewer", None, ""),
            ("docs-reviewer", "APPROVED", "Loosens: no\nAlways waits: no"),
        ]
    )
    assert answers["code-reviewer"].loosens == ta.Answer("yes", ("deletes a test",), missing=True)
    assert answers["code-reviewer"].always_waits == ta.Answer("no", missing=True)
    assert answers["docs-reviewer"] == ta.Answers(NO, NO)


@pytest.mark.parametrize(
    ("output", "why"),
    [
        ("Could not review: the diff cannot be read", "the diff cannot be read"),
        ("I tried.\n**Could not review:** no diff\n", "no diff"),
        ("Could not review:", "it does not say why"),
        ("Reviewer agent (local, r): CHANGES_REQUESTED\n\nCould not review: no diff", "no diff"),
        ("Reviewer agent (local, r): APPROVED\n\nLooks right.", ""),
        ("```\nCould not review: quoted\n```", ""),
        (
            "Reviewer agent (local, r): CHANGES_REQUESTED\n\n- [block] Wrong sum.\n\n"
            "Could not review: the pictures",
            "",
        ),
    ],
)
def test_a_reading_says_it_could_not_review(output: str, why: str) -> None:
    assert ta.could_not_review(output) == why


def test_a_reading_that_could_not_review_is_missing_with_its_reason() -> None:
    said = "Could not review: no diff"
    alone = joined_verdict.join([joined_verdict.Given(None, said)])
    assert (alone.token, alone.incomplete) == (None, "it could not review the change: no diff")
    both = joined_verdict.join(
        [
            joined_verdict.Given("CHANGES_REQUESTED", "- [block] Wrong sum."),
            joined_verdict.Given(None, said),
        ]
    )
    assert both.token == "CHANGES_REQUESTED"
    assert "gave no review: it could not review the change: no diff" in both.text


def test_the_brief_s_own_example_reads_as_two_answers_and_names_a_record_that_is_there() -> None:
    example = "\n".join(line for line in ta.QUESTIONS.splitlines() if line.startswith("  "))
    assert ta.read(example) == ta.Answers(
        NO, _unsure("may change which merges the report lists first")
    )
    assert (REPO / ".pkit/decisions/core/COR-082-stops-at-the-merge.md").is_file()
    assert "COR-082-stops-at-the-merge.md" in ta.QUESTIONS
