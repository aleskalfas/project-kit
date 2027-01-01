"""What the fact reviewer read of each real thing of a product (DEC-015 point 3): a *reading*, one
file for each thing in the product's folder of readings, which holds the questions asked of it, the
passages read for each kind of them, and the answers that held. It is a working copy: nothing cites
it, and it can be made again. A passage whose words changed since counts as not read, and what was
answered from it no longer stands. One that an answer was dropped from for its quote is left to read
again too, so that the answer is not lost, and so is each of a run that gave as many answers as one
may, since it was not read to its end. What else was answered from these stands. One that was alone
in the file of such a run counts as read, and is named as one that may say more.

What a run came to waits in the agent workspace as soon as the run ended (`keep_waiting`), so that a
call cut short loses nothing that was paid for. Each call takes what waits into the readings with
one write (`take_in`), and until then `of_product` reads both as one. Of a thing nothing could be
read for, why waits there too, for the day it was tried (`keep_failed`)."""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from _lib.common import layout, writes
from _lib.common.reading import ReadError, as_mapping, as_text, read_yaml
from _lib.common.writes import Files, Refused
from _lib.research.facts import fact_answers, fact_questions
from _lib.research.facts.fact_answers import Answer
from _lib.research.facts.fact_passages import Passage

_VERSION = 1

#: Where what a run came to waits, a folder for each product.
WORKSPACE = ".agent-workspace/product-development/readings"

#: The file there that says of each thing nothing could be read for why, by the thing's key.
_FAILED = "failed.json"

#: The most characters of a thing's name in its file's.
_NAMED = 40

#: Under what a reading's file holds the passages to read again, where there are any.
_AGAIN = "read-again"
#: Under what it holds those that may say more than one run gives, where there are any.
_MORE = "may-say-more"


@dataclass(frozen=True)
class Reading:
    """A reading: its product, the thing by its `name`, its `purpose`, what it is for, as read for a
    sketch, and `what` it is, as read for a field place, at least one of the two; the questions
    `asked` of it, by their kind; for each kind the passages `read` for its questions, each slug
    with what tells whether its words changed since; the slugs of those to read `again` for it,
    and of those that say `more` than one run gives, though each was read alone; those of them
    that address an AI, as they were read; and the answers."""

    product: str
    name: str
    purpose: str | None
    what: str | None
    asked: Mapping[str, tuple[str, ...]]
    read: Mapping[str, Mapping[str, str]]
    again: Mapping[str, frozenset[str]] = field(default_factory=dict)
    more: Mapping[str, frozenset[str]] = field(default_factory=dict)
    addressing: Mapping[str, str] = field(default_factory=dict)
    answers: tuple[Answer, ...] = ()

    @property
    def key(self) -> str:
        return fact_questions.key_of(self.name)

    def unread(
        self, kind: str, questions: tuple[str, ...], passages: Mapping[str, Passage]
    ) -> list[Passage]:
        """Those of `passages` not read, as they stand, for the `questions` of `kind`, or to read
        again."""
        if self.asked.get(kind) != questions:
            return list(passages.values())
        read, again = self.read.get(kind, {}), self.again.get(kind, frozenset())
        return [
            each
            for each in passages.values()
            if read.get(each.slug) != each.fingerprint or each.slug in again
        ]

    def may_say_more(self, passages: Mapping[str, Passage]) -> set[str]:
        """The slugs of those of `passages` that, as they stand, say more than one run gives."""
        return {
            slug
            for kind, slugs in self.more.items()
            for slug in slugs
            if slug in passages and self.read.get(kind, {}).get(slug) == passages[slug].fingerprint
        }

    def standing(self, passages: Mapping[str, Passage]) -> tuple[Answer, ...]:
        """The answers whose passage still stands among `passages` as it was read."""
        return tuple(each for each in self.answers if self._stands(each, passages))

    def _stands(self, answer: Answer, passages: Mapping[str, Passage]) -> bool:
        passage = passages.get(answer.passage)
        kinds = self.read if answer.question is None else [fact_questions.kind_of(answer.question)]
        return passage is not None and any(
            self.read.get(kind, {}).get(passage.slug) == passage.fingerprint for kind in kinds
        )

    def joined(self, later: Reading) -> Reading:
        """This reading with what `later`, of the same thing, read. For a passage and a kind both
        read, the later one holds, and so does it for whatever else that passage says. One read
        again for an answer it lost adds to what was answered from it. Where a kind's questions
        changed, what was answered to the earlier ones goes."""
        afresh = {
            kind for kind, questions in later.asked.items() if self.asked.get(kind) != questions
        }
        read = {kind: held for kind, held in self.read.items() if kind not in afresh}
        again = {kind: held for kind, held in self.again.items() if kind not in afresh}
        more = {kind: held for kind, held in self.more.items() if kind not in afresh}
        taken_over = {
            (kind, slug)
            for kind, held in later.read.items()
            for slug, words in held.items()
            if slug not in again.get(kind, ()) or read.get(kind, {}).get(slug) != words
        }
        taken_over_at_all = {slug for _, slug in taken_over}
        repeated = {(each.question, each.passage, each.quote) for each in later.answers}

        def stays(answer: Answer) -> bool:
            if (answer.question, answer.passage, answer.quote) in repeated:
                return False
            if answer.question is None:
                return answer.passage not in taken_over_at_all
            kind = fact_questions.kind_of(answer.question)
            return kind not in afresh and (kind, answer.passage) not in taken_over

        for kind, held in later.read.items():
            read[kind] = {**read.get(kind, {}), **held}
            again[kind] = again.get(kind, frozenset()).difference(held)
            more[kind] = more.get(kind, frozenset()).difference(held)
        for kind, slugs in later.again.items():
            again[kind] = again.get(kind, frozenset()) | slugs
        for kind, slugs in later.more.items():
            more[kind] = more.get(kind, frozenset()) | slugs
        return Reading(
            product=self.product,
            name=self.name,
            purpose=self.purpose if self.purpose is not None else later.purpose,
            what=self.what if self.what is not None else later.what,
            asked={**self.asked, **later.asked},
            read=read,
            again=again,
            more=more,
            addressing={**self.addressing, **later.addressing},
            answers=(*filter(stays, self.answers), *later.answers),
        )


