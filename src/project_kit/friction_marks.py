"""Whether an artefact marks a point (COR-067 point 1; ADR-112 points 1 and 3).

The one judgement of an artefact's marks, beside artefact discovery and not
within it (ADR-057 point 2). Discovery reads each entry of an artefact's
`marks` as written (`Artefact.marks`); this module applies to them the shape
ADR-112 point 1 gives a mark, and the cases COR-067 point 1 fails one in, and
resolves the anchors a mark rests on through the home of a record's points
(`record_points.point_key`), so discovery reads no record's points.
Validation, the change check, the lookup of which artefacts mark a point
(`friction_marks_lookup`), and every later reader of marks call it, and no
other module judges a mark.

A mark **fails**, and marks nothing, where:

- its key is not in the one form a key takes (`record_points.is_point_key`):
  a record's id, `#` and the point's id, a capability's record without its
  slug, or a record's id alone for a record tracked whole;
- its value is no mapping of kinds to lists of texts;
- it names an anchor its artefact does not hold, matched by kind and value,
  or an anchor on a record;
- its artefact anchors neither the point it marks nor that point's record
  whole, an anchor written with a capability record's slug or without;
- its artefact is a record.

A mark that fails leaves the artefact's other marks standing. Its record's
status changes none of this (COR-067 point 1). Where a mark counts — whether
its artefact lies in a place and under no excluded path — is the caller's to
read from the artefact (`counts_for_marks`).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass

from project_kit.friction_discovery import Artefact, ArtefactKind, Mark
from project_kit.record_points import is_point_key, point_key, split_anchor

#: The kind of anchor a mark never names: it names what carries the point out, and a
#: record carries nothing out (COR-067 point 1).
RECORD_KIND = "record"


@dataclass(frozen=True)
class JudgedMark:
    """One mark of an artefact, judged (COR-067 point 1; ADR-112 point 1).

    - `key`: the point it marks, as written.
    - `anchors`: the anchors it names, by kind, as `Mark.anchors` reads them, `None`
      where its value is no mapping of kinds to lists of texts.
    - `fails`: why it fails, each a sentence, in the order this module tests them;
      empty where it holds.
    - `on_record`: the record its artefact's file is, where it is one, which fails
      it, else `None`; the lookup of which artefacts mark a point lists such a mark
      apart (`friction_marks_lookup`).
    """

    key: str
    anchors: Mapping[str, tuple[str, ...]] | None
    fails: tuple[str, ...] = ()
    on_record: str | None = None

    @property
    def holds(self) -> bool:
        """Whether it fails none of the checks, so it marks its point."""
        return not self.fails

    @property
    def record(self) -> str:
        """The record its key names, as written."""
        return split_anchor(self.key)[0]

    @property
    def point(self) -> str | None:
        """The point its key names, or `None` for a mark of a record whole."""
        return split_anchor(self.key)[1]


def counts_for_marks(artefact: Artefact) -> bool:
    """Whether an artefact counts for marks at the state it was read from (COR-050 point
    1): a place holds it, which every artefact discovery finds meets, and no excluded
    path covers it. A file the project receives by sync marks nothing either, as a
    synced copy is never walked (ADR-112 point 5)."""
    return not artefact.excluded and not artefact.received


def judge_marks(
    artefact: Artefact, record_named: Callable[[str], str | None]
) -> tuple[JudgedMark, ...]:
    """Each mark of `artefact`, in written order, judged by COR-067 point 1 and ADR-112
    point 1. `record_named` gives the record a file is, or `None` where it is none, as
    the change check reads it (`friction_check.record_naming`)."""
    marks = artefact.marks
    if not marks:
        return ()
    on_record = record_named(artefact.path) if artefact.kind is ArtefactKind.DOCUMENT else None
    anchored = frozenset(point_key(value) for value in artefact.anchors_of_kind(RECORD_KIND))
    return tuple(_judged(mark, artefact, anchored, on_record) for mark in marks)


def _judged(
    mark: Mark, artefact: Artefact, anchored: frozenset[str], on_record: str | None
) -> JudgedMark:
    fails: list[str] = []
    if not is_point_key(mark.key):
        fails.append(
            f"its key {mark.key!r} names no point in the form a mark's key takes: a "
            f"record's id, `#` and the point's id, such as `PRJ-002#3`, a capability's "
            f"record without its slug, such as `living-docs:DEC-001#2`, or a record's id "
            f"alone for a record tracked whole (ADR-112 point 1)"
        )
    if mark.anchors is None:
        fails.append(
            "its value is no mapping of kinds to lists of anchor values, in the layout of "
            "`anchors` (ADR-112 point 1)"
        )
    else:
        for kind, values in mark.anchors.items():
            if kind == RECORD_KIND:
                fails.append(
                    f"it names record anchors ({', '.join(map(repr, values))}): a mark names "
                    f"what carries its point out, never a record (COR-067 point 1)"
                )
                continue
            held = artefact.anchors_of_kind(kind)
            for value in values:
                if value not in held:
                    fails.append(
                        f"it names the {kind} anchor {value!r}, which the artefact does not "
                        f"hold (COR-067 point 1)"
                    )
    if is_point_key(mark.key) and not _anchors_point(mark.key, anchored):
        record, point = split_anchor(mark.key)
        what = f"point {point} of {record}" if point is not None else record
        fails.append(
            f"the artefact anchors neither {what} nor {record} whole, so a change to the "
            f"point would not ask whether the mark still holds (COR-067 point 1)"
        )
    if on_record is not None:
        fails.append(
            f"the artefact is the record {on_record}, and a record marks no point, since it "
            f"decides and carries nothing out (COR-067 point 1)"
        )
    return JudgedMark(key=mark.key, anchors=mark.anchors, fails=tuple(fails), on_record=on_record)


def _anchors_point(key: str, anchored: frozenset[str]) -> bool:
    """Whether the artefact's record anchors, read in a key's form, name the point `key`
    marks or its record whole (COR-067 point 1). A mark of a record whole needs an anchor
    on the record whole."""
    record, _point = split_anchor(key)
    return key in anchored or record in anchored
