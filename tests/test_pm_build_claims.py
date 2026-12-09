"""The one reader of an issue's claims on deferred builds and its watch, and what it
asks the backbone — `_lib/build_claims`
([project-management:DEC-087-deferred-builds-claimed] points 1 to 3).

An issue claims a deferred build with a `Builds:` line in its `## Deferred builds`
section, and a watch issue states a build's start with a `Watches:` line there. The
reader reads them in that section alone, outside HTML comments, fenced code and code
spans. It asks `pkit decisions deferred-builds` which builds are owed and `pkit
friction marks` which points an artefact marks, and a point the backbone gives no
answer for is not shown built.

The backbone is answered by a fake runner the reader is handed, the argument lists
and the documents as the CLI reference states them.
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load

(build_claims, body_sections, default_branch) = load(
    "project-management", "build_claims", "body_sections", "default_branch"
)


def _body(*lines: str, head: str = "Feature: #5\n\n## What\n\nIt is.\n") -> str:
    return head + "\n## Deferred builds\n\n" + "\n".join(lines) + "\n"


# ---- the lines ----------------------------------------------------------------------


def test_a_builds_line_claims_the_point_it_opens_with() -> None:
    lines = build_claims.read(
        _body(
            "Builds: PRJ-012#4",
            "- Builds: billing:DEC-004#2, the cache's read path, not PRJ-001#1",
            "* builds: COR-076#D1.",
            "1. BUILDS : ADR-112#5",
        )
    )
    assert lines.points == ("PRJ-012#4", "billing:DEC-004#2", "COR-076#D1", "ADR-112#5")
    assert all(claim.why is None for claim in lines.claims)
    assert not lines.is_watch


def test_a_point_claimed_twice_is_one_point() -> None:
    lines = build_claims.read(_body("Builds: PRJ-012#4", "Builds: PRJ-012#4, again"))
    assert len(lines.claims) == 2
    assert lines.points == ("PRJ-012#4",)


@pytest.mark.parametrize(
    ("line", "said"),
    [
        ("Builds: DEC-004#2", "without its capability"),
        ("Builds: PRJ-012", "without one of its points"),
        ("Builds: billing:DEC-004", "without one of its points"),
        ("Builds:", "names no point"),
        ("Builds: the cache, later", "names no point in the form"),
        ("Builds: PRJ-012#4a", "names no point in the form"),
        ("Builds: billing:DEC-004-slug#2", "names no point in the form"),
        ("Builds: `PRJ-012#4`", "names no point"),
    ],
)
def test_a_line_whose_first_words_are_no_point_says_why(line: str, said: str) -> None:
    [claim] = build_claims.read(_body(line)).claims
    assert claim.point is None
    assert claim.why is not None and said in claim.why


def test_a_watches_line_gives_its_start_as_written() -> None:
    lines = build_claims.read(
        _body("Watches: once measurements show the same reads repeating", "- Watches:")
    )
    assert lines.is_watch
    assert [watch.start for watch in lines.watches] == [
        "once measurements show the same reads repeating",
        "",
    ]
    assert lines.claims == ()


@pytest.mark.parametrize("marker", ["", "- ", "* ", "1. "], ids=["plain", "-", "*", "1."])
def test_a_line_reads_the_same_written_plain_or_typed_with_a_list_marker(marker: str) -> None:
    claim = build_claims.read(_body(f"{marker}Builds: PRJ-012#4, the cache's read path"))
    assert claim.points == ("PRJ-012#4",)
    watch = build_claims.read(_body(f"{marker}Watches: once the reads repeat"))
    assert [line.start for line in watch.watches] == ["once the reads repeat"]


def test_lines_are_read_in_the_section_alone_and_outside_comments_fences_and_spans() -> None:
    body = (
        "Feature: #5\n\nBuilds: PRJ-001#1\n\n## What\n\nWatches: elsewhere\n\n"
        "## Deferred builds\n\n"
        "<!-- Builds: PRJ-002#1 -->\n"
        "<!--\nBuilds: PRJ-003#1\n-->\n"
        "```\nBuilds: PRJ-004#1\nWatches: fenced\n```\n"
        "`Watches: spanned`\n"
        "Some prose that says Builds: PRJ-005#1 mid-line.\n"
        "Builds: PRJ-006#1\n"
        "### A third-level heading stays inside\n\n"
        "Builds: PRJ-007#1\n\n"
        "## Acceptance criteria\n\nBuilds: PRJ-008#1\n"
    )
    lines = build_claims.read(body)
    assert lines.points == ("PRJ-006#1", "PRJ-007#1")
    assert lines.watches == ()


def test_the_provenance_footer_is_not_read() -> None:
    body = _body("Builds: PRJ-006#1") + (
        "\n<!-- pkit-provenance:start -->\n\n## Deferred builds\n\nBuilds: PRJ-009#1\n"
        "<!-- pkit-provenance:end -->\n"
    )
    assert build_claims.read(body).points == ("PRJ-006#1",)


def test_a_body_with_no_section_has_no_lines() -> None:
    lines = build_claims.read("Feature: #5\n\n## What\n\nBuilds: PRJ-001#1\n")
    assert not lines.any
    assert build_claims.read("").points == ()


def test_the_section_reader_gives_what_a_line_of_a_label_says() -> None:
    assert body_sections.value_of("- Builds:  PRJ-001#1, why ", label="Builds") == (
        "PRJ-001#1, why"
    )
    assert body_sections.value_of("Builds on PRJ-001#1", label="Builds") is None
    assert body_sections.value_of("Rebuilds: PRJ-001#1", label="Builds") is None


# ---- the backbone's answers ---------------------------------------------------------


class Backbone:
    """`pkit` as the reader runs it: each argument list recorded, each answered by the
    document, exit code and standard error the test gives."""

    def __init__(
        self, document: Any = None, *, code: int = 0, stderr: str = "", raw: str | None = None
    ) -> None:
        self.document = document
        self.code = code
        self.stderr = stderr
        self.raw = raw
        self.calls: list[list[str]] = []
        self.options: list[dict[str, Any]] = []

    def __call__(self, argv: Sequence[str], **options: Any) -> subprocess.CompletedProcess[str]:
        self.calls.append(list(argv))
        self.options.append(options)
        stdout = self.raw if self.raw is not None else json.dumps(self.document)
        return subprocess.CompletedProcess(list(argv), self.code, stdout, self.stderr)


def _build(key: str, *, owed: bool = True, status: str | None = "accepted") -> dict[str, Any]:
    record, _, point = key.rpartition("#")
    return {
        "record": record,
        "key": key,
        "path": f"records/{record}.md",
        "point": point,
        "start": "once the reads repeat",
        "status": status,
        "owed": owed,
        "ended": [],
        "notes": [],
    }


def _builds(*builds: Mapping[str, Any], whole: bool = True, unread=()) -> dict[str, Any]:
    return {"schema_version": 1, "whole": whole, "unread": list(unread), "builds": list(builds)}


def test_owed_reads_each_build_and_whether_the_state_owes_it() -> None:
    run = Backbone(_builds(_build("PRJ-012#4"), _build("billing:DEC-004#2", owed=False)))
    reading = build_claims.owed("abc123", cwd=Path("/repo"), run=run)
    assert run.calls == [["pkit", "decisions", "deferred-builds", "--json", "--at", "abc123"]]
    assert run.options[0]["cwd"] == "/repo"
    assert reading.problem is None and reading.whole
    built = reading.build("PRJ-012#4")
    assert built is not None and built.owed and built.start == "once the reads repeat"
    later = reading.build("billing:DEC-004#2")
    assert later is not None and not later.owed
    assert reading.build("PRJ-099#1") is None


def test_owed_reads_the_working_tree_without_a_commit() -> None:
    run = Backbone(_builds())
    build_claims.owed(run=run)
    assert run.calls == [["pkit", "decisions", "deferred-builds", "--json"]]


def test_an_answer_that_is_not_whole_names_the_files() -> None:
    unread = [{"path": "records/PRJ-020.md", "field": None, "why": "does not parse"}]
    reading = build_claims.owed(run=Backbone(_builds(whole=False, unread=unread)))
    assert not reading.whole
    assert reading.unread == ("records/PRJ-020.md",)


@pytest.mark.parametrize(
    ("backbone", "said"),
    [
        (Backbone(code=1, stderr="error: no such commit\n"), "exited 1: error: no such commit"),
        (Backbone(code=2, stderr="Error: No such command 'deferred-builds'."), "predates it"),
        (Backbone(raw="not json"), "not JSON"),
        (Backbone({"schema_version": 2, "whole": True, "unread": [], "builds": []}), "version 1"),
        (Backbone({"schema_version": 1, "unread": [], "builds": []}), "`whole` is missing"),
        (
            Backbone(_builds({"key": "PRJ-1#1", "record": "PRJ-1", "point": "1", "owed": True})),
            "`builds[0].start` is missing",
        ),
    ],
)
def test_owed_gives_no_answer_where_the_backbone_gives_none(backbone, said: str) -> None:
    reading = build_claims.owed(run=backbone)
    assert reading.builds == ()
    assert reading.problem is not None and said in reading.problem


def test_owed_on_the_default_branch_reads_at_its_commit(monkeypatch) -> None:
    branch = default_branch.Branch(
        name="main", declared=True, ref="origin/main", commit="f00d", problem=None
    )
    base = default_branch.Base(ref="origin/main", tip="f00d", fork=None, problem=None)
    monkeypatch.setattr(default_branch, "read", lambda **_k: default_branch.Reading(branch, base))
    run = Backbone(_builds(_build("PRJ-012#4")))
    reading = build_claims.owed_on_default_branch(Path("/repo"), run=run)
    assert run.calls[0][-2:] == ["--at", "f00d"]
    assert reading.build("PRJ-012#4") is not None
    # The reading with its commit, for a caller that asks the marks of the same state.
    assert build_claims.on_default_branch(Path("/repo"), run=run).commit == "f00d"


def test_a_default_branch_with_no_commit_yet_owes_none_and_names_no_commit(monkeypatch) -> None:
    branch = default_branch.Branch(
        name="main", declared=True, ref=None, commit=None, problem=None, unborn=True
    )
    base = default_branch.Base(ref="main", tip=None, fork=None, problem=None)
    monkeypatch.setattr(default_branch, "read", lambda **_k: default_branch.Reading(branch, base))
    run = Backbone(_builds())
    reading = build_claims.on_default_branch(Path("/repo"), run=run)
    assert (reading.owed.builds, reading.owed.problem, reading.commit) == ((), None, None)
    assert run.calls == []


def test_owed_on_a_default_branch_that_cannot_be_read_says_why(monkeypatch) -> None:
    def unanswered(**_k):
        raise default_branch.Unanswered("no backbone")

    monkeypatch.setattr(default_branch, "read", unanswered)
    reading = build_claims.owed_on_default_branch(Path("/repo"), run=Backbone(_builds()))
    assert reading.problem is not None and "no backbone" in reading.problem


def _point(point: str, verdict: str, *artefacts: str) -> dict[str, Any]:
    marks = [{"artefact": a, "path": f"{a}.md", "type": None, "anchors": {}} for a in artefacts]
    return {
        "point": point,
        "verdict": verdict,
        "marks": marks,
        "whole_marks": [],
        "not_counted": [],
    }


def _marks(*points: Mapping[str, Any]) -> dict[str, Any]:
    return {"schema_version": 1, "unread": [], "points": list(points)}


def test_marks_shows_built_only_a_point_an_artefact_marks() -> None:
    run = Backbone(
        _marks(
            _point("PRJ-012#4", "marked", "docs/cache"),
            _point("PRJ-012#5", "not-marked"),
        )
    )
    shown = build_claims.marks(["PRJ-012#4", "PRJ-012#5", "PRJ-012#4"], "f00d", run=run)
    assert run.calls == [
        ["pkit", "friction", "marks", "--json", "--at", "f00d", "PRJ-012#4", "PRJ-012#5"]
    ]
    assert shown["PRJ-012#4"].built and shown["PRJ-012#4"].artefacts == ("docs/cache",)
    assert not shown["PRJ-012#5"].built and shown["PRJ-012#5"].answered


@pytest.mark.parametrize("verdict", ["cannot-tell", "maybe"])
def test_a_point_the_backbone_cannot_tell_is_not_shown_built(verdict: str) -> None:
    shown = build_claims.marks(["PRJ-012#4"], run=Backbone(_marks(_point("PRJ-012#4", verdict))))
    assert not shown["PRJ-012#4"].built
    assert not shown["PRJ-012#4"].answered and shown["PRJ-012#4"].why


@pytest.mark.parametrize(
    "backbone",
    [
        Backbone(code=1, stderr="error: the configuration cannot be read"),
        Backbone(raw=""),
        Backbone({"schema_version": 1, "unread": []}),
        Backbone(_marks({"point": "PRJ-012#4"})),
        Backbone(_marks()),
    ],
)
def test_a_point_given_no_answer_is_not_shown_built(backbone) -> None:
    shown = build_claims.marks(["PRJ-012#4", "COR-076#2"], run=backbone)
    assert set(shown) == {"PRJ-012#4", "COR-076#2"}
    assert all(not s.built and not s.answered and s.why for s in shown.values())


def test_a_run_that_cannot_start_is_no_answer() -> None:
    def missing(argv, **_options):
        raise FileNotFoundError("pkit")

    shown = build_claims.marks(["PRJ-012#4"], run=missing)
    assert not shown["PRJ-012#4"].built
    assert "not on PATH" in (shown["PRJ-012#4"].why or "")
    assert "not on PATH" in (build_claims.owed(run=missing).problem or "")


def test_no_point_asks_nothing() -> None:
    run = Backbone(_marks())
    assert build_claims.marks([], run=run) == {}
    assert run.calls == []
