"""A change's numbering, checked against its base (COR-058 point 8).

`pkit decisions check-diff` runs it. Validation answers about the project's
state and takes no base (COR-055 point 2), so a check that compares a change
with its base is a command of its own, and a line of its own in a project's
check gate, beside `pkit migrations check-diff`.

**What it compares.** The base comes from the backbone's one resolution
(`default_branch`, COR-054): `--base`, else `$PKIT_CHECK_BASE`, else the
default branch. Two states of it are read:

- **the branch point** (the base's `fork`), where this branch left the base.
  The change's own edits run from there to the working tree, so a branch that
  fell behind is not failed for what the default branch gained meanwhile.
- **the base's tip,** read only for the ids another change took since the
  branch point, and only when the tip moved on.

The head is the working tree's one listing (`working_tree`), and a commit is
read from git's objects (`friction_git.CommitTree`). Which file is a record,
and of which id-space, is `decisions_validate.record_space`'s answer. A record
the project receives by sync is skipped, since it is refined where it is
authored (`is_synced_copy` of the tree's `.pkit/lifecycle/ownership.py`).

**Which records.** A head record is paired with the branch point's record at
its path, else with the one record there of its id-space and id, so a record
renamed by the change keeps its pair. A record the change adds has no pair.
Each record whose text differs from its pair's, and each record the change
adds, is compared. A record the change removes is not.

**How a record is read.** Through `record_points.read_points`, the one reading
of a record's points, and each stub is held to its entry by
`record_points.hold_stubs` (ADR-057 point 2). The check reads point headings
only, except in a record the change converts: one in list form at the branch
point, with point headings at the head (COR-058 point 2). There it pairs each
head point with the list point whose words it holds, else whose bold lead is its
title, since converting keeps both (COR-058 point 9). It never pairs by id,
which is what it checks. Any other record in list form meets only the warning
below. A record with neither point headings nor a list is read for the headings
in a refused form that the change adds.

**It fails on**, for each record compared:

- an id the branch point holds or retires that the head neither holds nor
  retires: a point dropped without being retired
- a new id that is not past every id of its series that the branch point holds
  or retires
- a point whose text, read without its id (`RecordPoints.point_text`), sits at
  the head only under another id: a renumbering, or a retirement whose
  successor kept the claim
- a duplicate id, or a heading in a refused form, that the change added
- a retired id without its stub, or a stub without its entry, at the head
- a new entry in `retired-points` whose successor is not a live point at the head
- in a record the change converts, a point whose id differs from the number
  its numbered item showed at the branch point
- a point id another change took on the default branch since the branch point,
  in the same record, that the change takes too. A point the tip holds under
  that id with the head's very text is this change's own work landed, as a
  stacked branch's parent is, and is no clash.
- a record id another change took on the default branch since the branch
  point, for a record the change adds at another path

**It warns of:**

- a point's title at the branch point found at the head under another id, with
  its text changed: likely a renumbering with an edit, which the check cannot
  be sure of
- in a record the change converts, a point whose id differs from the bold
  number or bold label that opened it at the branch point
- a point added to a record in list form, or a new record in list form
- a name of a deferred build the change adds for a point that a record standing
  at the head overturns whole or takes up, since that point owes nothing to
  build (COR-076 point 6). Which records stand is `record_standing`'s answer,
  over every record the head holds, synced copies among them.
- a name the change adds in `overturns` or `takes-up` for a record of the
  naming record's own id-space numbered after it: a sign the naming record may
  not be the later one, for a person to judge (ADR-112 point 4)

Each finding names the record and the id: `<file>#<id>`, or `<file>` for a
record id. The findings on a record's points are errors, and the rest
warnings (COR-058 point 8). A point id another change took is not followed to
what anchors it: the command compares records only, and what an anchor on a
point finds is the friction checks' to report (COR-050 point 7).

**What it lists beside them** (`ChangedRecord`): each record accepted at the
branch point that the change alters, or removes. Whether such an edit changes
what the record decides is for whoever accepts it to judge (the decisions
README, "Refining an accepted record"). The list fails nothing, and adds no
finding to those COR-058 point 8 decides.

- **Each point** the head adds, alters, retires or removes, with its title. A
  point is compared by its text read without its id
  (`RecordPoints.point_text`), whitespace folded, so a reflowed point is no
  change. Every point that holds an id is compared, so an edit to the second
  of two points sharing one is found. A point the head neither holds nor
  retires is listed as removed, beside the error.
- **Each field every point stands on** that changed (`GROUND_FIELDS`: its
  title, status and supersession fields), by name.
- **The text its points stand on**: its preamble, its Summary and the
  Decision's text outside every point and stub (`RecordPoints.shared_extents`),
  whitespace folded.
- **Its other text**: the body with the points, the stubs and that text cut
  out, such as its Context, Rationale and Implications.
- **Each of its names** the change adds, alters or removes, by field and entry
  (`record_points.RecordPoints.name_entries`), apart from its other edits: a
  person accepts a name, and a delegate never does alone (COR-067 point 2,
  COR-076 point 3; ADR-112 point 3).
- **A record in list form** at either state is listed whole, since its points
  are not told apart. A record with neither point headings nor a list has no
  points, and is read as one with headings: its Decision is text its points
  stand on.
- **A record the change removes**, or one no head record pairs with, such as
  one moved to another id-space, is listed as removed.

The head is the working tree, or a commit named with `--head` whose records
are read from git objects. Where the ADR folder is, and which records the
project receives by sync, is read from the working tree either way, and where the
ADR folder cannot be told, an error says so rather than no ADR being compared in
silence (`decisions_validate.adr_folder_untold`, ADR-110 point 1). The JSON
document (`as_json`) gives the findings and the list, for a component that
shows the list, such as a landing command.

**Which record is which across a change** is this module's one home (ADR-057
point 2), and the landing check calls it too. `read_records` reads what a state
holds and names each record file it cannot read, which the numbering check
leaves to validation. `state_records` reads a state so too, the working tree or a commit, for
the list of deferred builds, and `own_records` leaves out what the project
receives by sync (ADR-112 point 3). `pair_records` pairs a record at its path,
else by its id-space and id. `adr_folder_at` gives the ADR folder at a state, with
why it may not read, and `accepted_change` reads how an accepted record's points
changed, `accepted_changes` over two states.
"""

