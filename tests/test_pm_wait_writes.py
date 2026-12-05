"""The waits seam's writers — `_lib/wait_writes`, `_lib/wait_links` ([pkit:ADR-109]
points 5, 8 and 9).

Every wait the capability writes passes the writer's checks: not on the waiting issue
itself, not on what names no issue of this repository, not on its own ancestor. It is
written in the selected form alone. In the native form the body goes first, then the
link, so a write cut short leaves the Task held; a removal takes the links first and
the lines last, and the removal of a Task's last wait carries the declaration while
the key is on. A link write that fails is attributed by asking the tracker's schema.

GitHub is faked by `World` (`tests/pm_waits_world`).
"""

from __future__ import annotations

from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.in_process import CAPABILITIES, load
from tests.pm_waits_world import Issue, World

(waits, wait_writes, wait_links, wait_lines, containment, axis_labels) = load(
    "project-management",
    "waits",
    "wait_writes",
    "wait_links",
    "wait_lines",
    "containment",
    "axis_labels",
)

ROOT = CAPABILITIES / "project-management"
ISSUE_TYPES = YAML(typ="safe").load((ROOT / "schemas" / "issue-types.yaml").read_text("utf-8"))
NATIVE = axis_labels.WaitsSelection()
TEXTUAL = axis_labels.WaitsSelection("textual")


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


def _task(number: int, deps: str = "- Blocked by: nothing", parent: int = 5, **kw: Any) -> Issue:
    return Issue(
        number, body=f"Feature: #{parent}\n\n## Dependencies\n\n{deps}\n", parent=parent, **kw
    )


def _writer(*, selection=NATIVE, key_on: bool = False):
    reader = waits.Reader({}, selection=selection, issue_types=ISSUE_TYPES)
    return wait_writes.Writer(
        {},
        reader=reader,
        selection=selection,
        key_on=key_on,
        issue_types=ISSUE_TYPES,
        capability_root=ROOT,
    )


def _section(world: World, number: int):
    return waits.section(world.issues[number].body, own=number)


# ---- the checks --------------------------------------------------------------------


def test_a_wait_on_the_issue_itself_is_refused_before_anything_is_read(world) -> None:
    world.add(_task(10))
    assert _writer().check(10, 10) == "#10 cannot wait on itself"
    assert world.calls == []


def test_a_wait_that_names_no_issue_of_the_repository_is_refused(world) -> None:
    world.add(_task(10), Issue(20))
    world.pull_requests.add(20)
    why = _writer().check(10, 20)
    assert why is not None and why.startswith("#20 names no issue of this repository")


def test_a_number_whose_record_cannot_be_read_refuses_and_names_no_cause_it_did_not_see(
    world,
) -> None:
    world.add(_task(10))
    why = _writer().check(10, 99)
    assert why is not None
    assert "could not be told" in why and "gh exited 1" in why
    assert "names no issue" not in why


@pytest.mark.parametrize("ancestor", [5, 1])
def test_a_wait_on_the_issues_own_ancestor_is_refused(world, ancestor: int) -> None:
    world.add(_task(10))
    why = _writer().check(10, ancestor)
    assert why == f"#{ancestor} is an ancestor of #10, which a wait on it would hold back for good"


def test_an_ancestor_whose_record_cannot_be_read_refuses_the_wait(world) -> None:
    world.add(_task(10), Issue(20))
    world.unreadable.add(5)
    why = _writer().check(10, 20)
    assert why is not None and "#5's record could not be read" in why


def test_a_parent_in_another_repository_ends_the_walk_and_the_check_passes(world) -> None:
    world.add(_task(10, parent=7), Issue(20))
    world.issues[10].parent_repo = "other/repo"
    world.issues[10].body = "## Dependencies\n\n- Blocked by: nothing\n"
    assert _writer().check(10, 20) is None


