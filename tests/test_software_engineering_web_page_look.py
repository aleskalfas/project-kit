"""What a change to a web page says of its look in a real browser, held between the agent
that writes it and the review that blocks on its absence
([software-engineering:DEC-022-page-looked-at-in-browser] point 6)."""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
CAPABILITY = REPO_ROOT / ".pkit" / "capabilities" / "software-engineering"
PROCESS = CAPABILITY / "decisions" / "DEC-006-development-process.md"
AGENTS = {
    "canonical": CAPABILITY / "agents",
    "deployed": REPO_ROOT / ".claude" / "agents",
}

#: The three answers, by the words the review looks for in a description.
ANSWERS = ("looked at in a real browser", "pictures only, nothing pressed", "not looked at")


def _section(document: Path, heading: str) -> str:
    """The text under a heading, up to the next one of its level, or none."""
    level = heading.split(" ", 1)[0]
    _before, _found, after = document.read_text(encoding="utf-8").partition(f"\n{heading}\n")
    return after.split(f"\n{level} ", 1)[0]


def _answers_named(section: str, about: str) -> list[str]:
    """The answers that the section's items on `about` name."""
    items = [line for line in section.splitlines() if about in line]
    return [answer for answer in ANSWERS if any(answer in item for item in items)]


@pytest.mark.parametrize("copy", AGENTS)
def test_the_builder_reports_an_answer_the_review_accepts(copy):
    """A builder that reported in other words would have its change blocked."""
    review = _section(PROCESS, "### 8. Land: passing at the head, and reviewed")
    hand_off = _section(AGENTS[copy] / "software-engineer.md", "## The development process")
    assert _answers_named(review, "whose description says none of these") == list(ANSWERS)
    assert _answers_named(hand_off, "a change to what a person sees on a web page") == list(ANSWERS)


@pytest.mark.parametrize("copy", AGENTS)
def test_the_code_reviewer_blocks_where_the_process_says_a_change_fails(copy):
    """The definition restates no list, so this pointer is all that brings the item on a
    web page's look to the reviewer."""
    tests = _section(AGENTS[copy] / "code-reviewer.md", "## The tests")
    assert "[software-engineering:DEC-006-development-process] point 8" in tests
    assert "Block where that point says a change fails" in tests


@pytest.mark.parametrize("copy", AGENTS)
def test_the_builder_runs_the_look_and_reads_its_pictures_before_it_hands_a_page_over(copy):
    """Now that a command opens a page, no missing command excuses a page not looked at, and
    where no browser can run the builder asks whoever started it to look."""
    definition = (AGENTS[copy] / "software-engineer.md").read_text(encoding="utf-8")
    steps = _section(AGENTS[copy] / "software-engineer.md", "## When your change alters a web page")
    hand_off = _section(AGENTS[copy] / "software-engineer.md", "## The development process")
    assert "no command yet" not in definition
    assert "pkit software-engineering look" in steps
    assert "Open every picture it names" in steps
    item = next(
        line for line in hand_off.splitlines() if "**Whether the page was looked at,**" in line
    )
    assert "ask whoever started you to look at the page" in item
