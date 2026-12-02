"""`pkit decisions deferred-builds`: the deferred builds of the project's own records at a
state, and whether each is owed (Task #3656; COR-076 point 4, ADR-112 points 4 and 6).

A build is owed where its record is not proposed and no record that stands ends it:
by replacing its record, overturning it or its record, or taking it up. A name ends
one only while its record stands, so a build comes back once the record that ended
it no longer stands. A record file that does not read, gives no id, or has a field
standing reads out of shape leaves the answer not whole, and is named.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner, Result

from project_kit import deferred_builds
from project_kit.cli import main
from tests.adopter_repo import GitRepo, MakeAdopterRepo
from tests.adr_folders import UNTOLD, leave_untold, name_adr_folder

PROJECT = ".pkit/decisions/project"
CACHE = "once measurements show the same reads repeating"


def _record(
    record_id: str,
    *,
    status: str = "accepted",
    points: tuple[str, ...] = ("1", "2"),
    extra: str = "",
) -> str:
    """A record with a point heading for each of `points`, and `extra` front matter."""
    decision = "".join(f"### {point}. Point {point}\n\nText of {point}.\n\n" for point in points)
    return (
        f"---\nid: {record_id}\ntitle: A record\nstatus: {status}\ndate: 2026-12-01\n"
        f"author: t\n{extra}---\n\n## Context\n\nWhy.\n\n## Decision\n\nWhat.\n\n{decision}"
        f"## Rationale\n\nBecause.\n"
    )


def _path(record_id: str) -> str:
    return f"{PROJECT}/{record_id}-a.md"


def _deferring(point: str = "2", start: str = CACHE) -> str:
    return f'deferred-builds:\n  "{point}": "{start}"\n'


def _naming(field: str, *points: str) -> str:
    return f"{field}:\n" + "".join(f'  - "{point}"\n' for point in points)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> GitRepo:
    """A repository on `main` with no commit yet, the command's working directory."""
    made = GitRepo.init(tmp_path / "work")
    monkeypatch.chdir(made.root)
    return made


def _write(repo: GitRepo, records: dict[str, str]) -> None:
    repo.write({_path(record_id): text for record_id, text in records.items()})


def _run(*args: str) -> Result:
    return CliRunner().invoke(main, ["decisions", "deferred-builds", *args])


def _document(*args: str) -> dict[str, Any]:
    result = _run("--json", *args)
    assert result.exit_code == 0, result.output
    return json.loads(result.output)


def _builds(*args: str) -> dict[str, dict[str, Any]]:
    """Each build of the document by its key."""
    return {build["key"]: build for build in _document(*args)["builds"]}


# --- what it lists ---------------------------------------------------------------------


def test_a_deferred_build_is_listed_with_its_record_point_and_start_and_is_owed(
    repo: GitRepo,
) -> None:
    _write(repo, {"PRJ-001": _record("PRJ-001", extra=_deferring())})

    document = _document()

    assert document == {
        "schema_version": 1,
        "whole": True,
        "unread": [],
        "builds": [
            {
                "record": "PRJ-001",
                "key": "PRJ-001#2",
                "path": _path("PRJ-001"),
                "point": "2",
                "start": CACHE,
                "status": "accepted",
                "owed": True,
                "ended": [],
                "notes": [],
            }
        ],
    }
    human = _run()
    assert human.exit_code == 0
    assert "1 deferred build(s) of the project's own records, 1 owed." in human.output
    assert f"PRJ-001#2  owed  ({_path('PRJ-001')})" in human.output
    assert f"starts {CACHE}" in human.output


def test_builds_are_listed_by_record_then_point_and_a_capability_s_by_its_key(
    repo: GitRepo,
) -> None:
    capability = ".pkit/capabilities/alpha/decisions/DEC-003-a.md"
    deferring = 'deferred-builds:\n  "10": "once a"\n  "2": "once b"\n'
    _write(repo, {"PRJ-002": _record("PRJ-002", points=("2", "10"), extra=deferring)})
    _write(repo, {"PRJ-001": _record("PRJ-001", extra=_deferring("1", "once c"))})
    repo.write({capability: _record("DEC-003", extra=_deferring("1", "once d"))})

    keys = [build["key"] for build in _document()["builds"]]

    assert keys == ["PRJ-001#1", "PRJ-002#2", "PRJ-002#10", "alpha:DEC-003#1"]
    assert _builds()["alpha:DEC-003#1"]["record"] == "alpha:DEC-003"


