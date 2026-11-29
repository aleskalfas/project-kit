"""The waits seam's reader — `_lib/waits` ([pkit:ADR-109] points 1 to 4 and 6).

One reader gives an issue's waits, read from the tracker's blocked-by links and the
typed lines of its `## Dependencies` section alike, with its own waits and its
ancestors', two verdicts on whether its answer is whole, and findings with no
severity. A failed read of links is attributed by asking the tracker's schema, and a
project's no-links declaration answers what that leaves open. Read issue by issue,
or over a listing whose rows carry each issue's links, one issue gets one answer.

GitHub is faked by `World`, which answers every `gh` call the reader and the
containment seam make, and records them.
"""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass, field
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.in_process import CAPABILITIES, load

(waits, containment, axis_labels) = load(
    "project-management", "waits", "containment", "axis_labels"
)

ISSUE_TYPES = YAML(typ="safe").load(
    (CAPABILITIES / "project-management" / "schemas" / "issue-types.yaml").read_text(
        encoding="utf-8"
    )
)
API = "https://api.github.com"
HERE = "o/r"
NATIVE = axis_labels.WaitsSelection()
TEXTUAL = axis_labels.WaitsSelection("textual")
DECLARED = axis_labels.WaitsSelection("textual", no_links=True)


@dataclass
class Issue:
    number: int
    title: str = "[Task] A task"
    body: str = "Feature: #5\n\n## Dependencies\n\n- Blocked by: nothing\n"
    state: str = "open"
    reason: str | None = None
    parent: int | None = None
    parent_repo: str = HERE
    blocked_by: list[int | str] = field(default_factory=list)
    repo: str = HERE


#: The path of one issue's REST record, its number captured.
_ISSUE = r"repos/\{owner\}/\{repo\}/issues/(\d+)"


def _url(repo: str, number: int, kind: str = "issues") -> str:
    return f"https://github.com/{repo}/{kind}/{number}"


