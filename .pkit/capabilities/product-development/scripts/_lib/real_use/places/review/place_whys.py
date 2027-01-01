"""The person's whys against the review of a field place, as they give them (product-development
DEC-017 point 3): one for each finding that goes against the place, and for something left out the
guide's words for it too, never the review's, since these are shown wherever its part is. How a
place keeps them is `place_whys_kept`'s."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from _lib.common.plain_text import one_line
from _lib.common.writes import Refused
from _lib.real_use.places.review.place_findings import Findings, Open
from _lib.research.facts import fact_whys

#: The flag that gives the person's why for going on against a finding, and the one that says what
#: is left out, in the guide's words.
DESPITE = "--despite"
LEFT_OUT = "--left-out"


@dataclass(frozen=True)
class Whys:
    """The person's whys, each by the name of its finding, and the guide's words for each thing left
    out."""

    despite: Mapping[str, str]
    left_out: Mapping[str, str]


def given(
    findings: Findings, despite: Sequence[Sequence[str]], left_out: Sequence[Sequence[str]]
) -> Whys:
    """The whys given for what `findings` ask one for. Raises Refused for one given twice, with no
    words, or for a finding that asks for none; for something left out said in the review's own
    words; and where a finding that asks is left without."""
    asking = {each.finding.name: each for each in findings.asking}
    missing = {name for name, each in asking.items() if each.left_out is not None}
    whys = Whys(
        despite=fact_whys.given(DESPITE, despite, asking),
        left_out=fact_whys.given(LEFT_OUT, left_out, missing, "no words for"),
    )
    for name, words in whys.left_out.items():
        if one_line(words).casefold() == asking[name].finding.words.casefold():
            raise Refused(
                f"`{LEFT_OUT}` says `{name}` in the review's words, which nobody beside the "
                f"reviewer wrote: say it in yours"
            )
    unanswered = [
        each
        for name, each in asking.items()
        if name not in whys.despite or (name in missing and name not in whys.left_out)
    ]
    if unanswered:
        told = "; ".join(f"{each.finding.name}, {each.finding.told}" for each in unanswered)
        raise Refused(
            f"the review goes against this, and no why is given: {told} Mend the draft and have it "
            f"judged again, which judges only what changed, or, on the person's why alone: "
            f"{flags(findings)}"
        )
    return whys


def flags(findings: Findings) -> str:
    """What to give for each finding that asks for a why."""
    return " ".join(_flags(each) for each in findings.asking)


def _flags(each: Open) -> str:
    name = each.finding.name
    words = f' {LEFT_OUT} {name} "<what is left out, in your words>"' if each.left_out else ""
    return f'{DESPITE} {name} "<why>"{words}'


def asked(findings: Findings, whys: Whys) -> list[str]:
    """What the question that takes the person's yes says of their whys, a line each."""
    lines = []
    for each in findings.asking:
        name = each.finding.name
        why = one_line(whys.despite[name])
        if each.left_out is None:
            lines.append(f"Kept against the review, {name}, since {why}")
        else:
            words = one_line(whys.left_out[name])
            lines.append(f"Left out all the same, {name}: {words} Left out since {why}")
    return lines