def test_a_task_not_yet_filed_is_checked_against_the_parents_it_is_filed_under(world) -> None:
    world.add(Issue(20))
    writer = _writer()
    assert writer.check(None, 1, parents=(5,)) == (
        "#1 is an ancestor of the issue, which a wait on it would hold back for good"
    )
    assert writer.check(None, 20, parents=(5,)) is None


# ---- adding, in each form ----------------------------------------------------------


def test_native_with_the_key_off_writes_the_body_and_then_the_link(world) -> None:
    world.add(_task(10), Issue(20))
    written = _writer().add(10, 20)
    assert written.outcome == wait_writes.WRITTEN
    assert world.writes == [("body", 10), ("link", 10, 20)]
    section = _section(world, 10)
    # The declaration goes, and the section names the issue in a line of prose that
    # is no typed line, since only the section holds the Task with the key off.
    assert section.declarations == () and section.typed == ()
    assert section.named == (20,)
    assert wait_lines.prose_line(20) in world.issues[10].body
    assert "pkit-provenance:start" in world.issues[10].body


def test_native_with_the_key_on_names_no_issue_in_the_body(world) -> None:
    world.add(_task(10), Issue(20))
    _writer(key_on=True).add(10, 20)
    assert world.writes == [("body", 10), ("link", 10, 20)]
    assert _section(world, 10).named == ()


def test_textual_writes_one_typed_line_and_no_link(world) -> None:
    world.add(_task(10), Issue(20))
    written = _writer(selection=TEXTUAL).add(10, 20)
    assert written.outcome == wait_writes.WRITTEN
    assert world.writes == [("body", 10)]
    assert [line.issue for line in _section(world, 10).typed] == [20]
    assert _section(world, 10).declarations == ()


@pytest.mark.parametrize("selection", [NATIVE, TEXTUAL])
def test_writing_a_wait_again_writes_nothing(world, selection) -> None:
    world.add(_task(10), Issue(20))
    _writer(selection=selection).add(10, 20)
    world.writes.clear()
    again = _writer(selection=selection).add(10, 20)
    assert again.outcome == wait_writes.ALREADY
    assert world.writes == []


def test_a_refused_wait_writes_nothing(world) -> None:
    world.add(_task(10))
    written = _writer().add(10, 5)
    assert written.outcome == wait_writes.REFUSED
    assert world.writes == []


def test_a_wait_across_an_integration_branchs_edge_is_written_on_its_owner_too(world) -> None:
    world.add(
        Issue(
            7, title="[Feature] Branched", body="Integration: integration/big\nEPIC: #1\n", parent=1
        ),
        Issue(30, body="Integration: integration/big\nFeature: #7\n", parent=7),
        _task(10, parent=6),
    )
    written = _writer().add(10, 30)
    assert written.outcome == wait_writes.WRITTEN
    assert world.writes == [("body", 10), ("link", 10, 30), ("link", 10, 7)]
    assert "owner of its integration branch, #7" in written.detail


def test_a_link_refused_cuts_the_write_short_and_names_what_was_written(world) -> None:
    world.add(_task(10), Issue(20))
    world.links_refuse[10] = "Blocking issue limit reached"
    written = _writer().add(10, 20)
    assert written.outcome == wait_writes.CUT_SHORT
    assert written.done == ("#10's body",) and written.left == ("the link to #20",)
    assert 'GitHub said: "Blocking issue limit reached"' in written.detail
    # The body names the issue, so the Task is held with the key off.
    assert _section(world, 10).named == (20,)
    # Writing it again completes it, each step done skipped.
    del world.links_refuse[10]
    world.writes.clear()
    assert _writer().add(10, 20).outcome == wait_writes.WRITTEN
    assert world.writes == [("link", 10, 20)]


def test_a_link_failing_on_a_tracker_with_no_links_names_the_textual_selection(world) -> None:
    world.add(_task(10), Issue(20))
    world.links_refuse[10] = "Not Found"
    world.schema = "none"
    written = _writer().add(10, 20)
    assert written.no_links
    assert "`waits: textual`" in written.detail


