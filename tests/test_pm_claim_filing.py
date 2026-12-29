"""What filing an issue and editing its body check of its claims on deferred builds
and of its watch — `_lib/claim_filing`
([project-management:DEC-087-deferred-builds-claimed] points 1 to 3).

A `Builds:` line whose point is in no form a claim takes, a `Watches:` line with no
start or beside a `Builds:` line, and a watch issue given a parent are refused. A
claim of a point the default branch does not owe, where no open wait names another
issue, and a claim with no wait on a watch issue, are warned of.

GitHub is faked by `World` (`tests/pm_waits_world`); the default branch's deferred
builds by the reading the check is handed.
"""

from __future__ import annotations

from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.in_process import CAPABILITIES, load
from tests.pm_waits_world import Issue, World

(
    claim_filing,
    build_claims,
    wait_filing,
    waits,
    containment,
    wait_links,
    wait_writes,
    axis_labels,
) = load(
    "project-management",
    "claim_filing",
    "build_claims",
    "wait_filing",
    "waits",
    "containment",
    "wait_links",
    "wait_writes",
    "axis_labels",
)

ROOT = CAPABILITIES / "project-management"
ISSUE_TYPES = YAML(typ="safe").load((ROOT / "schemas" / "issue-types.yaml").read_text("utf-8"))
TEXTUAL = axis_labels.WaitsSelection("textual")
HEAD = "Feature: #5\n\n## What\n\nIt is.\n"
WATCH = "## What\n\nWatches the start.\n\n## Deferred builds\n\nWatches: once the reads repeat\n"


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch) -> World:
    fake = World()
    for module in (waits, containment, wait_links, wait_writes):
        monkeypatch.setattr(module, "_gh_call", fake)
    monkeypatch.setattr(waits, "_default_branch", lambda config: "main")
    waits.forget_service_answers()
    return fake.add(
        Issue(1, title="[EPIC] An epic", body="Milestone: [#3](../milestone/3)\n"),
        Issue(5, title="[Feature] A feature", body="EPIC: #1\n", parent=1),
        Issue(10, body=HEAD, parent=5),
        Issue(20),
        Issue(21, state="closed", reason="completed"),
        Issue(30, body=WATCH),
        Issue(31, body=WATCH, state="closed", reason="completed"),
    )


class Owed:
    """The default branch's deferred builds, as the check is handed them: counted, so
    a test sees whether the check asked."""

    def __init__(self, reading: Any) -> None:
        self.reading = reading
        self.asked = 0

    def __call__(self) -> Any:
        self.asked += 1
        return self.reading


def _owing(*points: str, whole: bool = True) -> Owed:
    builds = tuple(
        build_claims.Build(p, p.split("#")[0], p.split("#")[1], "once", "accepted", True)
        for p in points
    )
    return Owed(build_claims.Owed(builds, whole, () if whole else ("records/PRJ-020.md",)))


def _check(
    body: str,
    *,
    issue: int | None = 10,
    parents: tuple[str, ...] = (),
    owed: Owed | None = None,
    waits_on: tuple[int, ...] = (),
) -> list[tuple[str, str, str]]:
    reader = waits.Reader({}, selection=TEXTUAL, issue_types=ISSUE_TYPES)
    given = wait_filing.Body(body=body, before=None, issue=issue, task=True, waits_on=waits_on)
    return claim_filing.check(
        given, reader=reader, parents=parents, owed=owed or _owing("PRJ-012#4")
    )


def _labels(findings) -> list[str]:
    return [label for _severity, label, _detail in findings]


def _claims(*lines: str, waits_on: tuple[str, ...] = ("#30",)) -> str:
    dependencies = "".join(f"- Blocked by: {n}\n" for n in waits_on)
    return (
        HEAD
        + "\n## Dependencies\n\n"
        + (dependencies or "- Blocked by: nothing\n")
        + "\n## Deferred builds\n\n"
        + "\n".join(lines)
        + "\n"
    )


# ---- what is refused ----------------------------------------------------------------


def test_a_body_with_no_claim_or_watch_checks_nothing(world) -> None:
    owed = _owing()
    assert _check(HEAD, owed=owed) == []
    assert owed.asked == 0


@pytest.mark.parametrize("line", ["Builds: DEC-004#2", "Builds: PRJ-012", "- Builds:"])
def test_a_builds_line_that_is_no_claim_is_refused(world, line: str) -> None:
    findings = _check(_claims("Builds: PRJ-012#4", line))
    refused = [f for f in findings if f[0] == "hard-reject"]
    assert _labels(refused) == [claim_filing.NO_CLAIM]
    assert line.lstrip("- ") in refused[0][2] or "Builds:" in refused[0][2]


