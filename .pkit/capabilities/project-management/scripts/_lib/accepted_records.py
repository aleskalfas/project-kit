"""The accepted decision records a change alters, shown to the person who authorises its
merge (#2161).

An edit to an accepted record that changes what the record decides, in either
direction, is a decision of its own (the decisions README, "Refining an accepted
record"). The backbone lists each record accepted where the change left its base
that the change alters or removes: each point it adds, alters or retires, each of
the record's own fields that changed, and whether the text its points stand on,
or its other text, changed, and each of the record's names the change adds, alters
or removes, apart from those edits (`pkit decisions check-diff --json`, its
`names` key). The landing command prints that list among the findings a person
judges, before it stops ready, asks or merges.

A name says what kind of commitment a point makes, and a person accepts each name
added to an accepted record, in the change that adds it; the delegate never does
alone (COR-067 point 2, COR-076 point 3, ADR-112 point 3). So each edit to a
record's names is a line of its own, which whatever holds an edit for a person
can tell from the record's other edits without reading any text.

- `derive(head, base)` runs `pkit decisions check-diff --json --base <base> --head
  <head>`, unrouted, as the change check's derivation runs the backbone
  (`friction_answers`), after fetching the base where it is a remote's
  (`friction_answers.refresh_base`). It returns each record the change alters, or
  why the list could not be read, which is never an empty list.
- `lines(records)` is the list for a terminal: a line for each record's edits
  beside its names, and a line for each edit to its names, every character a
  terminal would act on escaped (`friction_answers.shown`).

This capability never reads a record's points itself: which points a change edits
is the backbone's one reading of them.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

# Sibling _lib imports, dual-form, as `friction_answers` imports its own.
try:
    import friction_answers  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    from _lib import friction_answers  # type: ignore[no-redef]
# The one start of a `pkit` call, the package's first, as `friction_answers` imports it.
try:
    from _lib import backbone
except ImportError:  # pragma: no cover
    import backbone  # type: ignore[no-redef]

#: The backbone's command, as `friction_answers` runs it: routing off.
CHECK_DIFF = ("decisions", "check-diff")
#: The version of `pkit decisions check-diff --json` this module reads; a document of
#: another is no list, never misread.
SCHEMA_VERSION = 1
#: How the change alters a point, as the backbone names it: a change of another name is
#: one pm cannot say to the person, so the list is none (ADR-097 point 3).
CHANGES = ("added", "altered", "retired", "removed")
#: The fields that hold a record's names, as the backbone names them: a name in another
#: field is one pm cannot say to the person, so the list is none (ADR-097 point 3).
NAME_FIELDS = ("nothing-to-carry-out", "deferred-builds", "overturns", "takes-up")
#: How the change alters a name, as the backbone names it, read as `CHANGES` is.
NAME_CHANGES = ("added", "altered", "removed")
#: How a line of the list begins, as a reviewer's finding begins with its reviewer.
SOURCE = "accepted record"
#: How a line on an edit to a record's names begins, so it is told from the record's
#: other edits by its start alone.
NAME_SOURCE = "accepted record's name"
#: What the person is asked of each record, after what the change does to it.
ASK = "Judge whether each edit changes what the record decides."
#: What the person is told of each edit to a record's names (COR-067 point 2, COR-076
#: point 3).
NAME_ASK = (
    "A person accepts each edit to an accepted record's names; the delegate never does alone."
)


@dataclass(frozen=True)
class Point:
    """One point of an accepted record the change alters: its id, how, and its title."""

    id: str
    change: str
    title: str = ""


@dataclass(frozen=True)
class Name:
    """One edit to an accepted record's names: the field, the entry, a point as the field
    writes it or `None` where the field names no entry, such as the sentence that names
    the record whole, and how the change alters it."""

    field: str
    entry: str | None
    change: str

    def said(self) -> str:
        """What the change does to it: `its deferred-builds entry 6 added`, or `its
        nothing-to-carry-out altered`."""
        entry = "" if self.entry is None else f" entry {self.entry}"
        return f"its {self.field}{entry} {self.change}"


@dataclass(frozen=True)
class Altered:
    """One accepted record the change alters or removes, as the backbone's document gives
    it: its path, its id, each point the change adds, alters, retires or removes, each of
    its own fields that changed, whether the text its points stand on or its other text
    changed, whether it is listed whole since its points are a list, whether the change
    removes it, and each edit to its names, apart from the rest."""

    path: str
    record: str
    points: tuple[Point, ...] = ()
    fields: tuple[str, ...] = ()
    shared: bool = False
    other: bool = False
    list_form: bool = False
    removed: bool = False
    names: tuple[Name, ...] = ()

    def beside_names(self) -> bool:
        """Whether the change edits more of it than its names. A record with no edit told
        at all is still said to be altered, so it is never left out of the list."""
        edits = (self.points, self.fields, self.shared, self.other, self.list_form, self.removed)
        return any(edits) or not self.names

    def said(self) -> str:
        """What the change does to it beside its names: `point 1 (Scope) altered and point
        4 (Who) added`."""
        if self.removed:
            return "removed"
        if self.list_form:
            return "altered as a whole, since its points are a list"
        parts = [
            f"point {point.id}" + (f" ({point.title})" if point.title else "") + f" {point.change}"
            for point in self.points
        ]
        if self.fields:
            parts.append(f"its {_and(self.fields)} altered")
        if self.shared:
            parts.append("the text its points stand on altered")
        if self.other:
            parts.append("its other text altered")
        return _and(parts) if parts else "altered"


@dataclass(frozen=True)
class Derivation:
    """The accepted records a change alters, or why they could not be read."""

    records: tuple[Altered, ...] = ()
    problem: str | None = None


def derive(head: str, base: str) -> Derivation:
    """The accepted records commit `head` alters against the branch `base`, the pull
    request's, named always, fetched first where it is a remote's. The backbone exits 1
    on an error in the change's numbering and still prints its document, so exit 0 and
    1 both carry one. Anything else, and a document of another version or without the
    list, is why the list could not be read."""
    problem = friction_answers.refresh_base(base)
    if problem is not None:
        return Derivation(problem=problem)
    argv = [*friction_answers.PKIT, *CHECK_DIFF, "--json", "--base", base, "--head", head]
    command = f"`{' '.join(argv)}`"
    try:
        proc = backbone.run(
            argv,
            env={**os.environ, **friction_answers.UNROUTED},
            capture_output=True,
            text=True,
            check=False,
            timeout=friction_answers.TIMEOUT,
        )
    except FileNotFoundError as exc:
        return Derivation(problem=f"{command}: `pkit` is not on PATH ({exc})")
    except subprocess.TimeoutExpired:
        timeout = friction_answers.TIMEOUT
        return Derivation(problem=f"{command}: it did not answer within {timeout}s")
    except OSError as exc:
        return Derivation(problem=f"{command}: it could not be run ({exc})")
    said = [line.strip() for line in (proc.stderr or "").splitlines() if line.strip()]
    why = f"it exited {proc.returncode}" + (f": {friction_answers.shown(said[-1])}" if said else "")
    if proc.returncode not in (0, 1):
        return Derivation(problem=f"{command}: {why}")
    try:
        document = json.loads(proc.stdout or "")
    except ValueError:
        return Derivation(problem=f"{command}: {why}, with no JSON document")
    return read(document, command)


def read(document: Any, command: str) -> Derivation:
    """The backbone's document read, every field the list rests on checked: a document
    missing one is no list. A version that is no whole number, such as `true` or `1.0`,
    is no version 1."""
    version = document.get("schema_version") if isinstance(document, Mapping) else None
    if type(version) is not int or version != SCHEMA_VERSION:
        return Derivation(problem=f"{command}: its answer is not a document of version 1")
    found = document.get("accepted_changes")
    if not isinstance(found, list):
        return Derivation(
            problem=f"{command}: its document lists no accepted records — the backbone "
            "predates the list"
        )
    records: list[Altered] = []
    for entry in found:
        if isinstance(entry, Mapping) and "names" not in entry:
            return Derivation(
                problem=f"{command}: an entry of its list gives no names — the backbone "
                "predates them"
            )
        altered = _altered(entry)
        if altered is None:
            return Derivation(problem=f"{command}: an entry of its list lacks what it needs")
        records.append(altered)
    return Derivation(tuple(records))


_FLAGS = ("shared_text", "other_text", "list_form", "removed")


def _altered(entry: Any) -> Altered | None:
    if not isinstance(entry, Mapping):
        return None
    path, record = entry.get("path"), entry.get("record")
    points, fields, names = entry.get("points"), entry.get("fields"), entry.get("names")
    flags = [entry.get(key) for key in _FLAGS]
    if not (
        isinstance(path, str)
        and isinstance(record, str)
        and isinstance(points, list)
        and isinstance(fields, list)
        and isinstance(names, list)
        and all(isinstance(field, str) for field in fields)
        and all(isinstance(flag, bool) for flag in flags)
    ):
        return None
    read_points: list[Point] = []
    for point in points:
        if not isinstance(point, Mapping):
            return None
        point_id, how, title = point.get("id"), point.get("change"), point.get("title")
        if not (isinstance(point_id, str) and how in CHANGES and isinstance(title, str)):
            return None
        read_points.append(Point(point_id, how, title))
    read_names: list[Name] = []
    for name in names:
        told = _name(name)
        if told is None:
            return None
        read_names.append(told)
    shared, other, list_form, removed = (bool(flag) for flag in flags)
    return Altered(
        path,
        record,
        tuple(read_points),
        tuple(fields),
        shared,
        other,
        list_form,
        removed,
        tuple(read_names),
    )


def _name(name: Any) -> Name | None:
    """One edit to a record's names, or None where it lacks what it needs. Its entry is
    read only where it is given: a `null` entry is the field's own, and a missing one is
    not told."""
    if not isinstance(name, Mapping) or "entry" not in name:
        return None
    key, entry, how = name.get("field"), name.get("entry"), name.get("change")
    if key in NAME_FIELDS and how in NAME_CHANGES and (entry is None or isinstance(entry, str)):
        return Name(key, entry, how)
    return None


def lines(records: Sequence[Altered]) -> list[str]:
    """The list for a terminal: for each record, a line for its edits beside its names,
    `[accepted record] PRJ-001, `path`: point 1 (Scope) altered and point 4 (Who) added.
    Judge whether …`, then a line for each edit to its names, `[accepted record's name]
    PRJ-001, `path`: its deferred-builds entry 4 added. A person accepts …`. Every text
    the author chose is escaped."""
    shown = friction_answers.shown
    listed: list[str] = []
    for altered in records:
        where = f"{shown(altered.record)}, `{shown(altered.path)}`"
        if altered.beside_names():
            listed.append(f"[{SOURCE}] {where}: {shown(altered.said())}. {ASK}")
        listed += [
            f"[{NAME_SOURCE}] {where}: {shown(name.said())}. {NAME_ASK}" for name in altered.names
        ]
    return listed


def _and(items: Sequence[str]) -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"