def test_a_body_write_that_fails_writes_nothing_more(world) -> None:
    world.add(_task(10), Issue(20))
    world.body_refuses.add(10)
    written = _writer().add(10, 20)
    assert written.outcome == wait_writes.FAILED
    assert world.writes == []
    assert written.left == ("#10's body", "the link to #20")


def test_links_that_cannot_be_read_never_read_as_the_link_being_there(world) -> None:
    # With the key on the body has nothing to change, so only the link write shows
    # that the writer took the failed read for no link and tried it.
    world.add(_task(10, deps=""), Issue(20))
    world.links_fail.add(10)
    written = _writer(key_on=True).add(10, 20)
    assert written.outcome == wait_writes.WRITTEN
    assert world.writes == [("link", 10, 20)]


# ---- removing ----------------------------------------------------------------------


def test_with_the_key_on_the_last_wait_is_not_removed_without_the_declaration(world) -> None:
    world.add(_task(10, deps="- Waits for #20, recorded as a blocked-by link", blocked_by=[20]))
    world.add(Issue(20))
    removed = _writer(key_on=True).remove(10, 20)
    assert removed.outcome == wait_writes.REFUSED
    assert "pass the declaration" in removed.detail
    assert world.writes == []


def test_the_declaration_goes_first_then_the_link_then_the_lines(world) -> None:
    world.add(_task(10, deps="- Waits for #20, recorded as a blocked-by link", blocked_by=[20]))
    world.add(Issue(20))
    removed = _writer(key_on=True).remove(10, 20, declaration=True)
    assert removed.outcome == wait_writes.REMOVED
    assert world.writes == [("body", 10), ("unlink", 10, 20), ("body", 10)]
    section = _section(world, 10)
    assert len(section.declarations) == 1 and section.named == ()


def test_with_the_key_off_the_last_wait_goes_without_a_declaration(world) -> None:
    world.add(_task(10, deps="- Waits for #20, recorded as a blocked-by link", blocked_by=[20]))
    world.add(Issue(20))
    removed = _writer().remove(10, 20)
    assert removed.outcome == wait_writes.REMOVED
    assert world.writes == [("unlink", 10, 20), ("body", 10)]
    assert _section(world, 10).named == ()


def test_a_wait_kept_beside_needs_no_declaration(world) -> None:
    world.add(_task(10, deps="", blocked_by=[20, 21]), Issue(20), Issue(21))
    removed = _writer(key_on=True).remove(10, 20)
    assert removed.outcome == wait_writes.REMOVED
    assert world.issues[10].blocked_by == [21]


def test_textual_removes_the_typed_line_and_writes_the_declaration_in_one_write(world) -> None:
    world.add(_task(10, deps="- Blocked by: #20, which decides"), Issue(20))
    removed = _writer(selection=TEXTUAL, key_on=True).remove(10, 20, declaration=True)
    assert removed.outcome == wait_writes.REMOVED
    assert world.writes == [("body", 10)]
    section = _section(world, 10)
    assert section.typed == () and len(section.declarations) == 1


def test_removing_a_wait_not_recorded_writes_nothing(world) -> None:
    world.add(_task(10), Issue(20))
    assert _writer().remove(10, 20).outcome == wait_writes.ALREADY
    assert world.writes == []


def test_across_an_edge_the_owners_link_goes_before_the_awaited_issues(world) -> None:
    world.add(
        Issue(
            7, title="[Feature] Branched", body="Integration: integration/big\nEPIC: #1\n", parent=1
        ),
        Issue(30, body="Integration: integration/big\nFeature: #7\n", parent=7),
        _task(10, deps="", parent=6, blocked_by=[30, 7, 40]),
        Issue(40),
    )
    removed = _writer().remove(10, 30)
    assert removed.outcome == wait_writes.REMOVED
    assert world.writes == [("unlink", 10, 7), ("unlink", 10, 30)]