from __future__ import annotations

import functools
import json
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any, Protocol

import click

from project_kit import (
    agent_overlay_values,
    cli_render,
    decisions,
    decisions_validate,
    document_parts,
    lifecycle_ownership,
    record_points,
    record_standing,
    working_tree,
)
from project_kit import friction_discovery as fd
from project_kit.friction_git import SHORT, CommitTree
from project_kit.record_points import ListForm, ListPoint, PointHeading, RecordPoints
from project_kit.validators import Finding, Severity


class _Tree(Protocol):
    """A state of the repository: the working tree, or one commit."""

    def files(self) -> Sequence[str]: ...

    def read_bytes(self, paths: Sequence[str]) -> Mapping[str, bytes | None]: ...


@dataclass(frozen=True)
class Record:
    """One decision record at one state: where it is, its id-space, its id and its text."""

    rel: str
    space: str
    record_id: str | None
    text: str

    @cached_property
    def points(self) -> RecordPoints:
        """Its points, read once (`record_points.read_points`)."""
        return record_points.read_points(self.text)

    @property
    def name(self) -> str:
        """Its id, or its path when its front matter gives none."""
        return self.record_id or self.rel

    def line(self, start: int) -> int:
        """The line of the file a place in its body sits on, counted from 1."""
        body = self.points.body.text
        return document_parts.body_first_line(self.text, body) + body.count("\n", 0, start)

    @property
    def key(self) -> str | None:
        """Its id as a name writes it, such as `<capability>:DEC-NNN`, or `None` without
        an id (`record_standing.record_key`)."""
        if self.record_id is None:
            return None
        return record_standing.record_key(self.space, self.record_id)


#: The status of a record that binds: the only one whose edits the list names.
ACCEPTED = "accepted"

#: How the head changed one point of an accepted record.
ADDED = "added"
ALTERED = "altered"
RETIRED = "retired"
#: A point the head neither holds nor retires, which the check also fails.
REMOVED = "removed"

#: The version of the JSON document (`as_json`).
SCHEMA_VERSION = 1


@dataclass(frozen=True)
class PointChange:
    """One point of an accepted record the change alters: its id, how, and its title, at
    the head where it holds one, else at the branch point."""

    id: str
    change: str
    title: str = ""


@dataclass(frozen=True)
class NameChange:
    """One name of an accepted record the change adds, alters or removes (ADR-112 point 3):
    its field, one of `record_points.NAME_FIELDS`; its entry, a point id or a point as
    written, `None` for the sentence that names the record whole or a field not in a
    list's or a mapping's shape; and how."""

    field: str
    entry: str | None
    change: str

    def said(self) -> str:
        """`its deferred-builds entry 6 added`, or `its nothing-to-carry-out altered`."""
        entry = "" if self.entry is None else f" entry {self.entry}"
        return f"its {self.field}{entry} {self.change}"


@dataclass(frozen=True)
class ChangedRecord:
    """A record accepted at the branch point that the change alters, or removes.

    - `points`: the points the head adds, alters, retires or removes.
    - `fields`: those of `GROUND_FIELDS` that changed, by name.
    - `shared`: the text its points stand on changed (`RecordPoints.shared_extents`).
    - `other`: its other text changed, such as its Rationale or Implications.
    - `list_form`: it is listed whole, since it is in list form at one state or both,
      so its points are not told apart, and its text or a field of `GROUND_FIELDS`
      changed. False for such a record whose only edits are to its names.
    - `removed`: the head holds no state of it.
    - `names`: each of its names the change adds, alters or removes, apart from
      its other edits, since a person accepts a name (ADR-112 point 3)."""

    rel: str
    name: str
    points: tuple[PointChange, ...] = ()
    fields: tuple[str, ...] = ()
    shared: bool = False
    other: bool = False
    list_form: bool = False
    removed: bool = False
    names: tuple[NameChange, ...] = ()

    def said(self) -> str:
        """What the change does to it, as a line says it: `point 1 (Scope) altered, point 4
        (Who) added and its status altered`."""
        if self.removed:
            return "removed"
        if self.list_form:
            parts = ["altered as a whole, since its points are a list"]
        else:
            parts = [
                f"point {point.id}"
                + (f" ({point.title})" if point.title else "")
                + f" {point.change}"
                for point in self.points
            ]
            if self.fields:
                parts.append(f"its {_and(self.fields)} altered")
            if self.shared:
                parts.append("the text its points stand on altered")
            if self.other:
                parts.append("its other text altered")
        parts += [name.said() for name in self.names]
        return _and(parts)


@dataclass(frozen=True)
class Report:
    """What the check found: the base compared with, the records compared, the findings,
    errors first, and the accepted records the change alters."""

    base: str
    fork: str
    tip: str
    compared: int
    findings: tuple[Finding, ...]
    changed: tuple[ChangedRecord, ...] = ()

    @property
    def errors(self) -> int:
        return sum(1 for finding in self.findings if finding.severity.fails)


def head_records(target_root: Path, commit: str | None = None) -> dict[str, Record]:
    """The records the working tree holds, or the commit `commit` names, read from git
    objects, a record the project receives by sync left out."""
    return own_records(target_root, held_records(target_root, commit))


def held_records(target_root: Path, commit: str | None = None) -> dict[str, Record]:
    """Every record the working tree holds, or the commit `commit` names, read from git
    objects, those the project receives by sync among them: what a record's standing
    reads at the head (`record_standing`)."""
    return state_records(target_root, commit).records


