"""A record's standing at a state, and the records that replace a record directly
(ADR-112 points 3 and 4; ADR-057 point 2).

A record's names end what another record decides only while the naming record
stands: a point it overturns whole or a deferred build it takes up (COR-067 point
2, COR-076 point 4). This module is the one place that computes whether a record
stands, and the one reading of which records replace a record directly. It reads
nothing itself: its callers give it the records a state holds, each read once by
`record_points.read_points`, the home of a record's points and names.

- `direct_replacers` reads, both ways, which records replace each record
  directly: those its own `superseded_by` names, then each whose `supersedes`
  names it. The lookup from a path to its records follows them one step to each
  accepted record (`path_records`), and standing through every step to a record
  that stands.
- `standing` gives, for each record a state holds, whether it **stands**, is
  **unsettled** or does **not stand**, by ADR-112 point 4:
  - A record stands where it is not overturned whole and it is accepted, or
    superseded and not replaced.
  - It is overturned whole only where it has points with headings, and each
    live one is named in `overturns` by a record that stands.
  - It is replaced where a record that stands replaces it, directly or through
    records that replace one another, any number of steps.
  - These rules read a record's standing from other records' standing. What
    they settle only by assuming it is unsettled, as logic programming's
    well-founded reading leaves it undefined, computed here by its alternating
    fixpoint. A record whose status is none of accepted, superseded and
    proposed is read as unsettled too.
- `Standing.naming` gives the records that stand and name a point in one of
  the two fields that name other records' points, which the check of a change
  on records reads (COR-076 point 6). `Standing.turns_on` gives the unsettled
  records an unsettled record's standing turns on, which validation names.
- `Standing.ending` gives the records that stand and end one point of a record,
  by how: its record replaced, it or its record overturned, or it taken up.
  `Standing.unsettled_for` gives the unsettled records whether a point is ended
  turns on. The list of deferred builds reads both (`deferred_builds`).
- `out_of_shape` gives each field of a record that standing reads and finds out
  of shape: front matter that does not read, a status missing or out of the
  set, and `supersedes`, `superseded_by`, `retired-points`, `deferred-builds`,
  `overturns` or `takes-up` out of their shape. Any of them may hide a build or
  a name that ends one, so the list of deferred builds names each file with
  them, and says its answer is not whole (ADR-112 point 4).

A record never ends a point of its own by naming it, so a name of the record
itself counts for nothing here.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, cast

from project_kit import record_points
from project_kit.record_points import RecordPoints

#: The statuses a record may have; any other is out of shape (ADR-112 point 4).
ACCEPTED = "accepted"
SUPERSEDED = "superseded"
PROPOSED = "proposed"
STATUSES = frozenset({ACCEPTED, SUPERSEDED, PROPOSED})

#: How a record that stands ends another record's point, in the order they are given:
#: its record replaced, it or its record overturned, or it taken up (ADR-112 point 6).
REPLACED = "replaced"
OVERTURNED = "overturned"
TAKEN_UP = "taken-up"
ENDINGS = (REPLACED, OVERTURNED, TAKEN_UP)

#: The fields a record names the records it replaces, or that replace it, with.
SUPERSEDES_KEY = "supersedes"
SUPERSEDED_BY_KEY = "superseded_by"

#: A record's id as `supersedes` and `superseded_by` name it: its own id, a capability's
#: record's with or without its slug, or with its capability (the decision-record
#: specification, "Schema").
_RECORD_ID = re.compile(r"^(?:[a-z][a-z0-9-]*[a-z0-9]:)?(?:COR|PRJ|ADR|DEC)-\d+(?:-[a-z0-9]+)*$")

#: The name fields standing reads; `nothing-to-carry-out` ends nothing, so it is not one.
_STANDING_NAMES = (
    record_points.DEFERRED_BUILDS_KEY,
    record_points.OVERTURNS_KEY,
    record_points.TAKES_UP_KEY,
)


class Stand(Enum):
    """Whether a record stands at a state (ADR-112 point 4)."""

    STANDS = "stands"
    UNSETTLED = "unsettled"
    DOES_NOT = "does-not-stand"


def record_key(space: str, record_id: str) -> str:
    """A record's id in the form a name or an anchor names it: `COR-076` for a core,
    project or architecture record, and `<capability>:DEC-NNN` for a capability's,
    from its id-space, such as `capability:<capability>` (ADR-112 point 1)."""
    capability = space.removeprefix("capability:")
    return f"{capability}:{record_id}" if capability != space else record_id


def in_space(key: str, named: str) -> str:
    """A record id a record's own field names, read as an anchor names it: a
    capability's bare `DEC-NNN` within the capability of the record `key`, without its
    slug. A record replaces only a record of its own namespace (the decision-record
    specification, "Statuses")."""
    capability, colon, _bare = key.rpartition(":")
    if colon and named.startswith("DEC-") and ":" not in named:
        return f"{capability}:{'-'.join(named.split('-')[:2])}"
    return named


def record_order(key: str) -> tuple[str, int, str]:
    """How records are ordered: by namespace, then by number, as a record's names list
    them (ADR-112 point 2). `COR-076` reads `("COR", 76, ...)` and `<capability>:DEC-002`
    reads `("<capability>:DEC", 2, ...)`."""
    namespace, _dash, number = key.rpartition("-")
    return (namespace, int(number), key) if number.isdigit() else (key, 0, key)


def named_records(value: Any) -> list[str]:
    """A field that names one record, or a list of them, as its texts."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [item for item in cast("list[Any]", value) if isinstance(item, str)]
    return []


