"""The graph of every issue's waits, and the writer's loop check over it — `_lib/wait_graph`
([pkit:ADR-109] points 4 and 5, [project-management:DEC-085-issue-waits] point 4).

The graph lists every issue, open and closed, under the containment seam's ceiling, and
says when it is not whole. The writer refuses a wait that closes a loop of waits, counting
each container as waiting on its children and each issue as inheriting its ancestors'
waits: an EPIC's wait on its own Task, and a Feature's wait closing a loop through one of
its Tasks, among them. The check of the project's waits reports each loop and each wait
the writer would refuse.

GitHub is faked by `World` (`tests/pm_waits_world`): EPIC #1 holds Features #5 and #6.
"""

from __future__ import annotations

from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.in_process import CAPABILITIES, load
from tests.pm_waits_world import Issue, World

(waits, wait_graph, wait_writes, wait_links, containment, axis_labels, issue_list) = load(
    "project-management",
    "waits",
    "wait_graph",
    "wait_writes",
    "wait_links",
    "containment",
    "axis_labels",
    "issue_list",
)

ROOT = CAPABILITIES / "project-management"
ISSUE_TYPES = YAML(typ="safe").load((ROOT / "schemas" / "issue-types.yaml").read_text("utf-8"))
NATIVE = axis_labels.WaitsSelection()


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch) -> World:
    fake = World()
    for module in (waits, containment, wait_links, wait_writes):
        monkeypatch.setattr(module, "_gh_call", fake)
    monkeypatch.setattr(waits, "_default_branch", lambda config: "main")
    waits.forget_service_answers()
    fake.add(
        Issue(1, title="[EPIC] An epic", body="Milestone: [#3](../milestone/3)\n"),
        Issue(5, title="[Feature] A feature", body="EPIC: #1\n", parent=1),
        Issue(6, title="[Feature] Another", body="EPIC: #1\n", parent=1),
    )
    return fake


def _task(number: int, parent: int = 5, **kw: Any) -> Issue:
    return Issue(
        number,
        body=f"Feature: #{parent}\n\n## Dependencies\n\n- Blocked by: nothing\n",
        parent=parent,
        **kw,
    )


def _reader() -> Any:
    return waits.Reader({}, selection=NATIVE, issue_types=ISSUE_TYPES)


def _graph() -> Any:
    return wait_graph.Graph.read({}, _reader(), selection=NATIVE)


def _writer() -> Any:
    return wait_writes.Writer(
        {},
        reader=_reader(),
        selection=NATIVE,
        key_on=False,
        issue_types=ISSUE_TYPES,
        capability_root=ROOT,
    )


# ---- what the graph reads ------------------------------------------------------------


def test_the_graph_lists_open_and_closed_issues_and_is_whole(world) -> None:
    world.add(_task(10), _task(11, state="closed", reason="completed"))
    graph = _graph()
    assert graph.issues() == (1, 5, 6, 10, 11)
    assert graph.is_open(10) and not graph.is_open(11)
    assert graph.whole and graph.reasons == ()
    # One GraphQL listing, of open and closed issues alike, each with its links.
    listed = _listings(world)
    assert len(listed) == 1
    query = _query(listed[0])
    assert "states:[OPEN,CLOSED]" in query and "blockedBy(first:50)" in query
    assert not any(argv[:3] == ["gh", "issue", "list"] for argv in world.calls)


def _listings(world: World) -> list[list[str]]:
    """Each page of the GraphQL listing of issues the world was asked for."""
    return [
        argv
        for argv in world.calls
        if argv[:3] == ["gh", "api", "graphql"] and "issues(" in _query(argv)
    ]


def _query(argv: list[str]) -> str:
    return next(part for part in argv if part.startswith("query=")).removeprefix("query=")


def test_the_graph_lists_its_issues_a_page_at_a_time_up_to_the_ceiling(world, monkeypatch) -> None:
    world.add(_task(10), _task(11, blocked_by=[10]), _task(12))
    monkeypatch.setattr(issue_list, "PAGE", 2)
    graph = _graph()
    assert graph.issues() == (1, 5, 6, 10, 11, 12)
    assert graph.whole
    assert [wait.awaited for wait in graph.recorded(11)] == [10]
    # Three pages, each past the cursor the last one gave, and no link read alone.
    pages = _listings(world)
    assert len(pages) == 3
    assert [part for part in pages[1] if part.startswith("after=")] == ["after=2"]
    assert world.calls_to("dependencies/blocked_by") == 0


def test_a_page_that_fails_names_itself_and_what_gh_said(world, monkeypatch) -> None:
    world.add(_task(10), _task(11), _task(12))
    monkeypatch.setattr(issue_list, "PAGE", 2)
    world.page_fails = 1
    graph = _graph()
    assert graph.reasons == (
        "the listing of every issue could not be read on its page 2: gh exited 1 (gh: HTTP 502)",
    )


