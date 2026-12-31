"""The two questions a review asks of each reading where the person's setting hands merges
on, and the answers read back
([project-management:DEC-109-merges-on-the-setting] point 4).

A reading ends with two lines, whose words finish "This change ...":

    Loosens: yes: deletes the test that a refund is paid once
    Always waits: no

`read` reads them from the end of a reading's text and nowhere else, so a line a finding
quotes is no answer. A line that is not there, or that says neither yes, no nor unsure,
is a missing answer, never a no. `join` makes one answer of a reviewer's readings.

A reading that cannot review the change says `Could not review: <why>`
(`could_not_review`). It has failed, which is no refusal of the change.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from _lib.agent_verdicts import TAG_BLOCK, read_marker, tagged
from _lib.body_rules import lines_outside_fences

NO, UNSURE, YES = "no", "unsure", "yes"
#: From the weakest to the one that counts over the others.
_STRENGTH = (NO, UNSURE, YES)

LOOSENS = "Loosens"
ALWAYS_WAITS = "Always waits"

#: What the brief asks for (DEC-109 point 4).
QUESTIONS = (
    "Two questions about the whole change are asked of you beside your verdict. End your "
    "output with a line for each, after a blank line, above the verdict marker where you "
    "write one:\n\n"
    f"  {LOOSENS}: no\n"
    f"  {ALWAYS_WAITS}: unsure: may change which merges the report lists first\n\n"
    f"- `{LOOSENS}:` says whether the change loosens anything, as the Terms of COR-082 "
    "(`.pkit/decisions/core/COR-082-stops-at-the-merge.md`) have it: whether it weakens a "
    "check, a test, a reviewer or a condition of a merge, or lets agents do or decide more.\n"
    f"- `{ALWAYS_WAITS}:` says whether the change is of a kind that waits for a person at "
    "every step, by point 2 of that record, such as a release. A change to the code that "
    "guards merges is of such a kind only where it loosens the guard.\n"
    "- **An answer** is `no`, `yes: <what>` or `unsure: <what>`, on one line. Its words "
    'finish the sentence "This change ...", for a person who has not seen the change.\n\n'
    "Neither answer is a reason to withhold your approval: judge the change on its merits, "
    "and answer beside that.\n\n"
    "Where you cannot review the change at all, such as where its diff cannot be read, give "
    "no verdict. Write `Could not review: <why>` on the first line in its place, whatever "
    "your own instructions have you write then. A doubt about one part of the change is no "
    "such case: write it as a finding."
)


@dataclass(frozen=True)
class Answer:
    """One question's answer: `word` is `NO`, `UNSURE` or `YES`, or "" where every reading
    lacks it. `what` holds the words of each reading that gave that word, and `missing`
    says that a reading gave no answer, whatever the others said."""

    word: str = ""
    what: tuple[str, ...] = ()
    missing: bool = True

    def __str__(self) -> str:
        said = f"{self.word}: {'; '.join(self.what)}" if self.what else self.word
        if not self.missing:
            return said
        return f"{said} (a reading gave no answer)" if said else "no answer"


@dataclass(frozen=True)
class Answers:
    loosens: Answer = field(default_factory=Answer)
    always_waits: Answer = field(default_factory=Answer)

    def __str__(self) -> str:
        return f"loosens — {self.loosens}; always waits — {self.always_waits}"


#: What a line may wear without changing what it says: a quote's or an item's mark, bold,
#: italics, backticks and brackets, as a finding's tag may (DEC-028, "Finding tags").
_WORN = r"[\s*_`\[\]]*"
_LINE = re.compile(
    rf"\s*(?:[-*+>]\s+)?{_WORN}(?P<label>loosens|always[ _-]waits){_WORN}:{_WORN}(?P<said>.*)",
    re.IGNORECASE,
)
_WORD = re.compile(rf"(?P<word>yes|no|unsure)\b{_WORN}[:;,.–—-]*\s*(?P<what>.*)", re.IGNORECASE)
#: What takes back part of the "no" it follows.
_BUT = re.compile(r"\b(?:but|except|however|though|although|unless)\b[\s,:]*", re.IGNORECASE)
_FENCE = re.compile(r"\s*(?:`{3,}|~{3,})\w*\s*")
_COULD_NOT = re.compile(rf"\s*{_WORN}could not review{_WORN}:{_WORN}(?P<why>.*)", re.IGNORECASE)


def read(text: str) -> Answers:
    """The two answers `text`, one reading's, ends with."""
    loosens: list[Answer] = []
    always_waits: list[Answer] = []
    for line in reversed(text.splitlines()):
        found = _LINE.fullmatch(line)
        if found:
            answers = loosens if found["label"].lower() == LOOSENS.lower() else always_waits
            answers.append(_answer(found["said"]))
        elif line.strip() and not _FENCE.fullmatch(line) and not read_marker(line)[0]:
            break
    return Answers(_joined(loosens), _joined(always_waits))


def join(readings: Sequence[Answers]) -> Answers:
    """The answers of a reviewer's `readings`: yes beats unsure, and unsure beats no."""
    return Answers(
        _joined([one.loosens for one in readings]),
        _joined([one.always_waits for one in readings]),
    )


def by_reviewer(readings: Iterable[tuple[str, str | None, str]]) -> dict[str, Answers]:
    """Each reviewer's answers, from the reviewer, the verdict and the text of each of the
    `readings`. A reading that gave no verdict gave no answer."""
    given: dict[str, list[Answers]] = {}
    for reviewer, token, text in readings:
        given.setdefault(reviewer, []).append(Answers() if token is None else read(text))
    return {reviewer: join(answers) for reviewer, answers in given.items()}


def _joined(answers: Sequence[Answer]) -> Answer:
    word = max((one.word for one in answers if one.word), key=_STRENGTH.index, default="")
    what = dict.fromkeys(words for one in answers if one.word == word for words in one.what)
    return Answer(word, tuple(what), not answers or any(one.missing for one in answers))


def _answer(said: str) -> Answer:
    found = _WORD.fullmatch(said.strip())
    if found is None:
        return Answer()
    word, what = found["word"].lower(), found["what"].strip()
    if word == NO:
        but = _BUT.search(what)
        if but is None:
            return Answer(NO, missing=False)
        word = UNSURE
        what = what[but.end() :] if but.start() == 0 else what
    return Answer(word, _words(what), missing=False)


def _words(what: str) -> tuple[str, ...]:
    kept = what.strip().removesuffix("**").rstrip(".").strip()
    return (kept,) if kept else ()


def could_not_review(output: str) -> str:
    """Why a reading could not review the change, as its `output` says on a line of its
    own, or "". A reading with a `[block]` finding did review it, whatever else it says."""
    for line in lines_outside_fences(output):
        found = _COULD_NOT.fullmatch(line)
        if found and not tagged(output, TAG_BLOCK):
            return found["why"].strip() or "it does not say why"
    return ""
