"""An issue's claims on deferred builds, its watch, and what the backbone says of the
builds ([project-management:DEC-087-deferred-builds-claimed] points 1 to 3).

A record may name a point it leaves to build later as a *deferred build*, with the
start that lets the build begin (COR-076). An issue *claims* one with a typed line in
its ``## Deferred builds`` section, and a *watch issue* states a build's start there:

```
## Deferred builds

Builds: PRJ-NNN#4
Builds: <capability>:DEC-NNN#2, the cache's read path
Watches: once measurements show the same reads repeating
```

Each line is written plain, one a line, as ``schemas/body-format.yaml``'s
``typed_lines`` gives it, and a line that opens with a list marker is read the same.

This module is the one reader of those lines. The writer's checks, the checks of a
change and the view of the work read them here, and no command reads a body for them
itself (DEC-087 point 3).

The lines
---------
:func:`read` reads the section through the capability's one section reader
(``_lib/body_sections``), so a line inside an HTML comment, a fenced code block or a
code span, a line of another section and the provenance footer are none (DEC-087
point 1). In the section:

- **a ``Builds:`` line** opens, after an optional list marker, with the point, named
  as an anchor's value names one: ``COR-NNN#N``, ``PRJ-NNN#N``, ``ADR-NNN#N``, or a
  capability's record by its capability, ``<capability>:DEC-NNN#N``. A point id is a
  number or a label, such as ``D1``. Words after the point explain, and a point they
  name is no claim. A line whose first words are no point in that form, a bare
  ``DEC-NNN#N`` among them, is read with why it is no claim.
- **a ``Watches:`` line** gives the start as written, empty where it names none.

The labels are matched whatever their case. Other lines of the section are prose.

What the backbone says
----------------------
Whether a point is owed and whether an artefact marks it are the backbone's to answer
(COR-076 point 5), and this module reads no record or artefact itself. It asks
``pkit decisions deferred-builds --json`` which deferred builds a state owes
(:func:`owed`, :func:`owed_on_default_branch`, :func:`on_default_branch`), and
``pkit friction marks --json``
which points an artefact marks (:func:`marks`), each at the working tree or at a
commit. Each document is read by its keys (ADR-097 point 3). A point the backbone
gives no answer for, a run that fails among them, is **not shown built**, said to be
unanswered, never taken for built.
"""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import backbone, body_sections, default_branch
from _lib import document_keys as keys

#: The section that holds an issue's claims and its watch, and the labels of its lines.
SECTION = "Deferred builds"
BUILDS = "Builds"
WATCHES = "Watches"

#: The backbone's reading commands, as a capability script runs them.
DEFERRED_BUILDS = ("pkit", "decisions", "deferred-builds", "--json")
MARKS = ("pkit", "friction", "marks", "--json")
#: The version of both documents this module reads: one of another is no answer.
SCHEMA_VERSION = 1
TIMEOUT = 120

#: The verdicts `pkit friction marks` gives a point. One this module does not know
#: reads as `cannot-tell` (the CLI reference, "friction marks").
MARKED = "marked"
NOT_MARKED = "not-marked"
CANNOT_TELL = "cannot-tell"

Runner = Callable[..., "subprocess.CompletedProcess[str]"]

# A record as a claim names it: a core, project or architecture record by its id, or a
# capability's record by its capability and its id without its slug.
_RECORD = r"(?:COR|PRJ|ADR)-\d+|[a-z][a-z0-9-]*[a-z0-9]:DEC-\d+"
# The point a claim names, its record, `#` and the point's id, ending where a word,
# another `#`, a colon or a hyphen does not go on.
_POINT = re.compile(rf"^(?P<point>(?:{_RECORD})#(?:\d+|[A-Za-z]+\d+))(?![\w#:-])")
# A capability's record named without its capability.
_BARE_DEC = re.compile(r"^DEC-\d+(?![\w])")
# A record named without a point.
_RECORD_ALONE = re.compile(rf"^(?:{_RECORD})(?![\w#-])")


# ---- the lines ----------------------------------------------------------------------


@dataclass(frozen=True)
class Claim:
    """One ``Builds:`` line: the line as read, the point it claims in the form
    ``pkit friction marks`` takes, None where it names none, and why it is no claim."""

    line: str
    point: str | None
    why: str | None = None


@dataclass(frozen=True)
class Watch:
    """One ``Watches:`` line: the line as read and the start it names, empty where it
    names none."""

    line: str
    start: str


