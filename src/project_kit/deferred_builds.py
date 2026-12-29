"""The deferred builds of the project's own records at a state, and whether each is owed
(COR-076 point 4; ADR-112 points 4 and 6).

`pkit decisions deferred-builds` prints it, so that a component that reads the
project's issue tracker reads which builds are owed from the backbone, and never
reads a record itself (COR-076 point 4).

- **What it lists:** each name in `deferred-builds` of each record of the
  project's own at the state read, a record the project receives by sync left
  out, since its claims are owed where it is kept (`decisions_check_diff.own_records`).
- **For each,** its record, the point, its start as written, the record's status,
  whether the build is **owed** there, the records that end it where it is not,
  and notes on what its answer turns on.
- **Owed** is `record_standing`'s answer, the one computation of a record's
  standing: a build is owed where its record is not proposed and no record that
  stands ends it, by replacing its record, overturning it or its record, or taking
  it up (`Standing.ending`). Every record the state holds may end one, received by
  sync or not, and a name ends one only while its record stands.
- **The notes:** `not-live`, where the name keys no live point of its record,
  which keeps the build owed; `unsettled`, where the answer turns on a record
  whose standing the rules settle only by assuming it; and `out-of-shape`, where
  it turns on a record whose status is none of accepted, superseded and
  proposed, read as unsettled (`Standing.unsettled_for`).
- **Whether the answer is whole.** Each record file the state holds that could
  not be read, gives no id, or has a field standing reads out of shape
  (`record_standing.out_of_shape`) is named in `unread`, with the field. One such
  file anywhere makes the whole answer not whole, since a name can reach any
  build through a chain of standing (ADR-112 point 4).

It reads no tracking key, no mark and no issue tracker. The records a state holds,
and the files it cannot read, are the numbering check's reading of them
(`decisions_check_diff.state_records`), and the ADR folder and which files are
synced copies are the working tree's at any state (ADR-112 point 6).
"""

from __future__ import annotations

import json
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from project_kit import decisions, decisions_check_diff, record_points, record_standing
from project_kit.decisions_check_diff import Record, RecordsRead
from project_kit.record_standing import Ending, Held, Standing

#: The version of the JSON document (`as_json`; ADR-112 point 6).
SCHEMA_VERSION = 1

#: The notes an entry may carry, in the order it gives them (ADR-112 point 6).
NOT_LIVE = "not-live"
UNSETTLED = "unsettled"
OUT_OF_SHAPE = "out-of-shape"

#: Why a record file with no id is named: nothing keys its builds or its names.
_NO_ID = "it gives no id, so its builds and its names cannot be read"


@dataclass(frozen=True)
class Unread:
    """A record file whose builds or names may be hidden: its path, the field, `None` for
    a file or front matter that does not read, and why."""

    path: str
    field: str | None
    why: str


@dataclass(frozen=True)
class Build:
    """One deferred build at a state (ADR-112 points 4 and 6).

    - `record`: its record's id as a name writes it, such as `<capability>:DEC-NNN`.
    - `key`: the point as a mark's key names it, `<record>#<point>`.
    - `path`: its record's file.
    - `point`: the point's id as the name keys it.
    - `start`: its start as written, `None` where none is written.
    - `status`: the record's status as written, `None` where it gives none.
    - `owed`: whether the duty to claim it holds at the state.
    - `ended`: the records that stand and end it, by how, where it is not owed.
    - `notes`: from `NOT_LIVE`, `UNSETTLED` and `OUT_OF_SHAPE`.
    """

    record: str
    key: str
    path: str
    point: str
    start: str | None
    status: str | None
    owed: bool
    ended: tuple[Ending, ...] = ()
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Listing:
    """The deferred builds a state holds, and the record files that may hide one."""

    builds: tuple[Build, ...]
    unread: tuple[Unread, ...] = ()

    @property
    def whole(self) -> bool:
        """Whether every record file was read in full, so no build can be hidden."""
        return not self.unread


def read(target_root: Path, commit: str | None = None) -> Listing:
    """The deferred builds of the project's own records in the working tree, or in the
    commit `commit` read from git objects. Raises `decisions.AdrFolderUntold` where which
    folder holds the ADR records cannot be told, since every ADR would then be left out
    (ADR-110 point 1)."""
    untold = decisions.adr_folder_untold(target_root)
    if untold is not None:
        raise untold
    state = decisions_check_diff.state_records(target_root, commit)
    own = decisions_check_diff.own_records(target_root, state.records)
    return listing(state, own)


