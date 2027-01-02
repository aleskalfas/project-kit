"""A product's field places, read from their files in one way for all that tells of one, as `show`,
the status and the check do (product-development DEC-012 points 1 and 2). A place is read into its
account, its used things, each with its parts, and its questions; each part into what it holds, the
mark it carries, or neither, which is not written yet; and each statement into its words, the
passages its sources quote, by the product's evidence file, and the models it is of, by the
product's list of them (DEC-014 point 2). A part may hold statements of some models and marks of
others. A used thing that a step, a statement or another used thing names, here or at another place,
is told by its name. Whether something is set aside, and a question's state, are its latest state's.
Everything read says where in the file it lies, as a JSON Pointer. A file edited by hand to another
shape reads as holding nothing there, and the backbone's data validation says so."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Generic, TypeVar

from _lib.common import ids, layout, model
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use import cited, persons_yes
from _lib.real_use.cited import Cited, Evidence
from _lib.real_use.models import field_models
from _lib.real_use.models.field_models import FieldModels, Mention, Of
from _lib.real_use.persons_yes import SetAside, Yes
from _lib.real_use.places import field_place_kept
from _lib.real_use.places.field_place_kept import Kept
from _lib.records.references import Reference, Refs, under
from _lib.records.shaping import shaping

#: The keys of a place, of a used thing and of a question.
NAME = "name"
NUMBER = model.NUMBER
ACCOUNT = "account"
USED_THINGS = model.USED_THINGS
QUESTIONS = "questions"
STATES = persons_yes.STATES
HISTORY = persons_yes.HISTORY
CHANGED = persons_yes.CHANGED
BY = persons_yes.BY
AT = persons_yes.AT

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

#: The parts whose statements may name the used things they say so of (DEC-020 point 2).
NAMING_PARTS = (ACTED_ON, SHOWED_EFFECT)

#: That a model had no such thing, each a statement, beside the parts of a used thing. Where nobody
#: says so, nothing is missing (DEC-021 point 2).
HAD_NONE = "had-none"

#: What else a used thing may keep (DEC-014 point 3): the used things it was made of, by their ids;
#: how those worked together, in the guide's words; and other names for it, each with its source.
PIECES = "pieces"
WORKED_TOGETHER = "worked-together"
OTHER_NAMES = "other-names"
BESIDE = (OTHER_NAMES, PIECES, WORKED_TOGETHER)

#: The parts still to be written of a used thing made of pieces. The others are said at its pieces.
WHOLE_PARTS = (PURPOSE, WENT_WRONG)

#: How prose names each part, whether the place's or a used thing's, and its name. No data tells a
#: thing that ran, such as a dance, from one that was worked, so what is said of both fits both.
SAID = {
    NAME: "its name",
    HAD_NONE: "where there was none",
    PURPOSE: "what it was for",
    STEPS: "how the work ran",
    RECEIVED: "what it received from other places",
    PASSED_ON: "what it passed on to other places",
    HOW_WORKED: "how it was worked or ran",
    ACTED_ON: "what it acted on",
    SHOWED_EFFECT: "what showed the effect",
    WENT_WRONG: "what went wrong",
    FIELD_PICTURES: "pictures of the real thing",
    PIECES: "what it was made of",
    WORKED_TOGETHER: "how its pieces worked together",
    OTHER_NAMES: "other names for it",
}

#: The marks a part may carry in place of what it holds, or, for the models a mark names, beside
#: what it holds of others, under `MARK`; as the file writes each, and how prose says it; and how
#: prose says that a part carries neither, and holds nothing (DEC-012 point 2).
MARK = field_place_kept.MARK
NOT_FOUND = "not-found"
DOES_NOT_APPLY = "does-not-apply"
MARKS = {NOT_FOUND: "not found", DOES_NOT_APPLY: "does not apply"}
NOT_WRITTEN = "not written yet"
NOBODY_SAYS = "nobody says so"

#: The keys of a statement, of a step, of a picture that shows a used thing, and of a question's
#: guess and of what a finding claimed.
WORDS = field_place_kept.WORDS
HOLDS_FOR = field_place_kept.HOLDS_FOR
SOURCES = cited.SOURCES
MODELS = field_models.MODELS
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
SET_ASIDE = persons_yes.SET_ASIDE
REPLACED_BY = persons_yes.REPLACED_BY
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
class Around:
    """What a field place is read by, beside its own file: the records of its product's evidence
    file, by their slugs, the models of the product's field, the name of each used thing the
    product's places hold, by its id, and the ids of those set aside, or at a place set aside."""

    evidence: Evidence
    models: FieldModels
    things: Mapping[str, str]
    aside: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Statement:
    """What a part says, with the records it cites, and, where it holds only for some, for which;
    the models it is of, None where the product has none to ask about; and, of what a used thing
    acted on or what showed its effect, the used things it says so of."""

    at: str
    words: str
    holds_for: str | None
    sources: tuple[Cited, ...]
    of: Of | None
    used_things: tuple[Mention, ...] = ()