def state_records(target_root: Path, commit: str | None = None) -> RecordsRead:
    """Every record the working tree holds, or the commit `commit` names, read from git
    objects, those the project receives by sync among them, with each record file that
    could not be read: what the list of deferred builds reads (`deferred_builds`; ADR-112
    point 3). The ADR folder is the working tree's either way."""
    adr = decisions_validate.adr_folder(target_root)
    if commit is None:
        return read_records(working_tree.working_tree(target_root), adr)
    with CommitTree(target_root, commit) as tree:
        return read_records(tree, adr)


def own_records(target_root: Path, records: Mapping[str, Record]) -> dict[str, Record]:
    """`records` without those the project receives by sync, which are refined where they
    are authored (`is_synced_copy`)."""
    ownership = lifecycle_ownership.load_ownership(target_root)
    return {
        rel: record
        for rel, record in records.items()
        if ownership is None or not ownership.is_synced_copy(target_root, rel)
    }


def check(
    target_root: Path,
    head: Mapping[str, Record],
    *,
    base: str,
    fork: str,
    tip: str,
    held: Mapping[str, Record] | None = None,
) -> Report:
    """Compare the records `head` holds with the branch point `fork`, and the ids they take
    with the base's tip `tip` (COR-058 point 8). `base` is the base as named, for the report.
    `held` is every record the head holds, those received by sync among them, for the
    standing of the records a name the change adds meets (`held_records`); `head` alone
    where it is not given. Where which folder the working tree's overlay names for the ADR
    id-space cannot be told, that is the first error, since no ADR is then compared
    (ADR-110 point 1)."""
    adr = decisions_validate.adr_folder(target_root)
    untold = decisions_validate.adr_folder_untold(target_root)
    at_fork = _read_at(target_root, fork, adr)
    at_tip = _read_at(target_root, tip, adr) if tip != fork else at_fork
    pairs = pair_records(head, at_fork)
    compared = [
        record
        for rel, record in sorted(head.items())
        if rel not in pairs or pairs[rel].text != record.text
    ]
    standing = functools.cache(lambda: _standing(held if held is not None else head))
    found: list[Finding] = []
    for record in compared:
        before = pairs.get(record.rel)
        own = _points(record, before)
        own += _added_names(record, before, standing)
        if tip != fork:
            own += _taken_points(record, before, _tip_pair(record, before, at_tip), base)
            if before is None:
                own += _taken_record(record, at_fork, at_tip, head, base)
        found += sorted(own, key=_by_id)  # stable: one id's findings keep their order
    own_at_fork = own_records(target_root, at_fork)
    changed = accepted_changes(head, at_fork, lambda rel: rel not in own_at_fork)
    errors = [finding for finding in found if finding.severity.fails]
    warnings = [finding for finding in found if not finding.severity.fails]
    if untold is not None:
        errors.insert(0, Finding(untold.location, untold.message))
    return Report(base, fork, tip, len(compared), (*errors, *warnings), changed)


# --- reading and pairing -----------------------------------------------------------


@dataclass(frozen=True)
class RecordsRead:
    """What a state holds of records: each by path, and each record file that could not be
    read as text, by path, with why."""

    records: dict[str, Record]
    unreadable: dict[str, str]


def read_records(
    tree: _Tree, *adrs: str | None, only: Collection[str] | None = None
) -> RecordsRead:
    """Every record `tree` holds, by path, the ADR folder being any of `adrs`, of `only`
    those paths where given. A file that is not text is named, not read."""
    spaces: dict[str, str] = {}
    for rel in tree.files() if only is None else only:
        space = next(
            (found for adr in adrs if (found := decisions_validate.record_space(rel, adr))), None
        )
        if space is not None:
            spaces[rel] = space
    records: dict[str, Record] = {}
    unreadable: dict[str, str] = {}
    held = frozenset(tree.files())
    for rel, raw in tree.read_bytes(sorted(rel for rel in spaces if rel in held)).items():
        if raw is None:
            unreadable[rel] = "it is a link, not a file"
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            unreadable[rel] = "it is not UTF-8 text"
            continue
        records[rel] = Record(rel, spaces[rel], decisions_validate.record_id_of(text), text)
    return RecordsRead(records, unreadable)


def _read_at(target_root: Path, commit: str, adr: str | None) -> dict[str, Record]:
    """The records `commit` holds, read from git objects (`_read`)."""
    with CommitTree(target_root, commit) as tree:
        return _read(tree, adr)


def _read(tree: _Tree, adr: str | None) -> dict[str, Record]:
    """Every record `tree` holds, by path. A file that is not UTF-8 is left out, as
    validation's id pass reports it."""
    return read_records(tree, adr).records


def adr_folder_at(target_root: Path, tree: fd.RepositoryTree) -> tuple[str | None, str | None]:
    """The folder of the ADR id-space at the state `tree` holds, read forgivingly from
    that state's overlay, `None` where it names none, and why the overlay does not read,
    where it may name one. The overlay's text at the state is read as the reader of
    overlay values reads it, and its folder compared by the one rule for comparing a
    repository path (ADR-110 point 1); either missing from the tree is a reason too."""
    text, unread = fd.read_text_at(tree, decisions.OVERLAY_RELPATH)
    if text is None:
        return None, unread
    try:
        reader = agent_overlay_values.load(target_root)
        try:
            overlay = reader.read(text)
        except reader.DoesNotRead as exc:
            return None, f"does not read: {exc}"
        return (
            decisions.adr_folder_named(target_root, overlay),
            decisions.adr_folder_unread(target_root, overlay),
        )
    except (agent_overlay_values.Unreachable, lifecycle_ownership.Unreachable) as exc:
        return None, f"cannot be told: {exc.message}"


