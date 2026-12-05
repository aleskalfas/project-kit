"""The one read of project-management's issues leaves state issues out (#2139).

DEC-058 point 3: the capability's one read of its issues leaves state issues
out by their marker, so every listing, check and plan of work gets the issues of
work alone. `_lib/issue_list` is that read. These tests pin what marks a state
issue, and what the read gives back: the issues of work in the fields asked
for, and the count of what `gh` returned, against which a limit is measured.
No test reaches GitHub: the runner is a fake.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from _lib import issue_list, state_issues  # noqa: E402

STATE_BODY = f"{state_issues.marker_line('seat', 'planner')}\n\n## Current state\n\nfree\n"


def _work(number: int, **fields) -> dict:
    return {"number": number, "title": f"[Task] work {number}", "body": "## What\n", **fields}


def _state(number: int) -> dict:
    return {"number": number, "title": "Seat planner", "body": STATE_BODY}


class _Runner:
    """A fake `gh` runner: returns `rows` (or `stdout`) and records each call."""

    def __init__(self, rows=None, *, stdout=None, returncode=0, stderr="") -> None:
        self.stdout = json.dumps(rows) if stdout is None else stdout
        self.returncode = returncode
        self.stderr = stderr
        self.calls: list[tuple[list[str], dict, dict]] = []

    def __call__(self, argv, config, **kwargs):
        self.calls.append((list(argv), config, kwargs))
        return subprocess.CompletedProcess(argv, self.returncode, self.stdout, self.stderr)


# --- the marker ---------------------------------------------------------------


def test_the_seam_s_marker_marks_a_state_issue() -> None:
    """The read tells a state issue by the marker the state-issue seam builds,
    through the seam's one reader of it (ADR-071 point 6)."""
    line = state_issues.marker_line("seat", "two words")
    assert issue_list.is_state_issue(f"{line}\n## Current state\n")
    assert issue_list.is_state_issue(f"## Current state\n\nfree\n\n  {line}  \n")
    assert issue_list.is_state_issue("<!-- pkit:state-issue v=1 key=seat-planner -->")


def test_a_later_version_of_the_marker_still_marks_one() -> None:
    assert issue_list.is_state_issue("<!-- pkit:state-issue v=2 key=x kind=seat -->")
    assert issue_list.is_state_issue("<!--pkit:state-issue-->")


@pytest.mark.parametrize(
    "body",
    [
        "## What\n\nNo marker here.\n",
        "",
        # quoted in a sentence, as a work issue about state issues would
        "A state issue opens with `<!-- pkit:state-issue v=1 key=x -->`.\n",
        # quoted in a fenced code block
        "## What\n\n```\n<!-- pkit:state-issue v=1 key=x -->\n```\n",
        "~~~markdown\n<!-- pkit:state-issue v=1 key=x -->\n~~~\n",
        # another stamp of the capability
        "<!-- pkit:instance-owner v=1 event=claim instance=2 ts=2026-01-01T00:00:00+00:00 -->",
        "<!-- pkit:state-issues v=1 -->",
    ],
)
def test_a_body_without_the_marker_on_a_line_of_its_own_is_work(body: str) -> None:
    assert not issue_list.is_state_issue(body)


# --- the read -----------------------------------------------------------------


def test_the_read_leaves_state_issues_out_and_counts_what_gh_returned() -> None:
    runner = _Runner([_work(1), _state(2), _work(3)])
    listing = issue_list.list_issues({}, ["--state", "all"], fields="number,body", gh_call=runner)
    assert listing.rows is not None
    assert [row["number"] for row in listing.rows] == [1, 3]
    assert listing.returned == 3


def test_the_state_issues_left_out_come_back_apart_with_their_bodies() -> None:
    """The state-issue seam finds a state issue by its marker through this read
    (ADR-071 point 2), so the read hands back what it left out, body and all."""
    runner = _Runner([_work(1), _state(2), _work(3)])
    listing = issue_list.list_issues({}, ["--state", "open"], fields="number", gh_call=runner)
    assert listing.state_rows == (_state(2),)
    assert listing.rows is not None
    assert [row["number"] for row in listing.rows] == [1, 3]
    assert all("body" not in row for row in listing.rows)