@dataclass(frozen=True)
class Replacing:
    """What one record says of replacing: its key, the records its `supersedes` names
    and those its `superseded_by` names, each read in its namespace (`in_space`)."""

    key: str
    supersedes: Sequence[str] = ()
    superseded_by: Sequence[str] = ()

    @classmethod
    def of(cls, key: str, front_matter: Mapping[str, Any]) -> Replacing:
        """What a record's front matter says of replacing."""
        return cls(
            key,
            tuple(in_space(key, v) for v in named_records(front_matter.get("supersedes"))),
            tuple(in_space(key, v) for v in named_records(front_matter.get("superseded_by"))),
        )


def direct_replacers(records: Iterable[Replacing]) -> dict[str, tuple[str, ...]]:
    """For each record named on either side, the records that replace it directly, read
    both ways: those its own `superseded_by` names, then each record whose `supersedes`
    names it, in the order given, each once. The one reading of which records replace a
    record (ADR-112 point 3)."""
    given = list(records)
    found: dict[str, list[str]] = {}
    for record in given:
        found.setdefault(record.key, []).extend(record.superseded_by)
    for record in given:
        for replaced in record.supersedes:
            found.setdefault(replaced, []).append(record.key)
    return {key: tuple(dict.fromkeys(replacers)) for key, replacers in found.items() if replacers}


@dataclass(frozen=True)
class Held:
    """One record a state holds, as standing reads it: its key (`record_key`) and its
    points and names, read once."""

    key: str
    points: RecordPoints

    @property
    def status(self) -> str | None:
        status = self.points.front_matter.get("status")
        return status if isinstance(status, str) else None


@dataclass(frozen=True)
class Ending:
    """How the records that stand end a point: `by`, one of `ENDINGS`, and the records,
    in `record_order`."""

    by: str
    records: tuple[str, ...]