@dataclass
class World:
    """GitHub, as the reader and the containment seam read it."""

    issues: dict[int, Issue] = field(default_factory=dict)
    #: Issues of another repository a link may name, by `owner/repo#N`.
    elsewhere: dict[str, Issue] = field(default_factory=dict)
    links_fail: set[int] = field(default_factory=set)
    unreadable: set[int] = field(default_factory=set)
    pull_requests: set[int] = field(default_factory=set)
    #: What the schema says: it has `blockedBy`, it has none, or it cannot be read.
    schema: str = "has"
    #: Whether `gh issue list` knows the `blockedBy` field.
    listing_links: bool = True
    #: How many of an issue's links a listing's row carries, where fewer than all.
    listed_only: dict[int, int] = field(default_factory=dict)
    #: The issues each merged pull request of an integration branch names as closed.
    merged: dict[str, list[int]] = field(default_factory=dict)
    calls: list[list[str]] = field(default_factory=list)

    def add(self, *issues: Issue) -> World:
        for issue in issues:
            self.issues[issue.number] = issue
        return self

    def __call__(self, argv: list[str], config: Any = None, **_: Any):
        self.calls.append(list(argv))
        if argv[:3] == ["gh", "api", "graphql"]:
            return self._schema(argv)
        if argv[:3] == ["gh", "issue", "list"]:
            return self._list(argv)
        if argv[:3] == ["gh", "pr", "list"]:
            head = argv[argv.index("--head") + 1]
            closing = self.merged.get(head)
            if closing is None:
                return _ok([])
            refs = [{"number": number} for number in closing]
            return _ok([{"number": 900, "closingIssuesReferences": refs}])
        path = argv[-1]
        if m := re.fullmatch(rf"{_ISSUE}/dependencies/blocked_by.*", path):
            return self._links(int(m.group(1)))
        if m := re.fullmatch(rf"{_ISSUE}/sub_issues", path):
            return self._children(int(m.group(1)))
        if m := re.fullmatch(_ISSUE, path):
            return self._record_of(int(m.group(1)))
        raise AssertionError(f"unexpected gh call {argv}")

    def calls_to(self, needle: str) -> int:
        return sum(1 for argv in self.calls if any(needle in part for part in argv))

    # ---- answers --------------------------------------------------------------

    def record(self, issue: Issue) -> dict[str, Any]:
        record: dict[str, Any] = {
            "number": issue.number,
            "node_id": f"I_{issue.number}",
            "title": issue.title,
            "body": issue.body,
            "labels": [],
            "state": issue.state,
            "state_reason": issue.reason,
            "milestone": None,
            "repository_url": f"{API}/repos/{issue.repo}",
        }
        if issue.parent is not None:
            record["parent_issue_url"] = f"{API}/repos/{issue.parent_repo}/issues/{issue.parent}"
        return record

    def _record_of(self, number: int):
        if number in self.unreadable or number not in self.issues:
            return subprocess.CompletedProcess([], 1, "", "gh: Not Found (HTTP 404)\n")
        record = self.record(self.issues[number])
        if number in self.pull_requests:
            record["pull_request"] = {"url": "u"}
        return _ok(record)

    def _blocking(self, issue: Issue) -> list[Issue]:
        out: list[Issue] = []
        for ref in issue.blocked_by:
            out.append(self.elsewhere[ref] if isinstance(ref, str) else self.issues[ref])
        return out

    def _links(self, number: int):
        if number in self.links_fail:
            return subprocess.CompletedProcess([], 1, "", "gh: Not Found (HTTP 404)\n")
        return _ok([[self.record(issue) for issue in self._blocking(self.issues[number])]])

    def _children(self, number: int):
        children = [
            {
                "number": issue.number,
                "id": issue.number * 1000,
                "repository_url": f"{API}/repos/{HERE}",
                "parent_issue_url": f"{API}/repos/{HERE}/issues/{number}",
            }
            for issue in self.issues.values()
            if issue.parent == number and issue.parent_repo == HERE
        ]
        return _ok(children)

    def _schema(self, argv: list[str]):
        if self.schema == "fails":
            return subprocess.CompletedProcess(argv, 1, "", "gh: HTTP 502\n")
        names = ["number", "title", *(["blockedBy"] if self.schema == "has" else [])]
        return _ok({"data": {"__type": {"fields": [{"name": name} for name in names]}}})

    def _list(self, argv: list[str]):
        fields = argv[argv.index("--json") + 1].split(",")
        if "blockedBy" in fields and not self.listing_links:
            return subprocess.CompletedProcess(argv, 1, "", 'Unknown JSON field: "blockedBy"\n')
        rows = [self._row(issue, fields) for issue in self.issues.values()]
        return _ok(rows)

    def _row(self, issue: Issue, fields: list[str]) -> dict[str, Any]:
        row: dict[str, Any] = {}
        for name in fields:
            if name == "number":
                row[name] = issue.number
            elif name in ("title", "body"):
                row[name] = getattr(issue, name)
            elif name == "state":
                row[name] = issue.state.upper()
            elif name == "stateReason":
                row[name] = issue.reason.upper() if issue.reason else None
            elif name == "labels":
                row[name] = []
            elif name == "blockedBy":
                blocking = self._blocking(issue)
                carried = blocking[: self.listed_only.get(issue.number, len(blocking))]
                row[name] = {
                    "nodes": [
                        {"number": b.number, "url": _url(b.repo, b.number), "state": b.state}
                        for b in carried
                    ],
                    "totalCount": len(blocking),
                }
            else:
                row[name] = None
        return row


def _ok(document: Any) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], 0, json.dumps(document), "")


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch) -> World:
    fake = World()
    monkeypatch.setattr(waits, "_gh_call", fake)
    monkeypatch.setattr(containment, "_gh_call", fake)
    monkeypatch.setattr(waits, "_default_branch", lambda config: "main")
    waits.forget_service_answers()
    return fake


