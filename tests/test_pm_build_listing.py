"""The deferred builds the ladder of the work lists — `_lib/build_listing` and
`show-ladder` ([project-management:DEC-087-deferred-builds-claimed] point 6).

After its steps and before its legend, the ladder lists each deferred build owed that
no open issue claims, each closed as completed and not shown built, each claim that
names no deferred build, and each open watch issue with the claims that wait on it.
Nothing the backbone gives no answer for is shown built.

The issues are rows as the listing gives them; the default branch's deferred builds,
their marks and each claim's waits are what the listing is handed. The command's own
reading runs against `World` (`tests/pm_waits_world`) and a faked `pkit`.
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.in_process import CAPABILITIES, load
from tests.pm_waits_world import Issue, World

(
    build_listing,
    build_claims,
    claim_filing,
    ladder,
    waits,
    containment,
    axis_labels,
    default_branch,
    show_ladder,
) = load(
    "project-management",
    "build_listing",
    "build_claims",
    "claim_filing",
    "ladder",
    "waits",
    "containment",
    "axis_labels",
    "default_branch",
    "show-ladder.py",
)

ROOT = CAPABILITIES / "project-management"
ISSUE_TYPES = YAML(typ="safe").load((ROOT / "schemas" / "issue-types.yaml").read_text("utf-8"))
START = "once the reads repeat"
WATCH = f"## What\n\nWatches the start.\n\n## Deferred builds\n\nWatches: {START}\n"


def _claims(*lines: str) -> str:
    return "Feature: #5\n\n## What\n\nIt is.\n\n## Deferred builds\n\n" + "\n".join(lines) + "\n"


def _row(
    title: str, body: str, *, state: str = "OPEN", reason: str | None = None
) -> dict[str, Any]:
    return {"title": f"[Task] {title}", "body": body, "state": state, "stateReason": reason}


def _owed(*points: str, not_owed: Sequence[str] = (), proposed: Sequence[str] = ()) -> Any:
    def build(point: str, *, owed: bool, status: str) -> Any:
        record, _, number = point.partition("#")
        return build_claims.Build(point, record, number, START, status, owed)

    return build_claims.Owed(
        (
            *(build(p, owed=True, status="accepted") for p in points),
            *(build(p, owed=False, status="accepted") for p in not_owed),
            *(build(p, owed=False, status="proposed") for p in proposed),
        )
    )


class Marks:
    """The marks the listing is handed: each point asked recorded, each answered as
    the test gives, not marked where it gives nothing."""

    def __init__(self, **given: Any) -> None:
        self.given = given
        self.asked: list[list[str]] = []

    def __call__(self, points: Sequence[str]) -> dict[str, Any]:
        self.asked.append(list(points))
        return {p: self.given.get(p, build_claims.Shown(p, built=False)) for p in points}


def _waits(
    *, open_wait: Sequence[int] = (), watching: Mapping[int, Sequence[int]] | None = None
) -> Any:
    watched = dict(watching or {})

    def waits_of(number: int, body: str) -> Any:
        return claim_filing.ClaimWaits(number in open_wait, tuple(watched.get(number, ())), ())

    return waits_of


def _list(
    rows: Mapping[int, Mapping[str, Any]],
    owed: Any,
    *,
    marks: Marks | None = None,
    waits_of: Any = None,
) -> Any:
    return build_listing.read(
        rows,
        owed=owed,
        marks=marks or Marks(),
        waits_of=waits_of or _waits(),
        words=ladder.words_of,
    )


# ---- unclaimed ------------------------------------------------------------------------


def test_a_build_owed_that_no_issue_claims_is_unclaimed() -> None:
    listing = _list({}, _owed("PRJ-012#4"))
    [item] = listing.unclaimed
    assert (item.point, item.start, item.untold) == ("PRJ-012#4", START, None)
    assert listing.closed == ()
    assert listing.reasons == ()


def test_a_build_claimed_by_an_open_issue_is_not_listed() -> None:
    rows = {10: _row("Build the cache", _claims("Builds: PRJ-012#4"))}
    marks = Marks()
    listing = _list(rows, _owed("PRJ-012#4"), marks=marks)
    assert listing.unclaimed == () and listing.closed == ()
    assert marks.asked == []


def test_an_unclaimed_build_names_each_issue_that_claimed_it_and_how_it_closed() -> None:
    rows = {
        10: _row(
            "Cache the reads", _claims("Builds: PRJ-012#4"), state="CLOSED", reason="NOT_PLANNED"
        ),
        11: _row("Twice", _claims("Builds: PRJ-012#4"), state="CLOSED", reason="DUPLICATE"),
    }
    listing = _list(rows, _owed("PRJ-012#4"))
    [item] = listing.unclaimed
    assert [(c.number, c.closed) for c in item.dropped] == [
        (10, "not planned"),
        (11, "as a duplicate"),
    ]
    text = "\n".join(build_listing.render(listing))
    assert (
        "PRJ-012#4, start: once the reads repeat — claimed before by “Cache the reads”, "
        "closed not planned; “Twice”, closed as a duplicate"
    ) in text


def test_a_build_no_longer_owed_is_not_listed() -> None:
    listing = _list({}, _owed(not_owed=("PRJ-012#4",), proposed=("PRJ-012#5",)))
    assert listing.unclaimed == () and listing.closed == ()


def test_a_build_an_artefact_marks_is_not_listed() -> None:
    marks = Marks(**{"PRJ-012#4": build_claims.Shown("PRJ-012#4", built=True)})
    listing = _list({}, _owed("PRJ-012#4", "PRJ-012#5"), marks=marks)
    assert [item.point for item in listing.unclaimed] == ["PRJ-012#5"]
    assert marks.asked == [["PRJ-012#4", "PRJ-012#5"]]


# ---- closed as completed, not shown built ----------------------------------------------


def test_a_build_whose_claim_closed_as_completed_is_listed_apart_with_its_open_claims() -> None:
    rows = {
        10: _row("Build part", _claims("Builds: PRJ-012#4"), state="CLOSED", reason="COMPLETED"),
        11: _row("Build the rest", _claims("Builds: PRJ-012#4")),
        12: _row("Closed, no reason", _claims("Builds: PRJ-012#5"), state="CLOSED"),
    }
    listing = _list(rows, _owed("PRJ-012#4", "PRJ-012#5"))
    assert listing.unclaimed == ()
    first, second = listing.closed
    assert [c.number for c in first.completed] == [10]
    assert [c.number for c in first.open] == [11]
    assert [c.number for c in second.completed] == [12]
    text = "\n".join(build_listing.render(listing, numbers=True))
    assert (
        "PRJ-012#4, start: once the reads repeat — closed as completed by “Build part” (#10) "
        "— still claimed by “Build the rest” (#11)"
    ) in text


def test_a_closed_build_an_artefact_marks_leaves_the_list() -> None:
    rows = {10: _row("Built", _claims("Builds: PRJ-012#4"), state="CLOSED", reason="COMPLETED")}
    marks = Marks(**{"PRJ-012#4": build_claims.Shown("PRJ-012#4", built=True)})
    assert _list(rows, _owed("PRJ-012#4"), marks=marks).closed == ()


# ---- what the backbone does not answer -------------------------------------------------


def test_a_build_whose_mark_is_untold_is_listed_never_shown_built() -> None:
    untold = build_claims.Shown("PRJ-012#4", built=False, answered=False, why="pkit exited 1")
    rows = {10: _row("Built?", _claims("Builds: PRJ-012#4"), state="CLOSED", reason="COMPLETED")}
    listing = _list(rows, _owed("PRJ-012#4"), marks=Marks(**{"PRJ-012#4": untold}))
    [item] = listing.closed
    assert item.untold == "pkit exited 1"
    assert listing.reasons == (
        "whether an artefact marks PRJ-012#4 could not be told (pkit exited 1), so each is "
        "listed as not shown built",
    )
    assert "whether an artefact marks it could not be told: pkit exited 1" in "\n".join(
        build_listing.render(listing)
    )


def test_a_mark_the_answer_leaves_out_is_untold() -> None:
    def marks(points: Sequence[str]) -> dict[str, Any]:
        return {}

    listing = build_listing.read(
        {}, owed=_owed("PRJ-012#4"), marks=marks, waits_of=_waits(), words=ladder.words_of
    )
    [item] = listing.unclaimed
    assert item.untold is not None


def test_where_the_owed_builds_are_untold_none_is_listed_and_the_view_says_so() -> None:
    rows = {
        10: _row("Claims", _claims("Builds: PRJ-099#1")),
        30: _row("Watch the reads", WATCH),
    }
    listing = _list(rows, build_claims.Owed(problem="`pkit` is not on PATH"))
    assert listing.untold == "`pkit` is not on PATH"
    assert (listing.unclaimed, listing.closed, listing.stray) == ((), (), ())
    assert [w.watch.number for w in listing.watches] == [30]
    assert "`pkit` is not on PATH" in listing.reasons[0]
    text = "\n".join(build_listing.render(listing))
    assert "could not be told, so none is listed" in text
    assert "Nothing to list" not in text


def test_an_owed_answer_that_is_not_whole_says_so_and_leaves_a_stray_claim_untold() -> None:
    owed = build_claims.Owed(
        (build_claims.Build("PRJ-012#4", "PRJ-012", "4", START, "accepted", True),),
        whole=False,
        unread=("records/PRJ-020.md",),
    )
    rows = {10: _row("Claims", _claims("Builds: PRJ-020#1"))}
    listing = _list(rows, owed)
    [stray] = listing.stray
    assert stray.untold
    assert stray.why == "whether the default branch owes it could not be told"
    assert any("records/PRJ-020.md" in reason for reason in listing.reasons)


# ---- claims that name no deferred build ------------------------------------------------


def test_an_open_claim_of_a_point_not_owed_names_no_deferred_build() -> None:
    rows = {
        10: _row("Build lanes", _claims("Builds: PRJ-099#1")),
        11: _row("Build proposed", _claims("Builds: PRJ-012#5")),
        12: _row("Build owed", _claims("Builds: PRJ-012#4")),
        13: _row("Closed", _claims("Builds: PRJ-099#1"), state="CLOSED", reason="COMPLETED"),
    }
    listing = _list(rows, _owed("PRJ-012#4", proposed=("PRJ-012#5",)))
    assert [(s.claimant.number, s.why) for s in listing.stray] == [
        (10, "the default branch holds no such deferred build"),
        (11, "the default branch holds its record as proposed"),
    ]
    text = "\n".join(build_listing.render(listing))
    assert (
        "“Build lanes”: `Builds: PRJ-099#1` — the default branch holds no such deferred build"
    ) in text


def test_a_claim_whose_issue_has_an_open_wait_on_another_issue_is_left_out() -> None:
    rows = {
        10: _row("Waits on the proposal", _claims("Builds: PRJ-099#1")),
        11: _row("Waits on a watch only", _claims("Builds: PRJ-099#2")),
    }
    listing = _list(rows, _owed(), waits_of=_waits(open_wait=(10,), watching={11: (30,)}))
    assert [s.claimant.number for s in listing.stray] == [11]


def test_a_line_that_names_no_point_is_a_claim_of_none() -> None:
    rows = {10: _row("Bare", _claims("Builds: DEC-004#2"))}
    listing = _list(rows, _owed(), waits_of=_waits(open_wait=(10,)))
    [stray] = listing.stray
    assert stray.line == "Builds: DEC-004#2"
    assert "without its capability" in stray.why


# ---- watch issues ----------------------------------------------------------------------


def test_each_open_watch_issue_is_listed_with_the_claims_that_wait_on_it() -> None:
    rows = {
        10: _row("Build the cache", _claims("Builds: PRJ-012#4")),
        30: _row("Watch the reads", WATCH),
        31: _row("Watch nothing waits on", WATCH),
        32: _row("Watch closed", WATCH, state="CLOSED", reason="COMPLETED"),
    }
    listing = _list(rows, _owed("PRJ-012#4"), waits_of=_waits(watching={10: (30, 32)}))
    assert [(w.watch.number, w.starts, [c.number for c in w.claims]) for w in listing.watches] == [
        (30, (START,), [10]),
        (31, (START,), []),
    ]
    text = "\n".join(build_listing.render(listing))
    assert (
        "“Watch the reads”, watching for: once the reads repeat — waited on by “Build the cache”"
    ) in text
    assert "“Watch nothing waits on”, watching for: once the reads repeat — no open claim" in text


def test_a_claim_whose_waits_cannot_be_read_says_so() -> None:
    rows = {10: _row("Build the cache", _claims("Builds: PRJ-012#4"))}

    def waits_of(number: int, body: str) -> Any:
        return claim_filing.ClaimWaits(False, (), ("#40 (gh exited 1)",))

    listing = _list(rows, _owed("PRJ-012#4"), waits_of=waits_of)
    assert "#40 (gh exited 1)" in listing.reasons[0]


# ---- rendering ---------------------------------------------------------------------------


def test_a_listing_with_nothing_says_so() -> None:
    text = build_listing.render(_list({}, _owed()))
    assert text[0] == "Deferred builds, as the default branch holds them"
    assert text[1].startswith("  Nothing to list")


def test_the_groups_come_in_their_order() -> None:
    rows = {
        10: _row("Done", _claims("Builds: PRJ-012#5"), state="CLOSED", reason="COMPLETED"),
        11: _row("Stray", _claims("Builds: PRJ-099#1")),
        30: _row("Watch", WATCH),
    }
    text = "\n".join(build_listing.render(_list(rows, _owed("PRJ-012#4", "PRJ-012#5"))))
    heads = [
        "Owed, and claimed by no open issue:",
        "Closed as completed, not shown built:",
        "Claims that name no deferred build:",
        "Open watch issues:",
    ]
    places = [text.index(head) for head in heads]
    assert places == sorted(places)


def test_the_ladder_shows_the_deferred_builds_after_its_steps_and_before_its_legend() -> None:
    listing = _list({}, _owed("PRJ-012#4"))
    text = ladder.render(ladder.View(()), before_legend=build_listing.render(listing))
    assert text.index("No EPIC to show.") < text.index("Deferred builds") < text.index("Legend:")


# ---- the command's reading ---------------------------------------------------------------


class Backbone:
    """`pkit` as the command runs it: `decisions deferred-builds` and `friction marks`
    answered with the documents the test gives, each call recorded."""

    def __init__(self, builds: Sequence[Mapping[str, Any]], marked: Sequence[str] = ()) -> None:
        self.builds = builds
        self.marked = marked
        self.calls: list[list[str]] = []

    def __call__(self, argv: Sequence[str], **_options: Any) -> subprocess.CompletedProcess[str]:
        self.calls.append(list(argv))
        if argv[1:3] == ["decisions", "deferred-builds"]:
            document: dict[str, Any] = {
                "schema_version": 1,
                "whole": True,
                "unread": [],
                "builds": list(self.builds),
            }
        else:
            points = [a for a in argv[4:] if "#" in a]
            document = {
                "schema_version": 1,
                "unread": [],
                "points": [
                    {
                        "point": p,
                        "verdict": "marked" if p in self.marked else "not-marked",
                        "marks": [{"artefact": "docs/cache"}] if p in self.marked else [],
                    }
                    for p in points
                ],
            }
        return subprocess.CompletedProcess(list(argv), 0, json.dumps(document), "")


def _build(key: str) -> dict[str, Any]:
    record, _, point = key.rpartition("#")
    return {
        "record": record,
        "key": key,
        "path": f"records/{record}.md",
        "point": point,
        "start": START,
        "status": "accepted",
        "owed": True,
        "ended": [],
        "notes": [],
    }


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch) -> World:
    fake = World()
    for module in (waits, containment):
        monkeypatch.setattr(module, "_gh_call", fake)
    monkeypatch.setattr(waits, "_default_branch", lambda config: "main")
    waits.forget_service_answers()
    branch = default_branch.Branch(
        name="main", declared=True, ref="origin/main", commit="f00d", problem=None
    )
    base = default_branch.Base(ref="origin/main", tip="f00d", fork=None, problem=None)
    monkeypatch.setattr(default_branch, "read", lambda **_k: default_branch.Reading(branch, base))
    return fake.add(
        Issue(1, title="[EPIC] An epic", body="Milestone: [#3](../milestone/3)\n"),
        Issue(5, title="[Feature] A feature", body="EPIC: #1\n", parent=1),
    )


def test_the_command_reads_the_builds_and_their_marks_at_the_default_branch(world) -> None:
    claim = _claims("Builds: PRJ-012#4").replace(
        "## Deferred builds", "## Dependencies\n\n- Blocked by: #30\n\n## Deferred builds"
    )
    world.add(
        Issue(10, title="[Task] Build the cache", body=claim, parent=5),
        Issue(30, title="[Task] Watch the reads", body=WATCH),
        Issue(31, title="[Task] Watch the writes", body=WATCH),
    )
    rows = {
        n: {
            "title": i.title,
            "body": i.body,
            "state": i.state.upper(),
            "stateReason": i.reason,
        }
        for n, i in world.issues.items()
    }
    run = Backbone([_build("PRJ-012#4"), _build("PRJ-012#5"), _build("PRJ-012#6")], ("PRJ-012#6",))
    reader = waits.Reader(
        {}, selection=axis_labels.WaitsSelection("textual"), issue_types=ISSUE_TYPES
    )
    listing = show_ladder._deferred_builds(rows, Path("/repo"), reader, run=run)
    assert run.calls[0][-2:] == ["--at", "f00d"]
    assert run.calls[1][:6] == ["pkit", "friction", "marks", "--json", "--at", "f00d"]
    assert run.calls[1][6:] == ["PRJ-012#5", "PRJ-012#6"]
    assert [item.point for item in listing.unclaimed] == ["PRJ-012#5"]
    assert [(w.watch.number, [c.number for c in w.claims]) for w in listing.watches] == [
        (30, [10]),
        (31, []),
    ]
    assert listing.stray == ()
