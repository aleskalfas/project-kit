"""An in-memory GitHub for the state-issue seam and the reader of comment logs.

`FakeRepo` answers the `gh` calls `_lib/state_issues` and `_lib/comment_log`
make: a page of an issue's comments, an author's access and who opened an issue
(`gh api`), a read of an issue, a listing of issues, a comment, a description
written from a file, a new issue, a lock, and a reopen or a close. It also lists
the open pull requests, which `prs` holds as each one's head branch by its
number. Every comment and issue it is handed is authored by `author`, as GitHub
authors one by the account `gh` runs as, with the type GitHub records for it: a
bot's for a login with the `[bot]` suffix, else a user's. An issue a test adds is opened by
`author` too, unless the test names its `opener`, and carries the labels and
assignees the test names. No test reaches GitHub.

`access` maps a login to the level GitHub would answer; a login it lacks
answers 404. `failing` holds the verbs whose next call fails once (`"comment"`,
`"edit"`, `"create"`, `"view"`, `"list"`, `"page"`, `"access"`, `"issue"`,
`"lock"`, `"reopen"`, `"pr-list"`, `"milestones"`, `"repo"`), `"page:<N>"` for a page of
issue N's comments, and `"comment-landed"` for a comment that lands though its
call fails. `before_post` runs before each comment lands, with the issue's
number, so a test can post another clone's comment there to stand for one made
in the same instant. `milestones` are the open milestones it lists, and an
issue a test adds may sit in one of them by its number. `permissions` are the
rights the read of the repository gives the account `gh` runs as, write access
by default, and None stands for an answer that holds none, as GitHub gives a
credential that is no person's.

GitHub numbers the comments of every issue from one sequence, so a comment made
later has the higher id, whichever issue it is on. `COMMENT_IDS` stands for it:
this fake and `pm_ownership_support.FakeGitHub` both number their comments from
it, so a comment on a seat's state issue and one on a Task compare in the order
a test posted them.
"""

from __future__ import annotations

import itertools
import json
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_PAGE = re.compile(r"repos/\{owner\}/\{repo\}/issues/(\d+)/comments\?per_page=(\d+)&page=(\d+)")
_ACCESS = re.compile(r"repos/\{owner\}/\{repo\}/collaborators/([^/]+)/permission")
_ISSUE = re.compile(r"repos/\{owner\}/\{repo\}/issues/(\d+)")

#: The id of the first comment the fakes post.
FIRST_COMMENT_ID = 1001

#: The ids of the comments every fake posts, in the order it posts them.
COMMENT_IDS = itertools.count(FIRST_COMMENT_ID)


@dataclass
class FakeIssue:
    """One issue. ``opener`` is the login that opened it, and ``""`` stands for
    an account GitHub no longer has."""

    title: str
    body: str
    state: str = "OPEN"
    comments: list[dict[str, Any]] = field(default_factory=list)
    args: list[str] = field(default_factory=list)
    opener: str = "me"
    locked: bool = False
    labels: list[str] = field(default_factory=list)
    assignees: list[str] = field(default_factory=list)
    milestone: int | None = None
    #: The repository's labels' descriptions, by name, which a read gives.
    label_descriptions: dict[str, str] = field(default_factory=dict)

    def record(self, number: int) -> dict[str, Any]:
        """The issue as `gh` gives it, in every field a read or a listing asks for."""
        return {
            "number": number,
            "id": f"I_{number}",
            "state": self.state,
            "title": self.title,
            "body": self.body,
            "labels": [
                {"name": name, "description": self.label_descriptions.get(name, "")}
                for name in self.labels
            ],
            "assignees": [{"login": login} for login in self.assignees],
            "milestone": None
            if self.milestone is None
            else {"number": self.milestone, "title": f"M{self.milestone}"},
        }


