"""The one read of this capability's issues, which leaves state issues out (DEC-058).

[project-management:DEC-058-state-issues] keeps shared state that changes while
agents work in *state issues*: issues outside the work hierarchy, each with a
hidden marker that says it is one (point 2). Point 3 puts the exclusion here.
This capability's one read of its issues leaves state issues out by their
marker, so every listing, check and plan of work gets the issues of work alone.
The exclusion lives in this one read, never in each consumer, as the one reader
of labels does ([pkit:ADR-026]).

Every `gh issue list` in project-management runs through :func:`list_issues`,
and `tests/test_pm_issue_list_guard.py` fails on any other. It runs the listing
its caller describes, asks `gh` for each issue's body as well, and drops each
issue whose body carries the marker. Each issue of work comes back in the fields
the caller asked for, with `body` only where the caller asked for it, so a work
issue reads as it did before this read existed. The state issues it dropped come
back apart (:attr:`IssueListing.state_rows`), so the state-issue seam finds one
by its marker through this read ([pkit:ADR-071] point 2).

A page that reached its limit is judged by what `gh` returned
(:attr:`IssueListing.returned`), state issues included. A page of 50 that held
two state issues still reached its limit, and the issues past it were never
read.

A listing that needs a field `gh issue list` cannot give, such as each issue's
blocked-by links, lists through GraphQL instead (:func:`list_issue_nodes`), a
hundred issues a page, and leaves state issues out in the same way. Its rows come
back in `gh issue list`'s shape for the fields both know, with each field of the
caller's own selection as GraphQL gives it.

The runner is injectable (`gh_call`), as in the board read seam
(`_lib/board_fields`). A caller passes its own `gh` runner, so its invocation
path and its tests' patch point stay as they were.

The marker
----------
The state-issue seam (`_lib/state_issues`) builds a state issue's marker and
holds its one reader ([pkit:ADR-071] point 6). :func:`is_state_issue` asks that
reader, so this read and the seam agree on what a state issue is. A marker
counts on a line of its own, outside a fenced code block, in any version. A
work issue that quotes one in a sentence or a code block stays a work issue.
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from _lib import state_issues
from _lib.gh import gh_run

GhCall = Callable[..., "subprocess.CompletedProcess[str]"]

_BODY = "body"


def is_state_issue(body: str) -> bool:
    """Whether `body` marks its issue a state issue, by the state-issue seam's
    one reader of the marker."""
    return state_issues.is_state_issue(body)


@dataclass(frozen=True)
class IssueListing:
    """What one `gh issue list` returned, with the state issues left out.

    ``rows`` holds the issues of work, each as `gh` returned it in the fields
    the caller asked for. It is None when the command failed (``returncode``
    and ``stderr`` are `gh`'s, verbatim) or printed no JSON list.
    ``state_rows`` holds the state issues left out, each with its body.
    ``returned`` counts every issue `gh` returned, state issues included: what
    a limit is measured against. ``why`` says, where ``rows`` is None, what
    failed, in a clause such as ``gh exited 1 (HTTP 502)``.
    """

    rows: tuple[Any, ...] | None
    state_rows: tuple[Any, ...] = ()
    returned: int = 0
    returncode: int = 0
    stderr: str = ""
    why: str = ""


def list_issues(
    config: dict[str, Any],
    flags: Sequence[str],
    *,
    fields: str,
    gh_call: GhCall | None = None,
    **kwargs: Any,
) -> IssueListing:
    """Run ``gh issue list <flags> --json <fields>``, and keep the issues of work.

    ``gh_call`` runs the command as ``gh_call(argv, config, **kwargs)``. It
    defaults to `gh_run` with ``check=False``. A `gh` that is not installed
    raises `FileNotFoundError`, as the runner raises it, so each caller keeps
    its own answer to that.
    """
    asked_body = _BODY in (name.strip() for name in fields.split(","))
    argv = ["gh", "issue", "list", *flags, "--json", fields if asked_body else f"{fields},{_BODY}"]
    runner = gh_call
    if runner is None:
        runner = gh_run
        kwargs.setdefault("check", False)
    proc = runner(argv, config, **kwargs)
    stderr = proc.stderr or ""
    if proc.returncode != 0:
        return IssueListing(
            rows=None,
            returncode=proc.returncode,
            stderr=stderr,
            why=_exited(proc.returncode, stderr),
        )
    try:
        parsed = json.loads(proc.stdout or "[]")
    except (ValueError, json.JSONDecodeError):
        return IssueListing(rows=None, stderr=stderr, why="gh's answer was not JSON")
    if not isinstance(parsed, list):
        return IssueListing(rows=None, stderr=stderr, why="gh's answer was not a list of issues")
    return _split(parsed, asked_body, returned=len(parsed), stderr=stderr)


#: The fields :func:`list_issue_nodes` lists, by the names `gh issue list --json`
#: gives them, each with the GraphQL selection that reads it.
NODE_FIELDS = {
    "number": "number",
    "title": "title",
    "body": "body",
    "state": "state",
    "stateReason": "stateReason",
    "url": "url",
    "labels": "labels(first:100){nodes{name}}",
    "assignees": "assignees(first:100){nodes{login}}",
    "milestone": "milestone{number title}",
    "id": "id",
    "updatedAt": "updatedAt",
}
#: The issues a page of :func:`list_issue_nodes` asks for: GraphQL's most.
PAGE = 100
_STATES = {"open": "[OPEN]", "closed": "[CLOSED]", "all": "[OPEN,CLOSED]"}


def list_issue_nodes(
    config: dict[str, Any],
    *,
    state: str,
    limit: int,
    fields: str,
    selection: str = "",
    gh_call: GhCall | None = None,
) -> IssueListing:
    """List the repository's issues through GraphQL, newest first as `gh issue
    list` lists them, a page of :data:`PAGE` at a time, up to ``limit``, and keep
    the issues of work.

    ``state`` is ``open``, ``closed`` or ``all``. ``fields`` names fields of
    :data:`NODE_FIELDS`, and each comes back in `gh issue list`'s shape: a label
    as ``{"name": ...}``, an assignee as ``{"login": ...}``, and ``id`` the
    issue's node id. ``selection`` is GraphQL the caller adds to each issue's
    selection, such as a connection `gh issue list` has no field for, and each key
    it adds comes back as GraphQL gives it. A page that fails fails the listing,
    and its ``why`` names the page and what failed, as ``on its page 2: gh exited
    1 (...)``. ``gh_call`` runs each page as ``gh_call(argv, config)``, and
    defaults to `gh_run` with ``check=False``.
    """
    names = [name.strip() for name in fields.split(",") if name.strip()]
    unknown = [name for name in names if name not in NODE_FIELDS]
    if unknown or state not in _STATES:
        raise ValueError(f"list_issue_nodes cannot list {unknown or state!r}")
    asked_body = _BODY in names
    picked = [NODE_FIELDS[name] for name in dict.fromkeys([*names, _BODY])]
    query = (
        "query($owner:String!,$name:String!,$first:Int!,$after:String){"
        "repository(owner:$owner,name:$name){"
        f"issues(first:$first,after:$after,states:{_STATES[state]},"
        "orderBy:{field:CREATED_AT,direction:DESC}){"
        "pageInfo{hasNextPage endCursor} "
        f"nodes{{{' '.join([*picked, selection]).strip()}}}}}}}}}"
    )
    runner = gh_call or _default_runner
    parsed: list[Any] = []
    after: str | None = None
    page = 0
    while len(parsed) < limit:
        page += 1
        argv = [
            "gh", "api", "graphql",
            "-F", "owner={owner}", "-F", "name={repo}",
            "-F", f"first={min(PAGE, limit - len(parsed))}",
            "-f", f"query={query}",
            *(["-f", f"after={after}"] if after else []),
        ]  # fmt: skip
        proc = runner(argv, config)
        stderr = proc.stderr or ""
        issues, why = _page(proc)
        if issues is None:
            return IssueListing(
                rows=None,
                returncode=proc.returncode,
                stderr=stderr,
                why=f"on its page {page}: {why}",
            )
        nodes, more, after = issues
        parsed += [_node_row(node) for node in nodes]
        if not more or not after:
            break
    return _split(parsed, asked_body, returned=len(parsed))


def _default_runner(argv: list[str], config: dict[str, Any]) -> subprocess.CompletedProcess[str]:
    return gh_run(argv, config, check=False)


def _page(
    proc: subprocess.CompletedProcess[str],
) -> tuple[tuple[list[Any], bool, str | None] | None, str]:
    """A page's issues, whether more follow and the cursor past them; or None, and
    what failed."""
    try:
        document = json.loads(proc.stdout or "")
    except ValueError:
        document = None
    errors = document.get("errors") if isinstance(document, dict) else None
    if proc.returncode != 0 or errors:
        said = _error_messages(errors) or _first_line(proc.stderr)
        exited = (
            f"gh exited {proc.returncode}"
            if proc.returncode != 0
            else "GitHub's GraphQL answer held errors"
        )
        return None, exited + (f" ({said})" if said else "")
    if document is None:
        return None, "gh's answer was not JSON"
    try:
        issues = document["data"]["repository"]["issues"]
        nodes, info = issues["nodes"], issues["pageInfo"]
        more, after = info["hasNextPage"], info["endCursor"]
    except (KeyError, TypeError):
        return None, "gh's answer held no page of the repository's issues"
    if not isinstance(nodes, list) or not isinstance(more, bool):
        return None, "gh's answer held no page of the repository's issues"
    return (nodes, more, after if isinstance(after, str) else None), ""


def _node_row(node: Any) -> Any:
    """A GraphQL issue in `gh issue list`'s shape: its labels and its assignees
    lists."""
    if not isinstance(node, dict):
        return node
    for name in ("labels", "assignees"):
        connection = node.get(name)
        if isinstance(connection, dict):
            node = {**node, name: list(connection.get("nodes") or [])}
    return node


def _split(parsed: list[Any], asked_body: bool, *, returned: int, stderr: str = "") -> IssueListing:
    rows: list[Any] = []
    state_rows: list[Any] = []
    for row in parsed:
        if _is_state_row(row):
            state_rows.append(row)
        else:
            rows.append(row if asked_body else _without_body(row))
    return IssueListing(
        rows=tuple(rows), state_rows=tuple(state_rows), returned=returned, stderr=stderr
    )


def _exited(returncode: int, stderr: str) -> str:
    said = _first_line(stderr)
    return f"gh exited {returncode}" + (f" ({said})" if said else "")


def _first_line(text: str | None) -> str:
    """The first line `gh` printed, which says what failed; the lines after it,
    such as the fields it knows, only help."""
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    return lines[0] if lines else ""


def _error_messages(errors: Any) -> str:
    if not isinstance(errors, list):
        return ""
    messages = [str(e.get("message")) for e in errors if isinstance(e, dict) and e.get("message")]
    return "; ".join(messages)


def _is_state_row(row: Any) -> bool:
    return isinstance(row, dict) and is_state_issue(str(row.get(_BODY) or ""))


def _without_body(row: Any) -> Any:
    """`row` as `gh` returns it without the body this read added."""
    if not isinstance(row, dict):
        return row
    return {name: value for name, value in row.items() if name != _BODY}
