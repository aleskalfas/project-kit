"""GitHub as the waits seam reads and writes it, for the tests of its reader, its
writers and the commands that use them.

`World` answers every `gh` call the reader, the writers and the containment seam
make: each issue's record, its blocked-by links, a container's sub-issues, the
listing of issues, the tracker's schema and the merges of an integration branch;
and a link added or removed, and a body written. It records every call.

It answers as GitHub and `gh` 2.92 do: `gh issue list` knows no `blockedBy` field
and refuses one in `gh`'s own words, and the GraphQL listing of issues answers in
GraphQL's shape, a page at a time, its labels a connection.
"""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

API = "https://api.github.com"
HERE = "o/r"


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


def issue_url(repo: str, number: int, kind: str = "issues") -> str:
    return f"https://github.com/{repo}/{kind}/{number}"


@dataclass
class World:
    """GitHub, as the reader, the writers and the containment seam read and write
    it. An issue's integer id is its number times a thousand."""

    issues: dict[int, Issue] = field(default_factory=dict)
    #: Issues of another repository a link may name, by `owner/repo#N`.
    elsewhere: dict[str, Issue] = field(default_factory=dict)
    links_fail: set[int] = field(default_factory=set)
    unreadable: set[int] = field(default_factory=set)
    pull_requests: set[int] = field(default_factory=set)
    #: What the schema says: it has `blockedBy`, it has none, or it cannot be read.
    schema: str = "has"
    #: Whether the GraphQL listing that asks for each issue's links answers, on a
    #: tracker whose schema has them. Where the schema has none, it never does.
    listing_links: bool = True
    #: Whether a listing of issues fails, `gh issue list` or GraphQL, whatever it
    #: asks for.
    listing_fails: bool = False
    #: The page past which the GraphQL listing fails, where one does.
    page_fails: int | None = None
    #: The issues whose sub-issues cannot be read.
    children_fail: set[int] = field(default_factory=set)
    #: How many of an issue's links a listing's row carries, where fewer than all.
    listed_only: dict[int, int] = field(default_factory=dict)
    #: The issues each merged pull request of an integration branch names as closed.
    merged: dict[str, list[int]] = field(default_factory=dict)
    #: The issues whose blocked-by list refuses a write, with what GitHub says.
    links_refuse: dict[int, str] = field(default_factory=dict)
    #: The issues whose body refuses a write.
    body_refuses: set[int] = field(default_factory=set)
    #: Each write made, in order: `("body", N)`, `("link", N, M)` or `("unlink", N, M)`.
    writes: list[tuple[Any, ...]] = field(default_factory=list)
    calls: list[list[str]] = field(default_factory=list)

    def add(self, *issues: Issue) -> World:
        for issue in issues:
            self.issues[issue.number] = issue
        return self

    def __call__(self, argv: list[str], config: Any = None, **_: Any):
        self.calls.append(list(argv))
        if argv[:3] == ["gh", "api", "graphql"]:
            query = _field(argv, "-f", "query")
            if "__type" in query:
                return self._schema(argv)
            return self._list_nodes(argv, query)
        if argv[:3] == ["gh", "issue", "list"]:
            return self._list(argv)
        if argv[:3] == ["gh", "issue", "edit"]:
            return self._edit(argv)
        if argv[:4] == ["gh", "api", "--method", "POST"]:
            return self._link(argv)
        if argv[:4] == ["gh", "api", "--method", "DELETE"]:
            return self._unlink(argv)
        if argv[:3] == ["gh", "pr", "list"]:
            head = argv[argv.index("--head") + 1]
            closing = self.merged.get(head)
            if closing is None:
                return ok([])
            refs = [{"number": number} for number in closing]
            return ok([{"number": 900, "closingIssuesReferences": refs}])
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
            "id": issue.number * 1000,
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

    # ---- writes ---------------------------------------------------------------

    def _edit(self, argv: list[str]):
        number = int(argv[3])
        if number in self.body_refuses:
            return subprocess.CompletedProcess(argv, 1, "", "gh: HTTP 502\n")
        self.issues[number].body = Path(argv[argv.index("--body-file") + 1]).read_text(
            encoding="utf-8"
        )
        self.writes.append(("body", number))
        return ok({})

    def _link(self, argv: list[str]):
        m = re.fullmatch(rf"{_ISSUE}/dependencies/blocked_by", argv[4])
        assert m is not None, argv
        number = int(m.group(1))
        awaited = int(argv[argv.index("-F") + 1].removeprefix("issue_id=")) // 1000
        if number in self.links_refuse:
            said = json.dumps({"message": self.links_refuse[number], "status": "422"})
            return subprocess.CompletedProcess(argv, 1, said, "gh: HTTP 422\n")
        self.issues[number].blocked_by.append(awaited)
        self.writes.append(("link", number, awaited))
        return ok({})

    def _unlink(self, argv: list[str]):
        m = re.fullmatch(rf"{_ISSUE}/dependencies/blocked_by/(\d+)", argv[4])
        assert m is not None, argv
        number, awaited = int(m.group(1)), int(m.group(2)) // 1000
        if number in self.links_refuse:
            said = json.dumps({"message": self.links_refuse[number], "status": "422"})
            return subprocess.CompletedProcess(argv, 1, said, "gh: HTTP 422\n")
        self.issues[number].blocked_by.remove(awaited)
        self.writes.append(("unlink", number, awaited))
        return ok({})

    def _record_of(self, number: int):
        if number in self.unreadable or number not in self.issues:
            return subprocess.CompletedProcess([], 1, "", "gh: Not Found (HTTP 404)\n")
        record = self.record(self.issues[number])
        if number in self.pull_requests:
            record["pull_request"] = {"url": "u"}
        return ok(record)

    def _blocking(self, issue: Issue) -> list[Issue]:
        out: list[Issue] = []
        for ref in issue.blocked_by:
            out.append(self.elsewhere[ref] if isinstance(ref, str) else self.issues[ref])
        return out

    def _links(self, number: int):
        if number in self.links_fail:
            return subprocess.CompletedProcess([], 1, "", "gh: Not Found (HTTP 404)\n")
        return ok([[self.record(issue) for issue in self._blocking(self.issues[number])]])

    def _children(self, number: int):
        if number in self.children_fail:
            return subprocess.CompletedProcess([], 1, "", "gh: HTTP 502\n")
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
        return ok(children)

    def _schema(self, argv: list[str]):
        if self.schema == "fails":
            return subprocess.CompletedProcess(argv, 1, "", "gh: HTTP 502\n")
        names = ["number", "title", *(["blockedBy"] if self.schema == "has" else [])]
        return ok({"data": {"__type": {"fields": [{"name": name} for name in names]}}})

    def _list(self, argv: list[str]):
        fields = argv[argv.index("--json") + 1].split(",")
        if self.listing_fails:
            return subprocess.CompletedProcess(argv, 1, "", "gh: HTTP 502\n")
        unknown = [name for name in fields if name not in GH_ISSUE_LIST_FIELDS]
        if unknown:
            said = f'Unknown JSON field: "{unknown[0]}"\nAvailable fields:\n' + "".join(
                f"  {name}\n" for name in GH_ISSUE_LIST_FIELDS
            )
            return subprocess.CompletedProcess(argv, 1, "", said)
        rows = [self._row(issue, fields) for issue in self.issues.values()]
        return ok(rows)

    def _list_nodes(self, argv: list[str], query: str):
        """The GraphQL listing of issues, a page of `first` past the cursor `after`,
        newest first."""
        if self.listing_fails:
            return subprocess.CompletedProcess(argv, 1, "", "gh: HTTP 502\n")
        if "blockedBy" in query and (self.schema == "none" or not self.listing_links):
            if self.schema == "none":
                message = "Field 'blockedBy' doesn't exist on type 'Issue'"
            else:
                message = "Something went wrong while executing your query."
            said = json.dumps({"errors": [{"message": message}]})
            return subprocess.CompletedProcess(argv, 1, said, f"gh: {message}\n")
        first = int(_field(argv, "-F", "first"))
        after = _field(argv, "-f", "after")
        start = int(after) if after else 0
        page = start // max(first, 1) + 1
        if self.page_fails is not None and page > self.page_fails:
            return subprocess.CompletedProcess(argv, 1, "", "gh: HTTP 502\n")
        states = re.search(r"states:\[([A-Z,]+)\]", query)
        asked = states.group(1).split(",") if states else ["OPEN", "CLOSED"]
        issues = sorted(
            (issue for issue in self.issues.values() if issue.state.upper() in asked),
            key=lambda issue: -issue.number,
        )
        taken = issues[start : start + first]
        nodes = [self._node(issue, query) for issue in taken]
        more = start + first < len(issues)
        info = {"hasNextPage": more, "endCursor": str(start + first) if taken else None}
        return ok({"data": {"repository": {"issues": {"pageInfo": info, "nodes": nodes}}}})

    def _node(self, issue: Issue, query: str) -> dict[str, Any]:
        """One issue as the GraphQL listing selects it: the fields its selection
        names, and its connections."""
        selection = query[query.index("nodes{") :]
        plain = re.sub(r"\w+\([^)]*\)\{(?:[^{}]|\{[^{}]*\})*\}", " ", selection)
        names = [name for name in _NODE_FIELDS if re.search(rf"\b{name}\b", plain)]
        node = self._row(issue, names)
        if "labels(" in query:
            node["labels"] = {"nodes": []}
        if "blockedBy(" in query:
            blocking = self._blocking(issue)
            carried = blocking[: self.listed_only.get(issue.number, len(blocking))]
            node["blockedBy"] = {
                "totalCount": len(blocking),
                "nodes": [
                    {"number": b.number, "url": issue_url(b.repo, b.number)} for b in carried
                ],
            }
        return node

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
            elif name == "url":
                row[name] = issue_url(issue.repo, issue.number)
            else:
                row[name] = None
        return row


#: The fields `gh issue list --json` knows, as `gh` 2.92 lists them: no `blockedBy`.
GH_ISSUE_LIST_FIELDS = (
    "assignees", "author", "body", "closed", "closedAt", "closedByPullRequestsReferences",
    "comments", "createdAt", "id", "isPinned", "labels", "milestone", "number",
    "projectCards", "projectItems", "reactionGroups", "state", "stateReason", "title",
    "updatedAt", "url",
)  # fmt: skip


#: The fields of an issue the GraphQL listing may select that are no connection.
_NODE_FIELDS = ("number", "title", "body", "state", "stateReason", "url")


def _field(argv: list[str], flag: str, name: str) -> str:
    """The value of a `gh api` field `name` given with `flag`, empty where none is."""
    for at, part in enumerate(argv[:-1]):
        if part == flag and argv[at + 1].startswith(f"{name}="):
            return argv[at + 1].split("=", 1)[1]
    return ""


def ok(document: Any) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], 0, json.dumps(document), "")
