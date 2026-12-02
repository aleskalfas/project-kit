"""Tests for marks and a record's names in friction (Task #3655; COR-050 point 1,
COR-067 points 1 and 2, ADR-112 points 1 and 3).

An artefact declares, in `marks` beside its anchors, each point of a record it
carries out, with those of its anchors that carry it out. Discovery reads the
marks and its reading document gives them; the one judgement of a mark
(`friction_marks`) fails one that names an anchor its artefact does not hold or
one on a record, one whose point its artefact does not anchor, one on a record,
and one out of shape, and validation reports each, warning of a mark of a point
that is not live and of a record's whole. The change check lists the marks a
change adds, removes or changes, and those of an artefact it asks or edits, for
the reviewer of marks, failing nothing. And a change to a record's names alone
asks nothing of an anchor on the record.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from project_kit import friction_check as fc
from project_kit import friction_discovery as fd
from project_kit import friction_repository as fr
from project_kit import friction_validate as fv
from project_kit.friction_check import record_naming
from project_kit.friction_marks import judge_marks
from project_kit.record_points import NAME_FIELDS, is_point_key, point_key
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.friction_documents import (
    ADR,
    ADR_OVERLAY,
    CONFIG,
    POINTED,
    POINTS,
    Timeline,
    friction_config,
    pointed_record,
)

GUIDE = "docs/guide.md"
CLI = "src/cli/**"
ENGINE = "src/core/**"
FK = fv.FrictionFindingKind


def marked(
    artefact_id: str,
    anchors: dict[str, list[str]],
    marks: Any,
    *,
    body: str = "Body.",
) -> str:
    """A document whose friction block holds `anchors` and `marks`, front matter as JSON."""
    front = {"id": artefact_id, "pkit": {"friction": {"anchors": anchors, "marks": marks}}}
    return f"---\n{json.dumps(front, indent=2)}\n---\n\n{body}\n"


def named_record(**names: Any) -> str:
    """`PRJ-900` as `pointed_record` writes it, its front matter holding `names` too."""
    text = pointed_record()
    _open, front, rest = text.split("---\n", 2)
    fields = json.loads(front) | names
    return f"---\n{json.dumps(fields, indent=2)}\n---\n{rest}"


def _mark_findings(result: fv.FrictionValidation) -> list[tuple[str, str, str]]:
    kinds = {FK.FAILING_MARK, FK.MARK_NOT_LIVE, FK.WHOLE_RECORD_MARK}
    return [(f.kind.value, f.severity.value, f.message) for f in result.findings if f.kind in kinds]


@pytest.fixture
def adopter(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    return make_adopter_repo()


# --- the form of a key ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "form"),
    [
        ("PRJ-002#3", True),
        ("COR-050#D1", True),
        ("ADR-112", True),
        ("living-docs:DEC-001#2", True),
        ("living-docs:DEC-001-living-docs-discipline#2", False),
        ("PRJ-002#", False),
        ("PRJ-002#3.1", False),
        ("docs/guide.md", False),
    ],
)
def test_a_key_takes_one_form(text: str, form: bool) -> None:
    assert is_point_key(text) is form


def test_an_anchor_with_a_capability_record_s_slug_reads_in_the_key_s_form() -> None:
    assert point_key("living-docs:DEC-001-living-docs-discipline#2") == "living-docs:DEC-001#2"
    assert point_key("living-docs:DEC-001-living-docs-discipline") == "living-docs:DEC-001"
    assert point_key("PRJ-002#3") == "PRJ-002#3"


# --- discovery and its reading document ---------------------------------------------------


def test_discovery_reads_marks_and_the_document_gives_them(adopter: AdopterRepo) -> None:
    adopter.write(
        {
            CONFIG: friction_config(),
            POINTED: pointed_record(),
            GUIDE: marked(
                "guide",
                {"path": [CLI], "record": ["PRJ-900#2"]},
                {"PRJ-900#2": {"path": [CLI]}, "PRJ-900#3": {}, "PRJ-900#1": ["no"]},
            ),
        }
    )
    (artefact,) = [a for a in fd.shared_discovery(adopter.root).artefacts if a.path == GUIDE]
    assert artefact.marks == (
        fd.Mark("PRJ-900#2", {"path": (CLI,)}),
        fd.Mark("PRJ-900#3", {}),
        fd.Mark("PRJ-900#1", None),
    )
    document = fd.artefacts_document(adopter.root)
    (entry,) = [a for a in document["artefacts"] if a["path"] == GUIDE]
    assert entry["marks"] == {"PRJ-900#2": {"path": [CLI]}, "PRJ-900#3": {}}


# --- validation ----------------------------------------------------------------------


def test_a_mark_on_an_anchored_point_or_record_holds(adopter: AdopterRepo) -> None:
    adopter.write(
        {
            CONFIG: friction_config(),
            POINTED: pointed_record(),
            GUIDE: marked(
                "guide",
                {"path": [CLI], "record": ["PRJ-900#2"]},
                {"PRJ-900#2": {"path": [CLI]}},
            ),
            "docs/whole.md": marked("whole", {"record": ["PRJ-900"]}, {"PRJ-900#3": {}}),
        }
    )
    result = fv.validate_friction(adopter.root)
    assert _mark_findings(result) == []
    assert result.errors == ()


@pytest.mark.parametrize(
    ("anchors", "marks", "reasons"),
    [
        pytest.param(
            {"path": [CLI], "record": ["PRJ-900#2"]},
            {"PRJ-900#2": {"path": [ENGINE]}},
            ["it names the path anchor 'src/core/**', which the artefact does not hold"],
            id="an-anchor-it-does-not-hold",
        ),
        pytest.param(
            {"record": ["PRJ-900#2"]},
            {"PRJ-900#2": {"record": ["PRJ-900#2"]}},
            ["it names record anchors ('PRJ-900#2'): a mark names what carries its point out"],
            id="a-record-anchor",
        ),
        pytest.param(
            {"path": [CLI], "record": ["PRJ-900#1"]},
            {"PRJ-900#2": {"path": [CLI]}},
            ["the artefact anchors neither point 2 of PRJ-900 nor PRJ-900 whole"],
            id="a-point-it-does-not-anchor",
        ),
        pytest.param(
            {"record": ["PRJ-900#2"]},
            {"PRJ-900": {}},
            ["the artefact anchors neither PRJ-900 nor PRJ-900 whole"],
            id="a-whole-record-anchored-only-on-a-point",
        ),
    ],
)
def test_a_mark_in_a_case_cor_067_fails_is_an_error_and_marks_nothing(
    adopter: AdopterRepo,
    anchors: dict[str, list[str]],
    marks: dict[str, Any],
    reasons: list[str],
) -> None:
    adopter.write(
        {
            CONFIG: friction_config(),
            POINTED: pointed_record(),
            GUIDE: marked("guide", anchors, marks),
        }
    )
    result = fv.validate_friction(adopter.root)
    found = _mark_findings(result)
    assert [(kind, severity) for kind, severity, _m in found] == [("failing-mark", "error")] * len(
        reasons
    )
    for (_kind, _severity, message), reason in zip(found, reasons, strict=True):
        assert reason in message
        assert "marks nothing" in message
    pointer = f"/pkit/friction/marks/{next(iter(marks))}"
    assert {f.pointer for f in result.findings if f.kind is FK.FAILING_MARK} == {pointer}


def test_a_mark_out_of_shape_fails_the_schema_and_the_judgement(adopter: AdopterRepo) -> None:
    adopter.write(
        {
            CONFIG: friction_config(),
            POINTED: pointed_record(),
            GUIDE: marked(
                "guide",
                {"path": [CLI], "record": ["PRJ-900"]},
                {"PRJ-900-pointed#2": {}, "PRJ-900#3": [CLI], "PRJ-900#1": {"path": [CLI]}},
            ),
        }
    )
    result = fv.validate_friction(adopter.root)
    malformed = {f.pointer for f in result.errors if f.kind is FK.MALFORMED_BLOCK}
    assert any(p.startswith("/pkit/friction/marks") for p in malformed), malformed
    failing = sorted({f.pointer for f in result.errors if f.kind is FK.FAILING_MARK})
    assert failing == ["/pkit/friction/marks/PRJ-900#3", "/pkit/friction/marks/PRJ-900-pointed#2"]
    (artefact,) = [a for a in result.discovery.artefacts if a.path == GUIDE]
    holding = [m.key for m in judge_marks(artefact, lambda _path: None) if m.holds]
    assert holding == ["PRJ-900#1"]  # one mark that fails leaves the others standing


def test_a_mark_on_a_record_fails(make_adopter_repo: MakeAdopterRepo) -> None:
    adopter = make_adopter_repo()
    adopter.write(
        {
            CONFIG: friction_config(),
            **ADR_OVERLAY,
            POINTED: pointed_record(),
            ADR: marked(
                "ADR-007",
                {"record": ["PRJ-900#2"]},
                {"PRJ-900#2": {}},
                body="## Decision\n\nOne.\n\n### 1. One\n\nOne.\n",
            ),
        }
    )
    result = fv.validate_friction(adopter.root)
    messages = [m for kind, _s, m in _mark_findings(result) if kind == "failing-mark"]
    assert len(messages) == 1
    assert "the artefact is the record ADR-007, and a record marks no point" in messages[0]
    assert record_naming(adopter.root, ADR) == "ADR-007"


def test_a_mark_of_a_point_that_is_not_live_or_of_a_whole_record_is_warned_of(
    adopter: AdopterRepo,
) -> None:
    adopter.write(
        {
            CONFIG: friction_config(),
            POINTED: pointed_record(),
            GUIDE: marked("guide", {"record": ["PRJ-900"]}, {"PRJ-900#9": {}, "PRJ-900": {}}),
        }
    )
    result = fv.validate_friction(adopter.root)
    found = _mark_findings(result)
    assert [(kind, severity) for kind, severity, _m in found] == [
        ("mark-not-live", "warning"),
        ("whole-record-mark", "warning"),
    ]
    assert "PRJ-900 holds no point 9" in found[0][2]
    assert "counts for each of its points until it is moved to them" in found[1][2]
    assert result.errors == ()


# --- the change check lists marks ---------------------------------------------------


@pytest.fixture
def timeline(committed_adopter: AdopterRepo) -> Timeline:
    return Timeline(committed_adopter)


ANCHORS = {"path": [CLI, ENGINE], "record": ["PRJ-900"]}


def _start(timeline: Timeline, files: dict[str, str], config: str | None = None) -> None:
    timeline.start({POINTED: pointed_record(), **files}, config=config)
    timeline.adopter.checkout("feature", create=True)


def _listed(timeline: Timeline) -> list[tuple[str, str, str, Any, Any]]:
    result = fc.run_change_check(timeline.adopter.root, "main")
    return [
        (m.location, m.point, m.change.value, m.anchors, m.before)
        for m in result.marks
        if not m.location.startswith(".pkit/")
    ]


def test_the_change_check_lists_marks_added_removed_and_changed(timeline: Timeline) -> None:
    _start(
        timeline,
        {
            GUIDE: marked(
                "guide", ANCHORS, {"PRJ-900#1": {"path": [CLI]}, "PRJ-900#2": {}, "PRJ-900#3": {}}
            )
        },
    )
    timeline.commit(
        "mark",
        {
            GUIDE: marked(
                "guide",
                ANCHORS,
                {"PRJ-900#1": {"path": [ENGINE]}, "PRJ-900#2": {}, "PRJ-900#D1": {}},
            )
        },
    )
    assert _listed(timeline) == [
        (GUIDE, "PRJ-900#1", "changed", {"path": (ENGINE,)}, {"path": (CLI,)}),
        (GUIDE, "PRJ-900#D1", "added", {}, None),
        (GUIDE, "PRJ-900#3", "removed", None, {}),
    ]


def test_a_mark_change_fails_nothing(timeline: Timeline) -> None:
    _start(timeline, {GUIDE: marked("guide", ANCHORS, {"PRJ-900#1": {}})})
    timeline.commit("mark", {GUIDE: marked("guide", ANCHORS, {"PRJ-900#2": {"path": [CLI]}})})
    result = fc.run_change_check(timeline.adopter.root, "main")
    assert [f for f in result.findings if f.location == GUIDE] == []
    document = json.loads(fc.render_json(result))
    listed = [m for m in document["marks"] if m["location"] == GUIDE]
    assert listed == [
        {
            "artefact": "guide",
            "location": GUIDE,
            "point": "PRJ-900#2",
            "change": "added",
            "anchors": {"path": [CLI]},
            "before": None,
            "fails": [],
        },
        {
            "artefact": "guide",
            "location": GUIDE,
            "point": "PRJ-900#1",
            "change": "removed",
            "anchors": None,
            "before": {},
            "fails": [],
        },
    ]
    human = fc.render_human(result)
    assert "Marks in this change" in human
    assert f"{GUIDE} marks PRJ-900#2: added, through {CLI}" in human
    assert f"{GUIDE} marks PRJ-900#1: removed" in human


def test_a_change_that_leaves_the_marks_lists_none(timeline: Timeline) -> None:
    _start(timeline, {GUIDE: marked("guide", ANCHORS, {"PRJ-900#1": {}})})
    timeline.commit("elsewhere", {"src/unrelated.txt": "x\n"})
    assert _listed(timeline) == []
    assert "Marks in this change" not in fc.render_human(
        fc.run_change_check(timeline.adopter.root, "main")
    )


def test_the_marks_of_an_artefact_the_change_edits_or_asks_are_listed_unchanged(
    timeline: Timeline,
) -> None:
    _start(
        timeline,
        {
            GUIDE: marked("guide", ANCHORS, {"PRJ-900#1": {"path": [CLI]}}),
            "docs/other.md": marked("other", {"path": [ENGINE]}, {}),
        },
    )
    timeline.commit(
        "edit and change the engine",
        {
            GUIDE: marked("guide", ANCHORS, {"PRJ-900#1": {"path": [CLI]}}, body="Rewritten."),
            "src/core/engine.py": "ENGINE = 2\n",
        },
    )
    assert _listed(timeline) == [
        (GUIDE, "PRJ-900#1", "unchanged", {"path": (CLI,)}, {"path": (CLI,)}),
    ]


def test_an_artefact_asked_an_answer_lists_its_marks(timeline: Timeline) -> None:
    _start(timeline, {GUIDE: marked("guide", ANCHORS, {"PRJ-900#1": {"path": [CLI]}})})
    timeline.commit("change the engine", {"src/core/engine.py": "ENGINE = 2\n"})
    assert _listed(timeline) == [
        (GUIDE, "PRJ-900#1", "unchanged", {"path": (CLI,)}, {"path": (CLI,)}),
    ]


def test_an_artefact_added_brings_its_marks_and_one_removed_takes_them(
    timeline: Timeline,
) -> None:
    _start(timeline, {GUIDE: marked("guide", ANCHORS, {"PRJ-900#1": {}}, body=_words(1))})
    timeline.commit(
        "swap",
        {
            GUIDE: None,
            "docs/new.md": marked("new", ANCHORS, {"PRJ-900#2": {"path": [CLI]}}, body=_words(2)),
        },
    )
    assert _listed(timeline) == [
        ("docs/new.md", "PRJ-900#2", "added", {"path": (CLI,)}, None),
        (GUIDE, "PRJ-900#1", "removed", None, {}),
    ]


def test_a_moved_artefact_is_the_one_artefact_and_keeps_its_marks(timeline: Timeline) -> None:
    """A move the pairing follows adds and removes no mark. It asks the artefact a
    revalidation (COR-050 point 3), so its marks are listed, unchanged."""
    _start(timeline, {GUIDE: marked("guide", ANCHORS, {"PRJ-900#1": {}})})
    timeline.rename(GUIDE, "docs/moved.md")
    assert _listed(timeline) == [("docs/moved.md", "PRJ-900#1", "unchanged", {}, {})]


def _words(seed: int) -> str:
    """A body of its own, so git pairs no two documents as a rename."""
    return " ".join(f"word{seed}x{n}" for n in range(60))


def test_an_artefact_the_change_excludes_takes_its_marks_and_carries_its_failures(
    timeline: Timeline,
) -> None:
    _start(
        timeline,
        {
            GUIDE: marked("guide", ANCHORS, {"PRJ-900#1": {}}),
            "docs/held.md": marked("held", {"path": [CLI]}, {}),
        },
    )
    timeline.commit(
        "exclude the guide, mark without an anchor",
        {
            CONFIG: friction_config(exclude=[GUIDE]),
            "docs/held.md": marked("held", {"path": [CLI]}, {"PRJ-900#2": {}}),
        },
    )
    result = fc.run_change_check(timeline.adopter.root, "main")
    listed = [
        (m.location, m.point, m.change.value, bool(m.fails))
        for m in result.marks
        if not m.location.startswith(".pkit/")
    ]
    assert listed == [
        (GUIDE, "PRJ-900#1", "removed", False),
        ("docs/held.md", "PRJ-900#2", "added", True),
    ]


# --- a record's names ----------------------------------------------------------------


def test_the_names_are_the_four_fields_adr_112_gives() -> None:
    assert NAME_FIELDS == ("nothing-to-carry-out", "deferred-builds", "overturns", "takes-up")


@pytest.mark.parametrize(
    "anchors",
    [
        pytest.param({"record": ["PRJ-900"]}, id="whole"),
        pytest.param({"record": ["PRJ-900#2"]}, id="point"),
    ],
)
def test_a_change_to_a_record_s_names_alone_asks_nothing_of_an_anchor_on_it(
    timeline: Timeline, anchors: dict[str, list[str]]
) -> None:
    timeline.start({POINTED: pointed_record(), GUIDE: marked("guide", anchors, {})})
    timeline.adopter.checkout("feature", create=True)
    timeline.commit(
        "name the record's points",
        {
            POINTED: named_record(
                **{
                    "nothing-to-carry-out": {"1": "It decides a principle no artefact carries."},
                    "deferred-builds": {"2": "once measurements show the same reads repeating"},
                    "overturns": ["PRJ-901#4"],
                    "takes-up": ["PRJ-902#7"],
                }
            )
        },
    )
    result = fc.run_change_check(timeline.adopter.root, "main")
    assert [f for f in result.findings if f.location == GUIDE] == []
    repository = fr.run_repository_check(timeline.adopter.root)
    assert [f for f in repository.findings if f.kind is fr.RepositoryFindingKind.STALE] == []


def test_a_change_to_another_field_still_asks_a_whole_anchor(timeline: Timeline) -> None:
    timeline.start({POINTED: pointed_record(), GUIDE: marked("guide", {"record": ["PRJ-900"]}, {})})
    timeline.adopter.checkout("feature", create=True)
    timeline.commit("retitle", {POINTED: named_record(date="2026-12-01")})
    result = fc.run_change_check(timeline.adopter.root, "main")
    asked = [(f.kind.value, f.anchor) for f in result.findings if f.location == GUIDE]
    assert asked == [("friction", fd.Anchor("record", "PRJ-900"))]


def test_points_are_unchanged_by_the_names(adopter: AdopterRepo) -> None:
    """The names sit beside the points, so the record's points read as before."""
    assert [pid for pid, _name, _text in POINTS] == ["1", "2", "3"]
    assert named_record(overturns=["PRJ-901#4"]).count("### ") == len(POINTS)
