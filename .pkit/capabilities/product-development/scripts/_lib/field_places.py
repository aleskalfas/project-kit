"""A product's field places, read from their files in one way for all that tells of one, as `show`,
the status and the check do (product-development DEC-012 points 1 and 2). A place is read into its
account, its used things, each with its parts, and its questions; each part into what it holds, the
mark it carries, or neither, which is not written yet; and each statement into its words and the
passages its sources quote, by the product's evidence file. Whether something is set aside, and a
question's state, are its latest state's. Everything read says where in the file it lies, as a JSON
Pointer. A file edited by hand to another shape reads as holding nothing there, and the backbone's
data validation says so."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Generic, TypeVar

from _lib import ids, layout, model, shaping
from _lib.model import Holdings, Record
from _lib.reading import as_list, as_mapping, as_text
from _lib.references import Reference, Refs, under

#: The keys of a place, of a used thing and of a question.
NAME = "name"
NUMBER = model.NUMBER
ACCOUNT = "account"
USED_THINGS = model.USED_THINGS
QUESTIONS = "questions"
STATES = shaping.STATES
HISTORY = "history"
CHANGED = "changed"
BY = "by"
AT = shaping.AT

#: The parts of a place's account (DEC-012 point 1), and of a used thing, those that hold
#: statements in their order.
PURPOSE = "purpose"
STEPS = "steps"
RECEIVED = "received"
PASSED_ON = "passed-on"
HOW_WORKED = "how-worked"
ACTED_ON = "acted-on"
SHOWED_EFFECT = "showed-effect"
WENT_WRONG = "went-wrong"
FIELD_PICTURES = "field-pictures"
THING_PARTS = (PURPOSE, HOW_WORKED, ACTED_ON, SHOWED_EFFECT, WENT_WRONG)

#: How prose names each part, whether the place's or a used thing's, and its name.
SAID = {
    NAME: "its name",
    PURPOSE: "what it was for",
    STEPS: "how the work ran",
    RECEIVED: "what it received from other places",
    PASSED_ON: "what it passed on to other places",
    HOW_WORKED: "how it was worked",
    ACTED_ON: "what it acted on",
    SHOWED_EFFECT: "what showed the effect",
    WENT_WRONG: "what went wrong",
    FIELD_PICTURES: "field pictures that show it",
}

#: The marks a part may carry in place of what it holds, as the file writes each, and how prose says
#: it; and how prose says that a part carries neither, and holds nothing (DEC-012 point 2).
NOT_FOUND = "not-found"
DOES_NOT_APPLY = "does-not-apply"
MARKS = {NOT_FOUND: "not found", DOES_NOT_APPLY: "does not apply"}
NOT_WRITTEN = "not written yet"

#: The keys of a statement, of a step, of a picture that shows a used thing, and of a question's
#: guess and of what a finding claimed.
WORDS = "words"
HOLDS_FOR = "holds-for"
SOURCES = "sources"
STATEMENTS = "statements"
PICTURE = "picture"
THINGS = "things"
QUESTION = shaping.QUESTION
GUESS = "guess"
CLAIMED = "claimed"
REPORT = "report"
WHY = shaping.WHY

#: The state that sets a place or a used thing aside, what it names in its place, and the state of a
#: question that is kept.
SET_ASIDE = shaping.SET_ASIDE
REPLACED_BY = "replaced-by"
OPEN = shaping.OPEN

#: What is said once wherever passages are shown (DEC-012 point 6).
UNCHECKED = (
    "Each passage is a fetching tool's, copied or summed up, and nobody checked it against its "
    "page."
)

#: The field place that takes the place of one set aside, as the state that sets it aside names it.
_REPLACED_BY = Refs(
    REPLACED_BY,
    {REPLACED_BY: ids.FIELD_PLACE_NAMESPACE},
    "The field place that takes its place, by its id.",
    single=True,
)

#: The folder of the agent workspace for what is built from field places and lies on this computer
#: alone: the page of each product's, and each draft that waits for the person's yes.
WORKSPACE = ".agent-workspace/product-development/places"

T = TypeVar("T")


@dataclass(frozen=True)
class Cited:
    """An evidence record a statement cites: its slug, the passage it quotes, the page it was read
    on, by address and title, the day, and the record's own note. The passage is None where the
    product's evidence file holds no such record."""

    slug: str
    passage: str | None
    address: str = ""
    title: str = ""
    on: str = ""
    note: str = ""


