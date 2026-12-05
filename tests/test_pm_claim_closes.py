"""The hold on a completed close of an issue that claims a deferred build —
`_lib/claim_closes` ([project-management:DEC-087-deferred-builds-claimed] point 5).

A completed close of an issue whose `## Deferred builds` section claims a point is held
for the person unless an artefact marks the point: a merge asks at the change's head
and at the default branch's tip, a close with no merge at the tip. A point the state
does not owe is not asked about, and one the backbone gives no answer for is held,
said to be unanswered. The hold shows the other open issues that claim the point. The
person's go-ahead names each point. A close as not planned holds nothing, and names
each point it leaves that no other open issue claims.

The backbone is answered by a fake runner, the argument lists and the documents as
the CLI reference states them; the default branch by a stand-in reading; the tracker by
a fake `gh` that answers the listing of open issues.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load

(claim_closes, build_claims, default_branch, pr_head) = load(
    "project-management", "claim_closes", "build_claims", "default_branch", "pr_head"
)

ROOT = Path("/repo")
TIP = "f00d"
HEAD = "beef"
POINT = "PRJ-012#4"
OTHER = "billing:DEC-004#2"
START = "once the reads repeat"
SOURCE = pr_head.Source("origin", "refs/heads/feat/42-cache")


def _claiming(*points: str, number: int = 42) -> Any:
    lines = "\n".join(f"Builds: {p}" for p in points)
    return claim_closes.Closing(number, f"## What\n\nIt is.\n\n## Deferred builds\n\n{lines}\n")


def _build(key: str, *, owed: bool = True) -> dict[str, Any]:
    record, _, point = key.rpartition("#")
    return {
        "record": record,
        "key": key,
        "path": f"records/{record}.md",
        "point": point,
        "start": START,
        "status": "accepted",
        "owed": owed,
        "ended": [],
        "notes": [],
    }


def _builds(*builds: Mapping[str, Any], whole: bool = True, unread=()) -> dict[str, Any]:
    return {"schema_version": 1, "whole": whole, "unread": list(unread), "builds": list(builds)}


def _marked(answers: Mapping[str, str]) -> dict[str, Any]:
    """`pkit friction marks`'s document from a mapping of point to verdict."""
    return {
        "schema_version": 1,
        "unread": [],
        "points": [
            {
                "point": point,
                "verdict": verdict,
                "marks": [{"artefact": "docs/cache", "path": "docs/cache.md"}]
                if verdict == "marked"
                else [],
                "whole_marks": [],
                "not_counted": [],
            }
            for point, verdict in answers.items()
        ],
    }


class Backbone:
    """`pkit` as the module runs it: each argument list recorded, the deferred builds
    and the marks answered per commit asked, a failure where the test gives none."""

    def __init__(
        self,
        *,
        owed: Mapping[str, Any] | None = None,
        marks: Mapping[str, Mapping[str, str]] | None = None,
    ) -> None:
        self.owed = dict(owed or {})
        self.marks = dict(marks or {})
        self.calls: list[list[str]] = []

    def __call__(self, argv: Sequence[str], **_options: Any) -> subprocess.CompletedProcess[str]:
        argv = list(argv)
        self.calls.append(argv)
        at = argv[argv.index("--at") + 1] if "--at" in argv else None
        if argv[1:3] == ["decisions", "deferred-builds"] and at in self.owed:
            return subprocess.CompletedProcess(argv, 0, json.dumps(self.owed[at]), "")
        if argv[1:3] == ["friction", "marks"] and at in self.marks:
            return subprocess.CompletedProcess(argv, 0, json.dumps(_marked(self.marks[at])), "")
        return subprocess.CompletedProcess(argv, 1, "", "error: not answered here\n")

    def asked(self, command: str) -> list[str | None]:
        """The commit each call of `command` (`deferred-builds`, `marks`) asked at."""
        return [
            argv[argv.index("--at") + 1] if "--at" in argv else None
            for argv in self.calls
            if argv[2] == command
        ]


