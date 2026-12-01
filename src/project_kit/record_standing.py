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

A record never ends a point of its own by naming it, so a name of the record
itself counts for nothing here.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Any, cast

from project_kit import record_points
from project_kit.record_points import RecordPoints

#: The statuses a record may have; any other is out of shape (ADR-112 point 4).
ACCEPTED = "accepted"
SUPERSEDED = "superseded"
PROPOSED = "proposed"
STATUSES = frozenset({ACCEPTED, SUPERSEDED, PROPOSED})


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
class Standing:
    """Each record's standing at one state, and what the names of those that stand end.

    - `of`: each record's key with its `Stand`.
    - `names`: for each point, as `PRJ-001#4`, and each of `overturns` and
      `takes-up`, the records that name it so, its own record left out.
    - `depends`: for each record, the records whose standing its own turns on: those
      that name one of its points in `overturns`, and those that replace it, directly
      or through steps.
    """

    of: Mapping[str, Stand]
    names: Mapping[tuple[str, str], tuple[str, ...]]
    depends: Mapping[str, frozenset[str]]

    def stands(self, key: str) -> bool:
        return self.of.get(key) is Stand.STANDS

    def naming(self, point: str, field: str) -> tuple[str, ...]:
        """The records that stand and name `point` in `field`: what ends it while they
        stand (COR-067 point 2, COR-076 point 4)."""
        return tuple(key for key in self.names.get((point, field), ()) if self.stands(key))

    def turns_on(self, key: str) -> tuple[str, ...]:
        """The unsettled records the standing of `key` turns on, sorted."""
        return tuple(
            sorted(k for k in self.depends.get(key, ()) if self.of.get(k) is Stand.UNSETTLED)
        )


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
    return Standing(of, {k: tuple(v) for k, v in names.items()}, depends)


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