def pair_records(head: Mapping[str, Record], other: Mapping[str, Record]) -> dict[str, Record]:
    """For each head record, its record in `other`: at its path, else the one record of
    `other` with its id-space and id that no head record holds at its own path."""
    pairs = {rel: other[rel] for rel in head if rel in other}
    left: dict[tuple[str, str], list[Record]] = {}
    for rel, record in other.items():
        if rel not in head and record.record_id is not None:
            left.setdefault((record.space, record.record_id), []).append(record)
    for rel, record in head.items():
        if rel in pairs or record.record_id is None:
            continue
        found = left.get((record.space, record.record_id), [])
        if len(found) == 1:
            pairs[rel] = found.pop()
    return pairs


def _tip_pair(record: Record, before: Record | None, at_tip: Mapping[str, Record]) -> Record | None:
    """The tip's state of a record: at the head's path; for a record the branch point
    holds, at the branch point's path, else the one tip record of its id-space and id.
    A record the change adds is looked for at its own path only, so another change's
    record of the same id is no state of it."""
    if record.rel in at_tip:
        return at_tip[record.rel]
    if before is None:
        return None
    if before.rel in at_tip:
        return at_tip[before.rel]
    found = [
        other
        for other in at_tip.values()
        if other.record_id is not None
        and (other.space, other.record_id) == (before.space, before.record_id)
    ]
    return found[0] if len(found) == 1 else None


def _headed(points: RecordPoints) -> bool:
    """Whether a record's points are headings (COR-058 point 1)."""
    return points.level is not None


def _held(points: RecordPoints) -> set[str]:
    """The ids a record holds or retires: its point headings' and stubs', its retired
    ids, and in list form its list points'."""
    if _headed(points):
        listed = {p.id for p in (*points.points, *points.stubs)}
    else:
        listed = {p.id for p in points.list_points}
    return listed | set(points.retired)


# --- the change's own edits ----------------------------------------------------------


def _points(record: Record, before: Record | None) -> list[Finding]:
    """A record's points at the head against the branch point."""
    head = record.points
    base = before.points if before is not None else None
    if not _headed(head):
        if base is not None and _headed(base):
            return [*_dropped(record, base, set(head.retired)), *_added_refused(record, base)]
        if head.in_list_form:
            return [*_list_form(record, base)]
        return [*_added_refused(record, base)]  # neither headings nor a list: no point is read
    if base is not None and not _headed(base) and base.list_points:
        return _converted(record, base)
    found: list[Finding] = []
    if base is not None:
        held = {p.id for p in (*head.points, *head.stubs)} | set(head.retired)
        found += _dropped(record, base, held)
        found += _not_past(record, _held(base), held - _held(base), held)
        found += _moved(record, base)
    found += _added_duplicates(record, base)
    found += _added_refused(record, base)
    found += _stubs(record)
    found += _new_successors(record, base)
    return found


def _dropped(record: Record, base: RecordPoints, held: set[str]) -> Iterator[Finding]:
    """An id the branch point holds or retires that the head neither holds nor retires."""
    for point_id in _sorted(_held(base) - held):
        how = "retires" if point_id in base.retired else "holds"
        yield Finding(
            f"{record.rel}#{point_id}",
            f"{record.name}: the branch point {how} `{point_id}`, and the head neither holds nor "
            f"retires it. A dropped point keeps its id in `retired-points`, with the points that "
            f"took its text, and a stub where it was ({_cite(4)}).",
        )


def _not_past(
    record: Record, base_ids: set[str], new_ids: Iterable[str], held: set[str]
) -> Iterator[Finding]:
    """A new id that is not past every id of its series the branch point holds or retires.
    The next unused id it names is past the head's ids too (`held`)."""
    for point_id in _sorted(new_ids):
        series = record_points.id_series(point_id)
        if series is None:
            continue
        highest = max(
            (
                s[1]
                for held in base_ids
                if (s := record_points.id_series(held)) and s[0] == series[0]
            ),
            default=0,
        )
        if series[1] > highest:
            continue
        unused = decisions_validate.next_unused(base_ids | held, point_id)
        yield Finding(
            f"{record.rel}#{point_id}",
            f"{record.name}: the new id `{point_id}` is not past every id of its series the "
            f"branch point holds or retires. A new point takes the next unused number, "
            f"`{unused}`, and no id is reused ({_cite(3)}).",
        )


def _moved(record: Record, base: RecordPoints) -> Iterator[Finding]:
    """A base point whose text sits at the head only under another id, as an error, and
    a base point whose title sits there under another id with its text changed, as a
    warning. A text two base points share is left out, since it names neither."""
    head = record.points
    texts = Counter(base.point_text(point) for point in base.points)
    under: dict[str, list[str]] = {}
    for point in head.points:
        under.setdefault(head.point_text(point), []).append(point.id)
    for point in base.points:
        text = base.point_text(point)
        if texts[text] > 1:
            continue
        ids = under.get(text, [])
        if point.id in ids:
            continue
        if ids:
            yield Finding(
                f"{record.rel}#{point.id}",
                f"{record.name}: the text of point `{point.id}` at the branch point sits at the "
                f"head only under {_listed(ids)}. That is a renumbering, or a retirement whose "
                f"successor kept the claim. A point keeps its id wherever it sits "
                f"({_cite(3)}).",
            )
            continue
        same_id = head.point(point.id)
        if same_id is not None and same_id.title == point.title:
            continue
        titled = [
            other.id
            for other in head.points
            if other.title == point.title
            and other.id != point.id
            and not _titled(base, other.id, point.title)
        ]
        if titled:
            yield Finding(
                f"{record.rel}#{point.id}",
                f"{record.name}: the title of point `{point.id}` at the branch point, "
                f'"{point.title}", sits at the head under {_listed(titled)}, with its text '
                f"changed. That is likely a renumbering with an edit. A point keeps its id "
                f"wherever it sits ({_cite(3)}).",
                severity=Severity.WARNING,
            )


def _titled(points: RecordPoints, point_id: str, title: str) -> bool:
    """Whether the point `point_id` has `title` in `points`."""
    found = points.point(point_id)
    return found is not None and found.title == title