@dataclass(frozen=True)
class Marked:
    """A mark that names the models it is of, which stands beside what a part holds of others."""

    at: str
    mark: str
    of: Of


@dataclass(frozen=True)
class Part(Generic[T]):
    """A part of an account or of a used thing: what it holds, with each mark that names its models;
    or, where it holds nothing, the one mark it carries, None for one not written yet. A mark that
    names no model holds for every one, those added later too, but one that says *not found* is
    `unasked` once the product has models, until the person said which it is of. Its one mark lies
    where the part does, at `at`."""

    at: str = field(compare=False)
    key: str
    holds: tuple[T, ...]
    mark: str | None
    marked: tuple[Marked, ...] = ()
    unasked: bool = False

    @property
    def written(self) -> bool:
        return self.mark is not None or bool(self.holds or self.marked)

    @property
    def missing(self) -> str | None:
        """How prose says that it holds nothing, or None where it holds something."""
        if self.holds or self.marked:
            return None
        if self.key == HAD_NONE:
            return NOBODY_SAYS
        return MARKS[self.mark] if self.mark is not None else NOT_WRITTEN


@dataclass(frozen=True)
class Step:
    """One step of how the work ran: its statements, and the things used in it, at this place or at
    another."""

    at: str
    statements: tuple[Statement, ...]
    used_things: tuple[Mention, ...]


@dataclass(frozen=True)
class OtherName:
    """Another name for a used thing, with the records it cites: what the models it is `of` called
    it, or, where that is None, the trade's word."""

    at: str
    name: str
    sources: tuple[Cited, ...]
    of: Of | None


@dataclass(frozen=True)
class Account:
    """A place's account, with what the person kept of it against its fact review."""

    purpose: Part[Statement]
    steps: Part[Step]
    received: Part[Statement]
    passed_on: Part[Statement]
    kept: Kept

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
class UsedThing:
    """A used thing: its number in its place, its id, its name, the statements that a model had no
    such thing, its parts that hold statements by their keys, the pictures that show it, the used
    things it was made of, in the order they worked, how those worked together, step by step, other
    names for it, what the person kept of it against its fact review, each yes to it, in order, and
    whether it is set aside."""

    at: str
    number: int
    id: str
    name: str
    had_none: Part[Statement]
    parts: Mapping[str, Part[Statement]]
    pictures: Part[Shown]
    pieces: tuple[Mention, ...]
    worked_together: tuple[str, ...]
    other_names: tuple[OtherName, ...]
    kept: Kept
    given: tuple[Yes, ...]
    set_aside: SetAside | None

    @property
    def all_said(self) -> tuple[Part[Statement], ...]:
        """All of it that holds statements: that a model had none, then its parts, in their
        order."""
        return self.had_none, *self.parts.values()

    @property
    def all_parts(self) -> tuple[Part[Statement] | Part[Shown], ...]:
        """`all_said`, and the pictures that show it, the last."""
        return *self.all_said, self.pictures

    @property
    def unwritten(self) -> tuple[Part[Statement] | Part[Shown], ...]:
        """Its parts not written yet, and never that a model had none, which nobody waits for. What
        is said at a piece is not said again at what it is a piece of (DEC-014 point 3), so of one
        with pieces only two are ever still to be written."""
        parts = (*self.parts.values(), self.pictures)
        due = parts if not self.pieces else tuple(self.parts[key] for key in WHOLE_PARTS)
        return tuple(part for part in due if not part.written)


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
        return tuple(said for part in self.parts for said in statements_of(part))

    @property
    def cites(self) -> tuple[Statement | OtherName, ...]:
        """All in it that cites sources, what is said of a used thing set aside among it."""
        return *self.statements, *(name for each in self.used_things for name in each.other_names)

    @property
    def parts(self) -> tuple[Part[Any], ...]:
        """Every part of its account and of its used things, those set aside among them."""
        return *self.account.parts, *(part for each in self.used_things for part in each.all_parts)

    def models_named(self, things: Iterable[UsedThing]) -> list[Mention]:
        """Each model that its account, and `things`, used things of it, name."""
        things = tuple(things)
        parts = [*self.account.parts, *(part for each in things for part in each.all_parts)]
        said = [each.of for part in parts for each in (*statements_of(part), *part.marked)]
        said += [name.of for each in things for name in each.other_names]
        return [named for of in said if of is not None for named in of.models]

    @property
    def unasked(self) -> tuple[int, int]:
        """How many statements, and how many marks, nobody was asked about, which models they are
        of, but for those of a used thing set aside."""
        parts = [*self.account.parts, *(part for each in self.in_use for part in each.all_parts)]
        said = [each for part in parts for each in statements_of(part)]
        statements = sum(each.of is not None and not each.of.asked for each in said)
        return statements, sum(part.unasked for part in parts)

    @property
    def not_written(self) -> int:
        """How many parts of its account and of its used things, but those set aside, are not
        written yet."""
        account = sum(not part.written for part in self.account.parts)
        return account + sum(len(thing.unwritten) for thing in self.in_use)


