"""What filing an issue and editing its body report of its waits — `_lib/wait_filing`
([pkit:ADR-109] point 8, [project-management:DEC-085-issue-waits] points 4, 6, 7
and 11).

A body is filed or written as given. The issues its typed lines await are compared
before and after, and each one it adds that the writer would refuse, or that lies in
the form the project did not select, is reported. A Task that declares neither a wait
nor that it waits for nothing is refused with the key on, and reported otherwise. A
hint of a wait that no wait names is flagged: text that places the Task after an open
issue, or that cites a record its branch does not hold as accepted.

GitHub is faked by `World` (`tests/pm_waits_world`).
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.in_process import CAPABILITIES, load
from tests.pm_waits_world import Issue, World

(wait_filing, waits, wait_writes, wait_links, containment, axis_labels, waits_key, dids) = load(
    "project-management",
    "wait_filing",
    "waits",
    "wait_writes",
    "wait_links",
    "containment",
    "axis_labels",
    "waits_key",
    "decision_ids",
)

ROOT = CAPABILITIES / "project-management"
ISSUE_TYPES = YAML(typ="safe").load((ROOT / "schemas" / "issue-types.yaml").read_text("utf-8"))
NATIVE = axis_labels.WaitsSelection()
TEXTUAL = axis_labels.WaitsSelection("textual")
ON = waits_key.Key("on", "`waits_checks` is on")
OFF = waits_key.Key("off", "`waits_checks` is off")
UNREAD = waits_key.Key("unread", "`waits_checks` could not be read: no default branch")
HEAD = "Feature: #5\n\n## What\n\nIt is.\n"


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
    )


def _check(
    body: str,
    *,
    before: str | None = None,
    issue: int | None = 10,
    selection=NATIVE,
    key=OFF,
    records=None,
    **kw: Any,
) -> list[tuple[str, str, str]]:
    reader = waits.Reader({}, selection=selection, issue_types=ISSUE_TYPES)
    writer = wait_writes.Writer(
        {},
        reader=reader,
        selection=selection,
        key_on=key.on,
        issue_types=ISSUE_TYPES,
        capability_root=ROOT,
    )
    kw.setdefault("parents", (5,) if issue is None else ())
    given = wait_filing.Body(body=body, before=before, issue=issue, task=True, **kw)
    return wait_filing.check(given, writer=writer, reader=reader, key=key, records=records)


def _labels(findings) -> list[str]:
    return [label for _severity, label, _detail in findings]


def _deps(*lines: str) -> str:
    return HEAD + "\n## Dependencies\n\n" + "\n".join(lines) + "\n"


# ---- the typed lines a body adds ---------------------------------------------------


def test_a_typed_line_the_writer_would_refuse_is_reported_not_refused(world) -> None:
    findings = _check(_deps("- Blocked by: #5", "- Blocked by: other/repo#3"), selection=TEXTUAL)
    refused = [f for f in findings if f[1] == wait_filing.REFUSED_LINE]
    assert [severity for severity, _l, _d in refused] == ["warning", "warning"]
    assert "#5 is an ancestor of #10" in refused[0][2]
    assert "other/repo#3 names no issue of this repository" in refused[1][2]


def test_at_filing_a_line_is_checked_against_the_parents_the_task_is_filed_under(world) -> None:
    findings = _check(_deps("- Blocked by: #1"), issue=None, selection=TEXTUAL)
    assert _labels(findings) == [wait_filing.REFUSED_LINE]
    assert "#1 is an ancestor of the issue" in findings[0][2]


def test_a_typed_line_where_links_are_selected_says_how_to_record_it(world) -> None:
    [finding] = _check(_deps("- Blocked by: #20"))
    assert finding[1] == wait_filing.OTHER_FORM
    assert "`pkit pm edit-issue 10 --add-wait 20`" in finding[2]
    assert _check(_deps("- Blocked by: #20"), selection=TEXTUAL) == []


def test_only_the_issues_a_body_adds_are_reported(world) -> None:
    before = _deps("- Blocked by: #20")
    assert _check(_deps("- Blocked by: #20, reworded"), before=before) == []
    assert _labels(_check(_deps("- Blocked by: #20", "- Blocked by: #5"), before=before)) == [
        wait_filing.REFUSED_LINE,
        wait_filing.OTHER_FORM,
    ]


# ---- the declaration -------------------------------------------------------------


def test_a_task_declaring_neither_is_a_hard_reject_with_the_key_on(world) -> None:
    [finding] = _check(HEAD, key=ON)
    assert finding[:2] == ("hard-reject", wait_filing.UNDECLARED)


def test_with_the_key_off_it_is_a_warning_and_unread_says_why(world) -> None:
    assert [f[:2] for f in _check(HEAD)] == [("warning", wait_filing.UNDECLARED)]
    assert [f[:2] for f in _check(HEAD, key=UNREAD)] == [
        ("warning", wait_filing.KEY_UNREAD),
        ("warning", wait_filing.UNDECLARED),
    ]


@pytest.mark.parametrize(
    ("body", "kw"),
    [
        (_deps("- Blocked by: nothing"), {}),
        (_deps("- Blocked by: #20"), {"selection": TEXTUAL}),
        (HEAD, {"waits_on": (20,)}),
        (HEAD, {"declares": True}),
    ],
)
def test_a_wait_or_the_declaration_in_either_place_declares(world, body, kw) -> None:
    assert wait_filing.UNDECLARED not in _labels(_check(body, key=ON, **kw))


def test_an_edit_reads_the_tasks_links_and_says_where_it_cannot(world) -> None:
    world.issues[10].blocked_by = [20]
    assert _check(HEAD, key=ON) == []
    assert _labels(_check(HEAD, key=ON, removes=(20,))) == [wait_filing.UNDECLARED]
    world.issues[10].blocked_by = []
    world.links_fail.add(10)
    world.schema = "fails"
    assert _labels(_check(HEAD, key=ON)) == [wait_filing.UNTOLD]


# ---- hints of a wait ---------------------------------------------------------------


def test_a_hint_of_an_open_issue_no_wait_names_is_flagged(world) -> None:
    body = _deps("- Blocked by: nothing") + "\nIt starts after #20 lands, once #21 has.\n"
    [finding] = _check(body)
    assert finding[:2] == ("warning", wait_filing.HINT)
    assert "after #20" in finding[2]


def test_a_hint_a_wait_names_or_of_the_chain_is_not_flagged(world) -> None:
    body = _deps("- Blocked by: #20") + "\nIt needs #20, and comes after #5 and #10.\n"
    assert wait_filing.HINT not in _labels(_check(body, selection=TEXTUAL))
    hinted = HEAD + "\nIt waits on #20.\n"
    assert wait_filing.HINT not in _labels(_check(hinted, waits_on=(20,)))
    assert wait_filing.HINT in _labels(_check(hinted))


def test_a_hint_in_a_comment_a_fence_or_a_code_span_is_not_read(world) -> None:
    body = _deps("- Blocked by: nothing") + (
        "\n<!-- after #20 -->\n```\nafter #20\n```\n`after #20`\n"
    )
    assert _check(body) == []


def test_a_record_its_branch_does_not_hold_as_accepted_is_flagged(world) -> None:
    body = _deps("- Blocked by: nothing") + "\nIt follows ADR-901, ADR-902 and COR-001.\n"
    asked: list[tuple[list[str], str | None]] = []

    def records(ids, slug):
        asked.append((list(ids), slug))
        return {"ADR-901": "proposed", "ADR-902": None, "COR-001": "accepted"}

    findings = _check(body, records=records)
    assert asked == [(["ADR-901", "ADR-902", "COR-001"], None)]
    details = [detail for _s, label, detail in findings if label == wait_filing.HINT]
    assert len(details) == 2
    assert "ADR-901, and the default branch holds it as proposed" in details[0]
    assert "ADR-902, and the default branch does not hold it" in details[1]


def test_a_task_on_an_integration_branch_reads_its_records_there(world) -> None:
    body = "Integration: integration/big\n" + _deps("- Blocked by: nothing") + "\nPer ADR-901.\n"
    findings = _check(body, records=lambda ids, slug: f"read at {slug}")
    assert findings[0][2].endswith("on `integration/big` could not be told: read at big")


# ---- the records' statuses, from git objects ---------------------------------------


def test_record_states_reads_each_status_at_the_default_branch(monkeypatch) -> None:
    held = {
        "a.md": "---\nid: ADR-901\nstatus: proposed\n---\n",
        "b.md": "---\nid: COR-001\nstatus: accepted\n---\n",
    }

    def git(args: list[str]) -> subprocess.CompletedProcess[str]:
        if args[0] == "ls-tree":
            path = args[-1]
            return subprocess.CompletedProcess(args, 0, f"{path}\0" if path in held else "", "")
        path = args[-1].split(":", 1)[1]
        return subprocess.CompletedProcess(args, 0, held[path], "")

    branch = wait_filing.default_branch.Branch("main", True, "origin/main", "abc1234", None)
    reading = wait_filing.default_branch.Reading(branch, None)
    monkeypatch.setattr(wait_filing.default_branch, "read", lambda **_k: reading)
    lookup = dids.once(
        lambda ids: dids.Answered(
            {"ADR-901": True, "COR-001": True, "ADR-903": True},
            {"ADR-901": "a.md", "COR-001": "b.md", "ADR-903": "c.md"},
        )
    )
    states = wait_filing.record_states(Path("."), lookup=lookup, git=git)
    assert states(["ADR-901", "COR-001", "ADR-903"], None) == {
        "ADR-901": "proposed",
        "COR-001": "accepted",
        "ADR-903": None,
    }
    # The records not looked up give no status: the check of the cited ids says so.
    missing = wait_filing.record_states(Path("."), lookup=lambda ids: dids.NotChecked("no"))
    assert missing(["ADR-901"], None) == {}


def test_a_superseded_record_is_a_hint_and_says_to_cite_what_supersedes_it(world) -> None:
    body = _deps("- Blocked by: nothing") + "\nIt follows ADR-901.\n"
    [detail] = [
        detail
        for _s, label, detail in _check(body, records=lambda ids, slug: {"ADR-901": "superseded"})
        if label == wait_filing.HINT
    ]
    assert "the default branch holds it as superseded" in detail
    assert "cite the record that supersedes it" in detail


def test_validate_issue_reads_the_hints_of_a_task_alone(world) -> None:
    reader = waits.Reader({}, selection=NATIVE, issue_types=ISSUE_TYPES)
    writer = wait_writes.Writer(
        {},
        reader=reader,
        selection=NATIVE,
        key_on=False,
        issue_types=ISSUE_TYPES,
        capability_root=ROOT,
    )
    body = _deps("- Blocked by: nothing") + "\nOnce #20 lands.\n"
    task = wait_filing.Body(body=body, before=None, issue=10, task=True)
    [(severity, label, _detail)] = wait_filing.hints(task, writer=writer, reader=reader)
    assert (severity, label) == (wait_filing.WARNING, wait_filing.HINT)
    feature = wait_filing.Body(body=body, before=None, issue=10, task=False)
    assert wait_filing.hints(feature, writer=writer, reader=reader) == []


def test_a_record_the_tasks_own_branch_changes_is_no_hint(monkeypatch, tmp_path) -> None:
    def git(*args: str) -> str:
        done = subprocess.run(
            ["git", "-C", str(tmp_path), *args], capture_output=True, text=True, check=True
        )
        return done.stdout.strip()

    git("init", "-q", "-b", "main")
    git("config", "user.email", "t@example.com")
    git("config", "user.name", "T")
    git("config", "commit.gpgsign", "false")
    git("config", "core.hooksPath", os.devnull)
    (tmp_path / "README.md").write_text("a\n", "utf-8")
    git("add", "README.md")
    git("commit", "-q", "-m", "a")
    main = git("rev-parse", "HEAD")
    for branch, path in (
        ("feat/10-mine", "adr/ADR-901-a.md"),
        ("feat/11-other", "adr/ADR-902-b.md"),
    ):
        git("checkout", "-q", "-b", branch, "main")
        (tmp_path / "adr").mkdir(exist_ok=True)
        (tmp_path / path).write_text("---\nstatus: proposed\n---\n", "utf-8")
        git("add", path)
        git("commit", "-q", "-m", path)
    branch = wait_filing.default_branch.Branch("main", True, "main", main, None)
    reading = wait_filing.default_branch.Reading(branch, None)
    monkeypatch.setattr(wait_filing.default_branch, "read", lambda **_k: reading)
    lookup = lambda ids: dids.Answered(  # noqa: E731
        {"ADR-901": True, "ADR-902": True},
        {"ADR-901": "adr/ADR-901-a.md", "ADR-902": "adr/ADR-902-b.md"},
    )
    states = wait_filing.record_states(tmp_path, issue=10, lookup=lookup)
    assert states(["ADR-901", "ADR-902"], None) == {"ADR-902": None}
    unowned = wait_filing.record_states(tmp_path, lookup=lookup)
    assert unowned(["ADR-901", "ADR-902"], None) == {"ADR-901": None, "ADR-902": None}
