"""The readers of package registries: the slot `pkit::code-checks:registries`, a call of one
reader through the backbone's means, and its answer read into values, by the companion
schema's `answer` ([software-engineering:DEC-016-technology-choices] point 3). Anything else
is no answer, which fails the check of libraries."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any, Callable, TypeVar

from _lib import backbone, connections, entry_runs
from _lib.answer_values import flag, text, texts
from _lib.connections import PointUnreadable, Runner

POINT = "pkit::code-checks:registries"

Fact = TypeVar("Fact")

#: A package asked about: its name, and its version or None for the versions it has.
Asked = tuple[str, "str | None"]


@dataclass(frozen=True)
class Reader:
    """One entry of the slot. Its id is that of the bundle that names the packages."""

    id: str
    registry: str
    address: str


@dataclass(frozen=True)
class Slot:
    """The slot as it resolved: its readers, and the project's removals with their reasons."""

    readers: tuple[Reader, ...] = ()
    removed: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Unavailable:
    """A fact the sources do not hold, with why."""

    why: str


@dataclass(frozen=True)
class Release:
    """What the sources hold about one version."""

    published: datetime | Unavailable
    digests: frozenset[str] | Unavailable
    licences: tuple[str, ...] | Unavailable
    vulnerabilities: tuple[str, ...] | Unavailable


@dataclass(frozen=True)
class Held:
    """What the registry holds about one package asked about: `release` for a version, and
    `versions`, the last published first, for none. `package` is the registry's one form of
    the name."""

    package: str
    exists: bool
    release: Release | None
    versions: tuple[tuple[str, datetime], ...] = ()


@dataclass(frozen=True)
class Counts:
    """The downloads of a month by package, and the day they were counted."""

    counted: date
    by_package: Mapping[str, int]


@dataclass(frozen=True)
class Answer:
    held: Mapping[Asked, Held]
    counts: Counts | None


def read_slot(run: Runner = backbone.run) -> Slot:
    """The slot, or `PointUnreadable` with why."""
    entries = connections.entries(POINT, run)
    readers: list[Reader] = []
    for entry in entries.entries:
        try:
            registry = entry.value["registry"]
            reader = Reader(entry.id, text(registry["name"]), text(registry["address"]))
        except (KeyError, TypeError) as exc:
            raise PointUnreadable(f"{POINT}: the entry {entry.id} names no registry") from exc
        readers.append(reader)
    removed = tuple((str(r.get("id")), str(r.get("reason", ""))) for r in entries.removals)
    return Slot(tuple(readers), removed)


def ask(
    reader: Reader, packages: Sequence[Asked], *, counts: bool, run: Runner = backbone.run
) -> Answer | str:
    """What the reader's sources hold about `packages`, with the download counts where
    `counts`, or why there is no answer."""
    asked = list(dict.fromkeys(packages))
    data = {"packages": [{"name": n, "version": v} for n, v in asked], "downloads": counts}
    document = entry_runs.printed(entry_runs.run_entry(POINT, reader.id, data, run=run))
    if isinstance(document, str):
        return document
    try:
        return _answer(document, asked, counts)
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        return f"it answered in another form than its schema's: {exc!r}"


def _answer(document: Mapping[str, Any], asked: list[Asked], counts: bool) -> Answer:
    found = document["packages"]
    if [(p["name"], p["version"]) for p in found] != asked:
        raise ValueError("it answered for other packages than those asked about")
    held = {package: _held(entry) for package, entry in zip(asked, found)}
    return Answer(held, _counts(document["downloads"]) if counts else None)


def _held(entry: Mapping[str, Any]) -> Held:
    exists = flag(entry["exists"])
    if entry["version"] is None:
        versions = [(text(v["version"]), _time(v["published"])) for v in entry["versions"]]
        latest = sorted(versions, key=lambda v: v[1], reverse=True)
        return Held(text(entry["package"]), exists, None, tuple(latest))
    release = Release(
        _fact(entry["published"], _time),
        _fact(entry["digests"], lambda v: frozenset(texts(v))),
        _fact(entry["licences"], texts),
        _fact(entry["vulnerabilities"], lambda v: tuple(text(known["id"]) for known in v)),
    )
    return Held(text(entry["package"]), exists, release)


def _fact(given: Mapping[str, Any], read: Callable[[Any], Fact]) -> Fact | Unavailable:
    """The fact `read` makes of the value given, or why there is none."""
    if "unavailable" in given:
        return Unavailable(text(given["unavailable"]))
    return read(given["value"])


def _counts(given: Mapping[str, Any]) -> Counts:
    counts = {text(p): c for p, c in given["counts"].items()}
    if not counts or not all(type(c) is int and c >= 0 for c in counts.values()):
        raise ValueError("the download counts are not numbers by package")
    return Counts(date.fromisoformat(text(given["counted"])), counts)


def _time(value: object) -> datetime:
    """A time in UTC, less the parts of its last second."""
    given = text(value)
    if not given.endswith("Z"):
        raise ValueError(f"{given!r} is no time in UTC")
    read = datetime.strptime(given[:-1].split(".")[0], "%Y-%m-%dT%H:%M:%S")
    return read.replace(tzinfo=timezone.utc)