def test_a_watch_with_no_start_is_refused(world) -> None:
    body = "## What\n\nIt watches.\n\n## Deferred builds\n\n- Watches:\n"
    assert [f[:2] for f in _check(body, issue=None)] == [("hard-reject", claim_filing.NO_START)]


def test_a_watch_beside_a_claim_is_refused(world) -> None:
    body = WATCH + "Builds: PRJ-012#4\n"
    findings = _check(body, issue=None, waits_on=(30,))
    assert ("hard-reject", claim_filing.WATCH_BESIDE_CLAIM) in [f[:2] for f in findings]


def test_a_watch_given_a_parent_is_refused_and_names_it(world) -> None:
    [finding] = _check(WATCH, issue=None, parents=("#5", "milestone 3"))
    assert finding[:2] == ("hard-reject", claim_filing.WATCH_PARENT)
    assert "#5 and milestone 3" in finding[2]
    assert _check(WATCH, issue=None) == []


# ---- what is warned of --------------------------------------------------------------


def test_a_claim_owed_on_the_default_branch_with_a_watch_reports_nothing(world) -> None:
    owed = _owing("PRJ-012#4")
    assert _check(_claims("Builds: PRJ-012#4"), owed=owed) == []
    assert owed.asked == 1


def test_a_claim_the_default_branch_does_not_owe_with_no_open_wait_is_warned(world) -> None:
    [finding] = _check(_claims("Builds: PRJ-099#1"), owed=_owing("PRJ-012#4"))
    assert finding[:2] == ("warning", claim_filing.NOT_OWED)
    assert "PRJ-099#1" in finding[2] and "holds no such deferred build" in finding[2]


def test_a_claim_with_an_open_wait_on_another_issue_asks_nothing_of_the_backbone(world) -> None:
    owed = _owing()
    body = _claims("Builds: PRJ-099#1", waits_on=("#30", "#20"))
    assert _check(body, owed=owed) == []
    assert owed.asked == 0


def test_a_wait_whose_work_landed_is_no_open_wait(world) -> None:
    # #31 is a closed watch issue, and #21 closed as completed: both waits ended.
    body = _claims("Builds: PRJ-099#1", waits_on=("#31", "#21"))
    assert _labels(_check(body, owed=_owing())) == [claim_filing.NOT_OWED]


def test_a_build_no_longer_owed_or_still_proposed_is_said_so(world) -> None:
    builds = (
        build_claims.Build("PRJ-012#4", "PRJ-012", "4", "once", "accepted", False),
        build_claims.Build("PRJ-013#1", "PRJ-013", "1", "once", "proposed", False),
    )
    owed = Owed(build_claims.Owed(builds))
    findings = _check(
        _claims("Builds: PRJ-012#4", "Builds: PRJ-013#1", waits_on=("#31",)), owed=owed
    )
    assert "no longer owed" in findings[0][2]
    assert "holds its record as proposed" in findings[1][2]


def test_where_the_backbone_cannot_tell_it_says_so(world) -> None:
    unanswered = Owed(build_claims.Owed(problem="`pkit decisions deferred-builds`: it exited 1"))
    [finding] = _check(_claims("Builds: PRJ-012#4", waits_on=("#31",)), owed=unanswered)
    assert finding[:2] == ("warning", claim_filing.NOT_OWED)
    assert "could not be told" in finding[2] and "exited 1" in finding[2]
    [partial] = _check(_claims("Builds: PRJ-099#1", waits_on=("#31",)), owed=_owing(whole=False))
    assert "could not read records/PRJ-020.md in full" in partial[2]


def test_a_claim_with_no_wait_on_a_watch_issue_is_warned(world) -> None:
    findings = _check(_claims("Builds: PRJ-012#4", waits_on=("#20",)))
    assert [f[:2] for f in findings] == [("warning", claim_filing.NO_WATCH)]
    assert "no wait on a watch issue" in findings[0][2]


def test_a_wait_written_with_the_command_counts(world) -> None:
    body = HEAD + "\n## Deferred builds\n\nBuilds: PRJ-012#4\n"
    assert _check(body, issue=None, waits_on=(30,)) == []


def test_an_edit_counts_the_issues_links(world) -> None:
    world.issues[10].blocked_by = [30]
    body = HEAD + "\n## Deferred builds\n\nBuilds: PRJ-012#4\n"
    assert _check(body) == []


def test_an_awaited_issue_that_cannot_be_read_leaves_the_watch_untold(world) -> None:
    world.unreadable.add(20)
    findings = _check(_claims("Builds: PRJ-012#4", waits_on=("#20",)))
    [no_watch] = [f for f in findings if f[1] == claim_filing.NO_WATCH]
    assert "could not be told" in no_watch[2] and "#20" in no_watch[2]