@pytest.fixture
def tip(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """The default branch at `TIP`; a test changes what `read` answers through it."""
    state: dict[str, Any] = {"commit": TIP, "unborn": False, "problem": None}

    def read(**_kwargs: Any) -> Any:
        if state["problem"]:
            raise default_branch.Unanswered(state["problem"])
        branch = default_branch.Branch(
            name="main",
            declared=True,
            ref="origin/main",
            commit=state["commit"],
            problem=None,
            unborn=state["unborn"],
        )
        base = default_branch.Base(ref="origin/main", tip=state["commit"], fork=None, problem=None)
        return default_branch.Reading(branch, base)

    monkeypatch.setattr(claim_closes.default_branch, "read", read)
    return state


def _claimants(**by_point: Sequence[int]) -> Any:
    return claim_closes.Claimants({p: tuple(n) for p, n in by_point.items()})


class Found:
    """What `find` answered, and whether it listed the open issues."""

    def __init__(self, hold: Any, listed: bool) -> None:
        self.hold = hold
        self.listed = listed
        self.held = hold.held
        self.points = hold.points


def _find(
    closing: Sequence[Any],
    run: Backbone,
    *,
    head: str | None = None,
    claimants: Any = None,
    fetched: str | None = None,
) -> Any:
    listed: list[bool] = []

    def listing() -> Any:
        listed.append(True)
        return claimants if claimants is not None else claim_closes.Claimants()

    hold = claim_closes.find(
        closing,
        root=ROOT,
        claimants=listing,
        head=head,
        source=SOURCE if head else None,
        run=run,
        fetch=lambda _head, _source: fetched,
    )
    return Found(hold, bool(listed))


# ---- what is held -------------------------------------------------------------------


def test_an_issue_that_claims_nothing_asks_nothing(tip) -> None:
    run = Backbone()
    hold = _find([claim_closes.Closing(42, "## What\n\nBuilds: PRJ-012#4\n")], run, head=HEAD)
    assert hold.held == ()
    assert run.calls == []
    assert not claim_closes.claims([claim_closes.Closing(42, "## What\n\nIt is.\n")])


def test_a_close_with_no_merge_is_held_where_nothing_marks_the_point_at_the_tip(tip) -> None:
    run = Backbone(owed={TIP: _builds(_build(POINT))}, marks={TIP: {POINT: "not-marked"}})
    hold = _find([_claiming(POINT)], run, claimants=_claimants(**{POINT: (42, 50)}))
    [held] = hold.held
    assert (held.point, held.issue, held.start, held.unanswered) == (POINT, 42, START, None)
    assert held.claimants == (50,)
    assert run.asked("deferred-builds") == [TIP]
    assert run.asked("marks") == [TIP]
    line = held.line()
    assert line.startswith(f"{claim_closes.TAG} {POINT}, claimed by #42, built once {START}")
    assert "no artefact marks it" in line and "Open issues that claim it too: #50" in line


@pytest.mark.parametrize("marked_at", [HEAD, TIP])
def test_a_merge_passes_where_an_artefact_marks_the_point_at_its_head_or_the_tip(
    tip, marked_at: str
) -> None:
    run = Backbone(
        owed={HEAD: _builds(_build(POINT))},
        marks={c: {POINT: "marked" if c == marked_at else "not-marked"} for c in (HEAD, TIP)},
    )
    hold = _find([_claiming(POINT)], run, head=HEAD)
    assert hold.held == ()
    assert not hold.listed
    assert run.asked("deferred-builds") == [HEAD]
    assert run.asked("marks") == [HEAD, TIP]


def test_a_merge_is_held_where_neither_its_head_nor_the_tip_marks_the_point(tip) -> None:
    run = Backbone(
        owed={HEAD: _builds(_build(POINT), _build(OTHER))},
        marks={HEAD: {POINT: "not-marked", OTHER: "marked"}, TIP: {POINT: "not-marked"}},
    )
    hold = _find([_claiming(POINT, OTHER)], run, head=HEAD)
    assert hold.points == (POINT,)
    assert hold.held[0].claimants == ()
    assert "No other open issue claims it." in hold.held[0].line()


@pytest.mark.parametrize(
    "owed",
    [
        _builds(_build(POINT, owed=False)),
        _builds(_build(OTHER)),
    ],
    ids=["no-longer-owed", "names-no-deferred-build"],
)
def test_a_point_the_state_does_not_owe_is_not_asked_about(tip, owed) -> None:
    run = Backbone(owed={TIP: owed}, marks={TIP: {POINT: "not-marked"}})
    hold = _find([_claiming(POINT)], run)
    assert hold.held == ()
    assert run.asked("marks") == []


def test_a_point_a_list_that_is_not_whole_leaves_out_is_held_unanswered(tip) -> None:
    unread = [{"path": "records/PRJ-012.md", "field": None, "why": "does not parse"}]
    run = Backbone(
        owed={TIP: _builds(whole=False, unread=unread)}, marks={TIP: {POINT: "not-marked"}}
    )
    [held] = _find([_claiming(POINT)], run).held
    assert held.unanswered is not None and "records/PRJ-012.md" in held.unanswered
    assert "the backbone gave no answer" in held.line()


def test_a_point_the_backbone_gives_no_answer_for_is_held_unanswered(tip) -> None:
    run = Backbone()
    [held] = _find([_claiming(POINT)], run).held
    assert held.unanswered is not None and "exited 1" in held.unanswered


def test_a_point_marked_though_the_owed_list_fails_is_shown_built(tip) -> None:
    run = Backbone(marks={TIP: {POINT: "marked"}})
    assert _find([_claiming(POINT)], run).held == ()


def test_a_head_that_cannot_be_fetched_is_asked_nothing_and_the_tip_still_is(tip) -> None:
    run = Backbone(marks={TIP: {POINT: "not-marked"}})
    [held] = _find([_claiming(POINT)], run, head=HEAD, fetched="the head beef is not here").held
    assert held.unanswered == "the head beef is not here"
    assert run.asked("deferred-builds") == []
    assert run.asked("marks") == [TIP]


def test_a_default_branch_that_cannot_be_read_holds_a_close_with_no_merge(tip) -> None:
    tip["problem"] = "no backbone"
    [held] = _find([_claiming(POINT)], Backbone()).held
    assert held.unanswered is not None and "no backbone" in held.unanswered


def test_a_default_branch_with_no_commit_owes_nothing(tip) -> None:
    tip.update(commit=None, unborn=True)
    run = Backbone()
    assert _find([_claiming(POINT)], run).held == ()
    assert run.calls == []


def test_the_closing_issues_are_no_other_claimants(tip) -> None:
    run = Backbone(owed={TIP: _builds(_build(POINT))}, marks={TIP: {POINT: "not-marked"}})
    hold = _find(
        [_claiming(POINT, number=42), _claiming(POINT, number=43)],
        run,
        claimants=claim_closes.Claimants({POINT: (42, 43, 60)}, problem="only the first 2"),
    )
    assert [h.issue for h in hold.held] == [42, 43]
    assert all(h.claimants == (60,) for h in hold.held)
    assert hold.points == (POINT,)
    assert "could not be read in full: only the first 2" in hold.held[0].line()


# ---- the go-ahead -------------------------------------------------------------------


def _hold(*points: str) -> Any:
    return claim_closes.Hold(tuple(claim_closes.Held(p, 42, START) for p in points))


def test_the_go_ahead_covers_each_point_it_names_and_no_other() -> None:
    hold = _hold(POINT, OTHER)
    assert hold.uncovered([POINT]).points == (OTHER,)
    assert hold.uncovered([POINT, OTHER]).held == ()
    assert hold.flags() == [claim_closes.GO_AHEAD, POINT, claim_closes.GO_AHEAD, OTHER]


def test_the_refusal_names_the_run_that_goes_ahead() -> None:
    said = _hold(POINT).refusal("closing #42 as completed", "pkit pm close-issue 42 --yes")
    assert said.startswith("[held] closing #42 as completed is held for the person")
    assert f"`pkit pm close-issue 42 --yes --close-unmarked {POINT}`" in said
    assert "DEC-087 point 5" in said


def test_the_flag_is_repeatable_and_empty_by_default() -> None:
    parser = argparse.ArgumentParser()
    claim_closes.add_argument(parser)
    assert parser.parse_args([]).close_unmarked == []
    given = parser.parse_args([claim_closes.GO_AHEAD, POINT, claim_closes.GO_AHEAD, OTHER])
    assert given.close_unmarked == [POINT, OTHER]


# ---- the other claims, and a close as not planned -----------------------------------


class Tracker:
    """`gh api graphql` listing the open issues, one page."""

    def __init__(self, issues: Sequence[tuple[int, str]] | None, *, code: int = 0) -> None:
        self.issues = issues
        self.code = code
        self.calls: list[list[str]] = []

    def __call__(self, argv: list[str], _config: Any) -> subprocess.CompletedProcess[str]:
        self.calls.append(argv)
        if self.issues is None:
            return subprocess.CompletedProcess(argv, self.code, "", "HTTP 502\n")
        nodes = [{"number": n, "body": body} for n, body in self.issues]
        page = {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": nodes}
        data = {"data": {"repository": {"issues": page}}}
        return subprocess.CompletedProcess(argv, 0, json.dumps(data), "")


def test_the_open_claimants_are_read_through_the_one_reader() -> None:
    tracker = Tracker(
        [
            (50, _claiming(POINT).body),
            (51, _claiming(POINT, OTHER).body),
            (52, "## What\n\nBuilds: PRJ-012#4, quoted outside the section\n"),
        ]
    )
    listed = claim_closes.open_claimants({}, gh_call=tracker)
    assert listed.problem is None
    assert listed.of(POINT) == (50, 51)
    assert listed.of(OTHER, besides=[51]) == ()
    assert any("states:[OPEN]" in word for word in tracker.calls[0])


def test_a_listing_that_fails_says_why() -> None:
    listed = claim_closes.open_claimants({}, gh_call=Tracker(None, code=1))
    assert listed.by_point == {}
    assert listed.problem is not None and "could not be listed" in listed.problem


def test_a_close_as_not_planned_names_each_point_it_leaves_unclaimed() -> None:
    closed = _claiming(POINT, OTHER)
    lines = claim_closes.left_unclaimed(closed, lambda: _claimants(**{POINT: (42, 50)}))
    assert len(lines) == 1
    assert lines[0].startswith(f"[deferred build left unclaimed] #42 claimed {OTHER}")


def test_a_close_as_not_planned_of_an_issue_that_claims_nothing_lists_nothing() -> None:
    def never() -> Any:
        raise AssertionError("nothing is claimed, so nothing is listed")

    assert claim_closes.left_unclaimed(claim_closes.Closing(42, "## What\n\nx\n"), never) == []