@pytest.mark.parametrize(
    ("key_on", "deps"),
    [(True, ""), (False, wait_lines.prose_line(20))],
    ids=["key-on-links-alone", "key-off-with-prose"],
)
def test_links_that_cannot_be_read_refuse_the_removal_and_leave_the_link(
    world, key_on: bool, deps: str
) -> None:
    # With the key on no line of prose names the wait, so the link is its only
    # record: a failed read of the links never reads as the wait being gone.
    world.add(_task(10, deps=deps, blocked_by=[20]), Issue(20))
    world.links_fail.add(10)
    removed = _writer(key_on=key_on).remove(10, 20, declaration=True)
    assert removed.outcome == wait_writes.REFUSED and not removed.ok
    assert "#10's blocked-by links could not be read" in removed.detail
    assert "nothing was written" in removed.detail
    assert world.writes == []
    assert world.issues[10].blocked_by == [20]


def test_an_awaited_record_that_cannot_be_read_refuses_the_removal(world) -> None:
    # Unread, the record cannot tell whether the wait has an owner's link too.
    world.add(_task(10, deps="", blocked_by=[20]), Issue(20))
    world.unreadable.add(20)
    removed = _writer().remove(10, 20)
    assert removed.outcome == wait_writes.REFUSED
    assert "#20's record could not be read" in removed.detail
    assert world.writes == []


def test_an_owner_that_cannot_be_told_refuses_the_removal(world) -> None:
    world.add(
        Issue(
            30,
            body="Integration: integration/big\nFeature: #7\n",
            parent=7,
            parent_repo="other/repo",
        ),
        _task(10, deps="", parent=6, blocked_by=[30]),
    )
    removed = _writer().remove(10, 30)
    assert removed.outcome == wait_writes.REFUSED
    assert "the owner of `integration/big`" in removed.detail
    assert world.writes == []
    assert world.issues[10].blocked_by == [30]


def test_in_the_typed_form_unread_links_leave_the_last_wait_to_the_declaration(world) -> None:
    world.add(_task(10, deps="- Blocked by: #20, which decides"), Issue(20))
    world.links_fail.add(10)
    refused = _writer(selection=TEXTUAL, key_on=True).remove(10, 20)
    assert refused.outcome == wait_writes.REFUSED
    assert "#10's blocked-by links could not be read" in refused.detail
    assert world.writes == []
    removed = _writer(selection=TEXTUAL, key_on=True).remove(10, 20, declaration=True)
    assert removed.outcome == wait_writes.REMOVED
    section = _section(world, 10)
    assert section.typed == () and len(section.declarations) == 1


@pytest.mark.parametrize("selection", [NATIVE, TEXTUAL], ids=["native", "textual"])
def test_an_end_that_cannot_be_told_keeps_the_declaration_passed(world, selection) -> None:
    # #20 is closed with no word of how, so its end cannot be told: that leaves the
    # list of #10's waits whole, and the declaration passed is written.
    native = selection is NATIVE
    deps = "" if native else "- Blocked by: #20, which decides"
    world.add(_task(10, deps=deps, blocked_by=[20] if native else []), Issue(20, state="closed"))
    removed = _writer(selection=selection, key_on=True).remove(10, 20, declaration=True)
    assert removed.outcome == wait_writes.REMOVED
    assert "declares that it waits for nothing" in removed.detail
    assert len(_section(world, 10).declarations) == 1


# ---- declaring ---------------------------------------------------------------------


def test_the_declaration_is_written_only_on_an_issue_with_no_wait(world) -> None:
    world.add(_task(10, deps=""), _task(11, deps="- Blocked by: #20"), Issue(20))
    assert _writer().declare(10).outcome == wait_writes.WRITTEN
    assert len(_section(world, 10).declarations) == 1
    refused = _writer().declare(11)
    assert refused.outcome == wait_writes.REFUSED
    assert "do not stand together" in refused.detail


def test_links_that_cannot_be_read_refuse_the_declaration(world) -> None:
    world.add(_task(10, deps=""), Issue(20))
    world.links_fail.add(10)
    refused = _writer().declare(10)
    assert refused.outcome == wait_writes.REFUSED
    assert "#10's blocked-by links could not be read" in refused.detail
    assert world.writes == []


