"""The file one run that judges a part of a field place opens (product-development DEC-017 point 2).
It tells the place by the names of all its things and its account, and the field's models, each with
those it is one of, so that the run can tell which level a passage speaks of (DEC-021 point 2); then
each subject the run judges, with all that is said of it, and what is said at its pieces and theirs,
and at all it is a piece of, at other places too, so that nothing said there counts as left out;
then the answers, and each passage cited, whole, with the title of its page. Every word of it is
somebody's, and stands indented under a line of the command's own."""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from _lib.real_use.models import field_level_words
from _lib.real_use.places import field_place_keys, field_place_pieces
from _lib.real_use.places.field_place_keys import Judgeable
from _lib.real_use.places.field_places import MARKS, SAID, UsedThing
from _lib.real_use.places.review.place_case import Case, Line, Of
from _lib.research.facts import fact_passages
from _lib.research.facts.fact_judging import WHOSE_WORDS, answer_block, block

#: The name the file takes in the run's folder.
FILE = "place-and-answers.txt"

#: What a used thing keeps beside its parts, as a line of the command's tells it.
_BESIDE = {
    field_place_keys.OTHER_NAME: "another name for it",
    field_place_keys.WORKED_TOGETHER: "a step of how its pieces worked together",
}


def text(case: Case, code: str) -> str:
    """The file that gives `case`, with `code` on its last line."""
    whose = f"{WHOSE_WORDS} {fact_passages.TITLE_TOLD}"
    return "\n".join([whose, *_place(case), of_one(case), f"{fact_passages.CODE}{code}", ""])


def of_one(case: Case) -> str:
    """What of the file is about the subjects of `case` alone: what is said of them, the answers and
    the passages."""
    parts = ["WHAT TO JUDGE, thing by thing"]
    for each in case.of:
        parts += _subject(case, each)
    parts.append("THE ANSWERS, each from one passage a search of the web kept")
    parts += map(answer_block, case.answers)
    parts.append("THE PASSAGES IT CITES, each whole")
    parts += [each.block for each in case.cited]
    return "\n".join(parts)


# --- the place ------------------------------------------------------------------------------------


def _place(case: Case) -> list[str]:
    """What every run is told of the place: its name, the names of its things, its open questions,
    and its account, where the run does not judge that."""
    place = case.scope.place
    parts = ["THE PLACE"]
    parts.append(block("its name", place.name))
    parts.append(block("all its things", *(each.name for each in place.in_use)))
    if asked := [each.words for each in place.open_questions]:
        parts.append(block("questions it keeps open, which say nothing", *asked))
    if models := case.scope.models.in_use:
        said = [field_level_words.placed(case.scope.models, each) for each in models]
        parts.append(block("the models there are, from a whole kind down to one thing", *said))
    if all(each.ready.subject.number is not None for each in case.of):
        said = next((each.said for each in case.scope.of_all() if each.number is None), ())
        parts.append("ITS ACCOUNT, judged elsewhere")
        parts += [block(f"said of its account, {_part(each)}", *_words(each)) for each in said]
    return parts


# --- one subject ----------------------------------------------------------------------------------


def _subject(case: Case, of: Of) -> Iterator[str]:
    subject, number = of.ready.subject, of.number
    what = "the account of the place" if subject.thing is None else of.ready.what
    yield block(f"thing {number}", subject.name, f"What it is: {what}")
    asked = (f"{name}: {words}" for name, words in of.ready.questions.items())
    yield block(f"what was asked of thing {number}, by its name", *asked)
    for line in of.lines:
        yield _said(case, line, number)
    for at, each in enumerate(of.ready.knowingly, start=1):
        head = f"left out knowingly {at}, of thing {number}, from {SAID.get(each.part, each.part)}"
        yield block(head, each.words)
    if subject.thing is not None:
        yield from _elsewhere(case, subject.thing, number)
    for each in subject.gone:
        yield from _taken_out(case, each, number)
    if of.ready.found_before:
        yield block(
            f"found left out of an earlier draft, of thing {number}", *of.ready.found_before
        )


def _said(case: Case, line: Line, of: int) -> str:
    kind = "mark" if line.is_mark else "statement"
    before = "" if line.judged else ", judged before"
    head = f"{kind} {line.number}, of thing {of}, {_part(line.said)}{before}"
    return block(head, *_words(line.said), *_beside(case, line.said))


def _part(said: Judgeable) -> str:
    return _BESIDE.get(said.kind) or SAID[said.part]


def _words(said: Judgeable) -> tuple[str, ...]:
    if said.kind != field_place_keys.MARK:
        return (said.words, *([f"Holds only for: {said.holds_for}"] if said.holds_for else []))
    return (MARKS.get(said.words, said.words),)


def _beside(case: Case, said: Judgeable) -> Iterator[str]:
    """Which models it is said of, which used things it names, numbered, and which passages it
    cites."""
    if said.models:
        yield f"Said of: {'; '.join(names_of(case, said))}"
    if said.named:
        yield f"Names: {'; '.join(_named(case, said))}"
    if said.sources:
        yield f"Cites: {', '.join(each.slug for each in said.sources)}"


def _named(case: Case, said: Judgeable) -> Iterator[str]:
    """Each used thing `said` names, by its number there and its name, and by its place where it
    stands at another."""
    at = {thing.id: place for place, thing in _in_use(case)}
    names = {each.id: each.name for each in case.scope.places}
    for number, each in enumerate(said.named, start=1):
        place = at.get(each.id, said.place)
        where = f", at {names[place]}" if place != said.place else ""
        yield f"({number}) {each.name or each.id}{where}"


def names_of(case: Case, said: Judgeable) -> list[str]:
    """The models `said` is of, by their names, in the order of its ids."""
    mentions = map(case.scope.models.mention, said.models)
    return [each.name or each.id for each in mentions]


# --- what is said elsewhere -----------------------------------------------------------------------


def _elsewhere(case: Case, thing: UsedThing, number: int) -> Iterator[str]:
    """What is said at the pieces of `thing`, and at what it is a piece of, at any depth and
    wherever they stand."""
    things = field_place_pieces.standing(case.scope.places)
    pieces = {each.id for each in field_place_pieces.beneath(thing, things)}
    for place, other in _in_use(case):
        if other.id == thing.id:
            continue
        if other.id in pieces:
            tells = f"said at a piece of thing {number}"
        elif thing.id in {each.id for each in field_place_pieces.beneath(other, things)}:
            tells = f"said at what thing {number} is a piece of"
        else:
            continue
        for each in case.scope.said_at(place, other.number):
            yield block(f"{tells}, {_part(each)}", f"Of: {other.name}", *_words(each))


def _taken_out(case: Case, thing: UsedThing, number: int) -> Iterator[str]:
    """That `thing` is taken out of the place, and what is said of what takes its place."""
    yield block(
        f"taken out of the place, judged with thing {number}",
        thing.name,
        *([f"Why: {thing.set_aside.why}"] if thing.set_aside is not None else []),
    )
    instead = thing.set_aside.replaced_by if thing.set_aside is not None else None
    for place, other in _in_use(case):
        if other.id == instead:
            for each in case.scope.said_at(place, other.number):
                head = f"said of what takes its place, {_part(each)}"
                yield block(head, f"Of: {other.name}", *_words(each))


def _in_use(case: Case) -> Iterable[tuple[str, UsedThing]]:
    return (
        (place.id, thing)
        for place in case.scope.places
        if place.set_aside is None
        for thing in place.in_use
    )
