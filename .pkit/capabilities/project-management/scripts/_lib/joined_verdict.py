"""One verdict made of a reviewer's readings of a change
([project-management:DEC-106-readings-of-one-reviewer] point 3).

The verdict approves only where every reading approved, and its comment holds each
reading's verdict and its findings word for word, under a heading of its own
(`agent_verdicts.reading_heading`):

    The reviewer read this change 2 times, no reading shown another's findings.

    ### Reading 1 of 2, "what the task says": APPROVED

    - [advisory] …

    ### Reading 2 of 2, "what breaks it": CHANGES_REQUESTED

    - [block] …

The heading names the reading's focus, where it has one
([project-management:DEC-107-focus-of-each-reading] point 3). A reviewer's only reading
takes a heading too where it has a focus, and is otherwise posted as it stands
([project-management:DEC-108-project-sets-the-focuses] point 4).

What a reading's text leaves open, such as a fenced block, is closed after it, so the
comment read whole gives the findings each reading read alone gives.

**A missing reading** gave no verdict, or could not review the change: it requested
changes with no `[block]` finding, which by DEC-028's finding tags says only that.
It makes the verdict incomplete, and an incomplete verdict never approves:

- Where a finished reading asks for changes, the verdict asks for changes, with a
  `[block]` line for each missing reading. The line is no judged block, so nobody may
  contest it, and no ruling on another block lets the change pass without the reading.
  The comment ends with `agent_verdicts.INCOMPLETE_MARKER`, by which the next review
  and the reviewer itself tell it.
- Where every finished reading approved, there is no verdict to post.

Where the reviewers are asked the two questions of
[project-management:DEC-109-merges-on-the-setting], a reading that cannot review the
change says so and gives no verdict (`_lib.two_answers.could_not_review`). It is missing
with that reason, a reviewer's only reading too, and what it said is in the text.

Pure: it reads and writes text alone.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from _lib.agent_verdicts import (
    APPROVED,
    CHANGES_REQUESTED,
    INCOMPLETE_MARKER,
    TAG_BLOCK,
    fence_left_open,
    reading_heading,
    tagged,
)
from _lib.body_rules import lines_outside_fences
from _lib.two_answers import could_not_review


@dataclass(frozen=True)
class Given:
    """What one reading gave: its verdict token, None where it gave none, and its text
    under the verdict line, or all it said where it could not review the change; and the
    name of its focus, "" for none."""

    token: str | None
    text: str = ""
    focus: str = ""

    @property
    def missing(self) -> str:
        """Why this reading is missing, or "" for one that reviewed the change."""
        if self.token is None:
            why = could_not_review(self.text)
            return f"it could not review the change: {why}" if why else "it ended with no verdict"
        if self.token == CHANGES_REQUESTED and not tagged(
            f"Reviewer agent: {self.token}\n\n{self.text}", TAG_BLOCK
        ):
            return (
                "it requested changes with no `[block]` finding, which says only that it "
                "could not review the change"
            )
        return ""


@dataclass(frozen=True)
class Joined:
    """The one verdict of a reviewer's readings: its token, None where there is none to
    post; the text under its verdict line, which with no verdict to post still holds
    what the readings found; and `incomplete`, which readings are missing, or ""."""

    token: str | None
    text: str
    incomplete: str = ""


def join(readings: Sequence[Given]) -> Joined:
    """The one verdict `readings`, a reviewer's readings in order, make. A single
    reading's is its own, as it gave it, under the name of its focus if it has one."""
    if len(readings) == 1:
        return _alone(readings[0])
    of = len(readings)
    missing = [str(number) for number, one in enumerate(readings, 1) if one.missing]
    parts = [f"The reviewer read this change {of} times, no reading shown another's findings."]
    for number, one in enumerate(readings, 1):
        parts += _section(number, of, one)
    if not missing:
        approved = all(one.token == APPROVED for one in readings)
        return Joined(APPROVED if approved else CHANGES_REQUESTED, "\n\n".join(parts))
    incomplete = (
        f"reading{'s' if len(missing) > 1 else ''} {' and '.join(missing)} of {of} gave no review"
    )
    if any(one.token == CHANGES_REQUESTED and not one.missing for one in readings):
        parts.append(INCOMPLETE_MARKER)
        return Joined(CHANGES_REQUESTED, "\n\n".join(parts), incomplete)
    return Joined(None, "\n\n".join(parts), incomplete)


def _alone(one: Given) -> Joined:
    """The verdict of a reviewer's only reading."""
    if one.token is None:
        return Joined(None, one.text, one.missing if one.text else "")
    if not one.focus:
        return Joined(one.token, one.text)
    heading = reading_heading(1, 1, one.token, one.focus)
    return Joined(one.token, f"{heading}\n\n{one.text.strip()}")


def _section(number: int, of: int, one: Given) -> list[str]:
    """The paragraphs of one reading: its heading, the line for a missing one, its text
    and what closes it."""
    parts = [reading_heading(number, of, one.token, one.focus)]
    if one.missing:
        parts.append(
            f"- [{TAG_BLOCK}] Reading {number} of {of} gave no review: {one.missing}. "
            "`review-pr` wrote this line. No fix answers it and nobody may contest it: "
            "the next review takes every reading again and clears it."
        )
    text = one.text.strip()
    return [*parts, text, *_closings(text)] if text else parts


#: A line that opens an HTML comment block, which runs to the line that closes it.
_COMMENT_OPENS = re.compile(r" {0,3}<!--")
_INLINE_CODE = re.compile(r"(`+).+?\1")
#: The elements that hide or reshape all that follows them until they are closed.
_ELEMENT = re.compile(r"<(?P<end>/?)(?P<name>details|pre)\b", re.IGNORECASE)


def _closings(text: str) -> list[str]:
    """What closes each thing `text` leaves open: a fenced block, then an HTML comment
    block, then each `<details>` and `<pre>`, the last opened first."""
    closings = [fence] if (fence := fence_left_open(text)) else []
    in_comment = False
    opened: list[str] = []
    for line in lines_outside_fences("\n".join([text, *closings])):
        if in_comment or _COMMENT_OPENS.match(line):
            in_comment = "-->" not in line
            continue
        for element in _ELEMENT.finditer(_INLINE_CODE.sub("", line)):
            name = element["name"].lower()
            if not element["end"]:
                opened.append(name)
            elif name in opened:
                del opened[len(opened) - 1 - opened[::-1].index(name)]
    if in_comment:
        closings.append("-->")
    return closings + [f"</{name}>" for name in reversed(opened)]