@pytest.mark.parametrize(
    ("selection", "line"),
    [(TEXTUAL, wait_lines.typed_line(20)), (NATIVE, wait_lines.prose_line(20))],
    ids=["textual", "native"],
)
def test_a_body_whose_lines_end_in_crlf_keeps_the_line_written(world, selection, line) -> None:
    # A body edited in GitHub's web editor, its footer among it: the stamp the
    # write carries never cuts the line it adds.
    footer = (
        "<!-- pkit-provenance:start -->\n\n---\n<sub>pkit</sub>\n<!-- pkit-provenance:end -->\n"
    )
    body = f"Feature: #5\n\n## What\n\nx\n\n{footer}".replace("\n", "\r\n")
    task = Issue(10, body=body, parent=5)
    world.add(task, Issue(20))
    assert _writer(selection=selection).add(10, 20).outcome == wait_writes.WRITTEN
    assert line in world.issues[10].body.splitlines()
    world.writes.clear()
    assert _writer(selection=selection).add(10, 20).outcome == wait_writes.ALREADY
    assert world.writes == []


# ---- an edit, checked whole --------------------------------------------------------


def test_an_edit_whose_removals_leave_no_wait_is_refused_whole(world) -> None:
    world.add(_task(10, deps="", blocked_by=[20, 21]), Issue(20), Issue(21))
    refused = _writer(key_on=True).refusals(10, removes=(20, 21))
    assert refused == (
        "#20 and #21 are #10's last own waits, and with the checks on a Task declares its "
        "waits or that it waits for nothing: pass the declaration (`Blocked by: nothing`) "
        "with the removal",
    )
    assert _writer(key_on=True).refusals(10, removes=(20, 21), declaration=True) == ()
    # A wait added in the same edit is a wait the Task keeps.
    world.add(Issue(22))
    assert _writer(key_on=True).refusals(10, adds=(22,), removes=(20, 21)) == ()
    # With the key off the last wait goes without the declaration.
    assert _writer().refusals(10, removes=(20, 21)) == ()
    assert world.writes == []


def test_an_edit_names_every_refusal_of_its_adds_and_removals(world) -> None:
    world.add(
        Issue(
            7, title="[Feature] Branched", body="Integration: integration/big\nEPIC: #1\n", parent=1
        ),
        Issue(30, body="Integration: integration/big\nFeature: #7\n", parent=7),
        # #10 lies under #7, the owner of the branch: a wait on #30 is a wait on #7 too.
        _task(10, deps="", parent=7, blocked_by=[20]),
        Issue(20),
    )
    world.unreadable.add(20)
    refused = _writer().refusals(10, adds=(30, 1), removes=(20,))
    assert len(refused) == 3
    assert "the branch's owner #7 too" in refused[0]
    assert "#1 is an ancestor of #10" in refused[1]
    assert "#20's record could not be read" in refused[2]
    assert world.writes == []


def test_an_edit_that_adds_a_wait_beside_the_declaration_or_adds_and_removes_one_is_refused(
    world,
) -> None:
    world.add(_task(10, deps="", blocked_by=[20]), Issue(20), Issue(21))
    assert "do not stand together" in _writer().refusals(10, adds=(21,), declaration=True)[0]
    assert "both added and removed" in _writer().refusals(10, adds=(20,), removes=(20,))[0]


def test_the_declaration_beside_removals_that_leave_other_waits_is_refused(world) -> None:
    """`--remove-wait 20 --waits-on-nothing` on a Task that waits on #21 too would
    write no declaration, so the edit is refused rather than drop it unsaid."""
    world.add(_task(10, deps="", blocked_by=[20, 21]), Issue(20), Issue(21))
    for key_on in (True, False):
        [refused] = _writer(key_on=key_on).refusals(10, removes=(20,), declaration=True)
        assert refused.startswith("#10 still waits on #21 once the removal is written")
    assert world.writes == []
