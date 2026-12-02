"""Which artefacts mark a point at a state, or that it cannot tell (COR-076 point 5;
ADR-112 points 5 and 6).

`pkit friction marks` prints it, so that a component asking whether a deferred
build is built reads the marks from the backbone, and never reads an artefact
itself (COR-076 point 4). It runs artefact discovery once at the state, and
judges each mark by the one judgement of a mark (`friction_marks`; ADR-057 point
2); it judges nothing of a mark itself.

- **What it takes:** points, each `PRJ-NNN#3` or `<capability>:DEC-NNN#2`, or a
  record's id alone for a record tracked whole (`record_points.is_point_key`).
- **What counts** for a point: each mark keyed by it as written, on an artefact
  the state's places walk, under no excluded path, whose file is no decision
  record, which the judgement does not fail. A synced copy is never walked, so it
  marks nothing.
- **A mark of the whole record,** for a point, counts apart, in `whole_marks`,
  and never makes the point's verdict marked: a deferred build is built only once
  an artefact marks its point (COR-076 point 5).
- **What does not count** is listed apart, with why: it fails the judgement, its
  artefact lies under an excluded path, or its artefact is a decision record.
- **The verdict:** `marked` where a mark counts; else `cannot-tell` where some
  file a place matches could not be read, since it may hold a mark; else
  `not-marked`. One file that does not read makes every point no mark settles
  cannot tell, which a caller reads as not shown built (COR-076 point 5).

It reads no friction state, so a stale mark still marks; no answer file; no
history; and of records only what resolves an artefact's anchors, never whether
a point is live or its record accepted.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from project_kit import friction_discovery
from project_kit.friction_check import record_naming
from project_kit.friction_discovery import Artefact, Discovery, RepositoryTree
from project_kit.friction_marks import JudgedMark, counts_for_marks, judge_marks
from project_kit.record_points import split_anchor

#: The version of the JSON document (`as_json`; ADR-112 point 6).
SCHEMA_VERSION = 1

#: A point's verdict (ADR-112 point 5).
MARKED = "marked"
NOT_MARKED = "not-marked"
CANNOT_TELL = "cannot-tell"

#: Why a mark keyed by a point does not count for it (ADR-112 point 5).
FAILS_CHECK = "fails-check"
EXCLUDED = "excluded"
DECISION_RECORD = "decision-record"


@dataclass(frozen=True)
class Marking:
    """A mark that counts: its artefact, as `pkit friction artefacts` names it by `id`,
    its file, the artefact's type, `None` where it has none, and the anchors the mark
    names, by kind."""

    artefact: str
    path: str
    type: str | None
    anchors: Mapping[str, tuple[str, ...]]


@dataclass(frozen=True)
class NotCounted:
    """A mark keyed by a point that does not count for it: its artefact, its file, and
    why, one of `FAILS_CHECK`, `EXCLUDED` and `DECISION_RECORD`."""

    artefact: str
    path: str
    why: str


@dataclass(frozen=True)
class PointMarks:
    """What marks one point: its verdict, the marks that count, those of its record
    whole, and those keyed by it that do not count."""

    point: str
    verdict: str
    marks: tuple[Marking, ...] = ()
    whole_marks: tuple[Marking, ...] = ()
    not_counted: tuple[NotCounted, ...] = ()


@dataclass(frozen=True)
class Lookup:
    """The answer for each point given, in the order given, and the files a place
    matches that could not be read, each `(path, why)`."""

    points: tuple[PointMarks, ...]
    unread: tuple[tuple[str, str], ...] = ()


def read(target_root: Path, points: Sequence[str], tree: RepositoryTree | None = None) -> Lookup:
    """Which artefacts mark each of `points` in the working tree, or at the state `tree`
    holds, from one run of artefact discovery there. The working tree's is the walk a
    validate run shares (`friction_discovery.shared_discovery`), so validation's warning
    of a point both marked and named reads the walk its other members read."""
    named: dict[str, str | None] = {}

    def record_named(path: str) -> str | None:
        if path not in named:
            named[path] = record_naming(target_root, path)
        return named[path]

    discovery = (
        friction_discovery.shared_discovery(target_root)
        if tree is None
        else friction_discovery.discover_artefacts(target_root, tree=tree)
    )
    return look_up(discovery, points, record_named)


def look_up(
    discovery: Discovery, points: Sequence[str], record_named: Callable[[str], str | None]
) -> Lookup:
    """Which artefacts mark each of `points` among those `discovery` found. `record_named`
    gives the record a file is, as the change check reads it (`friction_check.record_naming`)."""
    judged: list[tuple[Artefact, JudgedMark]] = [
        (artefact, mark)
        for artefact in discovery.artefacts
        if artefact.marks and not artefact.received
        for mark in judge_marks(artefact, record_named)
    ]
    unread = tuple((found.path, found.reason) for found in discovery.unreadable)
    return Lookup(tuple(_point(point, judged, discovery, bool(unread)) for point in points), unread)


def _point(
    point: str,
    judged: Sequence[tuple[Artefact, JudgedMark]],
    discovery: Discovery,
    unread: bool,
) -> PointMarks:
    record, point_id = split_anchor(point)
    marks: list[Marking] = []
    whole: list[Marking] = []
    not_counted: list[NotCounted] = []
    for artefact, mark in judged:
        if mark.key == point:
            why = _not_counted(artefact, mark)
            if why is None:
                marks.append(_marking(artefact, mark, discovery))
            else:
                not_counted.append(NotCounted(artefact.id, artefact.path, why))
        elif point_id is not None and mark.key == record and _not_counted(artefact, mark) is None:
            whole.append(_marking(artefact, mark, discovery))
    verdict = MARKED if marks else CANNOT_TELL if unread else NOT_MARKED
    return PointMarks(point, verdict, tuple(marks), tuple(whole), tuple(not_counted))


def _not_counted(artefact: Artefact, mark: JudgedMark) -> str | None:
    """Why a mark does not count, or `None` where it does: its artefact lies under an
    excluded path, its artefact is a decision record, or the judgement fails it."""
    if not counts_for_marks(artefact):
        return EXCLUDED
    if mark.on_record is not None:
        return DECISION_RECORD
    return None if mark.holds else FAILS_CHECK


def _marking(artefact: Artefact, mark: JudgedMark, discovery: Discovery) -> Marking:
    return Marking(
        artefact=artefact.id,
        path=artefact.path,
        type=discovery.types.of(artefact).type,
        anchors=mark.anchors or {},
    )


# --- output ---------------------------------------------------------------------------


def as_json(found: Lookup) -> dict[str, Any]:
    """The document `--json` prints (ADR-112 point 6)."""
    return {
        "schema_version": SCHEMA_VERSION,
        "unread": [{"path": path, "why": why} for path, why in found.unread],
        "points": [
            {
                "point": entry.point,
                "verdict": entry.verdict,
                "marks": [_marking_json(m) for m in entry.marks],
                "whole_marks": [_marking_json(m) for m in entry.whole_marks],
                "not_counted": [
                    {"artefact": n.artefact, "path": n.path, "why": n.why}
                    for n in entry.not_counted
                ],
            }
            for entry in found.points
        ],
    }


def _marking_json(marking: Marking) -> dict[str, Any]:
    return {
        "artefact": marking.artefact,
        "path": marking.path,
        "type": marking.type,
        "anchors": {kind: list(values) for kind, values in marking.anchors.items()},
    }


def render_json(document: Mapping[str, Any]) -> str:
    """The document as stable JSON: keys sorted, the same bytes for the same state."""
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def render_human(found: Lookup) -> str:
    """One line for each point with its verdict, then each mark under it, then the files
    that could not be read."""
    lines: list[str] = []
    for entry in found.points:
        lines.append(f"{entry.point}: {entry.verdict}")
        lines += [f"  marked by {m.artefact} ({m.path})" for m in entry.marks]
        lines += [
            f"  its record marked whole by {m.artefact} ({m.path})" for m in entry.whole_marks
        ]
        lines += [f"  not counted, {n.why}: {n.artefact} ({n.path})" for n in entry.not_counted]
    if found.unread:
        lines.append(
            f"{len(found.unread)} file(s) a place matches could not be read, and may hold a mark:"
        )
        lines += [f"  {path}: {why}" for path, why in found.unread]
    return "\n".join(lines) + "\n"