def test_a_work_issue_comes_back_in_the_fields_asked_for() -> None:
    """The read asks `gh` for the body it needs, and gives none back unasked,
    so a work issue reads as it did before."""
    runner = _Runner([_work(1), _state(2)])
    listing = issue_list.list_issues(
        {"gh": {"host": "h"}},
        ["--state", "open", "--limit", "50"],
        fields="number,title",
        gh_call=runner,
        check=False,
    )
    assert listing.rows == ({"number": 1, "title": "[Task] work 1"},)
    argv, config, kwargs = runner.calls[0]
    assert argv == [
        "gh",
        "issue",
        "list",
        "--state",
        "open",
        "--limit",
        "50",
        "--json",
        "number,title,body",
    ]
    assert config == {"gh": {"host": "h"}}
    assert kwargs == {"check": False}


def test_a_body_asked_for_is_asked_once_and_kept() -> None:
    runner = _Runner([_work(1)])
    listing = issue_list.list_issues({}, [], fields="number,body,state", gh_call=runner)
    assert runner.calls[0][0][-2:] == ["--json", "number,body,state"]
    assert listing.rows == (_work(1),)


def test_a_failed_listing_carries_gh_s_words() -> None:
    runner = _Runner(stdout="", returncode=1, stderr="HTTP 502\n")
    listing = issue_list.list_issues({}, [], fields="number", gh_call=runner)
    assert listing.rows is None
    assert (listing.returncode, listing.stderr) == (1, "HTTP 502\n")


@pytest.mark.parametrize("stdout", ["not json", '{"number": 1}'])
def test_an_answer_that_is_no_json_list_has_no_rows(stdout: str) -> None:
    listing = issue_list.list_issues({}, [], fields="number", gh_call=_Runner(stdout=stdout))
    assert listing.rows is None
    assert listing.returncode == 0


def test_an_empty_answer_is_an_empty_listing() -> None:
    listing = issue_list.list_issues({}, [], fields="number", gh_call=_Runner(stdout=""))
    assert (listing.rows, listing.returned) == ((), 0)


def test_a_row_that_is_no_issue_passes_through_for_its_caller_to_judge() -> None:
    listing = issue_list.list_issues({}, [], fields="number", gh_call=_Runner([1, _work(2)]))
    assert listing.rows == (1, {"number": 2, "title": "[Task] work 2"})


def test_a_missing_gh_raises_as_the_runner_raises() -> None:
    def missing(argv, config, **kwargs):
        raise FileNotFoundError("gh")

    with pytest.raises(FileNotFoundError):
        issue_list.list_issues({}, [], fields="number", gh_call=missing)


def test_the_default_runner_is_gh_run_without_check(monkeypatch) -> None:
    runner = _Runner([_state(1)])
    monkeypatch.setattr(issue_list, "gh_run", runner)
    listing = issue_list.list_issues({"gh": {}}, ["--limit", "1"], fields="number")
    assert listing.rows == ()
    assert listing.returned == 1
    assert runner.calls[0][2] == {"check": False}


def test_a_failed_listing_says_what_failed_in_gh_s_first_line() -> None:
    """`gh` names the cause on its first line, and what helps after it: a field it
    does not know is followed by every field it does, the last of them `url`."""
    said = 'Unknown JSON field: "blockedBy"\nAvailable fields:\n  title\n  updatedAt\n  url\n'
    runner = _Runner(stdout="", returncode=1, stderr=said)
    listing = issue_list.list_issues({}, [], fields="number,blockedBy", gh_call=runner)
    assert listing.why == 'gh exited 1 (Unknown JSON field: "blockedBy")'


# ---- the listing made through GraphQL ----------------------------------------------


def _node(number: int, *, body: str = "## What\n", **fields) -> dict:
    """An issue as GitHub's GraphQL API gives it: its labels a connection, and an
    open issue's `stateReason` null."""
    return {
        "number": number,
        "title": f"[Task] work {number}",
        "body": body,
        "state": "OPEN",
        "stateReason": None,
        "url": f"https://github.com/o/r/issues/{number}",
        "labels": {"nodes": [{"name": "type:task"}]},
        **fields,
    }


def _page(nodes: list, *, more: bool = False, cursor: str | None = "c") -> dict:
    info = {"hasNextPage": more, "endCursor": cursor}
    return {"data": {"repository": {"issues": {"pageInfo": info, "nodes": nodes}}}}


class _Pages:
    """A fake `gh` that answers each GraphQL page in turn, and records each call."""

    def __init__(self, *answers: subprocess.CompletedProcess) -> None:
        self.answers = list(answers)
        self.calls: list[list[str]] = []

    def __call__(self, argv, config, **kwargs):
        self.calls.append(list(argv))
        return self.answers.pop(0)


def _ok(document) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess([], 0, json.dumps(document), "")


def _query(argv: list[str]) -> str:
    return next(part for part in argv if part.startswith("query=")).removeprefix("query=")


