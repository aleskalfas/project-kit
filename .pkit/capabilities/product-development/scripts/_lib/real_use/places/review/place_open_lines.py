"""How what the review of a field place left open is told (product-development DEC-017 point 4):
what takes the person's why always, each with the passages and the reviewer's reason; of the rest
the worst five, a line each, and how many more; what holds as a number, with how many stand on one
site alone; and what nobody read or weighed. What nothing said is one line, by subject. All of it,
with every quote, is told where it is asked for."""

from __future__ import annotations

from collections.abc import Iterable

from _lib.common.phrasing import count
from _lib.real_use.places.review.place_findings import Findings, Open
from _lib.real_use.places.review.place_whole_review import Whole
from _lib.research.facts import fact_findings, fact_quote_lines

#: How many lines at most tell what is open and takes no why.
MOST = 5

#: How many questions nothing answers still are told in their words in that one line.
_FEW = 3

#: What is said beside what holds, since the person's yes covers it.
NOT_BY_THE_PERSON = "An agent compared the rest with their passages. You did not."


def lines(findings: Findings, whole: Whole, *, listed_by: str | None) -> list[str]:
    """What `findings`, those of the review `whole`, say. Given the command that lists all,
    `listed_by`, only the worst of what takes no why is told, and how much more there is; with None,
    all is."""
    asking = findings.asking
    rest = [
        each
        for each in findings.open
        if each not in asking and each.finding.kind != fact_findings.HARMLESS
    ]
    harmless = [each for each in findings.open if each.finding.kind == fact_findings.HARMLESS]
    told = [line for each in asking for line in _whole_lines(each)]
    if listed_by is None:
        told += [line for each in (*rest, *harmless) for line in _whole_lines(each)]
        told += [f"  {line}" for line in _not_found(findings)]
    else:
        short = [*(_told(each) for each in rest), *_not_found_in_short(findings)]
        told += [f"  {line}" for line in short[:MOST]]
        if more := len(short) - MOST:
            told += [f"  and {more} more, which `{listed_by}` lists"] if more > 0 else []
    head = ["What is open, the worst first:"] if told else ["Nothing is open."]
    return [*head, *told, *_holding(findings, len(harmless)), *_not_weighed(findings, whole)]


def _told(each: Open) -> str:
    finding = each.finding
    kept = f" You kept it all the same, since {finding.despite}." if finding.despite else ""
    return f"{finding.name}, {finding.told}{kept}"


def _whole_lines(each: Open) -> list[str]:
    return [f"  {_told(each)}", *fact_quote_lines.of(each.finding.quotes, "    ")]


def _not_found(findings: Findings) -> list[str]:
    """Which questions nothing read answers, a line for each subject."""
    return [f"not found, {name}: {' '.join(asked)}" for name, asked in findings.not_found.items()]


def _not_found_in_short(findings: Findings) -> list[str]:
    """That, in the one line it takes, by subject: the questions where they are few, and else how
    many there are; none where all is answered."""
    asked = findings.not_found
    if sum(map(len, asked.values())) <= _FEW:
        return ["; ".join(_not_found(findings))] if asked else []
    number = (
        f"{name}, {count(len(each), 'question', 'questions')}" for name, each in asked.items()
    )
    return [f"not found: nothing says an answer for {'; '.join(number)}"]


def _holding(findings: Findings, harmless: int) -> Iterable[str]:
    hold = count(findings.hold, "statement or mark holds", "statements and marks hold")
    one_site = f", {findings.on_one_site} of them on one site alone" if findings.on_one_site else ""
    yield f"  {hold}{one_site}."
    if harmless:
        what = count(harmless, "more thing is", "more things are")
        yield f"  {what} left out that would mislead nobody."


def _not_weighed(findings: Findings, whole: Whole) -> Iterable[str]:
    """What the review could not know: the passages not read, those that may say more, the answers
    that were too many for a run, and what each run was not told of the rest of the place."""
    if findings.unread:
        unread = count(findings.unread, "passage was", "passages were")
        yield f"  Not read for some of it: up to {unread}."
    judged = [whole.tried[each.number] for each in whole.judged if each.number in whole.tried]
    if more := max((each.may_say_more for each in judged), default=0):
        yield f"  May say more than was read: up to {count(more, 'passage', 'passages')}."
    if not_given := sum(each.not_given for each in judged):
        answers = count(not_given, "answer was", "answers were")
        yield f"  Not weighed: {answers} too many for one run."
    if alone := max((each.names_alone for each in judged), default=0):
        things = count(alone, "other thing", "other things")
        yield (
            f"  Not given to each run: what the place says of up to {things}, which it was told "
            f"the names of alone."
        )