@dataclass(frozen=True)
class Lines:
    """What :func:`read` gives of an issue's ``## Deferred builds`` section. A body
    with no such section gives both empty."""

    claims: tuple[Claim, ...] = ()
    watches: tuple[Watch, ...] = ()

    @property
    def points(self) -> tuple[str, ...]:
        """Each point the issue claims, once, in the order its lines name them."""
        return tuple(dict.fromkeys(c.point for c in self.claims if c.point is not None))

    @property
    def is_watch(self) -> bool:
        """Whether the issue is a watch issue: its section holds a ``Watches:`` line."""
        return bool(self.watches)

    @property
    def any(self) -> bool:
        """Whether the section holds a ``Builds:`` or a ``Watches:`` line."""
        return bool(self.claims or self.watches)


def read(body: str) -> Lines:
    """The ``Builds:`` and ``Watches:`` lines of ``body``'s ``## Deferred builds``
    section, as the module docstring says."""
    section = body_sections.read(body or "", SECTION, label=BUILDS)
    claims: list[Claim] = []
    watches: list[Watch] = []
    for line in section.lines:
        shown = line.strip()
        claimed = body_sections.value_of(line, label=BUILDS)
        if claimed is not None:
            claims.append(_claim(shown, claimed))
            continue
        start = body_sections.value_of(line, label=WATCHES)
        if start is not None:
            watches.append(Watch(shown, start))
    return Lines(tuple(claims), tuple(watches))


def _claim(line: str, value: str) -> Claim:
    found = _POINT.match(value)
    if found is not None:
        return Claim(line, found.group("point"))
    if not value:
        why = "names no point"
    elif _BARE_DEC.match(value):
        why = (
            "names a capability's record without its capability: write it as "
            "`<capability>:DEC-NNN#N`"
        )
    elif _RECORD_ALONE.match(value):
        why = "names a record without one of its points: add `#` and the point's id"
    else:
        why = (
            "names no point in the form `COR-NNN#N`, `PRJ-NNN#N`, `ADR-NNN#N` or "
            "`<capability>:DEC-NNN#N`"
        )
    return Claim(line, None, why)


# ---- which deferred builds a state owes ---------------------------------------------


@dataclass(frozen=True)
class Build:
    """One deferred build, as ``pkit decisions deferred-builds`` lists it: its point as
    a claim names it (``key``), its record and point id, its start as written, None
    where none is, its record's status, None where it gives none, whether the state
    owes it, and the path of its record's file in that state."""

    key: str
    record: str
    point: str
    start: str | None
    status: str | None
    owed: bool
    path: str = ""


@dataclass(frozen=True)
class Owed:
    """The deferred builds a state's records name, whether the backbone read every
    record file (``whole``), each file it could not read in full, or why there is no
    answer at all (``problem``), when the list is empty."""

    builds: tuple[Build, ...] = ()
    whole: bool = True
    unread: tuple[str, ...] = ()
    problem: str | None = None

    def build(self, point: str) -> Build | None:
        """The deferred build ``point`` names, None where the list holds none."""
        return next((b for b in self.builds if b.key == point), None)


def owed(at: str | None = None, *, cwd: Path | None = None, run: Runner = backbone.run) -> Owed:
    """The deferred builds of the working tree, or of commit ``at``, and whether each
    is owed there, from ``pkit decisions deferred-builds --json``."""
    argv = [*DEFERRED_BUILDS, *(["--at", at] if at else [])]
    document = _ask(argv, cwd, run)
    if isinstance(document, str):
        return Owed(problem=document)
    command = f"`{' '.join(argv)}`"
    try:
        whole = keys.flag(document, "whole", "")
        unread = tuple(
            keys.text(entry, "path", where) for where, entry in keys.objects(document, "unread", "")
        )
        builds = tuple(
            _build(entry, where) for where, entry in keys.objects(document, "builds", "")
        )
    except keys.Untold as exc:
        return Owed(problem=f"{command}: its document cannot be read: {exc}")
    return Owed(builds, whole, unread)


def _build(entry: Mapping[str, Any], where: str) -> Build:
    return Build(
        key=keys.text(entry, "key", where),
        record=keys.text(entry, "record", where),
        point=keys.text(entry, "point", where),
        start=keys.text_or_null(entry, "start", where),
        status=keys.text_or_null(entry, "status", where),
        owed=keys.flag(entry, "owed", where),
        path=keys.text(entry, "path", where),
    )


def owed_on_default_branch(root: Path, *, run: Runner = backbone.run) -> Owed:
    """The deferred builds the default branch owes, at the commit the backbone resolves
    it to from ``root``. A branch with no commit yet owes none."""
    return on_default_branch(root, run=run).owed


@dataclass(frozen=True)
class OnDefaultBranch:
    """The deferred builds the default branch owes, and the commit they were read at,
    None where none was: a branch with no commit yet, or one that could not be read."""

    owed: Owed
    commit: str | None = None