def read(root: Path, held: Holdings, record: Record) -> FieldPlace:
    """The field place `record`, each statement with the passages its sources quote."""
    read_by = around(root, held, product_of(record))
    return of_data(record.rel, record.data, read_by)


def of_product(root: Path, held: Holdings, product: str) -> list[FieldPlace]:
    """The field places of `product`, those set aside among them, in id order."""
    records = held.of_product(product, ids.FIELD_PLACE_NAMESPACE).values()
    read_by = around(root, held, product)
    return [of_data(record.rel, record.data, read_by) for record in records]


def around(root: Path, held: Holdings, product: str) -> Around:
    """What the field places of `product` are read by."""
    evidence = model.evidence_records(root, layout.evidence_of(held.location, product))
    places = held.of_product(product, ids.FIELD_PLACE_NAMESPACE).values()
    things = {each: entry for place in places for each, entry in _entries(place.data).items()}
    return Around(
        evidence=evidence or {},
        models=field_models.of_product(root, held, product),
        things={each: as_text(entry.get(NAME)) or "" for each, entry in things.items()},
        aside=frozenset(each for place in places for each in _aside(place.data)),
    )


def product_of(record: Record) -> str:
    """The product the field place `record` belongs to, empty where its id names none."""
    named = ids.named(record.data.get("id"))
    return named.product if named is not None and named.product else ""