def _added_duplicates(record: Record, base: RecordPoints | None) -> Iterator[Finding]:
    """An id more headings take at the head than at the branch point, where it is two or more."""
    head = record.points
    before = (
        Counter(p.id for p in (*base.points, *base.stubs)) if base is not None else Counter[str]()
    )
    lines: dict[str, list[int]] = {}
    for heading in (*head.points, *head.stubs):
        lines.setdefault(heading.id, []).append(record.line(heading.extent.start))
    for point_id, at in lines.items():
        if len(at) > 1 and len(at) > before[point_id]:
            yield Finding(
                f"{record.rel}#{point_id}",
                f"{record.name}: the change adds a duplicate id. {len(at)} headings take "
                f"`{point_id}`, at lines {_and(str(line) for line in sorted(at))}. A record's ids "
                f"are unique across all its groups ({_cite(1)}).",
            )


def _added_refused(record: Record, base: RecordPoints | None) -> Iterator[Finding]:
    """A heading in a form a point's heading refuses that the head holds more of than the
    branch point."""
    head = record.points
    before = Counter(h.title for h in base.misspelt) if base is not None else Counter[str]()
    for heading in head.misspelt:
        if before[heading.title] > 0:
            before[heading.title] -= 1
            continue
        token = decisions_validate.opening_token(heading.title)
        yield Finding(
            f"{record.rel}#{token}",
            f"{record.name}: the change adds the heading `{'#' * heading.level} "
            f"{heading.title}` at line {record.line(heading.start)}, which opens with `{token}` "
            f"in a form a point's heading refuses. A point's heading is `5. Title` or "
            f"`D1 — Title` ({_cite(1)}).",
        )


def _stubs(record: Record) -> Iterator[Finding]:
    """A retired id without its stub, or a stub without its entry, at the head, as
    `record_points.hold_stubs` finds them. A stub's sentence is validation's to judge."""
    head = record.points
    kind = record_points.StubMismatchKind
    for mismatch in record_points.hold_stubs(head):
        if mismatch.kind is kind.NO_STUB:
            level = head.level or 3
            heading = f"{'#' * level} {decisions_validate.stub_heading(mismatch.id)}"
            message = (
                f"retired point `{mismatch.id}` has no stub at the head. Where the point was, "
                f"write the heading `{heading}` and the sentence "
                f'"{record_points.stub_sentence(head.retired.get(mismatch.id, ()))}"'
            )
        elif mismatch.kind is kind.NOT_RETIRED and mismatch.stub is not None:
            message = (
                f"the stub of `{mismatch.id}` at line {record.line(mismatch.stub.extent.start)} "
                f"has no entry in `retired-points` at the head. Add the entry, with the points "
                f"that took its text"
            )
        else:
            continue
        yield Finding(
            f"{record.rel}#{mismatch.id}",
            f"{record.name}: {message} ({_cite(4)}).",
        )


def _new_successors(record: Record, base: RecordPoints | None) -> Iterator[Finding]:
    """A new entry in `retired-points` whose successor is not a live point at the head."""
    head = record.points
    live = {point.id for point in head.points}
    for retired_id, successors in head.retired.items():
        if base is not None and retired_id in base.retired:
            continue
        for successor in successors:
            if successor in live:
                continue
            yield Finding(
                f"{record.rel}#{retired_id}",
                f"{record.name}: the new entry `{retired_id}` in `retired-points` names "
                f"`{successor}`, which is no live point at the head. A successor is a live point "
                f"when its entry is written ({_cite(5)}).",
            )


def _list_form(record: Record, base: RecordPoints | None) -> Iterator[Finding]:
    """A point added to a record in list form, or a new record in list form, as a warning."""
    listed = len(record.points.list_points)
    if not listed:
        return
    keep = (
        "The decisions README's refining rule lets the list keep working, its later numbers "
        "moving. Or convert the record to point headings by hand first, so every number "
        f"stays for good ({_cite(9)})."
    )
    if base is None:
        yield Finding(
            record.rel,
            f"{record.name} is a new record in list form: its {listed} points are a numbered "
            f"list, or paragraphs that open with a bold number or label. {keep}",
            severity=Severity.WARNING,
        )
    elif listed > len(base.list_points):
        yield Finding(
            record.rel,
            f"{record.name} is in list form, and the change adds a point: {listed} points at "
            f"the head against {len(base.list_points)} at the branch point. {keep}",
            severity=Severity.WARNING,
        )


# --- the names a change adds (COR-076 point 6, ADR-112 point 4) -----------------------


def _standing(held: Mapping[str, Record]) -> record_standing.Standing:
    """The standing of every record `held` holds, each read once."""
    return record_standing.standing(
        record_standing.Held(record.key, record.points)
        for _rel, record in sorted(held.items())
        if record.key is not None
    )


def _added_names(
    record: Record, before: Record | None, standing: Callable[[], record_standing.Standing]
) -> list[Finding]:
    """The warnings on the names a change adds to a record: a deferred build named for a
    point that a record standing at the head overturns whole or takes up (COR-076 point
    6), and a point of another record named in `overturns` or `takes-up` whose record is
    of the naming record's own id-space and numbered after it (ADR-112 point 4). The
    head's standing is computed only where a deferred build is added."""
    head = record.points.names
    base = before.points.names if before is not None else record_points.Names()
    own = record.key
    if own is None:
        return []
    found: list[Finding] = []
    for point_id in head.deferred_builds:
        if point_id in base.deferred_builds:
            continue
        point = f"{own}#{point_id}"
        fields = (record_points.OVERTURNS_KEY, record_points.TAKES_UP_KEY)
        ending = {key: standing().naming(point, key) for key in fields}
        by = sorted({name for names in ending.values() for name in names})
        if not by:
            continue
        named_in = _and(f"`{key}`" for key, names in ending.items() if names)
        found.append(
            Finding(
                f"{record.rel}:/{record_points.DEFERRED_BUILDS_KEY}",
                f"{record.name}: the change names point `{point_id}` a deferred build, and "
                f"{_and(by)}, standing at the head, name it in {named_in}. The point owes "
                f"nothing to build while they stand (COR-076 point 6).",
                severity=Severity.WARNING,
            )
        )
    earlier = set(base.others)
    for key, point in head.others:
        named = record_points.split_named(point)
        if (key, point) in earlier or named is None:
            continue
        if _numbered_after(own, named[0]):
            found.append(
                Finding(
                    f"{record.rel}:/{key}",
                    f"{record.name}: the change names `{point}` in `{key}`, a record of its "
                    f"own id-space numbered after it. A record overturns or takes up only "
                    f"what was accepted before it, so this may not be the later record. "
                    f"Numbers follow the order records are written in, so judge it "
                    f"(ADR-112 point 4).",
                    severity=Severity.WARNING,
                )
            )
    return found


