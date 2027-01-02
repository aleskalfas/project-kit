"""What a person's draft of a field place says, read from the one YAML document `pkit product place
draft` takes on standard input (product-development DEC-012 points 1 to 3; DEC-014 points 2 and 3;
DEC-020 point 2; DEC-021 point 2):
the whole of a new place, or what changes in one. It names its parts as a place's file does, so what
is handed over reads as what is kept:

- `name`, and `account`, with `purpose`, `steps`, `received` and `passed-on`.
- `used-things`, each new one with its `name`, one there already with its `number`, and the parts
  written: `purpose`, `how-worked`, `acted-on`, `showed-effect`, `went-wrong`, `field-pictures`; and
  the `pieces` it was made of, how they `worked-together`, its `other-names`, and that a model
  `had-none`.
- `questions`: one to keep, its `question` with a `guess` or what a finding `claimed`; one that is
  answered, its `number` with `answered-in`, the parts its answer stands in; or one `dropped`, its
  `number` with why.

A part is a mark, or its statements, each with its `sources`, and replaces the part whole. A
statement gives the `models` it is of, by their ids, or `not-said` where its source names none; left
out, it reads *not asked yet* once the product has models. A `mark` that gives its `models` stands
beside the statements of others. A statement under `acted-on` or `showed-effect` may name the
`used-things` it says so of. What a used thing keeps beside its parts is taken away by an empty
list. A step, a statement, a piece and an answer name a used thing by its id, or, at this place, by
its name, since a new thing has no id yet; all but an answer may name one at another place, by its
id.

What is wrong in the document alone is refused here, in words that say where. Whether what it names
is there, such as a source or a picture, the check says of the place as it would stand. Words are
taken as they are shown, on one line and with no sign a terminal acts on, so that what is written is
what the person saw."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import given_document, ids
from _lib.common.plain_text import one_line
from _lib.common.writes import Refused
from _lib.real_use.draft_values import each_once as _each_once
from _lib.real_use.draft_values import mapping as _mapping
from _lib.real_use.draft_values import number as _number
from _lib.real_use.draft_values import optional_list as _optional_list
from _lib.real_use.draft_values import words as _words
from _lib.real_use.models import field_models
from _lib.real_use.places import field_places

#: How a refusal names the document.
WHERE = "standard input"

#: The keys of a question that is answered or dropped, beside its number, and of a part its answer
#: stands in, beside the used thing it is a part of.
ANSWERED_IN = "answered-in"
DROPPED = "dropped"
PART = "part"
USED_THING = "used-thing"

#: The parts of an account, in their order.
ACCOUNT_PARTS = (
    field_places.PURPOSE,
    field_places.STEPS,
    field_places.RECEIVED,
    field_places.PASSED_ON,
)


@dataclass(frozen=True)
class Thing:
    """A used thing as the draft writes it: its number, None for a new one, its name, None where it
    stays, and each part written, as the file holds it, but that a used thing may stand by its name,
    and that an empty list takes away what stood."""

    number: int | None
    name: str | None
    parts: Mapping[str, Any]


@dataclass(frozen=True)
class AnswerPart:
    """A part an answer stands in: its key, and the used thing it is a part of, None for the
    account, by its id or its name."""

    part: str
    thing: str | None


@dataclass(frozen=True)
class Answered:
    """A question that is answered, by its number, and the parts its answer stands in."""

    number: int
    parts: tuple[AnswerPart, ...]


@dataclass(frozen=True)
class Dropped:
    """A question that is dropped, by its number, and why."""

    number: int
    why: str


@dataclass(frozen=True)
class Document:
    """What a draft says: the name, None where it stays; each part of the account it writes, as the
    file holds it, a step naming its used things by id or by name; the used things; and the
    questions to keep, as the file holds each, those answered and those dropped."""

    name: str | None
    account: Mapping[str, Any]
    things: tuple[Thing, ...]
    kept: tuple[Mapping[str, Any], ...]
    answered: tuple[Answered, ...]
    dropped: tuple[Dropped, ...]


def read(text: str) -> Document:
    """The draft the document `text` holds. Raises Refused, saying where, for one of another
    form."""
    keys = (
        field_places.NAME,
        field_places.ACCOUNT,
        field_places.USED_THINGS,
        field_places.QUESTIONS,
    )
    data = given_document.mapping(text, WHERE, keys)
    account = _mapping(data.get(field_places.ACCOUNT, {}), ACCOUNT_PARTS, "`account`")
    things = _optional_list(data, field_places.USED_THINGS, _thing)
    questions = _optional_list(data, field_places.QUESTIONS, _question)
    numbers = [each.number for each in things if each.number is not None]
    _each_once(numbers, "used thing")
    ended = [each.number for each in questions if isinstance(each, Answered | Dropped)]
    _each_once(ended, "question")
    return Document(
        name=_words(data, field_places.NAME, "the draft") if field_places.NAME in data else None,
        account={key: _part(account[key], key, "`account`") for key in account},
        things=things,
        kept=tuple(each for each in questions if isinstance(each, Mapping)),
        answered=tuple(each for each in questions if isinstance(each, Answered)),
        dropped=tuple(each for each in questions if isinstance(each, Dropped)),
    )


# --- a used thing, and its parts ---------------------------------------------------------------


def _thing(value: object, at: str) -> Thing:
    parts = (*field_places.THING_PARTS, field_places.FIELD_PICTURES)
    keys = (field_places.NUMBER, field_places.NAME, *parts, *_BESIDE_ENTRIES)
    entry = _mapping(value, keys, at)
    if not entry.keys() & {field_places.NUMBER, field_places.NAME}:
        raise Refused(f"{at} has no `name`, and no `number` of a used thing there already")
    number = entry.get(field_places.NUMBER)
    return Thing(
        number=_number(number, at) if field_places.NUMBER in entry else None,
        name=_words(entry, field_places.NAME, at) if field_places.NAME in entry else None,
        parts={
            **{key: _part(entry[key], key, at) for key in parts if key in entry},
            **{key: _beside(entry[key], key, at) for key in _BESIDE_ENTRIES if key in entry},
        },
    )


def _part(value: object, key: str, at: str) -> str | list[dict[str, Any]]:
    """The part `key`: a mark, or a list of what it holds and of marks that name their models.
    Raises Refused for a mark beside statements that names none, for a model marked twice, and for a
    part that holds neither."""
    where = f"{at}, `{key}`"
    if isinstance(value, str) and value in field_places.MARKS:
        return value
    marks = " or ".join(f"`{mark}`" for mark in field_places.MARKS)
    if not isinstance(value, list) or not value:
        raise Refused(
            f"{where} is neither a mark, {marks}, nor a list of what it holds: leave out a part "
            f"that is not written yet"
        )
    if any(isinstance(each, str) and each in field_places.MARKS for each in value):
        raise Refused(
            f"{where} holds a mark beside something else: a mark stands alone, or names its "
            f"models, a `{field_places.MARK}` with its `{field_places.MODELS}`"
        )
    read_one = _PART_ENTRIES.get(key, _statement)
    entries = [
        (_marked if isinstance(each, Mapping) and field_places.MARK in each else read_one)(
            each, f"{where}, entry {index}"
        )
        for index, each in enumerate(value, 1)
    ]
    marked = [
        model
        for each in entries
        if field_places.MARK in each
        for model in each[field_places.MODELS]
    ]
    if twice := next((each for each in marked if marked.count(each) > 1), None):
        raise Refused(f"{where} marks the model `{twice}` twice: mark it once")
    return entries


def _marked(value: object, at: str) -> dict[str, Any]:
    """A mark that names its models."""
    entry = _mapping(value, (field_places.MARK, field_places.MODELS), at)
    mark = entry[field_places.MARK]
    if not isinstance(mark, str) or mark not in field_places.MARKS:
        marks = " or ".join(f"`{each}`" for each in field_places.MARKS)
        raise Refused(f"{at}: `{mark}` is no mark, {marks}")
    if field_places.MODELS not in entry:
        raise Refused(
            f"{at} is a mark beside something else, and names no `{field_places.MODELS}` it is of: "
            f"give them, or let the mark stand alone in place of the list"
        )
    models = _models(entry[field_places.MODELS], at)
    return {field_places.MARK: mark, field_places.MODELS: models}


def _statement(value: object, at: str) -> dict[str, Any]:
    keys = (field_places.WORDS, field_places.HOLDS_FOR, field_places.MODELS, field_places.SOURCES)
    return _stated(_mapping(value, keys, at), at)


def _naming(value: object, at: str) -> dict[str, Any]:
    """A statement that may name the used things it says so of."""
    used, sources = field_places.USED_THINGS, field_places.SOURCES
    keys = (field_places.WORDS, field_places.HOLDS_FOR, field_places.MODELS, used, sources)
    entry = _mapping(value, keys, at)
    stated = _stated(entry, at)
    cited = stated.pop(sources)
    named = list(_optional_list(entry, used, _named, at))
    return {**stated, **({used: named} if named else {}), sources: cited}


def _had_none(value: object, at: str) -> dict[str, Any]:
    """That the models it names had no such thing."""
    stated = _statement(value, at)
    if stated.get(field_places.MODELS) in (None, field_models.NOT_SAID):
        raise Refused(
            f"{at} names no `{field_places.MODELS}` that had none: give them, each by its id. What "
            f"no source says of a model is not written here"
        )
    return stated


def _stated(entry: Mapping[str, Any], at: str) -> dict[str, Any]:
    """The statement `entry`, without the used things it names."""
    only, models = field_places.HOLDS_FOR, field_places.MODELS
    none_named = entry.get(models) == field_models.NOT_SAID
    return {
        field_places.WORDS: _words(entry, field_places.WORDS, at),
        **({only: _words(entry, only, at)} if only in entry else {}),
        **({models: field_models.NOT_SAID} if none_named else _models_given(entry, at)),
        field_places.SOURCES: _sources(
            entry,
            at,
            f"a statement lists under `{field_places.SOURCES}` the slug of each record of the "
            f"product's evidence file whose passage says it. Where none does, mark the part "
            f"`{field_places.NOT_FOUND}`; a guess is a question",
        ),
    }


def _sources(entry: Mapping[str, Any], at: str, needs: str) -> list[str]:
    """The sources `entry` cites, by their slugs, each once. Raises Refused, saying what it `needs`,
    where it cites none."""
    sources = entry.get(field_places.SOURCES)
    if not isinstance(sources, list) or not sources:
        raise Refused(f"{at} names no source: {needs}")
    wrong = [str(each) for each in sources if not isinstance(each, str) or not ids.is_slug(each)]
    if wrong:
        raise Refused(f"{at}: `{wrong[0]}` is no slug of an evidence record")
    return list(dict.fromkeys(sources))


def _models_given(entry: Mapping[str, Any], at: str) -> dict[str, list[str]]:
    """The models `entry` names, under their key, none where it leaves the key out."""
    key = field_places.MODELS
    return {key: _models(entry[key], at)} if key in entry else {}


def _models(value: object, at: str) -> list[str]:
    """One or more models, by their ids, each once."""
    if not isinstance(value, list) or not value:
        raise Refused(
            f"{at}: its `{field_places.MODELS}` is no list of one or more models, each by its id, "
            f"such as `cafe--mo-002-faema-e61`. A statement whose source names none says "
            f"`{field_models.NOT_SAID}`"
        )
    wrong = next((each for each in value if ids.read_model(each) is None), None)
    if wrong is not None:
        raise Refused(
            f"{at}: `{wrong}` is no model's id, such as `cafe--mo-002-faema-e61`, as "
            f"`pkit product show <product>` lists them"
        )
    return list(dict.fromkeys(value))


def _step(value: object, at: str) -> dict[str, Any]:
    entry = _mapping(value, (field_places.STATEMENTS, field_places.USED_THINGS), at)
    said = entry.get(field_places.STATEMENTS)
    if not isinstance(said, list) or not said:
        raise Refused(f"{at} holds no list of `{field_places.STATEMENTS}`, what was done in it")
    step: dict[str, Any] = {
        field_places.STATEMENTS: [
            _statement(each, f"{at}, statement {index}") for index, each in enumerate(said, 1)
        ]
    }
    if field_places.USED_THINGS in entry:
        used = _optional_list(entry, field_places.USED_THINGS, _named, at)
        step[field_places.USED_THINGS] = list(used)
    return step


def _shown(value: object, at: str) -> dict[str, Any]:
    entry = _mapping(value, (field_places.PICTURE, field_places.THINGS), at)
    picture = _words(entry, field_places.PICTURE, at)
    if ids.read_picture(picture) is None:
        raise Refused(
            f"{at}: `{picture}` is no field picture's id, its report's with its code, as "
            f"`pkit product show <report>` gives it"
        )
    things = entry.get(field_places.THINGS)
    if not isinstance(things, list) or not things:
        raise Refused(
            f"{at} does not say which `{field_places.THINGS}` the viewer named in the picture are "
            f"this one"
        )
    # The names stand as the description gives them, which the check compares them with.
    if not all(isinstance(each, str) and each.strip() for each in things):
        raise Refused(f"{at}: each of its `{field_places.THINGS}` is a name in words")
    return {field_places.PICTURE: picture, field_places.THINGS: list(dict.fromkeys(things))}


def _other_name(value: object, at: str) -> dict[str, Any]:
    keys = (field_places.NAME, field_places.MODELS, field_places.SOURCES)
    entry = _mapping(value, keys, at)
    return {
        field_places.NAME: _words(entry, field_places.NAME, at),
        **_models_given(entry, at),
        field_places.SOURCES: _sources(
            entry,
            at,
            f"another name lists under `{field_places.SOURCES}` the slug of each record of the "
            f"product's evidence file whose passage uses it",
        ),
    }


def _beside(value: object, key: str, at: str) -> list[Any]:
    """What a used thing keeps under `key` beside its parts, an empty list where it is to keep
    nothing there any more."""
    where = f"{at}, `{key}`"
    if not isinstance(value, list):
        raise Refused(f"{where} is no list")
    read_one = _BESIDE_ENTRIES[key]
    return [read_one(each, f"{where}, entry {index}") for index, each in enumerate(value, 1)]


def _piece(value: object, at: str) -> str:
    """A used thing it was made of, by its id or its name."""
    return _named(value, at)


def _explained(value: object, at: str) -> str:
    """One step of how the pieces worked together."""
    words = one_line(value) if isinstance(value, str) else ""
    if not words:
        raise Refused(f"{at} is no step in words")
    return words


#: How the entries of a part are read, where they are no statements.
_PART_ENTRIES: Mapping[str, Callable[[object, str], dict[str, Any]]] = {
    field_places.STEPS: _step,
    **dict.fromkeys(field_places.NAMING_PARTS, _naming),
    field_places.FIELD_PICTURES: _shown,
}

#: How the entries of what a used thing keeps beside its parts are read.
_BESIDE_ENTRIES: Mapping[str, Callable[[object, str], Any]] = {
    field_places.HAD_NONE: _had_none,
    field_places.OTHER_NAMES: _other_name,
    field_places.PIECES: _piece,
    field_places.WORKED_TOGETHER: _explained,
}


# --- a question --------------------------------------------------------------------------------


def _question(value: object, at: str) -> Mapping[str, Any] | Answered | Dropped:
    """A question to keep, as the file holds it, or one that is answered or dropped."""
    kept = (field_places.QUESTION, field_places.GUESS, field_places.CLAIMED)
    entry = _mapping(value, (*kept, field_places.NUMBER, ANSWERED_IN, DROPPED), at)
    if field_places.NUMBER not in entry:
        _mapping(value, kept, f"{at}, a question to keep,")
        return _kept(entry, at)
    if entry.keys() == {field_places.NUMBER, ANSWERED_IN}:
        parts = _optional_list(entry, ANSWERED_IN, _answer_part, at)
        return Answered(_number(entry[field_places.NUMBER], at), parts)
    if entry.keys() == {field_places.NUMBER, DROPPED}:
        return Dropped(_number(entry[field_places.NUMBER], at), _words(entry, DROPPED, at))
    raise Refused(
        f"{at} names a question by its `{field_places.NUMBER}`, so beside it stands either "
        f"`{ANSWERED_IN}`, the parts its answer stands in, or `{DROPPED}`, why it is dropped"
    )


def _kept(entry: Mapping[str, Any], at: str) -> Mapping[str, Any]:
    question: dict[str, Any] = {
        field_places.QUESTION: _words(entry, field_places.QUESTION, at),
    }
    if field_places.GUESS in entry:
        where = f"{at}, `{field_places.GUESS}`"
        guess = _mapping(entry[field_places.GUESS], (field_places.WORDS, field_places.WHY), where)
        question[field_places.GUESS] = {
            field_places.WORDS: _words(guess, field_places.WORDS, where),
            field_places.WHY: _words(guess, field_places.WHY, where),
        }
    if field_places.CLAIMED in entry:
        where = f"{at}, `{field_places.CLAIMED}`"
        claimed = _mapping(
            entry[field_places.CLAIMED], (field_places.REPORT, field_places.WORDS), where
        )
        report = _words(claimed, field_places.REPORT, where)
        if ids.read_report(report) is None:
            raise Refused(f"{where}: `{report}` is no report's id")
        question[field_places.CLAIMED] = {
            field_places.REPORT: ids.reference(ids.NOTE_NAMESPACE, report),
            field_places.WORDS: _words(claimed, field_places.WORDS, where),
        }
    return question


def _answer_part(value: object, at: str) -> AnswerPart:
    entry = _mapping(value, (PART, USED_THING), at)
    thing = _named(entry[USED_THING], at) if USED_THING in entry else None
    parts = ACCOUNT_PARTS if thing is None else (*field_places.THING_PARTS, field_places.HAD_NONE)
    part = entry.get(PART)
    if part not in parts:
        of = "the account" if thing is None else "a used thing"
        raise Refused(
            f"{at} names no `{PART}` of {of} that holds statements: "
            f"{', '.join(f'`{each}`' for each in parts)}"
        )
    return AnswerPart(part, thing)


def _named(value: object, at: str) -> str:
    """A used thing, by its id or its name."""
    if isinstance(value, str) and one_line(value):
        return one_line(value)
    raise Refused(
        f"{at}: `{value}` names no used thing: give its id, such as "
        f"`cafe--fp-001-baristas-side--ut-003`, or, at this place, its name"
    )