def test_a_build_of_a_proposed_record_is_not_owed_and_names_no_ending(repo: GitRepo) -> None:
    _write(repo, {"PRJ-001": _record("PRJ-001", status="proposed", extra=_deferring())})

    build = _builds()["PRJ-001#2"]

    assert (build["owed"], build["ended"], build["status"]) == (False, [], "proposed")
    assert "not owed: its record is proposed" in _run().output


# --- what ends a build -------------------------------------------------------------------


def test_a_build_taken_up_by_a_record_that_stands_is_not_owed(repo: GitRepo) -> None:
    _write(
        repo,
        {
            "PRJ-001": _record("PRJ-001", extra=_deferring()),
            "PRJ-002": _record("PRJ-002", extra=_naming("takes-up", "PRJ-001#2")),
        },
    )

    build = _builds()["PRJ-001#2"]

    assert build["owed"] is False
    assert build["ended"] == [{"by": "taken-up", "records": ["PRJ-002"]}]
    assert "not owed: taken up by PRJ-002" in _run().output


def test_a_build_is_owed_again_once_the_record_that_took_it_up_is_overturned_whole(
    repo: GitRepo,
) -> None:
    _write(
        repo,
        {
            "PRJ-001": _record("PRJ-001", extra=_deferring()),
            "PRJ-002": _record("PRJ-002", extra=_naming("takes-up", "PRJ-001#2")),
            "PRJ-003": _record("PRJ-003", extra=_naming("overturns", "PRJ-002#1", "PRJ-002#2")),
        },
    )

    build = _builds()["PRJ-001#2"]

    assert (build["owed"], build["ended"]) == (True, [])


def test_a_build_whose_point_is_overturned_is_not_owed_and_a_name_of_its_own_ends_nothing(
    repo: GitRepo,
) -> None:
    _write(
        repo,
        {
            "PRJ-001": _record("PRJ-001", extra=_deferring() + _naming("takes-up", "PRJ-001#2")),
            "PRJ-002": _record("PRJ-002", extra=_naming("overturns", "PRJ-001#2")),
        },
    )

    build = _builds()["PRJ-001#2"]

    assert build["ended"] == [{"by": "overturned", "records": ["PRJ-002"]}]


def test_a_build_of_a_record_overturned_whole_by_several_records_names_each(
    repo: GitRepo,
) -> None:
    _write(
        repo,
        {
            "PRJ-001": _record("PRJ-001", extra=_deferring()),
            "PRJ-002": _record("PRJ-002", extra=_naming("overturns", "PRJ-001#1")),
            "PRJ-003": _record("PRJ-003", extra=_naming("overturns", "PRJ-001#2")),
        },
    )

    build = _builds()["PRJ-001#2"]

    assert build["ended"] == [{"by": "overturned", "records": ["PRJ-002", "PRJ-003"]}]


def test_a_build_of_a_record_replaced_through_a_chain_names_the_record_that_stands(
    repo: GitRepo,
) -> None:
    """X is replaced by Y and Y by Z: X's build is ended by Z, which stands, and it is
    still ended once Z is overturned whole, since Y then stands again (ADR-112 point 4)."""
    _write(
        repo,
        {
            "PRJ-001": _record("PRJ-001", status="superseded", extra=_deferring()),
            "PRJ-002": _record("PRJ-002", status="superseded", extra="supersedes: PRJ-001\n"),
            "PRJ-003": _record("PRJ-003", extra="supersedes: PRJ-002\n"),
        },
    )
    assert _builds()["PRJ-001#2"]["ended"] == [{"by": "replaced", "records": ["PRJ-003"]}]

    _write(
        repo, {"PRJ-004": _record("PRJ-004", extra=_naming("overturns", "PRJ-003#1", "PRJ-003#2"))}
    )

    assert _builds()["PRJ-001#2"]["ended"] == [{"by": "replaced", "records": ["PRJ-002"]}]
    assert "not owed: its record replaced by PRJ-002" in _run().output


def test_a_superseded_record_no_record_that_stands_replaces_owes_its_builds(repo: GitRepo) -> None:
    _write(
        repo,
        {
            "PRJ-001": _record("PRJ-001", status="superseded", extra=_deferring()),
            "PRJ-002": _record("PRJ-002", status="proposed", extra="supersedes: PRJ-001\n"),
        },
    )

    assert _builds()["PRJ-001#2"]["owed"] is True