def _numbered_after(own: str, other: str) -> bool:
    """Whether the record `other` is of the id-space of `own` and numbered after it."""
    own_space, _dash, own_number = own.rpartition("-")
    other_space, _dash, other_number = other.rpartition("-")
    if own_space != other_space or not (own_number.isdigit() and other_number.isdigit()):
        return False
    return int(other_number) > int(own_number)


# --- a record the change converts ----------------------------------------------------


def _converted(record: Record, base: RecordPoints) -> list[Finding]:
    """A record in list form at the branch point whose points are headings at the head.

    Each head point is paired with the list point it came from (`_conversion_pairs`),
    and its id is held to the number or label a reader saw there. A list point paired
    with none whose id the head neither holds nor retires is dropped. A head point
    paired with none whose id the list did not hold is new, and must be past every id
    of the list.
    """
    head = record.points
    pairs, unpaired_list, unpaired_head = _conversion_pairs(base, head)
    found: list[Finding] = []
    for listed, point in pairs:
        if listed.id == point.id:
            continue
        if listed.form is ListForm.ITEM:
            found.append(
                Finding(
                    f"{record.rel}#{point.id}",
                    f"{record.name}: point `{point.id}` comes from the numbered item that showed "
                    f"`{listed.id}` at the branch point. Converting takes the number a reader "
                    f"sees as the id, so it is `{listed.id}` ({_cite(9)}).",
                )
            )
        else:
            found.append(
                Finding(
                    f"{record.rel}#{point.id}",
                    f"{record.name}: point `{point.id}` comes from the paragraph that opened with "
                    f"the bold `{listed.id}` at the branch point. Converting takes the number or "
                    f"label a reader sees as the id ({_cite(9)}).",
                    severity=Severity.WARNING,
                )
            )
    held = {p.id for p in (*head.points, *head.stubs)} | set(head.retired)
    dropped = {listed.id for listed in unpaired_list} - held
    for point_id in _sorted(dropped):
        found.append(
            Finding(
                f"{record.rel}#{point_id}",
                f"{record.name}: the branch point's list holds `{point_id}`, and the converted "
                f"record neither holds nor retires it. Converting keeps every point's words "
                f"under the number a reader saw ({_cite(9)}).",
            )
        )
    base_ids = {listed.id for listed in base.list_points} | set(base.retired)
    new_ids = {point.id for point in unpaired_head} | set(head.retired)
    found += _not_past(record, base_ids, new_ids - base_ids, held)
    found += _added_duplicates(record, base)
    found += _added_refused(record, base)
    found += _stubs(record)
    found += _new_successors(record, base)
    return found


def _conversion_pairs(
    base: RecordPoints, head: RecordPoints
) -> tuple[list[tuple[ListPoint, PointHeading]], list[ListPoint], list[PointHeading]]:
    """Each head point with the list point it came from, and the list points and head
    points left unpaired.

    Converting keeps every point's words and makes its bold lead its title (COR-058
    point 9). So a head point is paired with the list point whose words it holds
    (`RecordPoints.list_point_words`, `RecordPoints.point_words`), then with the one
    whose bold lead is its title. Each pass pairs only what one list point and one head
    point share. Nothing is paired by id, which is what the pairing is to check: a list
    point whose words and title both changed stays unpaired, and its id is read as held
    or dropped.
    """
    left_list, left_head = list(base.list_points), list(head.points)
    pairs: list[tuple[ListPoint, PointHeading]] = []
    keys: tuple[tuple[Callable[[ListPoint], str | None], Callable[[PointHeading], str]], ...] = (
        (base.list_point_words, head.point_words),
        (lambda item: item.title, lambda point: point.title),
    )
    for list_key, head_key in keys:
        listed = Counter(key for item in left_list if (key := list_key(item)))
        headed = Counter(head_key(point) for point in left_head)
        for item in list(left_list):
            key = list_key(item)
            if not key or listed[key] != 1 or headed[key] != 1:
                continue
            point = next(point for point in left_head if head_key(point) == key)
            pairs.append((item, point))
            left_list.remove(item)
            left_head.remove(point)
    pairs.sort(key=lambda pair: pair[1].extent.start)
    return pairs, left_list, left_head


# --- what the default branch took meanwhile --------------------------------------------


def _taken_points(
    record: Record, before: Record | None, tip: Record | None, base: str
) -> Iterator[Finding]:
    """A point id another change took on the default branch since the branch point, in
    this record, that the change takes too. A record in list form at the head meets only
    the warning on list form, so it is not read here.

    A point the tip holds under that id with the head's very text is this change's own
    work, landed: a parent branch's point, squash-merged while this branch was stacked
    on it. It is no clash. A parent's point edited since on either side fails, and the
    finding says to merge the default branch in, which moves the branch point past it."""
    head = record.points
    if tip is None or not _headed(head):
        return
    forked = _held(before.points) if before is not None else set[str]()
    taken = _held(tip.points) - forked
    added = _held(head) - forked
    for point_id in _sorted(taken & added):
        ours, theirs = head.point(point_id), tip.points.point(point_id)
        if (
            ours is not None
            and theirs is not None
            and head.point_text(ours) == tip.points.point_text(theirs)
        ):
            continue  # this change's own work, landed
        unused = decisions_validate.next_unused(_held(tip.points) | _held(head), point_id)
        yield Finding(
            f"{record.rel}#{point_id}",
            f"{record.name}: another change took `{point_id}` on {base} since this branch left "
            f"it, and this change takes it too. The first to land keeps the number, so move "
            f"this change's point to the next unused, `{unused}`, and its citations with it. "
            f"If the point is a parent branch's that landed, merge {base} in instead "
            f"({_cite()}).",
        )