def test_the_graph_never_asks_gh_issue_list_for_links_it_has_no_field_for(world) -> None:
    """`gh issue list` has no `blockedBy` field: asked for one, it fails, and every
    add would be refused (#3621's fix round)."""
    world.add(_task(10), _task(20, parent=6))
    refused = world(["gh", "issue", "list", "--json", "number,blockedBy"])
    assert refused.returncode == 1 and refused.stderr.startswith('Unknown JSON field: "blockedBy"')
    writer = _writer()
    assert _graph().whole
    assert writer.check(10, 20) is None
    assert writer.add(10, 20).outcome == wait_writes.WRITTEN


def test_a_listing_at_the_ceiling_leaves_the_graph_not_whole(world, monkeypatch) -> None:
    world.add(_task(10))
    monkeypatch.setattr(wait_graph, "LIMIT", 4)
    graph = _graph()
    assert not graph.whole
    assert "reached the containment seam's ceiling of 4 issues" in graph.reasons[0]


def test_a_listing_that_fails_leaves_the_graph_not_whole_and_says_so(world) -> None:
    world.listing_fails = True
    graph = _graph()
    assert graph.issues() == ()
    assert graph.reasons == (
        "the listing of every issue could not be read on its page 1: gh exited 1 (gh: HTTP 502)",
    )


def test_links_the_listing_could_not_carry_leave_the_graph_not_whole(world) -> None:
    world.add(_task(10))
    world.listing_links = False
    graph = _graph()
    assert not graph.whole
    assert "so no issue's blocked-by links were read" in graph.reasons[0]


def test_an_issue_with_more_links_than_its_row_carries_is_read_alone(world) -> None:
    world.add(_task(10, blocked_by=[20, 21]), _task(20), _task(21))
    world.listed_only[10] = 1
    graph = _graph()
    assert [wait.awaited for wait in graph.recorded(10)] == [20, 21]
    assert world.calls_to("issues/10/dependencies/blocked_by") == 1


def test_the_graph_reads_typed_lines_from_the_listing(world) -> None:
    world.add(
        Issue(10, body="Feature: #5\n\n## Dependencies\n\n- Blocked by: #20\n", parent=5),
        _task(20),
    )
    graph = _graph()
    (wait,) = graph.recorded(10)
    assert (wait.awaited, wait.forms) == (20, (waits.LINE,))
    assert world.calls_to("issues/10") == 0


# ---- the writer refuses a wait that closes a loop ----------------------------------------


def test_an_epics_wait_on_its_own_task_is_refused(world) -> None:
    world.add(_task(10))
    why = _writer().check(1, 10)
    assert why == (
        "a wait of #1 on #10 closes a loop of waits: #10 is under #1, so it inherits the wait "
        "and would wait on itself"
    )


def test_a_features_wait_that_closes_a_loop_through_one_of_its_tasks_is_refused(world) -> None:
    # Task #20, under Feature #5, waits on #11, one of Feature #6's own Tasks.
    world.add(_task(11, parent=6), _task(20, blocked_by=[11]))
    why = _writer().check(6, 20)
    assert why == (
        "a wait of #6 on #20 closes a loop of waits: #20 waits on #11; and #11 is under #6, "
        "so it inherits the wait on #20"
    )


def test_a_wait_back_on_an_issue_that_waits_on_it_is_refused(world) -> None:
    world.add(_task(10, blocked_by=[20]), _task(20, parent=6))
    why = _writer().check(20, 10)
    assert why is not None and why.endswith(
        "#10 waits on #20; so #20 would wait on itself through #10"
    )


def test_a_wait_an_issue_inherits_closes_a_loop_too(world) -> None:
    # Feature #5 waits on #30, so #10 under it does; #30 waiting on #10 closes a loop.
    world.issues[5].blocked_by = [30]
    world.add(_task(10), _task(30, parent=6))
    why = _writer().check(30, 10)
    assert why is not None and "#10 inherits #5's wait on #30" in why


def test_a_wait_on_a_container_a_new_task_is_filed_under_closes_a_loop(world) -> None:
    # #20 waits on Feature #5; a Task filed under #5 that waits on #20 closes a loop.
    world.add(_task(20, parent=6, blocked_by=[5]))
    why = _writer().check(None, 20, parents=(5,))
    assert why is not None
    assert "#20 waits on #5; and #5 is above the issue, so it waits on the issue's work" in why


def test_a_chain_whose_work_has_landed_closes_no_loop(world) -> None:
    world.add(_task(10, blocked_by=[20]), _task(20, parent=6, state="closed", reason="completed"))
    assert _writer().check(20, 10) is None


def test_a_chain_through_a_wait_whose_end_cannot_be_told_refuses_as_untold(world) -> None:
    world.add(_task(10, blocked_by=[20]), _task(20, parent=6, state="closed"))
    why = _writer().check(20, 10)
    assert why is not None
    assert why.startswith("whether a wait of #20 on #10 closes a loop of waits could not be told")
    assert "does not say how it closed" in why