@dataclass(frozen=True)
class Statement:
    """What a part says, with the records it cites, and, where it holds only for some, for which."""

    at: str
    words: str
    holds_for: str | None
    sources: tuple[Cited, ...]


@dataclass(frozen=True)
class Part(Generic[T]):
    """A part of an account or of a used thing: what it holds, or, where it holds nothing, the mark
    it carries, None for one not written yet."""

    key: str
    holds: tuple[T, ...]
    mark: str | None

    @property
    def written(self) -> bool:
        return bool(self.holds) or self.mark is not None

    @property
    def missing(self) -> str | None:
        """How prose says that it holds nothing, or None where it holds something."""
        if self.holds:
            return None
        return MARKS[self.mark] if self.mark is not None else NOT_WRITTEN


@dataclass(frozen=True)
class Step:
    """One step of how the work ran: its statements, and the numbers of the things used in it."""

    at: str
    statements: tuple[Statement, ...]
    used_things: tuple[int, ...]


@dataclass(frozen=True)
class Account:
    """A place's account."""

    purpose: Part[Statement]
    steps: Part[Step]
    received: Part[Statement]
    passed_on: Part[Statement]

    @property
    def parts(self) -> tuple[Part[Statement] | Part[Step], ...]:
        """Its parts, in their order."""
        return self.purpose, self.steps, self.received, self.passed_on


@dataclass(frozen=True)
class Shown:
    """A field picture that shows a used thing, by its id, and what the viewer named in it that is
    that thing."""

    at: str
    picture: str
    things: tuple[str, ...]


@dataclass(frozen=True)
class Yes:
    """A yes of the person's to a place or a used thing: what it wrote anew, by the keys of the
    file, none for the yes that wrote it first, who said it and the moment."""

    changed: tuple[str, ...]
    by: str
    moment: str


@dataclass(frozen=True)
class SetAside:
    """That a place or a used thing is set aside: why, the id of the one that takes its place, None
    where none does, who set it aside and the moment."""

    at: str
    why: str
    replaced_by: str | None
    by: str
    moment: str


@dataclass(frozen=True)
class UsedThing:
    """A used thing: its number in its place, its id, its name, its parts that hold statements by
    their keys, the pictures that show it, each yes to it, in order, and whether it is set
    aside."""

    at: str
    number: int
    id: str
    name: str
    parts: Mapping[str, Part[Statement]]
    pictures: Part[Shown]
    given: tuple[Yes, ...]
    set_aside: SetAside | None

    @property
    def all_parts(self) -> tuple[Part[Statement] | Part[Shown], ...]:
        """Its parts, in their order, the pictures that show it the last."""
        return *self.parts.values(), self.pictures


@dataclass(frozen=True)
class Guess:
    """A guess at a question's answer, with its reason."""

    words: str
    why: str


@dataclass(frozen=True)
class Claimed:
    """What the finding of a report claims beyond its passage: the report's id, None where the file
    names none, and the claim."""

    at: str
    report: str | None
    words: str


@dataclass(frozen=True)
class Question:
    """A question at a place: its number there, the question alone, as research may be given it, the
    guess at it and what a finding claims, where there are any, and its state, with who set it, the
    moment, and why it was dropped."""

    at: str
    number: int
    words: str
    guess: Guess | None
    claimed: Claimed | None
    state: str | None
    why: str | None
    by: str
    moment: str