def on_default_branch(root: Path, *, run: Runner = backbone.run) -> OnDefaultBranch:
    """What :func:`owed_on_default_branch` gives, with the commit it read, so a caller
    asks :func:`marks` of the same state."""
    try:
        branch = default_branch.read(cwd=root, run=run).default_branch
    except default_branch.Unanswered as exc:
        return OnDefaultBranch(Owed(problem=f"the default branch could not be read: {exc}"))
    if branch.unborn:
        return OnDefaultBranch(Owed())
    if branch.commit is None:
        problem = f"the default branch `{branch.name}` resolves to no commit"
        return OnDefaultBranch(Owed(problem=problem))
    return OnDefaultBranch(owed(branch.commit, cwd=root, run=run), branch.commit)


# ---- which points an artefact marks -------------------------------------------------


@dataclass(frozen=True)
class Shown:
    """Whether an artefact shows a point built: ``built`` only where one marks it.
    ``answered`` is False where the backbone gave no answer for the point, with
    ``why``; the point is then not shown built. ``artefacts`` names each artefact
    whose mark counts."""

    point: str
    built: bool
    answered: bool = True
    why: str | None = None
    artefacts: tuple[str, ...] = ()


def marks(
    points: Sequence[str],
    at: str | None = None,
    *,
    cwd: Path | None = None,
    run: Runner = backbone.run,
) -> dict[str, Shown]:
    """For each of ``points``, whether an artefact of the working tree, or of commit
    ``at``, marks it, from ``pkit friction marks --json``. Each point is asked once.
    A point the backbone gives no answer for is not shown built, and unanswered."""
    asked = list(dict.fromkeys(points))
    if not asked:
        return {}
    argv = [*MARKS, *(["--at", at] if at else []), *asked]
    document = _ask(argv, cwd, run)
    if isinstance(document, str):
        return {point: _unanswered(point, document) for point in asked}
    command = f"`{' '.join(argv)}`"
    try:
        found = {
            keys.text(entry, "point", where): _shown(entry, where)
            for where, entry in keys.objects(document, "points", "")
        }
    except keys.Untold as exc:
        why = f"{command}: its document cannot be read: {exc}"
        return {point: _unanswered(point, why) for point in asked}
    return {
        point: found.get(point) or _unanswered(point, f"{command} gave no answer for it")
        for point in asked
    }


def _shown(entry: Mapping[str, Any], where: str) -> Shown:
    point = keys.text(entry, "point", where)
    verdict = keys.text(entry, "verdict", where)
    if verdict == MARKED:
        artefacts = tuple(
            keys.text(mark, "artefact", at) for at, mark in keys.objects(entry, "marks", where)
        )
        return Shown(point, built=True, artefacts=artefacts)
    if verdict == NOT_MARKED:
        return Shown(point, built=False)
    if verdict == CANNOT_TELL:
        return _unanswered(point, "the backbone could not tell whether an artefact marks it")
    return _unanswered(point, f"the backbone's verdict `{verdict}` is not one this reads")


def _unanswered(point: str, why: str) -> Shown:
    return Shown(point, built=False, answered=False, why=why)


# ---- asking the backbone ------------------------------------------------------------


def _ask(argv: list[str], cwd: Path | None, run: Runner) -> Mapping[str, Any] | str:
    """The document ``argv`` prints, of this module's version, or why there is none."""
    command = f"`{' '.join(argv)}`"
    options: dict[str, Any] = {"cwd": str(cwd)} if cwd is not None else {}
    try:
        proc = run(argv, capture_output=True, text=True, check=False, timeout=TIMEOUT, **options)
    except FileNotFoundError as exc:
        return f"{command}: `pkit` is not on PATH ({exc})"
    except subprocess.TimeoutExpired:
        return f"{command}: it did not answer within {TIMEOUT}s"
    except OSError as exc:
        return f"{command}: it could not be run ({exc})"
    stderr = proc.stderr or ""
    if proc.returncode != 0:
        if "No such command" in stderr:
            return f"{command}: the installed backbone predates it; upgrade it (`pkit upgrade`)"
        said = [line.strip() for line in stderr.splitlines() if line.strip()]
        return f"{command}: it exited {proc.returncode}" + (f": {said[-1]}" if said else "")
    try:
        document = json.loads(proc.stdout or "")
    except ValueError:
        return f"{command}: its answer is not JSON"
    version = document.get("schema_version") if isinstance(document, Mapping) else None
    if type(version) is not int or version != SCHEMA_VERSION:
        return f"{command}: its answer is not a document of version {SCHEMA_VERSION}"
    return document
