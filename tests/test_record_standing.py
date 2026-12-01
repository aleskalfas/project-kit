"""A record's standing at a state, and the records that replace a record directly
(ADR-112 points 3 and 4; ADR-057 point 2).

A record stands where it is not overturned whole and it is accepted, or superseded
and not replaced. What the rules settle only by assuming it is unsettled. The
records that replace a record are read both ways, through any number of steps.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from project_kit import record_points, record_standing
from project_kit.record_standing import Held, Replacing, Stand
from tests.friction_documents import pointed_record


def _held(
    key: str,
    *,
    status: str = "accepted",
    points: tuple[str, ...] = ("1", "2"),
    extra: str = "",
) -> Held:
    """A record `key` with a point heading for each of `points` and `extra` front matter."""
    decision = "".join(f"### {point}. Point {point}\n\nText.\n\n" for point in points)
    text = (
        f"---\nid: {key.rpartition(':')[2]}\ntitle: t\nstatus: {status}\ndate: 2026-12-01\n"
        f"{extra}---\n\n## Decision\n\nWhat.\n\n{decision}"
    )
    return Held(key, record_points.read_points(text))


def _of(*held: Held) -> dict[str, Stand]:
    return dict(record_standing.standing(held).of)


def _overturns(*points: str) -> str:
    return "overturns:\n" + "".join(f'  - "{point}"\n' for point in points)


# --- the records that replace a record directly ------------------------------------------


def test_the_replacers_of_a_record_are_read_both_ways_each_once() -> None:
    found = record_standing.direct_replacers(
        [
            Replacing("PRJ-001", superseded_by=("PRJ-003",)),
            Replacing("PRJ-002", supersedes=("PRJ-001",)),
            Replacing("PRJ-003", supersedes=("PRJ-001",)),
        ]
    )
    assert found == {"PRJ-001": ("PRJ-003", "PRJ-002")}


def test_a_capabilitys_bare_id_is_read_within_its_capability() -> None:
    read = Replacing.of("alpha:DEC-002", {"supersedes": "DEC-001-old", "superseded_by": ["X"]})
    assert read == Replacing("alpha:DEC-002", ("alpha:DEC-001",), ("X",))
    assert record_standing.record_key("capability:alpha", "DEC-002") == "alpha:DEC-002"
    assert record_standing.record_key("adr", "ADR-112") == "ADR-112"


def test_the_lookup_from_a_path_and_standing_read_the_direct_replacers_alike(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Both take the records that replace one directly from the one reading of them
    (ADR-112 point 3): the lookup's successor of a superseded record is the record
    standing finds replacing it."""
    from project_kit import path_records

    calls: list[str] = []
    reading = record_standing.direct_replacers

    def counted(records: list[Replacing]) -> dict[str, tuple[str, ...]]:
        calls.append("direct_replacers")
        return reading(records)

    monkeypatch.setattr(record_standing, "direct_replacers", counted)
    folder = tmp_path / ".pkit" / "decisions" / "project"
    folder.mkdir(parents=True)
    old = pointed_record(status="superseded").replace("PRJ-900", "PRJ-001")
    new = (
        pointed_record()
        .replace("PRJ-900", "PRJ-002")
        .replace('"status": "accepted",', '"status": "accepted",\n  "supersedes": "PRJ-001",')
    )
    (folder / "PRJ-001-old.md").write_text(old, encoding="utf-8")
    (folder / "PRJ-002-new.md").write_text(new, encoding="utf-8")

    records = path_records._Records(tmp_path)  # pyright: ignore[reportPrivateUsage] -- the lookup under test
    found = records.named("PRJ-001")
    assert found is not None
    assert records.successors(found) == ["PRJ-002"]
    assert calls == ["direct_replacers"]
    held = [
        Held("PRJ-001", record_points.read_points(old)),
        Held("PRJ-002", record_points.read_points(new)),
    ]
    standing = record_standing.standing(held)
    assert calls == ["direct_replacers", "direct_replacers"]
    assert dict(standing.of) == {"PRJ-001": Stand.DOES_NOT, "PRJ-002": Stand.STANDS}


# --- standing ----------------------------------------------------------------------------


def test_an_accepted_record_stands_and_a_proposed_one_does_not() -> None:
    assert _of(_held("PRJ-001"), _held("PRJ-002", status="proposed")) == {
        "PRJ-001": Stand.STANDS,
        "PRJ-002": Stand.DOES_NOT,
    }


