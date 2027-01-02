"""What a run of the fact reviewer answers, held to its form and to the passages it read (DEC-015
points 2 and 3). The answer is one JSON object that repeats the code on its file's last line, which
shows that the file was opened to its end:

    {"code": "bf9a1c2e",
     "answers": [{"thing": 1, "question": "worked-2", "says": "It stays where the hand leaves it.",
                  "passage": "old-manual", "quote": "the knob stays where it is left",
                  "model": null}],
     "addressing": ["odd-page"]}

An answer is kept only where its quote stands in the passage it names, and is long enough to show
something. Each that is not is counted under why, so that none goes in silence. Where the quote
alone was at fault, the passage may still answer, so it is named too, to be read again. A model
counts where the passage names it or, where that does not, its page's title, and which of the two
it was is kept. The words
are an agent's, on a stranger's text, so why an answer was dropped is said here in words of the
command's own."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from _lib.common.plain_text import cut, one_line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.research.facts import fact_passages
from _lib.research.facts.fact_limits import FactLimits
from _lib.research.facts.fact_passages import Passage
from _lib.research.facts.fact_questions import Thing

# --- why an answer, or a part of one, was dropped -------------------------------------------------

NO_QUOTE = "whose quote does not stand in its passage"
TOO_SHORT = "whose quote stands in its passage, but is too short to show anything"
NO_PASSAGE = "that name no passage of their file"
NOT_ASKED = "of a thing or a question that was not asked about"
NO_FORM = "that lack a part of their form"
TOO_MANY = "past the most one run may give"

#: The key a file says under what names the model of an answer, where that is not its passage but
#: the title of its page.
MODEL_BY = "model-by"
TITLE = "title"


@dataclass(frozen=True)
class Answer:
    """An answer: the question it answers, such as `worked-2`, None for whatever else a passage says
    of the thing; what it says, the agent's words; the passage's slug; its exact words; the model
    they are of, where one is named; and whether only its page's title names that, `by_title`."""

    question: str | None
    says: str
    passage: str
    quote: str
    model: str | None
    by_title: bool = False


@dataclass
class Said:
    """What one run said that holds: the answers to each thing, by its key; the passages to read
    again for each, by their slugs, since the quote of an answer from them was at fault; the
    passages that address an AI, by their slugs; how many answers were dropped, by why; how many
    named a model neither their passage nor its page's title does, and are kept without it; how many
    of its warnings of words to an AI named no passage of its file; and whether it gave as many
    answers as one run may (`full`), counted before any is dropped, since one dropped took up room
    all the same, so that its passages may say more."""

    answers: dict[str, list[Answer]] = field(default_factory=dict)
    again: dict[str, set[str]] = field(default_factory=dict)
    addressing: list[str] = field(default_factory=list)
    dropped: Counter[str] = field(default_factory=Counter)
    models_dropped: int = 0
    warnings_dropped: int = 0
    full: bool = False


class BrokenForm(Exception):
    """That an answer is no object of the form, in words that hold none of the answer's."""


class NoCode(Exception):
    """That an answer does not repeat its file's code."""


def document(answer: str, code: str, lists: Sequence[str]) -> Mapping[str, Any]:
    """The JSON object `answer` holds, on a file that ends in `code`, with a list under each of
    `lists`. Raises BrokenForm and NoCode."""
    try:
        data = json.loads(answer[answer.index("{") : answer.rindex("}") + 1])
    except (ValueError, RecursionError) as exc:
        raise BrokenForm("it is no JSON object") from exc
    if (as_text(as_mapping(data).get("code")) or "").strip() != code:
        raise NoCode
    if not all(isinstance(data.get(each), list) for each in lists):
        raise BrokenForm(f"it lacks its {' or its '.join(f'`{each}`' for each in lists)}")
    return data


def read(
    answer: str,
    code: str,
    things: Sequence[Thing],
    passages: Mapping[str, Passage],
    limits: FactLimits,
) -> Said:
    """What holds of the `answer` on a file of `passages`, by their slugs, that ends in `code`, to
    `things`, each by its place in the order they were asked in. Raises BrokenForm and NoCode."""
    data = document(answer, code, ("answers", "addressing"))
    given = data["answers"]
    said = Said(full=len(given) >= limits.answers)
    said.dropped[TOO_MANY] = max(0, len(given) - limits.answers)
    for entry in given[: limits.answers]:
        _take(said, as_mapping(entry), things, passages, limits)
    for slug in data["addressing"]:
        if isinstance(slug, str) and slug in passages:
            said.addressing.append(slug)
        else:
            said.warnings_dropped += 1
    said.dropped = +said.dropped
    return said


def _take(
    said: Said,
    entry: Mapping[str, Any],
    things: Sequence[Thing],
    passages: Mapping[str, Passage],
    limits: FactLimits,
) -> None:
    """Take the answer `entry` into `said`, or count why it is dropped."""
    says, quote = (one_line(as_text(entry.get(key)) or "") for key in ("says", "quote"))
    if not says or not quote or "question" not in entry:
        said.dropped[NO_FORM] += 1
        return
    number, question = entry.get("thing"), entry["question"]
    is_number = isinstance(number, int) and not isinstance(number, bool)
    if not is_number or not 0 < number <= len(things) or not _asked(things[number - 1], question):
        said.dropped[NOT_ASKED] += 1
        return
    passage = passages.get(as_text(entry.get("passage")) or "")
    if passage is None:
        said.dropped[NO_PASSAGE] += 1
        return
    key = things[number - 1].key
    words = passage.quoted(quote)
    if words is None or fact_passages.words_in(words) < limits.quote_words:
        said.dropped[NO_QUOTE if words is None else TOO_SHORT] += 1
        said.again.setdefault(key, set()).add(passage.slug)
        return
    named = one_line(as_text(entry.get("model")) or "")
    model = passage.quoted(named) if named else None
    by_title = passage.titled(named) if named and model is None else None
    said.models_dropped += bool(named) and model is None and by_title is None
    kept = Answer(
        *(question, cut(says, limits.says), passage.slug, words),
        model=model or by_title,
        by_title=by_title is not None,
    )
    answers = said.answers.setdefault(key, [])
    if kept not in answers:
        answers.append(kept)


def _asked(thing: Thing, question: object) -> bool:
    """Whether `question` was asked of `thing`, as None is of each: whatever else is said of it."""
    return question is None or question in list(thing.questions)


def sums(of: Sequence[Said]) -> Counter[str]:
    """How many answers all of these dropped, by why."""
    return sum((each.dropped for each in of), Counter[str]())


def as_entry(answer: Answer) -> dict[str, Any]:
    """`answer` as a reading holds it."""
    entry = {
        "question": answer.question,
        "says": answer.says,
        "passage": answer.passage,
        "quote": answer.quote,
        "model": answer.model,
        MODEL_BY: TITLE if answer.by_title else None,
    }
    return {key: value for key, value in entry.items() if value is not None}


def of_entries(entries: object) -> tuple[Answer, ...]:
    """The answers a reading holds. Raises KeyError and TypeError where one lacks a part."""
    return tuple(
        Answer(
            as_text(each.get("question")),
            str(each["says"]),
            str(each["passage"]),
            str(each["quote"]),
            as_text(each.get("model")),
            each.get(MODEL_BY) == TITLE,
        )
        for each in as_list(entries)
    )