def _reader(selection=NATIVE):
    return waits.Reader({}, selection=selection, issue_types=ISSUE_TYPES)


def _feature(number: int = 5, **kwargs: Any) -> Issue:
    kwargs.setdefault("title", "[Feature] A feature")
    under_epic = kwargs.get("parent") == 1
    kwargs.setdefault("body", "EPIC: #1\n" if under_epic else "Milestone: [#3](../milestone/3)\n")
    return Issue(number, **kwargs)


def _task(number: int = 10, deps: str = "- Blocked by: nothing", **kwargs: Any) -> Issue:
    kwargs.setdefault("parent", 5)
    return Issue(number, body=f"Feature: #5\n\n## Dependencies\n\n{deps}\n", **kwargs)


def _kinds(answer) -> list[str]:
    return [finding.kind for finding in answer.findings]


# ---- the waits, links and typed lines alike -------------------------------------


def test_links_and_typed_lines_are_read_alike_and_a_wait_in_both_counts_once(world) -> None:
    world.add(
        _feature(),
        _task(deps="- Blocked by: #21\n- Blocked by: #22, which decides", blocked_by=[20, 22]),
        Issue(20), Issue(21), Issue(22),
    )  # fmt: skip
    answer = _reader().read(10)
    forms = {wait.awaited: wait.forms for wait in answer.own_waits}
    assert forms == {20: ("link",), 22: ("link", "line"), 21: ("line",)}
    assert {wait.end for wait in answer.waits} == {"open"}
    assert answer.own.whole and answer.ancestors is not None and answer.ancestors.whole
    # A wait recorded only in the form the project did not select is reported, with
    # how to record it.
    other = answer.of_kind(waits.OTHER_FORM)
    assert [finding.issues for finding in other] == [(10, 21)]
    assert "link #10 as blocked by #21" in other[0].detail
    assert [f.issues for f in _reader(TEXTUAL).read(10).of_kind(waits.OTHER_FORM)] == [(10, 20)]


def test_the_issues_the_section_names_are_given_beside_the_waits(world) -> None:
    world.add(_feature(), _task(deps="- after #30 and #31", blocked_by=[]), Issue(30), Issue(31))
    answer = _reader().read(10)
    assert answer.named == (30, 31)
    assert answer.waits == ()


# ---- the declaration -------------------------------------------------------------


def test_a_task_declares_its_waits_or_that_it_waits_for_nothing(world) -> None:
    world.add(_feature(), _task(), _task(11, deps="- prose only"), Issue(20))
    assert _reader().read(10).declares_nothing
    assert waits.UNDECLARED not in _kinds(_reader().read(10))
    undeclared = _reader().read(11)
    assert not undeclared.declares_nothing
    assert _kinds(undeclared).count(waits.UNDECLARED) == 1


def test_the_declaration_beside_a_wait_is_reported_and_the_wait_counts(world) -> None:
    world.add(_feature(), _task(blocked_by=[20]), Issue(20))
    answer = _reader().read(10)
    assert [wait.awaited for wait in answer.own_waits] == [20]
    assert waits.DECLARATION_BESIDE_WAIT in _kinds(answer)


def test_an_issue_other_than_a_task_is_never_undeclared(world) -> None:
    world.add(_feature(parent=1), Issue(1, title="[EPIC] An epic", body=""))
    assert waits.UNDECLARED not in _kinds(_reader().read(5))


def test_a_line_of_the_label_that_names_neither_is_reported(world) -> None:
    world.add(_feature(), _task(deps="- Blocked by: nothing\n- Blocked by: the release"))
    assert waits.NEITHER in _kinds(_reader().read(10))


# ---- the ancestors -----------------------------------------------------------------