def _taken_record(
    record: Record,
    at_fork: Mapping[str, Record],
    at_tip: Mapping[str, Record],
    head: Mapping[str, Record],
    base: str,
) -> Iterator[Finding]:
    """A record id another change took on the default branch since the branch point, for a
    record this change adds. A tip record of the id at this record's own path is this
    change's own work, landed."""
    if record.record_id is None:
        return
    key = (record.space, record.record_id)
    if any((other.space, other.record_id) == key for other in at_fork.values()):
        return  # the branch point holds the id already: validation's duplicate, not a clash
    others = sorted(
        other.rel
        for other in at_tip.values()
        if (other.space, other.record_id) == key and other.rel != record.rel
    )
    if not others:
        return
    yield Finding(
        record.rel,
        f"{record.name}: another change took the record id `{record.record_id}` on {base} "
        f"since this branch left it, at {_listed(others)}. The first to land keeps the "
        f"number, so renumber this record to `{_next_record_id(record, at_tip, head)}` "
        f"({_cite()}).",
    )


def _next_record_id(record: Record, *states: Mapping[str, Record]) -> str:
    """One past the highest record number of `record`'s id-space in `states`, written
    with as many digits as its own id."""
    assert record.record_id is not None
    prefix, _dash, digits = record.record_id.partition("-")
    numbers = [
        int(other.record_id.partition("-")[2])
        for state in states
        for other in state.values()
        if other.space == record.space
        and other.record_id is not None
        and other.record_id.partition("-")[2].isdigit()
    ]
    return f"{prefix}-{max(numbers, default=0) + 1:0{len(digits)}d}"


# --- the accepted records the change alters ---------------------------------------------


def accepted_changes(
    head: Mapping[str, Record], base: Mapping[str, Record], received: Callable[[str], bool]
) -> tuple[ChangedRecord, ...]:
    """Each record accepted at `base` that `head` holds otherwise, by path, then each it no
    longer holds, save one `received` says the project receives by sync."""
    pairs = pair_records(head, base)
    altered = [
        accepted_change(record, pairs[rel])
        for rel, record in sorted(head.items())
        if rel in pairs and pairs[rel].text != record.text
    ]
    paired = {before.rel for before in pairs.values()}
    removed = [
        ChangedRecord(rel, before.name, removed=True)
        for rel, before in sorted(base.items())
        if rel not in paired
        and before.points.front_matter.get("status") == ACCEPTED
        and not received(rel)
    ]
    return (*(change for change in altered if change is not None), *removed)


def accepted_change(record: Record, before: Record) -> ChangedRecord | None:
    """What the change does to a record accepted at the branch point: each point the head
    adds, alters, retires or removes, each field every point stands on that changed, and
    whether the text its points stand on, or its other text, changed. None for a record not
    accepted there, or one that reads the same at both states, whitespace folded."""
    base, head = before.points, record.points
    if base.front_matter.get("status") != ACCEPTED:
        return None
    fields = tuple(
        key for key in record_points.GROUND_FIELDS if _field(base, key) != _field(head, key)
    )
    names = _name_changes(base, head)
    if base.in_list_form or head.in_list_form:
        whole = bool(fields) or _folded(base.body.text) != _folded(head.body.text)
        if not (whole or names):
            return None
        return ChangedRecord(record.rel, record.name, fields=fields, list_form=whole, names=names)
    points = _point_changes(base, head)
    shared = _shared(base) != _shared(head)
    other = _other(base) != _other(head)
    if not (points or fields or shared or other or names):
        return None
    return ChangedRecord(record.rel, record.name, points, fields, shared, other, names=names)


def _name_changes(base: RecordPoints, head: RecordPoints) -> tuple[NameChange, ...]:
    """Each name the head adds, alters or removes, field by field in the specification's
    order, then entry by entry, an entry naming the record whole first
    (`RecordPoints.name_entries`). A name is compared as written, so a reformatted one is
    no change."""
    was, now = base.name_entries(), head.name_entries()
    found: list[NameChange] = []
    for key in record_points.NAME_FIELDS:
        before, after = was.get(key, {}), now.get(key, {})
        for entry in sorted(before.keys() | after.keys(), key=_entry_key):
            if entry not in before:
                found.append(NameChange(key, entry, ADDED))
            elif entry not in after:
                found.append(NameChange(key, entry, REMOVED))
            elif before[entry] != after[entry]:
                found.append(NameChange(key, entry, ALTERED))
    return tuple(found)


def _entry_key(entry: str | None) -> tuple[int, tuple[int, str, int, str]]:
    """A name's entry in order: the whole record first, then by id as `_id_key` orders it."""
    return (0, (0, "", 0, "")) if entry is None else (1, _id_key(entry))


def _point_changes(base: RecordPoints, head: RecordPoints) -> tuple[PointChange, ...]:
    """Each point the head adds, alters, retires or removes, by id. Every point holding an
    id is compared, so an edit to one of two points sharing an id is found."""
    was = _texts(base)
    now = _texts(head)
    found: list[PointChange] = []
    for point_id in _sorted(was.keys() | now.keys()):
        title = _title(head, point_id) or _title(base, point_id)
        if point_id not in was:
            found.append(PointChange(point_id, ADDED, title))
        elif point_id not in now:
            found.append(
                PointChange(point_id, RETIRED if point_id in head.retired else REMOVED, title)
            )
        elif was[point_id] != now[point_id]:
            found.append(PointChange(point_id, ALTERED, title))
    return tuple(found)