def of_data(rel: str, data: Mapping[str, Any], read_by: Around) -> FieldPlace:
    """The field place `data`, the content of the file `rel`, read by what `read_by` holds."""
    place_id = as_text(data.get("id")) or ""
    account, at = as_mapping(data.get(ACCOUNT)), f"/{ACCOUNT}"
    own = {each: as_text(entry.get(NAME)) or "" for each, entry in _entries(data).items()}
    names = {**read_by.things, **own}
    aside = (read_by.aside - own.keys()) | _aside(data)
    models = read_by.models

    def mentions(value: object) -> tuple[Mention, ...]:
        named = map(str, as_list(value))
        return tuple(Mention(each, names.get(each), each in aside) for each in named)

    def statement(entry: Mapping[str, Any], at: str) -> Statement:
        words, holds_for = as_text(entry.get(WORDS)) or "", as_text(entry.get(HOLDS_FOR))
        sources = cited.of(entry, read_by.evidence)
        of, used = models.of(entry.get(MODELS)), mentions(entry.get(USED_THINGS))
        return Statement(at, words, holds_for, sources, of, used)

    def step(entry: Mapping[str, Any], at: str) -> Step:
        said = _each(entry, STATEMENTS, at, statement)
        return Step(at, said, mentions(entry.get(USED_THINGS)))

    def other_name(entry: Mapping[str, Any], at: str) -> OtherName:
        of = models.of(entry[MODELS]) if MODELS in entry else None
        sources = cited.of(entry, read_by.evidence)
        return OtherName(at, as_text(entry.get(NAME)) or "", sources, of)

    def part(
        data: Mapping[str, Any], key: str, at: str, read_one: Callable[[Mapping[str, Any], str], T]
    ) -> Part[T]:
        return _part(data, key, at, read_one, models)

    def used_thing(entry: Mapping[str, Any], at: str) -> UsedThing:
        number = _number(entry.get(NUMBER))
        return UsedThing(
            at=at,
            number=number,
            id=ids.used_thing_id(place_id, number),
            name=as_text(entry.get(NAME)) or "",
            had_none=part(entry, HAD_NONE, at, statement),
            parts={key: part(entry, key, at, statement) for key in THING_PARTS},
            pictures=part(entry, FIELD_PICTURES, at, _shown),
            pieces=mentions(entry.get(PIECES)),
            worked_together=tuple(str(each) for each in as_list(entry.get(WORKED_TOGETHER))),
            other_names=_each(entry, OTHER_NAMES, at, other_name),
            kept=field_place_kept.of(entry),
            given=persons_yes.given(entry),
            set_aside=_set_aside(entry, at),
        )

    return FieldPlace(
        id=place_id,
        rel=rel,
        name=as_text(data.get(NAME)) or "",
        account=Account(
            purpose=part(account, PURPOSE, at, statement),
            steps=part(account, STEPS, at, step),
            received=part(account, RECEIVED, at, statement),
            passed_on=part(account, PASSED_ON, at, statement),
            kept=field_place_kept.of(account),
        ),
        used_things=_each(data, USED_THINGS, "", used_thing),
        questions=_each(data, QUESTIONS, "", _question),
        given=persons_yes.given(data),
        set_aside=_set_aside(data, ""),
    )


def statements_of(part: Part[Any]) -> tuple[Statement, ...]:
    """The statements `part` holds, those of its steps where it holds steps, and none where it holds
    pictures."""
    found: list[Statement] = []
    for each in part.holds:
        if isinstance(each, Statement):
            found.append(each)
        elif isinstance(each, Step):
            found += each.statements
    return tuple(found)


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
    data: Mapping[str, Any],
    key: str,
    at: str,
    read_one: Callable[[Mapping[str, Any], str], T],
    models: FieldModels,
) -> Part[T]:
    """The part `data`, which lies at `at`, keeps under `key`: its one mark, or its entries, each a
    mark that names its models or what `read_one` reads."""
    mark = as_text(data.get(key))
    holds: list[T] = []
    marked: list[Marked] = []
    for index, each in enumerate(as_list(data.get(key))):
        entry, lies = as_mapping(each), f"{at}/{key}/{index}"
        if entry.get(MARK) in MARKS:
            named = Of(tuple(map(models.mention, map(str, as_list(entry.get(MODELS))))), asked=True)
            marked.append(Marked(lies, str(entry[MARK]), named))
        else:
            holds.append(read_one(entry, lies))
    unasked = mark == NOT_FOUND and bool(models.in_use)
    stands = mark if mark in MARKS else None
    return Part(f"{at}/{key}", key, tuple(holds), stands, tuple(marked), unasked)


def _entries(data: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    """What the field place `data` holds of each of its used things, by the thing's id."""
    place_id = as_text(data.get("id")) or ""
    things = [as_mapping(each) for each in as_list(data.get(USED_THINGS))]
    return {ids.used_thing_id(place_id, _number(each.get(NUMBER))): each for each in things}


def _aside(data: Mapping[str, Any]) -> frozenset[str]:
    """The ids of the used things of the field place `data` that are set aside, all of them where
    the place is."""
    every = persons_yes.set_aside(data, "") is not None
    return frozenset(
        each
        for each, entry in _entries(data).items()
        if every or persons_yes.set_aside(entry, "") is not None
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


def _set_aside(data: Mapping[str, Any], at: str) -> SetAside | None:
    """That the place or the used thing `data`, which lies at `at`, is set aside, what takes its
    place named by its id, or None where it is not."""
    found = persons_yes.set_aside(data, at)
    if found is None:
        return None
    place = ids.referred(found.replaced_by, ids.FIELD_PLACE_NAMESPACE)
    return replace(found, replaced_by=place) if place is not None else found


def _number(value: object) -> int:
    """The number `value`, or 0, which nothing is numbered, where it is none."""
    return value if isinstance(value, int) else 0