@dataclass(frozen=True)
class Standing:
    """Each record's standing at one state, and what the names of those that stand end.

    - `of`: each record's key with its `Stand`.
    - `names`: for each point, as `PRJ-001#4`, and each of `overturns` and
      `takes-up`, the records that name it so, its own record left out.
    - `depends`: for each record, the records whose standing its own turns on: those
      that name one of its points in `overturns`, and those that replace it, directly
      or through steps.
    - `statuses`: each record's status as written, `None` where it gives none that is
      text.
    - `replaced_through`: for each record, the records that replace it, directly or
      through records that replace one another.
    - `overturning`: for each record, for each of its live points with a heading, the
      records that name it in `overturns`.
    """

    of: Mapping[str, Stand]
    names: Mapping[tuple[str, str], tuple[str, ...]]
    depends: Mapping[str, frozenset[str]]
    statuses: Mapping[str, str | None] = field(default_factory=dict[str, str | None])
    replaced_through: Mapping[str, frozenset[str]] = field(
        default_factory=dict[str, frozenset[str]]
    )
    overturning: Mapping[str, tuple[frozenset[str], ...]] = field(
        default_factory=dict[str, tuple[frozenset[str], ...]]
    )

    def stands(self, key: str) -> bool:
        return self.of.get(key) is Stand.STANDS

    def naming(self, point: str, field: str) -> tuple[str, ...]:
        """The records that stand and name `point` in `field`: what ends it while they
        stand (COR-067 point 2, COR-076 point 4)."""
        return tuple(key for key in self.names.get((point, field), ()) if self.stands(key))

    def turns_on(self, key: str) -> tuple[str, ...]:
        """The unsettled records the standing of `key` turns on, sorted."""
        return tuple(sorted(k for k in self.depends.get(key, ()) if self._unsettled(k)))

    def ending(self, key: str, point_id: str) -> tuple[Ending, ...]:
        """The records that stand and end point `point_id` of the record `key`, by how
        (COR-076 point 4, ADR-112 point 4), in the order of `ENDINGS`; empty where none
        does, and for a proposed record, which ends nothing and owes nothing yet.

        - **replaced:** the record is superseded, and records that stand replace it,
          directly or through steps.
        - **overturned:** records that stand name the point in `overturns`, and, where
          every live point of the record is so named, each that names any of them.
        - **taken up:** records that stand name the point in `takes-up`.
        """
        status = self.statuses.get(key)
        if status == PROPOSED:
            return ()
        point = f"{key}#{point_id}"
        found: dict[str, set[str]] = {}
        if status == SUPERSEDED:
            replacing = {k for k in self.replaced_through.get(key, ()) if self.stands(k)}
            if replacing:
                found[REPLACED] = replacing
        overturning = set(self.naming(point, record_points.OVERTURNS_KEY))
        each = [{k for k in namers if self.stands(k)} for namers in self.overturning.get(key, ())]
        if each and all(each):
            overturning.update(*each)
        if overturning:
            found[OVERTURNED] = overturning
        taking = set(self.naming(point, record_points.TAKES_UP_KEY))
        if taking:
            found[TAKEN_UP] = taking
        return tuple(
            Ending(by, tuple(sorted(found[by], key=record_order))) for by in ENDINGS if by in found
        )

    def unsettled_for(self, key: str, point_id: str) -> tuple[str, ...]:
        """The unsettled records whether point `point_id` of the record `key` is ended
        turns on, in `record_order` (ADR-112 point 4): none where a record that stands
        ends it, which settles it whatever they are, or where its record is proposed.

        - **Its record, where it is unsettled,** with the unsettled records its own
          standing turns on (`turns_on`).
        - **Else those that would end its record if they stood:** each that replaces
          it, where it is superseded and no record that stands replaces it; and each
          that names one of its points in `overturns`, where every live point is
          named by a record that stands or is unsettled.
        - **Those that name the point** in `overturns` or `takes-up`.

        A record whose status is out of shape is unsettled, and is among them too.
        """
        if self.statuses.get(key) == PROPOSED or self.ending(key, point_id):
            return ()
        found: set[str] = set()
        if self._unsettled(key):
            found.add(key)
            found.update(self.turns_on(key))
        else:
            if self.statuses.get(key) == SUPERSEDED:
                found.update(k for k in self.replaced_through.get(key, ()) if self._unsettled(k))
            each = self.overturning.get(key, ())
            if each and all(any(self.stands(k) or self._unsettled(k) for k in n) for n in each):
                found.update(k for namers in each for k in namers if self._unsettled(k))
        point = f"{key}#{point_id}"
        for name_field in (record_points.OVERTURNS_KEY, record_points.TAKES_UP_KEY):
            found.update(k for k in self.names.get((point, name_field), ()) if self._unsettled(k))
        return tuple(sorted(found, key=record_order))

    def _unsettled(self, key: str) -> bool:
        return self.of.get(key) is Stand.UNSETTLED