def _texts(points: RecordPoints) -> dict[str, tuple[str, ...]]:
    """Each live id with the text of every point that holds it, read without its id."""
    texts: dict[str, list[str]] = {}
    for point in points.points:
        texts.setdefault(point.id, []).append(points.point_text(point))
    return {point_id: tuple(found) for point_id, found in texts.items()}


def _title(points: RecordPoints, point_id: str) -> str:
    found = points.point(point_id)
    return found.title if found is not None else ""


def _field(points: RecordPoints, key: str) -> str:
    """A field every point stands on, as JSON with its keys sorted, so a reformatted field
    is no change; "" where the record writes none."""
    if key not in points.front_matter:
        return ""
    return json.dumps(points.front_matter[key], sort_keys=True, default=str, ensure_ascii=False)


def _shared(points: RecordPoints) -> str:
    """The text a record's points stand on (`RecordPoints.shared_extents`), folded."""
    return _folded("\n".join(points.body.text_of(e) for e in points.shared_extents()))


def _other(points: RecordPoints) -> str:
    """A record's other text: its body with its points, its stubs and the text they stand
    on cut out, folded."""
    text = points.body.text
    cut = [*(p.extent for p in (*points.points, *points.stubs)), *points.shared_extents()]
    kept: list[str] = []
    cursor = 0
    for extent in sorted(cut, key=_start):
        kept.append(text[cursor : extent.start])
        cursor = max(cursor, extent.end)
    kept.append(text[cursor:])
    return _folded("".join(kept))


def _folded(text: str) -> str:
    return " ".join(text.split())


def _start(extent: document_parts.Extent) -> int:
    return extent.start


# --- the report ------------------------------------------------------------------------


def print_report(report: Report) -> None:
    """The records compared and the base, then each finding, errors first, then the
    accepted records the change alters."""
    where = f"{report.base} ({report.tip[:SHORT]}; this branch left it at {report.fork[:SHORT]})"
    if report.tip == report.fork:
        where = f"{report.base} (this branch left it at {report.fork[:SHORT]})"
    if not report.compared:
        click.echo(f"  No decision record differs from {where}; nothing to check.")
    else:
        errors = report.errors
        click.echo(
            "  "
            + cli_render.style(
                "strong",
                f"Compared {report.compared} decision record(s) with {where}: {errors} error(s) "
                f"and {len(report.findings) - errors} warning(s) in their numbering ({_cite()}).",
            )
        )
        for finding in report.findings:
            click.echo(f"    {finding.severity.value:<9}{finding.location}")
            click.echo(f"      → {finding.message}")
    if not report.changed:
        return
    click.echo(
        "  "
        + cli_render.style(
            "strong",
            f"{len(report.changed)} accepted record(s) the change alters or removes. Whether "
            f"each edit changes what its record decides is for whoever accepts it to judge "
            f'(the decisions README, "Refining an accepted record"):',
        )
    )
    for changed in report.changed:
        click.echo(f"    {changed.name} (`{changed.rel}`): {changed.said()}")


def as_json(report: Report | None, head: str | None) -> dict[str, Any]:
    """The check's JSON document: the base, the head named with `--head` (None for the
    working tree), the findings and the accepted records the change alters. `report` is
    None where the head holds no record, so no base was read."""
    if report is None:
        return {
            "schema_version": SCHEMA_VERSION,
            "base": None,
            "head": head,
            "compared": 0,
            "errors": 0,
            "findings": [],
            "accepted_changes": [],
        }
    return {
        "schema_version": SCHEMA_VERSION,
        "base": {"ref": report.base, "fork": report.fork, "tip": report.tip},
        "head": head,
        "compared": report.compared,
        "errors": report.errors,
        "findings": [
            {
                "severity": finding.severity.value,
                "location": finding.location,
                "message": finding.message,
            }
            for finding in report.findings
        ],
        "accepted_changes": [changed_entry(changed) for changed in report.changed],
    }


def changed_entry(changed: ChangedRecord) -> dict[str, Any]:
    """An accepted record's edits as the JSON documents give them."""
    return {
        "path": changed.rel,
        "record": changed.name,
        "points": [
            {"id": point.id, "change": point.change, "title": point.title}
            for point in changed.points
        ],
        "fields": list(changed.fields),
        "shared_text": changed.shared,
        "other_text": changed.other,
        "list_form": changed.list_form,
        "removed": changed.removed,
        "names": [
            {"field": name.field, "entry": name.entry, "change": name.change}
            for name in changed.names
        ],
    }


# --- helpers ---------------------------------------------------------------------------


def _sorted(ids: Iterable[str]) -> list[str]:
    """Ids by series, then number; what is no point id last, as written."""
    return sorted(ids, key=_id_key)


def _id_key(point_id: str) -> tuple[int, str, int, str]:
    series = record_points.id_series(point_id)
    return (0, series[0], series[1], "") if series else (1, "", 0, point_id)


def _by_id(finding: Finding) -> tuple[int, str, int, str]:
    """A record's finding by the id it names: the record's own finding first."""
    _rel, hash_sign, point_id = finding.location.partition("#")
    return _id_key(point_id) if hash_sign else (-1, "", 0, "")


def _cite(*points: int) -> str:
    """The points of COR-058 a finding rests on, with point 8, the check's own."""
    cited = sorted({*points, 8})
    if len(cited) == 1:
        return "COR-058 point 8"
    return f"COR-058 points {_and(str(point) for point in cited)}"


def _listed(ids: Sequence[str]) -> str:
    """`` `a` ``, `` `a` and `b` ``, `` `a`, `b` and `c` ``."""
    return _and(f"`{point_id}`" for point_id in ids)


def _and(items: Iterable[str]) -> str:
    listed = list(items)
    return listed[0] if len(listed) == 1 else f"{', '.join(listed[:-1])} and {listed[-1]}"