@dataclass
class FakeRepo:
    author: str = "me"
    issues: dict[int, FakeIssue] = field(default_factory=dict)
    access: dict[str, str] = field(default_factory=dict)
    failing: set[str] = field(default_factory=set)
    calls: list[list[str]] = field(default_factory=list)
    before_post: Callable[[int], None] | None = None
    next_issue: int = 100
    prs: dict[int, str] = field(default_factory=dict)
    #: The open milestones, as `gh api …/milestones?state=open` lists them.
    milestones: list[dict[str, Any]] = field(default_factory=list)
    #: The repository's labels, each name with its description.
    repo_labels: dict[str, str] = field(default_factory=dict)
    #: The rights the read of the repository gives, or None for none.
    permissions: dict[str, bool] | None = field(
        default_factory=lambda: {
            "admin": False,
            "maintain": False,
            "push": True,
            "triage": True,
            "pull": True,
        }
    )

    def add(
        self,
        number: int,
        body: str = "",
        *,
        title: str = "t",
        state: str = "OPEN",
        opener: str | None = None,
        labels: tuple[str, ...] = (),
        assignees: tuple[str, ...] = (),
        milestone: int | None = None,
    ):
        self.issues[number] = FakeIssue(
            title,
            body,
            state,
            opener=self.author if opener is None else opener,
            labels=list(labels),
            assignees=list(assignees),
            milestone=milestone,
            label_descriptions=self.repo_labels,
        )
        return self.issues[number]

    def post(self, number: int, body: str, author: str | None = None) -> dict[str, Any]:
        """A comment on the issue, by `author` (the fake's own by default); an
        author of `""` stands for an account GitHub no longer has."""
        cid = next(COMMENT_IDS)
        login = author or self.author
        kind = "Bot" if login.endswith("[bot]") else "User"
        user = None if author == "" else {"login": login, "type": kind}
        comment = {
            "id": cid,
            "user": user,
            "created_at": f"2026-10-26T00:00:{cid % 60:02d}Z",
            "body": body,
        }
        self.issues[number].comments.append(comment)
        return comment

    def writes(self) -> list[list[str]]:
        """Every call that changed something."""
        return [
            argv
            for argv in self.calls
            if argv[1] == "issue"
            and argv[2] in ("comment", "edit", "create", "lock", "reopen", "close")
        ]

    def bodies(self, number: int) -> list[str]:
        return [c["body"] for c in self.issues[number].comments]

    def __call__(self, argv: list[str]) -> subprocess.CompletedProcess[str]:
        argv = [str(a) for a in argv]
        self.calls.append(argv)
        if argv[1] == "api":
            return self._api(argv)
        if argv[1:3] == ["pr", "list"]:
            return self._list_prs(argv)
        if argv[1] == "label":
            return self._label(argv)
        assert argv[1] == "issue", f"unexpected gh call: {argv}"
        verb = argv[2]
        if verb == "create":
            if self._fails("create"):
                return _done(argv, 1, stderr="HTTP 502: Bad Gateway")
            title = argv[argv.index("--title") + 1]
            body = Path(argv[argv.index("--body-file") + 1]).read_text(encoding="utf-8")
            self.next_issue += 1
            issue = self.add(self.next_issue, body, title=title)
            issue.args = argv
            url = f"https://github.com/o/r/issues/{self.next_issue}\n"
            return _done(argv, stdout=url)
        if verb == "list":
            return self._list(argv)
        number = int(argv[3])
        issue = self.issues[number]
        if verb == "view":
            if self._fails("view"):
                return _done(argv, 1, stderr="HTTP 502: Bad Gateway")
            record = issue.record(number)
            fields = argv[argv.index("--json") + 1].split(",")
            return _done(argv, stdout=json.dumps({f: record[f] for f in fields}))
        if verb == "comment":
            if self.before_post is not None:
                self.before_post(number)
            if self._fails("comment"):
                return _done(argv, 1, stderr="HTTP 502: Bad Gateway")
            self.post(number, argv[argv.index("--body") + 1])
            if self._fails("comment-landed"):
                return _done(argv, 1, stderr="HTTP 504: Gateway Timeout")
            return _done(argv)
        if verb == "edit" and ("--add-label" in argv or "--remove-label" in argv):
            return self._edit_label(argv, issue)
        if verb == "edit":
            if self._fails("edit"):
                return _done(argv, 1, stderr="HTTP 502: Bad Gateway")
            issue.body = Path(argv[argv.index("--body-file") + 1]).read_text(encoding="utf-8")
            return _done(argv)
        if verb == "lock":
            if self._fails("lock"):
                return _done(argv, 1, stderr="HTTP 403: Resource not accessible by integration")
            issue.locked = True
            return _done(argv)
        if verb in ("reopen", "close"):
            if self._fails(verb):
                return _done(argv, 1, stderr="HTTP 502: Bad Gateway")
            issue.state = "OPEN" if verb == "reopen" else "CLOSED"
            return _done(argv)
        raise AssertionError(f"unexpected gh call: {argv}")

    def _list(self, argv: list[str]) -> subprocess.CompletedProcess[str]:
        """`gh issue list --state <s> --limit <n> --json <fields>`: the newest first,
        as GitHub lists them."""
        if self._fails("list"):
            return _done(argv, 1, stderr="HTTP 502: Bad Gateway")
        state = argv[argv.index("--state") + 1] if "--state" in argv else "open"
        limit = int(argv[argv.index("--limit") + 1]) if "--limit" in argv else 30
        fields = argv[argv.index("--json") + 1].split(",")
        rows = []
        for number in sorted(self.issues, reverse=True):
            issue = self.issues[number]
            if state != "all" and issue.state != state.upper():
                continue
            record = issue.record(number)
            rows.append({f: record[f] for f in fields})
        return _done(argv, stdout=json.dumps(rows[:limit]))

    def _label(self, argv: list[str]) -> subprocess.CompletedProcess[str]:
        """`gh label list --limit <n> --json name,description`, and `gh label
        create <name> --description <d>`."""
        if argv[2] == "list":
            if self._fails("label-list"):
                return _done(argv, 1, stderr="HTTP 502: Bad Gateway")
            rows = [{"name": n, "description": d} for n, d in sorted(self.repo_labels.items())]
            return _done(argv, stdout=json.dumps(rows))
        assert argv[2] == "create", f"unexpected gh label call: {argv}"
        if self._fails("label-create"):
            return _done(argv, 1, stderr="HTTP 403: Must have admin rights to Repository.")
        self.repo_labels[argv[3]] = argv[argv.index("--description") + 1]
        return _done(argv)

    def _edit_label(self, argv: list[str], issue: FakeIssue) -> subprocess.CompletedProcess[str]:
        """A label added to an issue, which the repository must hold, or removed."""
        if "--add-label" in argv:
            name = argv[argv.index("--add-label") + 1]
            if self._fails("add-label"):
                return _done(argv, 1, stderr="HTTP 403: Resource not accessible by integration")
            if name not in self.repo_labels:
                return _done(argv, 1, stderr=f"could not add label: '{name}' not found")
            if name not in issue.labels:
                issue.labels.append(name)
            return _done(argv)
        name = argv[argv.index("--remove-label") + 1]
        if self._fails("remove-label"):
            return _done(argv, 1, stderr="HTTP 502: Bad Gateway")
        if name in issue.labels:
            issue.labels.remove(name)
        return _done(argv)

    def _list_prs(self, argv: list[str]) -> subprocess.CompletedProcess[str]:
        """`gh pr list --state open --limit <n> --json number,headRefName`: the
        open pull requests, the newest first."""
        if self._fails("pr-list"):
            return _done(argv, 1, stderr="HTTP 502: Bad Gateway")
        limit = int(argv[argv.index("--limit") + 1]) if "--limit" in argv else 30
        fields = argv[argv.index("--json") + 1].split(",")
        rows = [
            {f: {"number": number, "headRefName": head}[f] for f in fields}
            for number, head in sorted(self.prs.items(), reverse=True)
        ]
        return _done(argv, stdout=json.dumps(rows[:limit]))

    def _api(self, argv: list[str]) -> subprocess.CompletedProcess[str]:
        path = argv[2]
        if path == "--paginate" and argv[3] == "repos/{owner}/{repo}/milestones?state=open":
            if self._fails("milestones"):
                return _done(argv, 1, stderr="HTTP 502: Bad Gateway")
            return _done(argv, stdout=json.dumps(self.milestones))
        if path == "repos/{owner}/{repo}":
            if self._fails("repo"):
                return _done(argv, 1, stderr="HTTP 502: Bad Gateway")
            answer: dict[str, Any] = {"full_name": "o/r"}
            if self.permissions is not None:
                answer["permissions"] = self.permissions
            return _done(argv, stdout=json.dumps(answer))
        page = _PAGE.fullmatch(path)
        if page:
            number, size, index = (int(g) for g in page.groups())
            if self._fails("page") or self._fails(f"page:{number}"):
                return _done(argv, 1, stderr="HTTP 502: Bad Gateway")
            comments = self.issues[number].comments
            chunk = comments[(index - 1) * size : index * size]
            return _done(argv, stdout=json.dumps(chunk))
        access = _ACCESS.fullmatch(path)
        if access:
            if self._fails("access"):
                return _done(argv, 1, stderr="HTTP 403: Resource not accessible by integration")
            login = access.group(1)
            if login not in self.access:
                return _done(argv, 1, stderr="gh: Not Found (HTTP 404)")
            level = self.access[login]
            return _done(argv, stdout=json.dumps({"permission": level, "role_name": level}))
        opened = _ISSUE.fullmatch(path)
        if opened:
            if self._fails("issue"):
                return _done(argv, 1, stderr="HTTP 502: Bad Gateway")
            number = int(opened.group(1))
            issue = self.issues[number]
            user = {"login": issue.opener} if issue.opener else None
            record = {"number": number, "state": issue.state.lower(), "user": user}
            record["locked"] = issue.locked
            return _done(argv, stdout=json.dumps(record))
        raise AssertionError(f"unexpected gh api call: {argv}")

    def _fails(self, verb: str) -> bool:
        if verb in self.failing:
            self.failing.discard(verb)
            return True
        return False


def _done(argv: list[str], rc: int = 0, stdout: str = "", stderr: str = ""):
    return subprocess.CompletedProcess(argv, rc, stdout, stderr)