def test_the_tracking_key_is_not_read(repo: GitRepo) -> None:
    """A deferred build is owed whatever the key that turns tracking on says (COR-076
    point 4): no key of the backbone configuration changes the answer."""
    _write(repo, {"PRJ-001": _record("PRJ-001", extra=_deferring())})
    before = _document()
    repo.write({".pkit/project/config.yaml": "decisions:\n  track-debt-from: 2027-01-01\n"})

    assert _document() == before


# --- the notes ---------------------------------------------------------------------------


def test_a_name_on_a_point_that_is_not_live_keeps_the_build_owed_and_says_so(
    repo: GitRepo,
) -> None:
    _write(repo, {"PRJ-001": _record("PRJ-001", extra=_deferring("9"))})

    build = _builds()["PRJ-001#9"]

    assert (build["owed"], build["notes"]) == (True, ["not-live"])


def test_a_build_whose_answer_turns_on_an_unsettled_record_is_owed_and_says_so(
    repo: GitRepo,
) -> None:
    """Two records that overturn each other whole are unsettled: each owes its builds as
    though it stood (ADR-112 point 4)."""
    _write(
        repo,
        {
            "PRJ-001": _record(
                "PRJ-001", extra=_deferring() + _naming("overturns", "PRJ-002#1", "PRJ-002#2")
            ),
            "PRJ-002": _record("PRJ-002", extra=_naming("overturns", "PRJ-001#1", "PRJ-001#2")),
        },
    )

    build = _builds()["PRJ-001#2"]

    assert (build["owed"], build["ended"], build["notes"]) == (True, [], ["unsettled"])


def test_a_taker_whose_status_is_out_of_shape_ends_nothing_and_leaves_the_answer_not_whole(
    repo: GitRepo,
) -> None:
    _write(
        repo,
        {
            "PRJ-001": _record("PRJ-001", extra=_deferring()),
            "PRJ-002": _record("PRJ-002", status="draft", extra=_naming("takes-up", "PRJ-001#2")),
        },
    )

    document = _document()

    (build,) = document["builds"]
    assert (build["owed"], build["notes"]) == (True, ["out-of-shape"])
    assert document["whole"] is False
    assert document["unread"] == [
        {
            "path": _path("PRJ-002"),
            "field": "status",
            "why": "its status 'draft' is none of accepted, superseded and proposed",
        }
    ]


# --- whether the answer is whole ---------------------------------------------------------


def test_a_build_with_no_start_is_listed_and_leaves_the_answer_not_whole(repo: GitRepo) -> None:
    _write(repo, {"PRJ-001": _record("PRJ-001", extra='deferred-builds:\n  "2": ""\n')})

    document = _document()

    assert [(b["key"], b["start"], b["owed"]) for b in document["builds"]] == [
        ("PRJ-001#2", None, True)
    ]
    assert document["whole"] is False
    assert [(u["field"], u["why"]) for u in document["unread"]] == [
        ("deferred-builds", "`2` gives no sentence")
    ]
    assert "gives no start" in _run().output


@pytest.mark.parametrize(
    ("front", "field"),
    [
        pytest.param("id: PRJ-002\ntitle: [unclosed\n", None, id="front-matter-does-not-read"),
        pytest.param("id: PRJ-002\ntitle: t\ndate: 2026-12-01\n", "status", id="no-status"),
        pytest.param(
            "id: PRJ-002\ntitle: t\nstatus: superseded\nsupersedes: [1]\n",
            "supersedes",
            id="supersedes",
        ),
        pytest.param(
            "id: PRJ-002\ntitle: t\nstatus: accepted\noverturns: PRJ-001#2\n",
            "overturns",
            id="overturns",
        ),
        pytest.param(
            'id: PRJ-002\ntitle: t\nstatus: accepted\ntakes-up:\n  - "PRJ-001"\n',
            "takes-up",
            id="takes-up",
        ),
        pytest.param(
            'id: PRJ-002\ntitle: t\nstatus: accepted\nretired-points:\n  "x": []\n',
            "retired-points",
            id="retired-points",
        ),
        pytest.param("title: t\nstatus: accepted\n", "id", id="no-id"),
    ],
)
def test_a_record_with_a_field_standing_reads_out_of_shape_leaves_every_answer_not_whole(
    repo: GitRepo, front: str, field: str | None
) -> None:
    """Any such record, of the project's own or received by sync, may hide a build or a
    name that ends one, so the whole answer is not whole, and the file is named with its
    field (ADR-112 point 4)."""
    _write(repo, {"PRJ-001": _record("PRJ-001", extra=_deferring())})
    repo.write({_path("PRJ-002"): f"---\n{front}---\n\n## Decision\n\nWhat.\n"})

    document = _document()

    assert document["whole"] is False
    assert [(u["path"], u["field"]) for u in document["unread"]] == [(_path("PRJ-002"), field)]
    assert [b["key"] for b in document["builds"]] == ["PRJ-001#2"]
    assert "The answer is not whole" in _run().output