def test_a_graph_that_is_not_whole_refuses_the_wait(world, monkeypatch) -> None:
    world.add(_task(10), _task(20, parent=6))
    monkeypatch.setattr(wait_graph, "LIMIT", 3)
    why = _writer().check(10, 20)
    assert why is not None and "could not be told" in why and "ceiling of 3 issues" in why


def test_children_that_cannot_be_read_leave_the_check_untold(world) -> None:
    world.add(_task(10), _task(20, parent=6, blocked_by=[6]))
    world.children_fail.add(6)
    why = _writer().check(10, 20)
    assert why is not None and "#6's children could not be read in full" in why


def test_a_wait_that_closes_no_loop_passes_and_the_first_checks_pay_nothing(world) -> None:
    world.add(_task(10), _task(20, parent=6))
    writer = _writer()
    assert writer.check(10, 10) == "#10 cannot wait on itself"
    assert world.calls_to("issue") == 0
    assert writer.check(10, 20) is None


def test_two_waits_written_in_one_run_cannot_close_a_loop_between_them(world) -> None:
    world.add(_task(10), _task(20, parent=6))
    writer = _writer()
    assert writer.check(10, 20) is None
    assert writer.add(10, 20).outcome == wait_writes.WRITTEN
    # The graph was listed before the write; the writer counts the wait it wrote.
    why = writer.check(20, 10)
    assert why is not None and "#10 waits on #20" in why
    assert len(_listings(world)) == 1


def test_a_wait_removed_in_the_run_no_longer_counts(world) -> None:
    world.add(_task(10, blocked_by=[20]), _task(20, parent=6))
    world.issues[10].body = "Feature: #5\n\n## Dependencies\n\n- Waits for #20\n"
    writer = _writer()
    assert writer.check(20, 10) is not None
    assert writer.remove(10, 20).ok
    assert writer.check(20, 10) is None


# ---- the check of the project's waits ------------------------------------------------------


def test_the_check_reports_each_loop(world) -> None:
    world.add(_task(10, blocked_by=[20]), _task(20, parent=6, blocked_by=[10]), _task(30))
    report = _graph().check()
    assert report.whole and report.refused == ()
    (loop,) = report.loops
    assert loop.holds and set(loop.issues) == {10, 20}
    assert loop.says() == "#10 waits on #20; #20 waits on #10"


def test_the_check_reports_a_loop_through_a_wait_a_task_inherits(world) -> None:
    # Feature #6 waits on #10, so #11 under it does; #10 waits on #11.
    world.issues[6].blocked_by = [10]
    world.add(_task(10, blocked_by=[11]), _task(11, parent=6))
    (loop,) = _graph().check().loops
    assert loop.says() == "#10 waits on #11; #11 inherits #6's wait on #10"


def test_the_check_reports_a_loop_through_a_containers_wait_on_its_children(world) -> None:
    # #10 waits on Feature #6, whose Task #11 waits on #10: #6 cannot land before #11.
    world.add(_task(10, blocked_by=[6]), _task(11, parent=6, blocked_by=[10]))
    (loop,) = _graph().check().loops
    assert set(loop.issues) == {6, 10, 11}
    assert "#6 waits on its child #11" in loop.says()


def test_the_check_reports_each_wait_the_writer_would_refuse(world) -> None:
    world.add(
        Issue(10, body="Feature: #5\n\n## Dependencies\n\n- Blocked by: #10\n", parent=5),
        _task(11, blocked_by=[5]),
        _task(13),
    )
    world.issues[6].blocked_by = [14]
    world.add(_task(14, parent=6))
    report = _graph().check()
    kinds = {(item.issue, item.kind) for item in report.refused}
    assert (10, wait_graph.ON_ITSELF) in kinds
    assert (11, wait_graph.ON_ANCESTOR) in kinds
    assert (6, wait_graph.UNDER) in kinds
    # A wait already reported as refused is not reported again as a loop.
    assert report.loops == ()


def test_a_wait_on_what_names_no_issue_is_reported(world) -> None:
    world.add(_task(12, blocked_by=["other/repo#3"]))
    world.elsewhere["other/repo#3"] = Issue(3, repo="other/repo")
    (item,) = _graph().check().refused
    assert item.kind == wait_graph.NO_ISSUE and item.awaited is None
    assert item.detail == "#12's wait on other/repo#3 names no issue of this repository"


def test_a_check_over_a_graph_that_is_not_whole_says_so(world, monkeypatch) -> None:
    world.add(_task(10))
    monkeypatch.setattr(wait_graph, "LIMIT", 2)
    report = _graph().check()
    assert not report.whole and "ceiling of 2 issues" in report.reasons[0]