def test_an_ancestors_wait_is_the_tasks_too_and_own_only_walks_no_ancestor(world) -> None:
    world.add(_feature(parent=1, blocked_by=[30]), Issue(1, title="[EPIC] E", body=""),
              _task(), Issue(30))  # fmt: skip
    answer = _reader().read(10)
    assert [(w.holder, w.awaited, w.inherited) for w in answer.waits] == [(5, 30, True)]
    assert answer.own_waits == ()
    assert answer.ancestors is not None and answer.ancestors.whole
    # The section does not name the inherited wait, which holds nothing while the
    # key is off.
    assert waits.NOT_NAMED in _kinds(answer)

    world.calls.clear()
    alone = _reader().read(10, own_only=True)
    assert alone.waits == () and alone.ancestors is None
    assert world.calls_to("issues/5") == 0


def test_a_parent_in_another_repository_leaves_the_ancestors_verdict_not_whole(world) -> None:
    world.add(_task(parent=7, parent_repo="x/y"))
    answer = _reader().read(10)
    assert answer.own.whole
    assert answer.ancestors is not None and not answer.ancestors.whole
    assert "x/y#7 is in another repository" in answer.ancestors.reasons[0]
    # Its two records disagree, said in the containment seam's words.
    assert waits.PARENTS_DISAGREE in _kinds(answer)


def test_a_parent_whose_record_cannot_be_read_leaves_the_ancestors_verdict_not_whole(
    world,
) -> None:
    world.add(_feature(), _task())
    world.unreadable.add(5)
    answer = _reader().read(10)
    assert answer.own.whole
    assert answer.ancestors is not None and not answer.ancestors.whole
    assert "#5's record could not be read" in answer.ancestors.reasons[0]


def test_the_issues_own_record_unread_leaves_both_verdicts_not_whole(world) -> None:
    world.unreadable.add(10)
    answer = _reader().read(10)
    assert not answer.own.whole
    assert answer.ancestors is not None and not answer.ancestors.whole


def test_a_wait_on_the_issue_itself_or_on_its_ancestor_is_reported(world) -> None:
    world.add(_feature(), _task(deps="- Blocked by: #10\n- Blocked by: #5"))
    kinds = _kinds(_reader().read(10))
    assert waits.ON_ITSELF in kinds and waits.ON_ANCESTOR in kinds


def test_a_containers_wait_on_the_task_under_it_is_the_tasks_wait_on_itself(world) -> None:
    world.add(_feature(blocked_by=[10]), _task())
    answer = _reader().read(10)
    assert [f.issues for f in answer.of_kind(waits.ON_ITSELF)] == [(5, 10)]


# ---- an awaited issue's end -------------------------------------------------------


@pytest.mark.parametrize(
    ("state", "reason", "end"),
    [
        ("open", None, "open"),
        ("closed", "completed", "ended"),
        ("closed", "not_planned", "open"),
        ("closed", None, "unknown"),
    ],
)
def test_a_wait_ends_once_its_issue_closed_as_completed(world, state, reason, end) -> None:
    world.add(_feature(), _task(deps="- Blocked by: #20"), Issue(20, state=state, reason=reason))
    answer = _reader().read(10)
    assert [wait.end for wait in answer.waits] == [end]
    assert answer.own.whole is (end != "unknown")
    assert (waits.CLOSED_NOT_LANDED in _kinds(answer)) is (reason == "not_planned")


def test_a_wait_that_names_no_issue_of_the_repository_cannot_be_told(world) -> None:
    world.elsewhere["a/b#3"] = Issue(3, repo="a/b")
    world.add(
        _feature(),
        _task(deps="- Blocked by: other/repo#4\n- Blocked by: #40", blocked_by=["a/b#3"]),
    )
    world.pull_requests.add(40)
    world.issues[40] = Issue(40)
    answer = _reader().read(10)
    assert sorted(wait.reference for wait in answer.waits) == ["#40", "a/b#3", "other/repo#4"]
    assert all(wait.awaited is None and wait.end == "unknown" for wait in answer.waits)
    assert len(answer.of_kind(waits.NO_ISSUE)) == 3
    assert not answer.own.whole