def test_a_record_file_that_is_no_text_is_named_and_leaves_the_answer_not_whole(
    repo: GitRepo,
) -> None:
    (repo.root / PROJECT).mkdir(parents=True)
    (repo.root / _path("PRJ-002")).write_bytes(b"\xff\xfe not text")

    document = _document()

    assert document["unread"] == [
        {"path": _path("PRJ-002"), "field": None, "why": "it is not UTF-8 text"}
    ]


# --- which records ----------------------------------------------------------------------


def test_a_record_received_by_sync_is_not_listed_and_its_names_still_end_a_build(
    make_adopter_repo: MakeAdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A synced record's claims are owed where it is kept, so its builds are not listed;
    a name means the same wherever its record is kept, so its names count (ADR-112 point
    4)."""
    adopter = make_adopter_repo()
    monkeypatch.chdir(adopter.root)
    core = ".pkit/decisions/core/COR-900-a.md"
    adopter.write(
        {
            core: _record(
                "COR-900", extra=_deferring("1", "once x") + _naming("takes-up", "PRJ-001#2")
            ),
            _path("PRJ-001"): _record("PRJ-001", extra=_deferring()),
        }
    )

    builds = _builds()

    assert list(builds) == ["PRJ-001#2"]
    assert builds["PRJ-001#2"]["ended"] == [{"by": "taken-up", "records": ["COR-900"]}]


def test_at_a_commit_it_reads_that_commit_s_records(repo: GitRepo) -> None:
    repo.commit("records", {_path("PRJ-001"): _record("PRJ-001", extra=_deferring())})
    committed = repo.head()
    _write(repo, {"PRJ-002": _record("PRJ-002", extra=_naming("takes-up", "PRJ-001#2"))})

    assert _builds()["PRJ-001#2"]["owed"] is False
    assert _builds("--at", committed)["PRJ-001#2"]["owed"] is True


def test_the_module_answers_as_the_command_does(repo: GitRepo) -> None:
    _write(repo, {"PRJ-001": _record("PRJ-001", extra=_deferring())})

    found = deferred_builds.read(repo.root)

    assert deferred_builds.as_json(found) == _document()


# --- exits --------------------------------------------------------------------------------


def test_a_revision_that_names_no_commit_exits_1_with_nothing_on_standard_output(
    repo: GitRepo,
) -> None:
    repo.commit("records", {_path("PRJ-001"): _record("PRJ-001")})

    result = CliRunner().invoke(main, ["decisions", "deferred-builds", "--at", "nowhere"])

    assert result.exit_code == 1
    assert result.stdout == ""
    assert "--at 'nowhere' names no commit" in result.stderr


@pytest.mark.parametrize(("way", "location"), UNTOLD)
def test_an_adr_folder_that_cannot_be_told_gives_no_answer(
    repo: GitRepo, way: str, location: str
) -> None:
    """An answer would leave every ADR's builds out in silence, so none is given, and the
    refusal names why (ADR-110 point 1)."""
    name_adr_folder(repo.root)
    leave_untold(repo.root, way)

    result = _run("--json")

    assert result.exit_code == 1
    assert result.stdout == ""
    assert "cannot tell which folder holds the ADR records: " in result.stderr
    assert location in result.stderr


def test_an_adr_s_deferred_build_is_listed(repo: GitRepo) -> None:
    folder = name_adr_folder(repo.root)
    (folder / "ADR-007-a.md").write_text(_record("ADR-007", extra=_deferring()), encoding="utf-8")

    assert list(_builds()) == ["ADR-007#2"]