def listing(state: RecordsRead, own: Collection[str]) -> Listing:
    """The deferred builds of the records of `state` whose paths are in `own`, each read
    against the standing of every record `state` holds."""
    unread = [Unread(rel, None, why) for rel, why in state.unreadable.items()]
    held: list[Held] = []
    for rel, record in sorted(state.records.items()):
        shape = record_standing.out_of_shape(record.points)
        unread += [Unread(rel, found.field, found.why) for found in shape]
        if record.key is None:
            if not any(found.field is None for found in shape):
                unread.append(Unread(rel, "id", _NO_ID))
            continue
        held.append(Held(record.key, record.points))
    standing = record_standing.standing(held)
    builds = [
        _build(record, point_id, start, standing)
        for rel, record in state.records.items()
        if rel in own and record.key is not None
        for point_id, start in record.points.names.deferred_builds.items()
    ]
    return Listing(
        tuple(sorted(builds, key=_order)),
        tuple(sorted(unread, key=lambda u: (u.path, u.field or ""))),
    )


def _build(record: Record, point_id: str, start: str | None, standing: Standing) -> Build:
    assert record.key is not None
    written = record.points.front_matter.get("status")
    status = written if isinstance(written, str) else None
    proposed = status == record_standing.PROPOSED
    ended = standing.ending(record.key, point_id)
    notes: list[str] = []
    if not record.points.is_live(point_id):
        notes.append(NOT_LIVE)
    unsettled = [standing.statuses.get(k) for k in standing.unsettled_for(record.key, point_id)]
    if any(s in record_standing.STATUSES for s in unsettled):
        notes.append(UNSETTLED)
    if any(s not in record_standing.STATUSES for s in unsettled):
        notes.append(OUT_OF_SHAPE)
    return Build(
        record=record.key,
        key=f"{record.key}{record_points.POINT_MARK}{point_id}",
        path=record.rel,
        point=point_id,
        start=start,
        status=status,
        owed=not proposed and not ended,
        ended=ended,
        notes=tuple(notes),
    )


def _order(build: Build) -> tuple[tuple[str, int, str], tuple[str, int], str]:
    """A build's place: by its record, then by its point id, a number by its value and a
    label by its letters, then its number (ADR-112 point 2)."""
    series = record_points.id_series(build.point) or (build.point, 0)
    return (record_standing.record_order(build.record), series, build.path)


# --- output ---------------------------------------------------------------------------


def as_json(found: Listing) -> dict[str, Any]:
    """The document `--json` prints (ADR-112 point 6)."""
    return {
        "schema_version": SCHEMA_VERSION,
        "whole": found.whole,
        "unread": [{"path": u.path, "field": u.field, "why": u.why} for u in found.unread],
        "builds": [
            {
                "record": build.record,
                "key": build.key,
                "path": build.path,
                "point": build.point,
                "start": build.start,
                "status": build.status,
                "owed": build.owed,
                "ended": [{"by": e.by, "records": list(e.records)} for e in build.ended],
                "notes": list(build.notes),
            }
            for build in found.builds
        ],
    }


def render_json(document: Mapping[str, Any]) -> str:
    """The document as stable JSON: keys sorted, the same bytes for the same state."""
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def render_human(found: Listing) -> str:
    """One line for each build, whether it is owed and its start, then the files that
    leave the answer not whole."""
    owed = sum(1 for build in found.builds if build.owed)
    lines = [f"{len(found.builds)} deferred build(s) of the project's own records, {owed} owed."]
    for build in found.builds:
        lines.append(f"  {build.key}  {_standing_said(build)}  ({build.path})")
        lines.append(f"    starts {build.start}" if build.start else "    gives no start")
        if build.notes:
            lines.append(f"    notes: {', '.join(build.notes)}")
    if not found.whole:
        lines.append(
            f"The answer is not whole: {len(found.unread)} field(s) of record files could not "
            f"be read, and any of them may hide a build or a name that ends one."
        )
        lines += [
            f"  {u.path}" + (f" `{u.field}`" if u.field else "") + f": {u.why}"
            for u in found.unread
        ]
    return "\n".join(lines) + "\n"


def _standing_said(build: Build) -> str:
    """`owed`, `not owed: taken up by PRJ-004`, or `not owed: its record is proposed`."""
    if build.owed:
        return "owed"
    if not build.ended:
        return f"not owed: its record is {build.status}"
    said = {
        record_standing.REPLACED: "its record replaced by",
        record_standing.OVERTURNED: "overturned by",
        record_standing.TAKEN_UP: "taken up by",
    }
    return "not owed: " + "; ".join(
        f"{said.get(e.by, e.by)} {', '.join(e.records)}" for e in build.ended
    )