def test_a_container_lands_once_each_child_closed_as_completed_has_landed(world) -> None:
    world.add(
        _feature(),
        _task(deps="- Blocked by: #40"),
        Issue(40, title="[Feature] Done", body="", state="closed", reason="completed"),
        Issue(41, body="Feature: #40\n", parent=40, state="closed", reason="completed"),
        Issue(42, body="Feature: #40\n", parent=40, state="closed", reason="not_planned"),
    )
    assert [wait.end for wait in _reader().read(10).waits] == ["ended"]

    world.issues[41].reason = None
    answer = _reader().read(10)
    assert [wait.end for wait in answer.waits] == ["unknown"]
    assert "#41 is closed" in (answer.waits[0].why or "")
    assert not answer.own.whole


def test_a_wait_across_an_integration_branch_waits_on_its_owner(world) -> None:
    marked = "Integration: integration/big\n"
    world.add(
        _feature(),
        _task(deps="- Blocked by: #50"),
        Issue(49, title="[Feature] Owner", body=marked, state="closed",
              reason="completed"),
        Issue(50, body=f"{marked}Feature: #49\n", parent=49, state="closed", reason="completed"),
    )  # fmt: skip
    assert [wait.end for wait in _reader().read(10).waits] == ["open"]
    world.merged["integration/big"] = [49]
    assert [wait.end for wait in _reader().read(10).waits] == ["ended"]


def test_two_issues_under_one_integration_branch_need_no_owner(world) -> None:
    marked = "Integration: integration/big\n"
    world.add(
        _feature(),
        Issue(10, body=f"{marked}Feature: #5\n\n## Dependencies\n\n- Blocked by: #50\n", parent=5),
        Issue(50, body=f"{marked}Feature: #5\n", state="closed", reason="completed"),
    )
    assert [wait.end for wait in _reader().read(10).waits] == ["ended"]
    assert world.calls_to("pr") == 0


def test_a_container_closed_before_its_childs_work_landed_leaves_the_wait_open(world) -> None:
    world.add(
        _feature(),
        _task(deps="- Blocked by: #40"),
        Issue(40, title="[Feature] F", body="", state="closed", reason="completed"),
        Issue(41, body="Integration: integration/side\nFeature: #40\n", parent=40, state="closed",
              reason="completed"),
    )  # fmt: skip
    answer = _reader().read(10)
    assert [wait.end for wait in answer.waits] == ["open"]
    assert "before its child #41's work landed" in (answer.waits[0].why or "")


# ---- a failed read of links ---------------------------------------------------------


def test_a_failed_read_where_the_schema_has_no_links_is_the_trackers_absence(world) -> None:
    world.add(_feature(), _task(deps="- Blocked by: #20"), Issue(20))
    world.links_fail.update({10, 5})
    world.schema = "none"
    answer = _reader().read(10)
    assert answer.own.whole and answer.ancestors is not None and answer.ancestors.whole
    assert [wait.awaited for wait in answer.waits] == [20]
    # The schema is asked once a run, however many reads failed.
    assert world.calls_to("graphql") == 1


@pytest.mark.parametrize("schema", ["has", "fails"])
def test_a_failed_read_the_schema_does_not_attribute_stays_failed(world, schema) -> None:
    world.add(_feature(), _task())
    world.links_fail.add(10)
    world.schema = schema
    answer = _reader().read(10)
    assert not answer.own.whole
    reason = answer.own.reasons[0]
    assert "gh exited 1 (gh: Not Found (HTTP 404))" in reason
    expected = "so the failure is not their absence" if schema == "has" else "could not be asked"
    assert expected in reason
    # Typed lines selected without the no-links declaration leave it failed.
    assert _reader(TEXTUAL).read(10).own.whole is False