def of_product(root: Path, location: str, product: str) -> dict[str, Reading]:
    """Each reading of `product`, by its thing's key (`fact_questions.key_of`), what waits joined to
    it. Raises Refused where one cannot be read."""
    return _joined(_kept(root, location, product), _waiting(root, product).values())


def addressing(readings: Mapping[str, Reading], passages: Mapping[str, Passage]) -> frozenset[str]:
    """The slugs of those of `passages` that address an AI, as any run on any of a product's
    `readings` said of their present words. What rests on such a passage alone is never said to
    hold (DEC-015 point 2)."""
    said = [each.addressing for each in readings.values()]
    return frozenset(
        slug
        for slug, each in passages.items()
        if any(s.get(slug) == each.fingerprint for s in said)
    )


# --- what waits ----------------------------------------------------------------------------------


def keep_waiting(root: Path, product: str, parts: Iterable[Reading]) -> None:
    """Have what one run came to, a part of a reading for each thing it was asked of, wait."""
    folder = root / WORKSPACE / product
    folder.mkdir(parents=True, exist_ok=True)
    data = {"version": _VERSION, "readings": [_record(each) for each in parts]}
    text = json.dumps(data, ensure_ascii=False, indent=1)
    # Named by the order they came in, so that where two read one passage the later one holds.
    number = len(list(folder.glob("*.json"))) + 1
    writes.write_whole(folder / f"{number:04d}-{secrets.token_hex(4)}.json", text.encode("utf-8"))


def take_in(files: Files, product: str) -> tuple[str, ...]:
    """Have the write `files` put what waits for `product` into its readings. Returns the names of
    the things it is of, none where nothing waits. Call under the capability's lock."""
    waiting = _waiting(files.root, product)
    changed = {part.key for parts in waiting.values() for part in parts}
    readings = _joined(_kept(files.root, files.location, product), waiting.values())
    for key in changed:
        files.put(_path(files.location, readings[key]), _record(readings[key]))
    for rel in waiting:
        files.take_away(rel)
    return tuple(readings[key].name for key in sorted(changed))


def _joined(
    kept: Mapping[str, Reading], waiting: Iterable[Iterable[Reading]]
) -> dict[str, Reading]:
    readings = dict(kept)
    for parts in waiting:
        for part in parts:
            held = readings.get(part.key)
            readings[part.key] = held.joined(part) if held else part
    return readings


def _waiting(root: Path, product: str) -> dict[str, list[Reading]]:
    """The parts that wait, by the file each run's lie in, in the order they came."""
    found: dict[str, list[Reading]] = {}
    for path in sorted((root / WORKSPACE / product).glob("[0-9]*.json")):
        rel = path.relative_to(root).as_posix()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data["version"] != _VERSION:
                raise ValueError("a version this command does not know")
            found[rel] = [_of_record(each) for each in data["readings"]]
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            raise _unreadable(rel, exc) from exc
    return found


# --- what could not be read ----------------------------------------------------------------------


@dataclass(frozen=True)
class Failed:
    """That nothing could be read for a thing: why, by its name, and in words."""

    why: str
    words: str