def _nodes(runner, **kw) -> issue_list.IssueListing:
    kw.setdefault("fields", "number,title,state,stateReason,labels,url")
    kw.setdefault("state", "all")
    kw.setdefault("limit", 5000)
    return issue_list.list_issue_nodes({}, gh_call=runner, **kw)


def test_the_graphql_listing_gives_rows_in_gh_issue_list_s_shape() -> None:
    runner = _Pages(_ok(_page([_node(2), {**_node(1), "body": STATE_BODY}])))
    listing = _nodes(runner)
    assert listing.rows == (
        {
            "number": 2,
            "title": "[Task] work 2",
            "state": "OPEN",
            "stateReason": None,
            "url": "https://github.com/o/r/issues/2",
            "labels": [{"name": "type:task"}],
        },
    )
    assert [row["number"] for row in listing.state_rows] == [1]
    assert listing.returned == 2
    query = _query(runner.calls[0])
    assert "states:[OPEN,CLOSED]" in query and "labels(first:100){nodes{name}}" in query
    # The body is asked for, to leave state issues out, though the caller did not.
    assert " body" in query


def test_the_caller_s_selection_comes_back_as_graphql_gives_it() -> None:
    links = {"totalCount": 1, "nodes": [{"number": 7, "url": "https://github.com/o/r/issues/7"}]}
    runner = _Pages(_ok(_page([_node(2, blockedBy=links)])))
    listing = _nodes(runner, fields="number", selection="blockedBy(first:50){totalCount}")
    assert listing.rows == ({"number": 2, "title": "[Task] work 2", "state": "OPEN",
                             "stateReason": None, "url": "https://github.com/o/r/issues/2",
                             "labels": [{"name": "type:task"}], "blockedBy": links},)  # fmt: skip
    assert "blockedBy(first:50){totalCount}" in _query(runner.calls[0])


def test_the_graphql_listing_follows_each_page_to_the_limit() -> None:
    runner = _Pages(
        _ok(_page([_node(5), _node(4)], more=True, cursor="A")),
        _ok(_page([_node(3), _node(2)], more=True, cursor="B")),
    )
    listing = _nodes(runner, limit=4)
    assert [row["number"] for row in listing.rows or ()] == [5, 4, 3, 2]
    assert listing.returned == 4
    # It asks no page past the limit, and asks each page for what is left of it.
    assert len(runner.calls) == 2
    firsts = [[p for p in argv if p.startswith("first=")] for argv in runner.calls]
    assert firsts == [["first=4"], ["first=2"]]
    assert "after=A" in runner.calls[1]
    assert not any(p.startswith("after=") for p in runner.calls[0])


def test_the_graphql_listing_ends_where_github_says_no_page_follows() -> None:
    runner = _Pages(_ok(_page([_node(1)], more=False, cursor=None)))
    listing = _nodes(runner, limit=100)
    assert listing.returned == 1 and len(runner.calls) == 1


def test_a_graphql_error_names_the_page_and_what_github_said() -> None:
    error = {"errors": [{"message": "Field 'blockedBy' doesn't exist on type 'Issue'"}]}
    runner = _Pages(
        _ok(_page([_node(2)], more=True, cursor="A")),
        subprocess.CompletedProcess(
            [], 1, json.dumps(error), "gh: Field 'blockedBy' doesn't exist on type 'Issue'\n"
        ),
    )
    listing = _nodes(runner)
    assert listing.rows is None
    assert listing.why == (
        "on its page 2: gh exited 1 (Field 'blockedBy' doesn't exist on type 'Issue')"
    )


@pytest.mark.parametrize(
    ("stdout", "why"),
    [
        ("not json", "on its page 1: gh's answer was not JSON"),
        ('{"data": {"repository": null}}', "on its page 1: gh's answer held no page of the "
                                           "repository's issues"),
    ],
)  # fmt: skip
def test_a_graphql_answer_that_holds_no_page_fails_the_listing(stdout: str, why: str) -> None:
    listing = _nodes(_Pages(subprocess.CompletedProcess([], 0, stdout, "")))
    assert (listing.rows, listing.why) == (None, why)


def test_the_graphql_listing_lists_only_what_it_knows() -> None:
    with pytest.raises(ValueError):
        _nodes(_Pages(), fields="number,blockedBy")


def test_errors_in_an_answer_gh_passed_fail_the_page() -> None:
    error = {"errors": [{"message": "Timeout on validation of query"}], "data": None}
    listing = _nodes(_Pages(_ok(error)))
    assert listing.why == (
        "on its page 1: GitHub's GraphQL answer held errors (Timeout on validation of query)"
    )