@pytest.mark.parametrize("schema", ["has", "fails"])
def test_the_no_links_declaration_answers_a_read_the_schema_does_not_attribute(
    world, schema
) -> None:
    world.add(_feature(), _task(deps="- Blocked by: #20"), Issue(20))
    world.links_fail.update({10, 5})
    world.schema = schema
    answer = _reader(DECLARED).read(10)
    assert answer.own.whole
    assert [wait.awaited for wait in answer.waits] == [20]
    assert waits.NO_LINKS_ANSWERED in _kinds(answer)


def test_a_read_that_answers_shows_the_no_links_declaration_false(world) -> None:
    world.add(_feature(), _task())
    answer = _reader(DECLARED).read(10)
    assert answer.own.whole
    assert waits.NO_LINKS_FALSE in _kinds(answer)
    # The schema is asked only after a failed read.
    assert world.calls_to("graphql") == 0


def test_no_links_declaration_under_native_counts_for_nothing(world) -> None:
    selection = axis_labels._parse_waits("native", True)
    assert not selection.no_links and selection.ignored is not None
    world.add(_feature(), _task())
    world.links_fail.add(10)
    assert not _reader(selection).read(10).own.whole


# ---- over a listing --------------------------------------------------------------


def _scene(world: World) -> None:
    world.add(
        _feature(parent=1, blocked_by=[30]),
        Issue(1, title="[EPIC] E", body=""),
        _task(deps="- Blocked by: #21", blocked_by=[20, 22]),
        Issue(20, state="closed", reason="completed"),
        Issue(21, state="closed", reason="not_planned"),
        Issue(22),
        Issue(30),
    )


def test_the_listing_and_the_per_issue_read_give_one_task_the_same_answer(world) -> None:
    _scene(world)
    alone = _reader().read(10)
    listing = waits.list_issues({}, ["--state", "open"], fields="number,body")
    assert listing.links == waits.LISTED
    world.calls.clear()
    over = _reader().read_listing(listing)
    assert over[10] == alone
    # The listing carried every link, so none was read alone.
    assert world.calls_to("blocked_by") == 0


def test_a_row_that_carries_fewer_links_than_its_count_is_read_alone(world) -> None:
    _scene(world)
    world.listed_only[10] = 1
    alone = _reader().read(10)
    listing = waits.list_issues({}, ["--state", "open"], fields="number,body")
    world.calls.clear()
    over = _reader().read_listing(listing)
    assert over[10] == alone
    assert [argv[-1] for argv in world.calls if "blocked_by" in argv[-1]] == [
        "repos/{owner}/{repo}/issues/10/dependencies/blocked_by?per_page=100"
    ]


def test_a_listing_gh_cannot_ask_links_of_is_made_again_and_each_issue_read_alone(
    world,
) -> None:
    _scene(world)
    world.listing_links = False
    listing = waits.list_issues({}, ["--state", "open"], fields="number,body")
    assert listing.links == waits.UNLISTED
    assert listing.listing.rows is not None and len(listing.listing.rows) == len(world.issues)
    assert listing.why is not None and "Unknown JSON field" in listing.why
    assert "schema has blocked-by links" in listing.why
    assert _reader().read_listing(listing)[10] == _reader().read(10)


def test_a_listing_on_a_tracker_without_links_is_made_again_without_them(world) -> None:
    _scene(world)
    world.listing_links = False
    world.schema = "none"
    listing = waits.list_issues({}, ["--state", "open"], fields="number,body")
    assert listing.links == waits.ABSENT
    world.calls.clear()
    answer = _reader().read_listing(listing)[10]
    assert world.calls_to("blocked_by") == 0
    assert answer.own.whole
    assert [wait.awaited for wait in answer.own_waits] == [21]


# ---- the pool reads the section through the seam ------------------------------------


def test_the_section_names_are_the_section_readers() -> None:
    body = "## Dependencies\n\n- Blocked by: #4\n- see #5 and #10\n"
    assert waits.section_names(body, own=10) == (4, 5)
