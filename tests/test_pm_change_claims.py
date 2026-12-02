"""What a change makes owed that no open issue claims — `_lib/change_claims`
([project-management:DEC-087-deferred-builds-claimed] point 4).

A change into the default branch is refused, where it is put up for review and before
it merges, while its head owes a deferred build its base does not, no artefact marks
it at the head, and no open issue the change does not close claims it. An issue the
change closes counts for a name the change adds to a record the base holds accepted.

The backbone's answers, the marks and the open issues' claims are handed to the check
as `Reads`; the listing of the open issues is answered by a fake `gh`.
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load

(change_claims, build_claims, change_waits, wait_gates) = load(
    "project-management", "change_claims", "build_claims", "change_waits", "wait_gates"
)

#: The gate, kept before the suite answers it passed in each test.
GATE = change_claims.gate

HEAD = "a1b2c3d4e5f60718293a4b5c6d7e8f9012345678"
BASE = "f00d"
START = "once a load test shows the reads repeating"


def _change(*, base: str = "main", closes: tuple[int, ...] = (42,)) -> Any:
    return change_waits.Change(
        pr=7,
        base=base,
        base_commit=BASE,
        head=HEAD,
        default="main",
        default_commit=BASE,
        closes=closes,
        tasks=(),
    )


def _build(
    key: str, *, owed: bool = True, status: str | None = "accepted", start: str | None = START
) -> Any:
    record, _, point = key.rpartition("#")
    return build_claims.Build(
        key=key,
        record=record,
        point=point,
        start=start,
        status=status,
        owed=owed,
        path=f"decisions/project/{record}-x.md",
    )


def _owed(*builds: Any, whole: bool = True, unread: tuple[str, ...] = ()) -> Any:
    return build_claims.Owed(tuple(builds), whole, unread)


class Reads:
    """The check's reads, each answer the test's, each call recorded."""

    def __init__(
        self,
        *,
        head: Any = None,
        base: Any = None,
        built: Sequence[str] = (),
        unanswered: Sequence[str] = (),
        claims: Mapping[str, tuple[int, ...]] | str | None = None,
        accepted_at_base: Sequence[str] = (),
    ) -> None:
        self.states = {HEAD: head if head is not None else _owed(), BASE: base or _owed()}
        self.built = set(built)
        self.unanswered = set(unanswered)
        self.claims_given = claims if claims is not None else {}
        self.accepted_at_base = set(accepted_at_base)
        self.asked: list[str] = []

    def owed(self, commit: str) -> Any:
        self.asked.append(f"owed {commit}")
        return self.states[commit]

    def marks(self, points: Sequence[str], commit: str) -> dict[str, Any]:
        self.asked.append(f"marks {commit} {' '.join(points)}")
        out: dict[str, Any] = {}
        for point in points:
            if point in self.unanswered:
                out[point] = build_claims.Shown(point, built=False, answered=False, why="no")
            else:
                out[point] = build_claims.Shown(point, built=point in self.built)
        return out

    def claims(self) -> Mapping[str, tuple[int, ...]] | str:
        self.asked.append("claims")
        return self.claims_given

    def status(self, commit: str, path: str) -> str | None:
        self.asked.append(f"status {commit} {path}")
        return "accepted" if path in self.accepted_at_base else None

    def reads(self) -> Any:
        return change_claims.Reads(
            owed=self.owed, marks=self.marks, claims=self.claims, status=self.status
        )


def _check(reads: Reads, **change: Any) -> Any:
    return change_claims.check(_change(**change), reads.reads())


# ---- what the change makes owed ------------------------------------------------------


def test_a_change_into_another_branch_is_checked_for_nothing() -> None:
    reads = Reads(head=_owed(_build("PRJ-104#4")))
    found = _check(reads, base="integration/cache")
    assert found == change_waits.Found()
    assert reads.asked == []


def test_a_head_that_owes_nothing_passes_without_reading_the_base() -> None:
    reads = Reads(head=_owed(_build("PRJ-104#4", owed=False)))
    assert _check(reads) == change_waits.Found()
    assert reads.asked == [f"owed {HEAD}"]


def test_a_build_the_base_owes_already_owes_no_claim_of_this_change() -> None:
    reads = Reads(head=_owed(_build("PRJ-104#4")), base=_owed(_build("PRJ-104#4")))
    assert _check(reads) == change_waits.Found()
    assert "claims" not in reads.asked


def test_a_build_an_artefact_marks_at_the_head_owes_no_claim() -> None:
    reads = Reads(head=_owed(_build("PRJ-104#4")), built=["PRJ-104#4"])
    assert _check(reads) == change_waits.Found()
    assert f"marks {HEAD} PRJ-104#4" in reads.asked
    assert "claims" not in reads.asked


def test_a_build_an_open_issue_claims_passes() -> None:
    reads = Reads(head=_owed(_build("PRJ-104#4")), claims={"PRJ-104#4": (42, 51)})
    assert _check(reads).refusals == ()


def test_an_unclaimed_build_the_change_makes_owed_is_refused_naming_it() -> None:
    reads = Reads(
        head=_owed(_build("PRJ-104#4"), _build("PRJ-104#5"), _build("PRJ-104#6", owed=False)),
        base=_owed(_build("PRJ-104#4", status="proposed", owed=False)),
        claims={"PRJ-104#5": (51,)},
    )
    found = _check(reads)
    assert len(found.refusals) == 1
    [refusal] = found.refusals
    assert refusal.startswith(f'`PRJ-104#4`, a deferred build of PRJ-104 whose start is "{START}"')
    assert "the change makes PRJ-104 accepted" in refusal
    assert "no open issue claims it" in refusal
    assert "`Builds: PRJ-104#4`" in refusal and "DEC-087 point 4" in refusal


def test_a_build_no_answer_shows_built_needs_a_claim() -> None:
    reads = Reads(head=_owed(_build("PRJ-104#4")), unanswered=["PRJ-104#4"])
    assert len(_check(reads).refusals) == 1


def test_a_build_claimed_only_by_an_issue_the_change_closes_is_refused() -> None:
    reads = Reads(head=_owed(_build("PRJ-104#4")), claims={"PRJ-104#4": (42,)})
    [refusal] = _check(reads, closes=(42, 43)).refusals
    assert "only #42 claims it, which the change closes" in refusal


def test_a_build_whose_record_writes_no_start_says_so() -> None:
    reads = Reads(head=_owed(_build("PRJ-104#4", start=None)))
    [refusal] = _check(reads).refusals
    assert "whose record writes no start" in refusal


# ---- a name added to an accepted record ----------------------------------------------


def test_a_name_added_to_an_accepted_record_may_be_claimed_by_an_issue_the_change_closes() -> (
    None
):
    build = _build("PRJ-020#3")
    reads = Reads(
        head=_owed(build),
        base=_owed(_build("PRJ-020#2")),
        claims={"PRJ-020#3": (42,)},
        accepted_at_base=[build.path],
    )
    assert _check(reads).refusals == ()
    assert f"status {BASE} {build.path}" in reads.asked


def test_a_name_added_to_an_accepted_record_that_nobody_claims_is_refused() -> None:
    build = _build("PRJ-020#3")
    reads = Reads(head=_owed(build), accepted_at_base=[build.path])
    [refusal] = _check(reads).refusals
    assert "the change names it in PRJ-020, which `main` holds accepted" in refusal


def test_a_name_on_a_record_the_base_does_not_hold_accepted_is_no_added_name() -> None:
    reads = Reads(head=_owed(_build("PRJ-020#3")), claims={"PRJ-020#3": (42,)})
    [refusal] = _check(reads).refusals
    assert "only #42 claims it" in refusal


def test_a_build_brought_back_into_force_is_checked_as_newly_owed() -> None:
    reads = Reads(
        head=_owed(_build("PRJ-030#1")),
        base=_owed(_build("PRJ-030#1", owed=False)),
        claims={"PRJ-030#1": (42,)},
    )
    [refusal] = _check(reads).refusals
    assert "the change brings it back into force" in refusal
    assert "only #42 claims it" in refusal


# ---- what cannot be read -------------------------------------------------------------


def test_a_head_the_backbone_gives_no_answer_of_refuses() -> None:
    reads = Reads(head=build_claims.Owed(problem="`pkit ...`: it exited 1"))
    [refusal] = _check(reads).refusals
    assert refusal.startswith("which deferred builds the change makes owed could not be told")


def test_a_base_the_backbone_gives_no_answer_of_refuses() -> None:
    reads = Reads(head=_owed(_build("PRJ-104#4")), base=build_claims.Owed(problem="no"))
    [refusal] = _check(reads).refusals
    assert "could not be told: no" in refusal


def test_an_answer_that_is_not_whole_is_warned_of_and_its_builds_checked() -> None:
    reads = Reads(
        head=_owed(_build("PRJ-104#4"), whole=False, unread=("decisions/project/PRJ-9.md",)),
        claims={"PRJ-104#4": (51,)},
    )
    found = _check(reads)
    assert found.refusals == ()
    [warning] = found.warnings
    assert "`decisions/project/PRJ-9.md`" in warning and "a1b2c3d4e5f6" in warning


def test_open_issues_that_cannot_be_read_in_full_refuse() -> None:
    reads = Reads(head=_owed(_build("PRJ-104#4")), claims="gh exited 1 (HTTP 502)")
    [refusal] = _check(reads).refusals
    assert "`PRJ-104#4`" in refusal and "gh exited 1 (HTTP 502)" in refusal


# ---- the open issues' claims ---------------------------------------------------------


def _page(*nodes: Mapping[str, Any], more: bool = False) -> str:
    issues = {"nodes": list(nodes), "pageInfo": {"hasNextPage": more, "endCursor": "c1"}}
    return json.dumps({"data": {"repository": {"issues": issues}}})


def _gh(*pages: str, code: int = 0) -> Any:
    answers = list(pages)

    def call(argv: list[str], _config: dict[str, Any]) -> subprocess.CompletedProcess[str]:
        assert argv[:3] == ["gh", "api", "graphql"]
        assert any("states:[OPEN]" in part for part in argv)
        return subprocess.CompletedProcess(argv, code, answers.pop(0) if answers else "", "")

    return call


def _claiming(*points: str) -> str:
    return "Task: #5\n\n## Deferred builds\n\n" + "\n".join(f"Builds: {p}" for p in points)


def test_the_open_issues_claims_are_read_once_by_their_builds_lines() -> None:
    gh = _gh(
        _page(
            {"number": 51, "body": _claiming("PRJ-104#4", "billing:DEC-004#2")},
            {"number": 52, "body": _claiming("PRJ-104#4")},
            {"number": 53, "body": "## What\n\nBuilds: PRJ-104#5\n"},
        )
    )
    read = change_claims.open_claims_of({}, gh_call=gh)
    claims = read()
    assert claims == {"PRJ-104#4": (51, 52), "billing:DEC-004#2": (51,)}
    assert read() is claims


def test_a_listing_that_fails_says_why() -> None:
    claims = change_claims.open_claims_of({}, gh_call=_gh("", code=1))()
    assert isinstance(claims, str) and "gh exited 1" in claims


def test_a_listing_that_reaches_the_limit_is_not_whole(monkeypatch) -> None:
    monkeypatch.setattr(change_claims, "LIMIT", 2)
    gh = _gh(_page({"number": 1, "body": ""}, {"number": 2, "body": ""}, more=True))
    claims = change_claims.open_claims_of({}, gh_call=gh)()
    assert isinstance(claims, str) and "2 open issues or more" in claims


# ---- the gate ------------------------------------------------------------------------


def _gate(monkeypatch, made: Any, reads: Reads, head: str = HEAD) -> Any:
    monkeypatch.setattr(wait_gates, "read_change", lambda *a: made)
    return GATE(
        Path("/repo"),
        {},
        pr=7,
        base="main",
        head=head,
        head_branch="feat/42-x",
        cross_repository=False,
        closes=[42, 42],
        reads=reads.reads(),
    )


def test_the_gate_passes_a_change_with_nothing_unclaimed_and_says_so(monkeypatch) -> None:
    gate = _gate(monkeypatch, _change(), Reads())
    assert gate.refusals == ()
    assert gate.note is not None and "makes none owed that no open issue claims" in gate.note


def test_the_gate_says_a_change_into_another_branch_is_not_checked(monkeypatch) -> None:
    gate = _gate(monkeypatch, _change(base="integration/cache"), Reads())
    assert gate.note is not None and "not checked" in gate.note


def test_the_gate_refuses_an_unclaimed_build(monkeypatch) -> None:
    gate = _gate(monkeypatch, _change(), Reads(head=_owed(_build("PRJ-104#4"))))
    assert len(gate.refusals) == 1 and gate.note is None


def test_the_gate_refuses_a_change_that_cannot_be_read(monkeypatch) -> None:
    gate = _gate(monkeypatch, "the base could not be fetched", Reads())
    assert gate.refusals == (
        "which deferred builds the change makes owed could not be read: the base could not "
        "be fetched",
    )


def test_the_gate_refuses_a_head_that_names_no_commit(monkeypatch) -> None:
    gate = _gate(monkeypatch, _change(), Reads(), head="")
    assert gate.refusals and "its head names no commit" in gate.refusals[0]


def test_the_suite_passes_every_change_unless_a_test_keeps_the_gate() -> None:
    assert change_claims.gate is not GATE
    assert change_claims.gate(Path("/repo"), {}) == wait_gates.Gate()