def keep_failed(root: Path, product: str, keys: Iterable[str], failed: Failed, on: str) -> None:
    """Keep that a reading tried on the day `on` gave nothing for the things of `keys`."""
    path = root / WORKSPACE / product / _FAILED
    path.parent.mkdir(parents=True, exist_ok=True)
    held = _failures(path)
    entry = {"on": on, "why": failed.why, "words": failed.words}
    text = json.dumps({**held, **dict.fromkeys(keys, entry)}, ensure_ascii=False, indent=1)
    writes.write_whole(path, text.encode("utf-8"))


def failed(root: Path, product: str, on: str) -> dict[str, Failed]:
    """Why nothing could be read for each thing it was tried for on the day `on`, by its key. What
    failed on an earlier day may go well now, so it is left out."""
    held = _failures(root / WORKSPACE / product / _FAILED)
    return {
        key: Failed(entry["why"], entry["words"])
        for key, entry in held.items()
        if entry["on"] == on
    }


def _failures(path: Path) -> dict[str, dict[str, str]]:
    """What the file holds, nothing where there is none or it is broken: the next try writes it."""
    try:
        held = json.loads(path.read_text(encoding="utf-8"))
        return {
            str(key): {each: str(v[each]) for each in ("on", "why", "words")}
            for key, v in held.items()
        }
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


# --- the files -----------------------------------------------------------------------------------


def _path(location: str, reading: Reading) -> str:
    """Where `reading` lies: named after its thing, with what tells two names apart that differ in
    signs a file's name leaves out."""
    plain = unicodedata.normalize("NFKD", reading.key).encode("ascii", "ignore").decode("ascii")
    named = "-".join(re.findall(r"[a-z0-9]+", plain))[:_NAMED].strip("-")
    told = hashlib.sha256(reading.key.encode("utf-8")).hexdigest()[:6]
    name = "-".join(each for each in (named, told) if each)
    return f"{layout.readings_folder(location, reading.product)}/{name}{layout.SUFFIX}"


def _kept(root: Path, location: str, product: str) -> dict[str, Reading]:
    folder = root / layout.readings_folder(location, product)
    found: dict[str, Reading] = {}
    for path in sorted(folder.glob(f"[!.]*{layout.SUFFIX}")):
        rel = path.relative_to(root).as_posix()
        try:
            data = as_mapping(read_yaml(path, rel))
            if data["pkit_schema"] != layout.FACT_READING or data["schema_version"] != _VERSION:
                raise ValueError("it is no reading this command knows")
            reading = _of_record(data)
        except (ReadError, ValueError, KeyError, TypeError, AttributeError) as exc:
            raise _unreadable(rel, exc) from exc
        found[reading.key] = reading
    return found


def _record(reading: Reading) -> dict[str, Any]:
    marked = {
        key: {kind: sorted(slugs) for kind, slugs in held.items() if slugs}
        for key, held in ((_AGAIN, reading.again), (_MORE, reading.more))
    }
    told = {"purpose": reading.purpose, "what": reading.what}
    return {
        "pkit_schema": layout.FACT_READING,
        "schema_version": _VERSION,
        "product": reading.product,
        "name": reading.name,
        **{key: words for key, words in told.items() if words is not None},
        "questions": {kind: list(asked) for kind, asked in reading.asked.items()},
        "read": {kind: dict(read) for kind, read in reading.read.items()},
        **{key: held for key, held in marked.items() if held},
        "addressing": dict(reading.addressing),
        "answers": [fact_answers.as_entry(each) for each in reading.answers],
    }


def _of_record(data: Mapping[str, Any]) -> Reading:
    purpose, what = as_text(data.get("purpose")), as_text(data.get("what"))
    if purpose is None and what is None:
        raise ValueError("it says neither what its thing is for nor what it is")
    return Reading(
        product=str(data["product"]),
        name=str(data["name"]),
        purpose=purpose,
        what=what,
        asked={kind: tuple(asked) for kind, asked in data["questions"].items()},
        read={kind: dict(read) for kind, read in data["read"].items()},
        again={kind: frozenset(slugs) for kind, slugs in data.get(_AGAIN, {}).items()},
        more={kind: frozenset(slugs) for kind, slugs in data.get(_MORE, {}).items()},
        addressing=dict(data["addressing"]),
        answers=fact_answers.of_entries(data["answers"]),
    )


def _unreadable(rel: str, exc: Exception) -> Refused:
    return Refused(
        f"`{rel}`, which holds what was read of a real thing, cannot be read: {exc}. It is a "
        f"working copy: once it is removed, its passages are read anew"
    )