@dataclass(frozen=True)
class FieldPlace:
    """A field place as its file `rel` holds it, with each yes to its name and its account, in
    order."""

    id: str
    rel: str
    name: str
    account: Account
    used_things: tuple[UsedThing, ...]
    questions: tuple[Question, ...]
    given: tuple[Yes, ...]
    set_aside: SetAside | None

    @property
    def in_use(self) -> tuple[UsedThing, ...]:
        """Its used things but those set aside."""
        return tuple(each for each in self.used_things if each.set_aside is None)

    @property
    def open_questions(self) -> tuple[Question, ...]:
        return tuple(each for each in self.questions if each.state == OPEN)

    @property
    def statements(self) -> tuple[Statement, ...]:
        """Every statement of its account and of its used things, those set aside among them."""
        account = self.account
        parts = [account.purpose, account.received, account.passed_on]
        parts += [part for thing in self.used_things for part in thing.parts.values()]
        return (
            *(each for part in parts for each in part.holds),
            *(each for step in account.steps.holds for each in step.statements),
        )

    @property
    def not_written(self) -> int:
        """How many parts of its account and of its used things, but those set aside, are not
        written yet."""
        parts: list[Part[Any]] = [
            *self.account.parts,
            *(part for thing in self.in_use for part in thing.all_parts),
        ]
        return sum(not part.written for part in parts)


def read(root: Path, held: Holdings, record: Record) -> FieldPlace:
    """The field place `record`, each statement with the passages its sources quote."""
    evidence = model.evidence_records(root, evidence_of(held, record))
    return of_data(record.rel, record.data, evidence or {})


def of_product(root: Path, held: Holdings, product: str) -> list[FieldPlace]:
    """The field places of `product`, those set aside among them, in id order."""
    records = held.of_product(product, ids.FIELD_PLACE_NAMESPACE).values()
    return [read(root, held, record) for record in records]


def evidence_of(held: Holdings, record: Record) -> str:
    """The evidence file of the product the field place `record` belongs to, whose records its
    statements cite."""
    named = ids.named(record.data.get("id"))
    product = named.product if named is not None and named.product else ""
    return f"{layout.product_folder(held.location, product)}/{layout.EVIDENCE}"


def of_data(
    rel: str, data: Mapping[str, Any], evidence: Mapping[str, Mapping[str, Any]]
) -> FieldPlace:
    """The field place `data`, the content of the file `rel`, whose statements cite the records of
    `evidence`, by their slugs."""
    place_id = as_text(data.get("id")) or ""
    account, at = as_mapping(data.get(ACCOUNT)), f"/{ACCOUNT}"

    def statement(entry: Mapping[str, Any], at: str) -> Statement:
        return _statement(entry, at, evidence)

    def step(entry: Mapping[str, Any], at: str) -> Step:
        used = tuple(_number(each) for each in as_list(entry.get(USED_THINGS)))
        return Step(at, _each(entry, STATEMENTS, at, statement), used)

    def used_thing(entry: Mapping[str, Any], at: str) -> UsedThing:
        number = _number(entry.get(NUMBER))
        return UsedThing(
            at=at,
            number=number,
            id=ids.used_thing_id(place_id, number),
            name=as_text(entry.get(NAME)) or "",
            parts={key: _part(entry, key, at, statement) for key in THING_PARTS},
            pictures=_part(entry, FIELD_PICTURES, at, _shown),
            given=_given(entry),
            set_aside=_set_aside(entry, at),
        )

    return FieldPlace(
        id=place_id,
        rel=rel,
        name=as_text(data.get(NAME)) or "",
        account=Account(
            purpose=_part(account, PURPOSE, at, statement),
            steps=_part(account, STEPS, at, step),
            received=_part(account, RECEIVED, at, statement),
            passed_on=_part(account, PASSED_ON, at, statement),
        ),
        used_things=_each(data, USED_THINGS, "", used_thing),
        questions=_each(data, QUESTIONS, "", _question),
        given=_given(data),
        set_aside=_set_aside(data, ""),
    )


def references(data: Mapping[str, Any]) -> list[Reference]:
    """Each reference to another field place that the field place `data` keeps: the one that takes
    its place, in each state that names one."""
    return [
        each
        for index, entry in enumerate(as_list(data.get(STATES)))
        for each in under(f"/{STATES}/{index}", _REPLACED_BY.references(as_mapping(entry)))
    ]


def _each(
    data: Mapping[str, Any], key: str, at: str, read_one: Callable[[Mapping[str, Any], str], T]
) -> tuple[T, ...]:
    """Each entry of the list `data`, which lies at `at`, keeps under `key`, read by `read_one` with
    where it lies."""
    return tuple(
        read_one(as_mapping(entry), f"{at}/{key}/{index}")
        for index, entry in enumerate(as_list(data.get(key)))
    )