def standing(held: Iterable[Held]) -> Standing:
    """Whether each record a state holds stands, is unsettled or does not (ADR-112 point
    4). Where two records share a key, the first given is read, as the lookup of a
    record by its id reads the first."""
    records: dict[str, Held] = {}
    for record in held:
        records.setdefault(record.key, record)
    replacers = direct_replacers(Replacing.of(k, r.points.front_matter) for k, r in records.items())
    names: dict[tuple[str, str], list[str]] = {}
    for key, record in records.items():
        for name_field, point in record.points.names.others:
            named = record_points.split_named(point)
            if named is not None and named[0] != key:
                names.setdefault((point, name_field), []).append(key)
    live = {key: tuple(dict.fromkeys(p.id for p in r.points.points)) for key, r in records.items()}
    overturners = {
        key: [
            frozenset(names.get((f"{key}#{point_id}", record_points.OVERTURNS_KEY), ()))
            for point_id in ids
        ]
        for key, ids in live.items()
    }
    reach = {key: _reach(key, replacers) for key in records}

    def stands_given(assumed: frozenset[str]) -> frozenset[str]:
        """The records that stand where exactly `assumed` stand, for what their names end."""
        standing_now: set[str] = set()
        for key, record in records.items():
            status = record.status
            if status not in (ACCEPTED, SUPERSEDED):
                continue
            each = overturners[key]
            if each and all(namers & assumed for namers in each):
                continue  # overturned whole
            if status == SUPERSEDED and reach[key] & assumed:
                continue  # replaced
            standing_now.add(key)
        return frozenset(standing_now)

    settled: frozenset[str] = frozenset()
    while True:
        possible = stands_given(settled)
        then = stands_given(possible)
        if then == settled:
            break
        settled = then
    of: dict[str, Stand] = {}
    for key, record in records.items():
        if record.status not in STATUSES or (key in possible and key not in settled):
            of[key] = Stand.UNSETTLED
        else:
            of[key] = Stand.STANDS if key in settled else Stand.DOES_NOT
    depends = {
        key: frozenset[str]().union(*overturners[key], reach[key]) - {key} for key in records
    }
    return Standing(
        of,
        {k: tuple(v) for k, v in names.items()},
        depends,
        statuses={key: record.status for key, record in records.items()},
        replaced_through=reach,
        overturning={key: tuple(each) for key, each in overturners.items()},
    )


def _reach(key: str, replacers: Mapping[str, Sequence[str]]) -> frozenset[str]:
    """The records that replace `key` directly or through records that replace one
    another, any number of steps, `key` itself left out."""
    seen: set[str] = set()
    queue = list(replacers.get(key, ()))
    while queue:
        found = queue.pop()
        if found in seen or found == key:
            continue
        seen.add(found)
        queue.extend(replacers.get(found, ()))
    return frozenset(seen)


@dataclass(frozen=True)
class OutOfShape:
    """A field of a record that standing reads and finds out of shape: `field`, `None`
    for front matter that does not read, and `why`, a clause."""

    field: str | None
    why: str


def out_of_shape(points: RecordPoints) -> tuple[OutOfShape, ...]:
    """Each field of one record that standing reads and finds out of shape (ADR-112
    point 4): front matter that does not read, alone, since nothing else of it reads;
    else a status missing or out of `STATUSES`; `supersedes` or `superseded_by` naming
    no record's id; `retired-points` out of the specification's Schema; and an entry of
    `deferred-builds`, `overturns` or `takes-up`, or the field, out of ADR-112 point 2's
    shape. Each may hide a build, or a name that ends one or brings one back."""
    if points.front_matter_problem is not None:
        return (OutOfShape(None, f"its front matter does not read: {points.front_matter_problem}"),)
    front = points.front_matter
    found: list[OutOfShape] = []
    status = front.get("status")
    if status is None:
        found.append(OutOfShape("status", "it gives no status"))
    elif status not in STATUSES:
        why = f"its status {status!r} is none of accepted, superseded and proposed"
        found.append(OutOfShape("status", why))
    for key in (SUPERSEDES_KEY, SUPERSEDED_BY_KEY):
        why = _replacing_problem(key, front.get(key))
        if why is not None:
            found.append(OutOfShape(key, why))
    found += [OutOfShape(record_points.RETIRED_POINTS_KEY, why) for why in points.retired_problems]
    for problem in points.names.problems:
        if problem.field in _STANDING_NAMES:
            what = f"`{problem.field}`" if problem.entry is None else f"`{problem.entry}`"
            found.append(OutOfShape(problem.field, f"{what} {problem.why}"))
    return tuple(found)


def _replacing_problem(key: str, value: Any) -> str | None:
    """Why `supersedes` or `superseded_by` names no record's id, or `None` where it does,
    or is not written: one id, or a list of them."""
    if value is None:
        return None
    items: list[Any] = cast("list[Any]", value) if isinstance(value, list) else [value]
    wrong = [item for item in items if not isinstance(item, str) or not _RECORD_ID.match(item)]
    if not wrong:
        return None
    return f"`{key}` names no record's id in {', '.join(repr(item) for item in wrong)}"
