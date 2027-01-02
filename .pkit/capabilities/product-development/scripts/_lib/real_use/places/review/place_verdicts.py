"""What a run that judges a part of a field place answers, held to its form and to what it was given
(product-development DEC-017 point 2). The answer is one JSON object that repeats the code on its
file's last line:

    {"code": "bf9a1c2e",
     "verdicts": [
       {"number": 1, "verdict": "holds", "questions": ["worked-2"], "disagrees-with": [2],
        "said-by": [{"passage": "old-manual", "quote": "stays where it is left", "models": []}],
        "answers": [3], "why": ""},
       {"number": 4, "verdict": "contradicted", "answers": [7], "why": "One says what broke."}],
     "left-out": [
       {"thing": 1, "part": "how-worked", "question": "worked-5", "answers": [9], "known": null,
        "says": "A tap undoes it.", "misleads": true, "how": "They would look for a switch."}]}

A quote counts only where it stands in a passage that its statement cites, and a model only where
the statement names it. A statement holds where a passage it cites says it, or, where none does,
where an answer does, and it then has no source that counts. One that a passage it cites says is
never contradicted by another passage: the two disagree, and a side the place lacks is left out.
One that is said of more, or of less, than its source speaks of says more than it. What else a
verdict says of the level of a statement, and of the used things it names, `place_beside` reads.
Nothing holds, and nothing misleads, on a passage alone that addresses an AI. What a run said
nothing of that stands is *not judged*, never good. The words are an agent's, so why something was
dropped is said here in words of the command's own."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.places import field_place_covered, field_place_keys, field_places
from _lib.real_use.places.field_place_reviews import NamedJudged, SaidBy
from _lib.real_use.places.review import place_beside, place_file
from _lib.real_use.places.review.place_case import Case, Line, Of
from _lib.research.facts import fact_answers, fact_questions, fact_verdicts
from _lib.research.facts.fact_limits import FactLimits
from _lib.research.facts.fact_verdicts import (
    ANOTHER_MODEL,
    CONTRADICTED,
    HOLDS,
    NO_SOURCE,
    NOT_JUDGED,
    SAYS_MORE,
)

# --- why something was dropped --------------------------------------------------------------------

NO_LINE = "of nothing the run was to judge"
NO_VERDICT = "that is none of the verdicts there are for it"
NO_ANSWER = "that names no answer that stands"
NOTHING_SAYS_IT = "that it holds, with no passage and no answer that says so"
NO_QUOTE = "that it holds, by a quote that does not stand in a passage it cites"
MISQUOTED = "passage that a quote does not stand in, or that the statement does not cite"
ONLY_TO_AN_AI = "that rests only on a passage that addresses an AI, on which nothing holds"
NO_FORM = "that lacks a part of its form"
TOO_MANY = "past the most one run may give"

#: The verdicts there are on a statement, and on a mark. Of a mark that nothing was asked of, and of
#: anything that says nothing of a real thing, a place has none.
ON_A_STATEMENT = (CONTRADICTED, SAYS_MORE, ANOTHER_MODEL, NO_SOURCE, HOLDS)
ON_A_MARK = (CONTRADICTED, HOLDS)

#: The part something is left out of where the run names none there is.
_PART_OF_THE_ACCOUNT = field_places.STEPS
_PART_OF_A_THING = field_places.HOW_WORKED
ACCOUNT_PARTS = (
    field_places.PURPOSE,
    field_places.STEPS,
    field_places.RECEIVED,
    field_places.PASSED_ON,
)
THING_PARTS = (
    field_places.HAD_NONE,
    *field_places.THING_PARTS,
    field_places.OTHER_NAMES,
    field_places.WORKED_TOGETHER,
)


@dataclass(frozen=True)
class Judged:
    """What stands of a statement or a mark: its verdict; the passages it cites that say it; the
    numbers of the answers it rests on, and of what it disagrees with; the questions it answers, by
    their names; why; whether it is said of the right `level`, None where the run did not say; and
    the verdict on each used thing it `named`."""

    verdict: str
    said_by: tuple[SaidBy, ...] = ()
    answers: tuple[int, ...] = ()
    disagrees_with: tuple[int, ...] = ()
    questions: tuple[str, ...] = ()
    why: str = ""
    level: str | None = None
    named: tuple[NamedJudged, ...] = ()


@dataclass(frozen=True)
class LeftOut:
    """What the answers say and the place lacks: the number of the thing that lacks it, the part,
    the question it answers, what the answers say, whether it misleads and how, their numbers, and,
    where the person left it out knowingly, which of these it is."""

    thing: int
    part: str
    question: str | None
    says: str
    misleads: bool
    how: str
    answers: tuple[int, ...]
    known: int | None = None


@dataclass
class Came:
    """What one run came to: what stands of each statement and mark it was to judge, by its number;
    what is left out; and how much the command dropped, by why."""

    judged: dict[int, Judged] = field(default_factory=dict)
    left_out: list[LeftOut] = field(default_factory=list)
    dropped: Counter[str] = field(default_factory=Counter)


def read(answer: str, code: str, case: Case, limits: FactLimits) -> Came:
    """What holds of the `answer` on the file that gives `case` and ends in `code`. Raises
    fact_answers.BrokenForm and NoCode."""
    data = fact_answers.document(answer, code, ("verdicts", "left-out"))
    return _Reading(case, limits).read(data)


class _Reading:
    def __init__(self, case: Case, limits: FactLimits) -> None:
        self._case = case
        self._limits = limits
        self._lines = {each.number: each for each in case.to_judge}
        self._any = {line.number for of in case.of for line in of.lines}
        self._suspect = {each.number: each.addresses_an_ai for each in case.answers}
        self._to_an_ai = {slug for of in case.of for slug in of.ready.to_an_ai}
        self._of = {line.number: of for of in case.of for line in of.lines}
        self._came = Came()

    def read(self, data: Mapping[str, Any]) -> Came:
        stands: dict[int, list[Judged]] = {number: [] for number in self._lines}
        lost: dict[int, str] = {}
        for entry in map(as_mapping, data["verdicts"]):
            number = entry.get("number")
            if not fact_verdicts.is_number(number) or number not in self._lines:
                self._came.dropped[NO_LINE] += 1
                continue
            judged, why_not = self._judged(self._lines[number], entry)
            if judged is None:
                self._came.dropped[why_not] += 1
                lost[number] = why_not
            else:
                stands[number].append(judged)
        for number, several in stands.items():
            self._came.judged[number] = _one_of(several, lost.get(number))
        self._left_out(data["left-out"])
        self._came.dropped = +self._came.dropped
        return self._came

    # --- one statement or mark --------------------------------------------------------------------

    def _judged(self, line: Line, entry: Mapping[str, Any]) -> tuple[Judged | None, str]:
        """What stands of the verdict `entry` gives on `line`, or None with why it is dropped."""
        verdict = as_text(entry.get("verdict")) or ""
        if verdict not in (ON_A_MARK if line.is_mark else ON_A_STATEMENT):
            return None, NO_VERDICT
        answers = fact_verdicts.named(entry.get("answers"), self._suspect)
        why = fact_verdicts.words(entry, "why", self._limits)
        if line.is_mark:
            if verdict != HOLDS and not self._counts(answers):
                return None, ONLY_TO_AN_AI if answers else NO_ANSWER
            return Judged(verdict, answers=answers, why=why), ""
        said_by, misquoted = self._said_by(line, entry)
        beside = place_beside.read(line.said, entry, said_by, self._limits)
        self._came.dropped += beside.dropped
        judged = Judged(
            verdict=verdict,
            said_by=beside.said_by,
            answers=answers,
            disagrees_with=self._disagrees_with(line, entry),
            questions=self._questions(line, entry),
            why=why,
            level=beside.level,
            named=beside.named,
        )
        if verdict == HOLDS:
            at_its_level = _at_its_level(judged)
            if at_its_level.verdict != HOLDS:
                return at_its_level, ""
            return self._holding(line, judged, misquoted)
        if verdict == CONTRADICTED and said_by:
            return _at_its_level(self._disagreeing(line, judged)), ""
        if verdict == NO_SOURCE and said_by:
            return None, NO_VERDICT
        return judged, ""

    def _holding(self, line: Line, judged: Judged, misquoted: bool) -> tuple[Judged | None, str]:
        """`judged`, which says that `line` holds, where something says it. How pieces worked
        together rests on what is said of them, and not on a passage."""
        if line.said.kind == field_place_keys.WORKED_TOGETHER:
            return judged, ""
        if any(not each.addresses_an_ai for each in judged.said_by):
            return judged, ""
        if misquoted:
            return None, NO_QUOTE
        if self._counts(judged.answers):
            return judged, ""
        suspect = judged.said_by or judged.answers
        return None, ONLY_TO_AN_AI if suspect else NOTHING_SAYS_IT

    def _disagreeing(self, line: Line, judged: Judged) -> Judged:
        """`judged`, which calls `line` contradicted though a passage it cites says it, as what it
        is: the two disagree. Where the run names no statement that holds the other side, the place
        lacks that side, so it is left out."""
        if not judged.disagrees_with and self._counts(judged.answers):
            of = self._of[line.number]
            says = next(
                each.answer.says for each in self._case.answers if each.number in judged.answers
            )
            self._came.left_out.append(
                LeftOut(
                    thing=of.number,
                    part=line.said.part,
                    question=None,
                    says=says,
                    misleads=True,
                    how=judged.why,
                    answers=judged.answers,
                )
            )
        return replace(judged, verdict=HOLDS, why="")

    def _said_by(self, line: Line, entry: Mapping[str, Any]) -> tuple[tuple[SaidBy, ...], bool]:
        """The passages `line` cites that `entry` quotes as saying it, and whether a quote of one
        was at fault."""
        cited = {each.slug for each in line.said.sources}
        by_name: dict[str, list[str]] = {}
        names = place_file.names_of(self._case, line.said)
        for name, model in zip(names, line.said.models, strict=True):
            by_name.setdefault(name.casefold(), []).append(model)
        found: dict[str, SaidBy] = {}
        misquoted = False
        for each in map(as_mapping, as_list(entry.get("said-by"))):
            slug = as_text(each.get("passage")) or ""
            passage = self._case.scope.passages.get(slug) if slug in cited else None
            words = fact_verdicts.quoted(passage, each, self._limits)
            if words is None:
                self._came.dropped[MISQUOTED] += 1
                misquoted = True
                continue
            models = [
                model
                for name in as_list(each.get("models"))
                for model in by_name.get(str(name).casefold(), ())
            ]
            earlier = found[slug].models if slug in found else ()
            quote = found[slug].quote if slug in found else words
            found[slug] = SaidBy(
                slug, quote, tuple(dict.fromkeys((*earlier, *models))), slug in self._to_an_ai
            )
        return tuple(found.values()), misquoted

    def _disagrees_with(self, line: Line, entry: Mapping[str, Any]) -> tuple[int, ...]:
        named = fact_verdicts.named(entry.get("disagrees-with"), self._any)
        return tuple(each for each in named if each != line.number)

    def _questions(self, line: Line, entry: Mapping[str, Any]) -> tuple[str, ...]:
        asked = self._of[line.number].ready.questions
        given = (str(each) for each in as_list(entry.get("questions")))
        return tuple(dict.fromkeys(each for each in given if each in asked))

    def _counts(self, answers: Sequence[int]) -> bool:
        """Whether one of `answers` is from a passage that addresses no AI."""
        return any(not self._suspect[each] for each in answers)

    # --- what is left out -------------------------------------------------------------------------

    def _left_out(self, given: Sequence[Any]) -> None:
        most = self._limits.place_judging.left_out
        self._came.dropped[TOO_MANY] += max(0, len(given) - most)
        by_number = {each.number: each for each in self._case.of}
        for entry in map(as_mapping, given[:most]):
            number = entry.get("thing")
            of = by_number.get(number) if fact_verdicts.is_number(number) else None
            answers = fact_verdicts.named(entry.get("answers"), self._suspect)
            says = fact_verdicts.words(entry, "says", self._limits)
            if of is None or not says:
                self._came.dropped[NO_FORM] += 1
            elif not answers:
                self._came.dropped[NO_ANSWER] += 1
            else:
                self._came.left_out.append(self._of_entry(of, entry, says, answers))

    def _of_entry(
        self, of: Of, entry: Mapping[str, Any], says: str, answers: tuple[int, ...]
    ) -> LeftOut:
        asked = as_text(entry.get("question"))
        question = asked if asked in of.ready.questions else None
        known = entry.get("known")
        is_known = fact_verdicts.is_number(known) and 0 < known <= len(of.ready.knowingly)
        return LeftOut(
            thing=of.number,
            part=_part(of, as_text(entry.get("part")), question),
            question=question,
            says=says,
            # Where the run does not say plainly that it misleads nobody, the person is asked.
            misleads=entry.get("misleads") is not False and self._counts(answers),
            how=fact_verdicts.words(entry, "how", self._limits),
            answers=answers,
            known=known if is_known else None,
        )


def _at_its_level(judged: Judged) -> Judged:
    """`judged`, which says that a statement holds, as one that says more than its source where it
    is said of another level than that speaks of."""
    is_wrong = judged.level in field_place_covered.WRONG_LEVELS
    return replace(judged, verdict=SAYS_MORE) if is_wrong else judged


def _one_of(several: Sequence[Judged], lost: str | None) -> Judged:
    """The worst of `several` verdicts on one thing said, and *not judged* where there is none, or
    where the worst is good and another was dropped, for `lost`, which may have been worse."""
    worst = min(
        several,
        key=lambda each: fact_verdicts.WORST_FIRST.index(each.verdict),
        default=None,
    )
    if worst is not None and (lost is None or worst.verdict != HOLDS):
        level = next((each.level for each in several if each.level is not None), None)
        named = place_beside.together(each.named for each in several)
        return replace(worst, level=worst.level or level, named=named)
    because = f"the run gave a verdict {lost}" if lost is not None else fact_verdicts.SILENT
    return Judged(NOT_JUDGED, why=f"{because[0].upper()}{because[1:]}.")


def _part(of: Of, named: str | None, question: str | None) -> str:
    """The part something is left out of: the one the run `named`, or that the answer of `question`
    goes into, or the one that says how the thing worked."""
    is_account = of.ready.subject.thing is None
    if named is not None and named in (ACCOUNT_PARTS if is_account else THING_PARTS):
        return named
    own = fact_questions.ACCOUNT if is_account else fact_questions.PART
    kind, _, number = (question or "").rpartition("-")
    if kind == own:
        return list(fact_questions.OF_PLACE[own])[int(number) - 1]
    return _PART_OF_THE_ACCOUNT if is_account else _PART_OF_A_THING
