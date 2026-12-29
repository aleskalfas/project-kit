"""`pkit friction marks`: which artefacts mark a point at a state, or that it cannot tell
(Task #3656; COR-076 point 5, ADR-112 points 5 and 6).

A mark counts for a point where it is keyed by the point, on an artefact a place
walks under no excluded path, whose file is no decision record, and the one
judgement of a mark does not fail it. A mark of the point's record whole is listed
apart and never makes the point marked. Where no mark counts, the verdict is
`cannot-tell` if some file a place matches could not be read, else `not-marked`.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from click.testing import CliRunner, Result

from project_kit import friction_marks_lookup as lookup
from project_kit.cli import main
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.friction_documents import (
    ADR,
    ADR_OVERLAY,
    CONFIG,
    POINTED,
    friction_config,
    pointed_record,
)
from tests.test_friction_marks import marked

GUIDE = "docs/guide.md"
CLI = "src/cli/**"


@pytest.fixture
def adopter(make_adopter_repo: MakeAdopterRepo, monkeypatch: pytest.MonkeyPatch) -> AdopterRepo:
    made = make_adopter_repo()
    monkeypatch.chdir(made.root)
    made.write({CONFIG: friction_config(), POINTED: pointed_record()})
    return made


def _run(*args: str) -> Result:
    return CliRunner().invoke(main, ["friction", "marks", *args])


def _document(*args: str) -> dict[str, Any]:
    result = _run("--json", *args)
    assert result.exit_code == 0, result.output
    return json.loads(result.output)


def _points(*args: str) -> dict[str, dict[str, Any]]:
    return {entry["point"]: entry for entry in _document(*args)["points"]}


# --- the verdict ---------------------------------------------------------------------------


def test_a_point_an_artefact_marks_is_marked_with_the_artefact_and_its_anchors(
    adopter: AdopterRepo,
) -> None:
    adopter.write(
        {
            GUIDE: marked(
                "guide", {"path": [CLI], "record": ["PRJ-900#2"]}, {"PRJ-900#2": {"path": [CLI]}}
            )
        }
    )

    document = _document("PRJ-900#2", "PRJ-900#3")

    assert document["schema_version"] == 1
    assert document["unread"] == []
    assert document["points"] == [
        {
            "point": "PRJ-900#2",
            "verdict": "marked",
            "marks": [
                {"artefact": "guide", "path": GUIDE, "type": None, "anchors": {"path": [CLI]}}
            ],
            "whole_marks": [],
            "not_counted": [],
        },
        {
            "point": "PRJ-900#3",
            "verdict": "not-marked",
            "marks": [],
            "whole_marks": [],
            "not_counted": [],
        },
    ]
    human = _run("PRJ-900#2", "PRJ-900#3")
    assert human.exit_code == 0
    assert f"PRJ-900#2: marked\n  marked by guide ({GUIDE})" in human.output
    assert "PRJ-900#3: not-marked" in human.output


def test_a_mark_whose_own_text_carries_the_point_out_marks_it(adopter: AdopterRepo) -> None:
    adopter.write({GUIDE: marked("guide", {"record": ["PRJ-900"]}, {"PRJ-900#3": {}})})

    entry = _points("PRJ-900#3")["PRJ-900#3"]

    assert entry["verdict"] == "marked"
    assert entry["marks"][0]["anchors"] == {}


def test_a_mark_of_the_record_whole_is_given_apart_and_marks_no_point(
    adopter: AdopterRepo,
) -> None:
    """A deferred build is built only once an artefact marks its point (COR-076 point 5),
    so a mark of its record whole never makes the point marked (ADR-112 point 5)."""
    adopter.write({GUIDE: marked("guide", {"record": ["PRJ-900"]}, {"PRJ-900": {}})})

    points = _points("PRJ-900#2", "PRJ-900")

    assert points["PRJ-900#2"]["verdict"] == "not-marked"
    assert [m["artefact"] for m in points["PRJ-900#2"]["whole_marks"]] == ["guide"]
    assert points["PRJ-900"]["verdict"] == "marked"
    assert points["PRJ-900"]["whole_marks"] == []


def test_points_are_answered_in_the_order_given(adopter: AdopterRepo) -> None:
    order = ["PRJ-900#3", "PRJ-900#1", "living-docs:DEC-001#2"]
    assert [entry["point"] for entry in _document(*order)["points"]] == order


# --- what does not count -----------------------------------------------------------------------


def test_a_mark_the_judgement_fails_does_not_count(adopter: AdopterRepo) -> None:
    adopter.write(
        {GUIDE: marked("guide", {"record": ["PRJ-900#1"]}, {"PRJ-900#2": {"path": [CLI]}})}
    )

    entry = _points("PRJ-900#2")["PRJ-900#2"]

    assert entry["verdict"] == "not-marked"
    assert entry["not_counted"] == [{"artefact": "guide", "path": GUIDE, "why": "fails-check"}]


def test_a_mark_under_an_excluded_path_does_not_count(
    make_adopter_repo: MakeAdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    adopter = make_adopter_repo()
    monkeypatch.chdir(adopter.root)
    adopter.write(
        {
            CONFIG: friction_config(exclude=["docs/old/**"]),
            POINTED: pointed_record(),
            "docs/old/guide.md": marked("old", {"record": ["PRJ-900#2"]}, {"PRJ-900#2": {}}),
        }
    )

    entry = _points("PRJ-900#2")["PRJ-900#2"]

    assert entry["verdict"] == "not-marked"
    assert entry["not_counted"] == [
        {"artefact": "old", "path": "docs/old/guide.md", "why": "excluded"}
    ]


def test_a_mark_on_a_decision_record_does_not_count(adopter: AdopterRepo) -> None:
    adopter.write(
        {
            **ADR_OVERLAY,
            ADR: marked(
                "ADR-007",
                {"record": ["PRJ-900#2"]},
                {"PRJ-900#2": {}},
                body="## Decision\n\nOne.\n\n### 1. One\n\nOne.\n",
            ),
        }
    )

    entry = _points("PRJ-900#2")["PRJ-900#2"]

    assert entry["verdict"] == "not-marked"
    assert entry["not_counted"] == [{"artefact": "ADR-007", "path": ADR, "why": "decision-record"}]


# --- cannot tell -------------------------------------------------------------------------------


def test_a_file_that_does_not_read_makes_a_point_no_mark_settles_cannot_tell(
    adopter: AdopterRepo,
) -> None:
    """That file could mark any point, so a point no mark settles cannot be told, which a
    caller reads as not shown built; a point a mark settles is still marked (COR-076 point
    5, ADR-112 point 5)."""
    adopter.write(
        {
            GUIDE: marked("guide", {"record": ["PRJ-900#2"]}, {"PRJ-900#2": {}}),
            "docs/broken.md": "---\ntitle: [unclosed\n---\n\nBody.\n",
        }
    )

    document = _document("PRJ-900#2", "PRJ-900#3")

    verdicts = {entry["point"]: entry["verdict"] for entry in document["points"]}
    assert verdicts == {"PRJ-900#2": "marked", "PRJ-900#3": "cannot-tell"}
    assert [entry["path"] for entry in document["unread"]] == ["docs/broken.md"]
    assert "may hold a mark" in _run("PRJ-900#3").output


# --- the state ---------------------------------------------------------------------------------


def test_at_a_commit_it_reads_that_commit_s_marks(adopter: AdopterRepo) -> None:
    adopter.commit(
        "state",
        {
            CONFIG: friction_config(),
            POINTED: pointed_record(),
            GUIDE: marked("guide", {"record": ["PRJ-900"]}, {"PRJ-900#2": {}}),
        },
    )
    committed = adopter.head()
    adopter.write({GUIDE: marked("guide", {"record": ["PRJ-900"]}, {})})

    assert _points("PRJ-900#2")["PRJ-900#2"]["verdict"] == "not-marked"
    assert _points("--at", committed, "PRJ-900#2")["PRJ-900#2"]["verdict"] == "marked"


def test_the_module_answers_as_the_command_does(adopter: AdopterRepo) -> None:
    adopter.write({GUIDE: marked("guide", {"record": ["PRJ-900"]}, {"PRJ-900#2": {}})})

    found = lookup.read(adopter.root, ["PRJ-900#2"])

    assert lookup.as_json(found) == _document("PRJ-900#2")


# --- exits ---------------------------------------------------------------------------------


@pytest.mark.parametrize("point", ["PRJ-900#", "docs/guide.md", "living-docs:DEC-001-slug#2"])
def test_a_point_in_no_form_a_key_takes_is_a_usage_error(adopter: AdopterRepo, point: str) -> None:
    result = _run(point)

    assert result.exit_code == 2
    assert "names no point" in result.output


def test_no_point_is_a_usage_error(adopter: AdopterRepo) -> None:
    assert _run().exit_code == 2


def test_a_revision_that_names_no_commit_exits_1_with_nothing_on_standard_output(
    adopter: AdopterRepo,
) -> None:
    result = _run("--at", "nowhere", "PRJ-900#2")

    assert result.exit_code == 1
    assert result.stdout == ""
    assert "--at 'nowhere' names no commit" in result.stderr


def test_a_configuration_that_does_not_read_exits_1_with_nothing_on_standard_output(
    adopter: AdopterRepo,
) -> None:
    adopter.write({CONFIG: "friction: [places\n"})

    result = _run("--json", "PRJ-900#2")

    assert result.exit_code == 1
    assert result.stdout == ""
    assert "the configuration .pkit/project/config.yaml" in result.stderr