def _part(
    data: Mapping[str, Any], key: str, at: str, read_one: Callable[[Mapping[str, Any], str], T]
) -> Part[T]:
    """The part `data`, which lies at `at`, keeps under `key`: its mark, or its entries, each read
    by `read_one`."""
    mark = as_text(data.get(key))
    return Part(key, _each(data, key, at, read_one), mark if mark in MARKS else None)


def _statement(
    entry: Mapping[str, Any], at: str, evidence: Mapping[str, Mapping[str, Any]]
) -> Statement:
    sources = tuple(_cited(str(slug), evidence) for slug in as_list(entry.get(SOURCES)))
    return Statement(at, as_text(entry.get(WORDS)) or "", as_text(entry.get(HOLDS_FOR)), sources)


def _cited(slug: str, evidence: Mapping[str, Mapping[str, Any]]) -> Cited:
    record = evidence.get(slug)
    if record is None:
        return Cited(slug, None)
    return Cited(
        slug=slug,
        passage=as_text(record.get("excerpt")) or "",
        address=as_text(record.get("source_url")) or "",
        title=as_text(record.get("title")) or "",
        on=as_text(record.get("fetched_at")) or "",
        note=as_text(record.get("note")) or "",
    )


def _shown(entry: Mapping[str, Any], at: str) -> Shown:
    things = tuple(str(each) for each in as_list(entry.get(THINGS)))
    return Shown(at, as_text(entry.get(PICTURE)) or "", things)


def _question(entry: Mapping[str, Any], at: str) -> Question:
    latest = shaping.latest(entry)
    state = latest.entry if latest is not None else {}
    return Question(
        at=at,
        number=_number(entry.get(NUMBER)),
        words=as_text(entry.get(QUESTION)) or "",
        guess=_guess(as_mapping(entry.get(GUESS))),
        claimed=_claimed(as_mapping(entry.get(CLAIMED)), f"{at}/{CLAIMED}"),
        state=latest.name if latest is not None else None,
        why=as_text(state.get(WHY)),
        by=as_text(state.get(BY)) or "",
        moment=as_text(state.get(AT)) or "",
    )


def _guess(entry: Mapping[str, Any]) -> Guess | None:
    if not entry:
        return None
    return Guess(as_text(entry.get(WORDS)) or "", as_text(entry.get(WHY)) or "")


def _claimed(entry: Mapping[str, Any], at: str) -> Claimed | None:
    if not entry:
        return None
    report = ids.referred(entry.get(REPORT), ids.NOTE_NAMESPACE)
    return Claimed(at, report, as_text(entry.get(WORDS)) or "")


def _given(data: Mapping[str, Any]) -> tuple[Yes, ...]:
    """Each yes to the place or the used thing `data`: the one that wrote it first, then each of its
    history."""
    first = shaping.first(data)
    entries = [
        *([first.entry] if first is not None else []),
        *(as_mapping(each) for each in as_list(data.get(HISTORY))),
    ]
    return tuple(
        Yes(
            changed=tuple(str(each) for each in as_list(entry.get(CHANGED))),
            by=as_text(entry.get(BY)) or "",
            moment=as_text(entry.get(AT)) or "",
        )
        for entry in entries
    )


def _set_aside(data: Mapping[str, Any], at: str) -> SetAside | None:
    """That the place or the used thing `data`, which lies at `at`, is set aside, by its latest
    state, or None where it is not."""
    latest = shaping.latest(data)
    if latest is None or latest.name != SET_ASIDE:
        return None
    entry = latest.entry
    replaced_by = as_text(entry.get(REPLACED_BY))
    return SetAside(
        at=f"{at}/{STATES}/{latest.index}",
        why=as_text(entry.get(WHY)) or "",
        replaced_by=ids.referred(replaced_by, ids.FIELD_PLACE_NAMESPACE) or replaced_by,
        by=as_text(entry.get(BY)) or "",
        moment=as_text(entry.get(AT)) or "",
    )


def _number(value: object) -> int:
    """The number `value`, or 0, which nothing is numbered, where it is none."""
    return value if isinstance(value, int) else 0