def test_a_record_overturned_whole_does_not_stand_and_one_overturned_in_part_does() -> None:
    whole = _held("PRJ-003", extra=_overturns("PRJ-001#1", "PRJ-001#2"))
    part = _held("PRJ-004", extra=_overturns("PRJ-002#1"))
    of = _of(_held("PRJ-001"), _held("PRJ-002"), whole, part)
    assert of["PRJ-001"] is Stand.DOES_NOT
    assert of["PRJ-002"] is Stand.STANDS


def test_several_records_overturn_one_whole_together_across_namespaces() -> None:
    of = _of(
        _held("alpha:DEC-001"),
        _held("PRJ-001", extra=_overturns("alpha:DEC-001#1")),
        _held("PRJ-002", extra=_overturns("alpha:DEC-001#2")),
    )
    assert of["alpha:DEC-001"] is Stand.DOES_NOT


def test_a_chain_of_replacements_is_followed_to_the_record_that_stands() -> None:
    """X is replaced by Y and Y by Z: X stays replaced while Z stands, and still does once
    Z is overturned whole, since Y then stands again (ADR-112 point 4)."""
    x = _held("PRJ-001", status="superseded")
    y = _held("PRJ-002", status="superseded", extra="supersedes: PRJ-001\n")
    z = _held("PRJ-003", extra="supersedes: PRJ-002\n")
    assert _of(x, y, z) == {
        "PRJ-001": Stand.DOES_NOT,
        "PRJ-002": Stand.DOES_NOT,
        "PRJ-003": Stand.STANDS,
    }
    overturning = _held("PRJ-004", extra=_overturns("PRJ-003#1", "PRJ-003#2"))
    assert _of(x, y, z, overturning) == {
        "PRJ-001": Stand.DOES_NOT,
        "PRJ-002": Stand.STANDS,
        "PRJ-003": Stand.DOES_NOT,
        "PRJ-004": Stand.STANDS,
    }


def test_a_superseded_record_no_record_replaces_stands() -> None:
    assert _of(_held("PRJ-001", status="superseded")) == {"PRJ-001": Stand.STANDS}


def test_two_records_that_overturn_each_other_whole_are_unsettled() -> None:
    a = _held("PRJ-001", extra=_overturns("PRJ-002#1", "PRJ-002#2"))
    b = _held("PRJ-002", extra=_overturns("PRJ-001#1", "PRJ-001#2"))
    standing = record_standing.standing([a, b])
    assert dict(standing.of) == {"PRJ-001": Stand.UNSETTLED, "PRJ-002": Stand.UNSETTLED}
    assert standing.turns_on("PRJ-001") == ("PRJ-002",)
    assert standing.naming("PRJ-001#1", "overturns") == ()


def test_a_loop_of_names_alone_unsettles_nothing() -> None:
    """A names point 1 of B and B names every point of A: B stands, since no record names
    its point 2, so A does not stand (ADR-112 point 4)."""
    a = _held("PRJ-001", extra=_overturns("PRJ-002#1"))
    b = _held("PRJ-002", extra=_overturns("PRJ-001#1", "PRJ-001#2"))
    assert _of(a, b) == {"PRJ-001": Stand.DOES_NOT, "PRJ-002": Stand.STANDS}


def test_a_status_out_of_shape_is_unsettled_and_ends_nothing() -> None:
    odd = _held("PRJ-002", status="draft", extra="takes-up:\n  - PRJ-001#1\n")
    standing = record_standing.standing([_held("PRJ-001"), odd])
    assert standing.of["PRJ-002"] is Stand.UNSETTLED
    assert standing.naming("PRJ-001#1", "takes-up") == ()


def test_a_name_ends_a_point_only_while_its_record_stands_and_never_its_own() -> None:
    taking = _held("PRJ-002", extra="takes-up:\n  - PRJ-001#1\n  - PRJ-002#2\n")
    standing = record_standing.standing([_held("PRJ-001"), taking])
    assert standing.naming("PRJ-001#1", "takes-up") == ("PRJ-002",)
    assert standing.naming("PRJ-002#2", "takes-up") == ()
    proposed = _held("PRJ-002", status="proposed", extra="takes-up:\n  - PRJ-001#1\n")
    assert (
        record_standing.standing([_held("PRJ-001"), proposed]).naming("PRJ-001#1", "takes-up") == ()
    )
