"""A clash between two changes made at once, caught before review and before merge
([project-management:DEC-090-clashes-caught-before-review]).

Each open pull request that is not a draft is a *change*, and has a *place* in line
(:func:`read_line`, point 1): the moment it was last marked ready for review, as the
host records it, or the moment it was opened where it never was a draft. Two places
in the same second fall to the lower number first. A *change ahead* of another is an
open pull request into the same base with an earlier place. A person's go-ahead
(point 7), posted on the held change's pull request, moves its place to just before
the change it names.

:func:`run_test` is the one *test* (point 2): from the repository's objects and with no
working tree, it merges the change's head onto its base's tip, then adds each change
ahead in their order, and tests the change after each. It names the first clash:

- **with the base,** where the head conflicts with the base's tip;
- **with a change ahead,** the first whose addition makes the change conflict. A
  change ahead that conflicts with the base, or with those before it, is left out of
  the stack, and the change is still tested against it, merged with it onto the base
  alone. There, a file the change ahead conflicts in with the base alone is not
  counted, since that change resolves it when it takes in its base.

It checks nothing out, moves no branch and runs no program the head carries: it adds
commit objects on no branch, never signed. A test git cannot make is no clash: it is
:class:`Untested`, with why.

:func:`check` is what each command that starts the reviewers or merges makes of the
test: the key :data:`KEY` (point 11), the line, the heads fetched, the third clash
(point 8), a person's bypass (points 7 and 8), and the lines to print. Nothing records
a hold: each run reads the line and the heads again (point 6).

A change ahead that clashes and is idle goes back to draft, and the test is made
again without it ([project-management:DEC-092-idle-changes-leave-line] point 2,
``_lib/idle_changes``): only in those two tests, never in the view of the work, which
marks it instead.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from _lib import comment, default_branch, idle_changes, pr_head, waits_key
from _lib.audit import audit_key, render_audit_comment
from _lib.gh import gh_run

#: The key in this capability's project configuration that turns the checks off
#: (point 11). The checks are on where it is absent.
KEY = "clash_checks"

#: The kinds of :class:`Outcome`, one for each way a check ends.
#: The key turns the checks off: the command behaves as before DEC-090.
OFF = "off"
#: The pull request is a draft, so outside the line (point 1).
OUTSIDE = "outside"
#: No clash with the base or any change ahead.
CLEAR = "clear"
#: A clash with a change ahead holds the review or the merge (points 3 and 4).
HELD = "held"
#: A clash with the base stops it until the change takes in its base.
BASE = "base"
#: The test, or a read it needs, could not be made.
UNTESTED = "untested"
#: A third clash, after two merges of the base that each resolved one (point 8).
ASK = "ask"

#: Where a check runs: before the reviewers start, or before a merge. An untested
#: review goes on, and an untested merge stops (points 3 and 4).
REVIEW = "review"
MERGE = "merge"

#: The flag through which a person lets a held change go first, or a change go on
#: past its third clash (points 7 and 8).
FLAG = "--bypass-clash"

#: How many merges of the base that each resolved a clash a change may hold before
#: its next clash stops and asks the person (point 8).
RESOLVED_BEFORE_ASKING = 2

#: The accounts whose go-ahead the line reads: those the repository grants, and the
#: account this clone posts as, which may be an application's (DEC-076).
_TRUSTED = ("OWNER", "MEMBER", "COLLABORATOR")
#: How the two kinds of bypass mark their comment, for the line to read.
_AHEAD = "<!-- pkit-clash-ahead of={of} head={head} -->"
_GO_ON = "<!-- pkit-clash-go-on head={head} -->"
_AHEAD_PREFIX = "<!-- pkit-clash-ahead "
_GO_ON_PREFIX = "<!-- pkit-clash-go-on "
#: The writers the audits' idempotency keys name.
_AHEAD_WRITER = "clash-go-ahead"
_GO_ON_WRITER = "clash-go-on"
#: How many open pull requests one page of the line's read holds, and how many of
#: each one's latest comments it reads for a bypass.
_PAGE = 50
_COMMENTS = 100
#: The identity the test's merge commits are recorded under: none of a person's.
_IDENTITY = {
    "GIT_AUTHOR_NAME": "pkit clash test",
    "GIT_AUTHOR_EMAIL": "pkit@localhost",
    "GIT_COMMITTER_NAME": "pkit clash test",
    "GIT_COMMITTER_EMAIL": "pkit@localhost",
}
SHORT = 7

#: A git call: its arguments after ``git``; git's completed process, its output text.
Git = Callable[..., subprocess.CompletedProcess[str]]


def _git(*argv: str, env: Mapping[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *argv],
        capture_output=True,
        text=True,
        check=False,
        env=None if env is None else {**os.environ, **env},
    )


# ---- the line ----------------------------------------------------------------------


@dataclass(frozen=True)
class Change:
    """One change in line: its pull request's number, head and title, its place,
    the moment it was last marked ready for review, and what the host's read says
    of whether it is idle, None where it says nothing."""

    number: int
    head: str
    place: datetime
    title: str = ""
    signs: idle_changes.Signs | None = None


@dataclass(frozen=True)
class Line:
    """The changes into one base, in line order, and, for each change, the heads at
    which a person let it go on past a third clash (point 8)."""

    base: str
    changes: tuple[Change, ...]
    go_ons: Mapping[int, tuple[str, ...]] = field(default_factory=dict)

    def find(self, number: int) -> Change | None:
        return next((change for change in self.changes if change.number == number), None)

    def ahead_of(self, number: int) -> tuple[Change, ...]:
        """The changes ahead of change ``number``, in their order; none where it is
        not in line."""
        numbers = [change.number for change in self.changes]
        if number not in numbers:
            return ()
        return self.changes[: numbers.index(number)]

    def without(self, number: int) -> Line:
        """The line once change ``number`` leaves it, as a change turned back into a
        draft does (point 1)."""
        return replace(self, changes=tuple(c for c in self.changes if c.number != number))

    def moved(self, number: int, before: int) -> Line:
        """The line with change ``number`` just before change ``before``, where it
        stands after it; as it is otherwise (point 7: a go-ahead never moves a change
        back)."""
        numbers = [change.number for change in self.changes]
        if number not in numbers or before not in numbers:
            return self
        if numbers.index(number) < numbers.index(before):
            return self
        rest = [change for change in self.changes if change.number != number]
        at = next(i for i, change in enumerate(rest) if change.number == before)
        moving = self.changes[numbers.index(number)]
        return replace(self, changes=(*rest[:at], moving, *rest[at:]))


def line_of(nodes: Sequence[Mapping[str, Any]], base: str) -> Line:
    """The line of the open pull requests ``nodes``, as the host's read gives them
    (:func:`read_line`), into ``base``. No I/O.

    A draft is outside the line. A change's place is its last ready-for-review
    event, else the moment it was opened. Each go-ahead a trusted account posted on a
    change moves it just before the change it names, in the order they were posted.
    """
    changes: list[Change] = []
    aheads: list[tuple[datetime, int, int]] = []
    go_ons: dict[int, list[str]] = {}
    for node in nodes:
        number = node.get("number")
        if not isinstance(number, int) or node.get("isDraft") is not False:
            continue
        if str(node.get("baseRefName") or base) != base:
            continue
        place = place_of(node)
        head = str(node.get("headRefOid") or "")
        if place is None or not head:
            continue
        title = str(node.get("title") or "")
        changes.append(Change(number, head, place, title, idle_changes.signs_of(node, place)))
        for said in _bypasses(node):
            posted, body = said
            for line in body.splitlines():
                ahead = _marker(line, _AHEAD_PREFIX)
                if ahead is not None and ahead.get("of", "").isdigit():
                    aheads.append((posted, number, int(ahead["of"])))
                went_on = _marker(line, _GO_ON_PREFIX)
                if went_on is not None and went_on.get("head"):
                    go_ons.setdefault(number, []).append(went_on["head"])
    changes.sort(key=lambda change: (change.place, change.number))
    line = Line(base, tuple(changes), {n: tuple(heads) for n, heads in go_ons.items()})
    for _posted, number, of in sorted(aheads):
        line = line.moved(number, before=of)
    return line


def place_of(node: Mapping[str, Any]) -> datetime | None:
    """The place of the open pull request ``node``, as the host's read gives it: the
    moment it was last marked ready for review, else the moment it was opened; None
    where it gives neither. No I/O."""
    return _last_ready(node) or _instant(node.get("createdAt"))


def _last_ready(node: Mapping[str, Any]) -> datetime | None:
    """The moment ``node`` was last marked ready for review, None where it never was."""
    events = _dig(node, "timelineItems", "nodes")
    known = [
        moment
        for event in (events if isinstance(events, list) else ())
        if isinstance(event, dict) and (moment := _instant(event.get("createdAt"))) is not None
    ]
    return max(known) if known else None


def _bypasses(node: Mapping[str, Any]) -> list[tuple[datetime, str]]:
    """The comments on ``node`` a bypass of the line may be read from: those a
    trusted account posted, or this clone's own account."""
    found: list[tuple[datetime, str]] = []
    comments = _dig(node, "comments", "nodes")
    for said in comments if isinstance(comments, list) else ():
        if not isinstance(said, dict):
            continue
        trusted = said.get("authorAssociation") in _TRUSTED or said.get("viewerDidAuthor") is True
        posted = _instant(said.get("createdAt"))
        body = str(said.get("body") or "")
        if trusted and posted is not None and "<!-- pkit-clash-" in body:
            found.append((posted, body))
    return found


def _marker(line: str, prefix: str) -> dict[str, str] | None:
    text = line.strip()
    if not text.startswith(prefix) or not text.endswith("-->"):
        return None
    fields = text[len(prefix) : -3].split()
    return dict(item.split("=", 1) for item in fields if "=" in item)


_QUERY = """
query($owner: String!, $repo: String!, $base: String, $after: String) {
  repository(owner: $owner, name: $repo) {
    pullRequests(states: OPEN, baseRefName: $base, first: PAGE, after: $after) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number title isDraft createdAt headRefOid baseRefName viewerDidAuthor
        timelineItems(itemTypes: [READY_FOR_REVIEW_EVENT], last: 1) {
          nodes { ... on ReadyForReviewEvent { createdAt } }
        }
        comments(last: COMMENTS) {
          nodes { body createdAt authorAssociation viewerDidAuthor author { login } }
        }
        IDLE
      }
    }
  }
}
""".replace("PAGE", str(_PAGE)).replace("COMMENTS", str(_COMMENTS))
_QUERY = _QUERY.replace("IDLE", idle_changes.QUERY_FIELDS.strip())


def unreadable(nodes: Sequence[Mapping[str, Any]]) -> str | None:
    """Why the line cannot be told from ``nodes``, where a pull request among them
    lacks what its place in line needs; None where each can be placed. A pull request
    left out because it could not be read could hide a clash, so the line is not
    told at all. No I/O."""
    for node in nodes:
        number = node.get("number")
        named = f"PR #{number}" if isinstance(number, int) else "an open pull request"
        if not isinstance(number, int) or not isinstance(node.get("isDraft"), bool):
            return f"{named} gave no number or no draft state"
        if node["isDraft"]:
            continue
        if not node.get("baseRefName") or not node.get("headRefOid"):
            return f"{named} gave no base or no head"
        if place_of(node) is None:
            return f"{named} gave no moment it was opened or marked ready"
    return None


def read_line(base: str, config: dict[str, Any]) -> Line | str:
    """The line into ``base``, read from the host: every open pull request into it,
    page by page; or why it could not be read whole."""
    nodes = _read_nodes(config, base)
    if isinstance(nodes, str):
        return nodes
    problem = unreadable(nodes)
    return problem if problem is not None else line_of(nodes, base)


def read_lines(config: dict[str, Any]) -> dict[str, Line] | str:
    """The line into each base an open pull request merges into, read from the host
    as :func:`read_line` reads one; or why they could not be read whole."""
    nodes = read_open(config)
    if isinstance(nodes, str):
        return nodes
    bases = dict.fromkeys(str(node.get("baseRefName") or "") for node in nodes)
    return {base: line_of(nodes, base) for base in bases if base}


def read_open(config: dict[str, Any]) -> list[Mapping[str, Any]] | str:
    """Every open pull request, drafts among them, as the host's read gives it, each
    with whether the account that reads them authored it (``viewerDidAuthor``); or
    why they could not be read whole, or a line told from them."""
    nodes = _read_nodes(config, None)
    if isinstance(nodes, str):
        return nodes
    problem = unreadable(nodes)
    return problem if problem is not None else nodes


def _read_nodes(config: dict[str, Any], base: str | None) -> list[Mapping[str, Any]] | str:
    nodes: list[Mapping[str, Any]] = []
    after: str | None = None
    while True:
        argv = ["gh", "api", "graphql", "-f", f"query={_QUERY}"]
        argv += ["-F", "owner={owner}", "-F", "repo={repo}"]
        if base is not None:
            argv += ["-f", f"base={base}"]
        if after is not None:
            argv += ["-f", f"after={after}"]
        try:
            proc = gh_run(argv, config, check=False)
        except FileNotFoundError:
            return "`gh` is not on PATH"
        if proc.returncode != 0:
            said = [line for line in (proc.stderr or "").strip().splitlines() if line]
            return f"gh exited {proc.returncode}" + (f" ({said[-1]})" if said else "")
        try:
            payload = json.loads(proc.stdout or "null")
        except ValueError:
            return "gh's answer was not JSON"
        page = _dig(payload, "data", "repository", "pullRequests")
        found = _dig(page, "nodes")
        if not isinstance(found, list):
            return "gh's answer names no pull requests"
        nodes.extend(node for node in found if isinstance(node, dict))
        if _dig(page, "pageInfo", "hasNextPage") is not True:
            return nodes
        cursor = _dig(page, "pageInfo", "endCursor")
        if not isinstance(cursor, str) or not cursor:
            return "gh's answer gave no next page of pull requests"
        after = cursor


# ---- the test ----------------------------------------------------------------------


@dataclass(frozen=True)
class Clash:
    """A clash the test found: with the change ahead ``ahead``, or with the base where
    it is None, and the files the two clash in. ``left_out`` says the change ahead
    was left out of the stack, since it conflicts with the base or with those before
    it."""

    files: tuple[str, ...]
    ahead: Change | None = None
    left_out: bool = False


@dataclass(frozen=True)
class Untested:
    """A test that could not be made: against the change ahead ``against``, or the
    base where it is None, and why."""

    why: str
    against: Change | None = None


@dataclass(frozen=True)
class _Merged:
    tree: str = ""
    conflicts: tuple[str, ...] = ()
    problem: str | None = None


def _merge_tree(first: str, second: str, git: Git) -> _Merged:
    """The merge of two commits as git merges them, in objects alone: its tree, the
    files it conflicts in, or why git could not build it."""
    proc = git("merge-tree", "--write-tree", "--name-only", "--no-messages", "-z", first, second)
    fields = [item for item in (proc.stdout or "").split("\0") if item]
    if proc.returncode == 1 and len(fields) > 1:
        return _Merged(fields[0], tuple(dict.fromkeys(fields[1:])))
    if proc.returncode != 0 or not fields:
        said = (proc.stderr or "").strip().splitlines()
        why = f"git could not merge {first[:SHORT]} with {second[:SHORT]}"
        return _Merged(problem=why + (f": {said[-1]}" if said else ""))
    return _Merged(fields[0])


def _commit(tree: str, parents: Sequence[str], git: Git) -> str | None:
    argv = ["commit-tree", "--no-gpg-sign", tree]
    for parent in parents:
        argv += ["-p", parent]
    made = git(*argv, "-m", "The merge the clash test builds", env=_IDENTITY)
    oid = (made.stdout or "").strip()
    return oid if made.returncode == 0 and oid else None


def run_test(
    head: str, tip: str, ahead: Sequence[Change], *, git: Git = _git
) -> Clash | Untested | None:
    """The test of ``head`` on the base's ``tip`` and the changes ``ahead``, in their
    order (point 2): the first clash, None where there is none, or why it could not
    be made."""
    alone = _merge_tree(tip, head, git)
    if alone.problem is not None:
        return Untested(alone.problem)
    if alone.conflicts:
        return Clash(alone.conflicts)
    stack = tip
    on_base: str | None = None
    for change in ahead:
        added = _merge_tree(stack, change.head, git)
        if added.problem is not None:
            return Untested(added.problem, change)
        if added.conflicts:
            if on_base is None:
                on_base = _commit(alone.tree, (tip, head), git)
                if on_base is None:
                    return Untested(f"git could not record the merge of {head[:SHORT]}", change)
            found = _left_out(on_base, tip, change, git)
            if found is not None:
                return found
            continue
        stacked = _commit(added.tree, (stack, change.head), git)
        if stacked is None:
            return Untested(f"git could not record the merge of {change.head[:SHORT]}", change)
        stack = stacked
        tested = _merge_tree(stack, head, git)
        if tested.problem is not None:
            return Untested(tested.problem, change)
        if tested.conflicts:
            return Clash(tested.conflicts, change)
    return None


def _left_out(on_base: str, tip: str, change: Change, git: Git) -> Clash | Untested | None:
    """The test against a change ahead left out of the stack: the head merged with it
    onto the base alone, less the files it conflicts in with the base alone."""
    both = _merge_tree(on_base, change.head, git)
    if both.problem is not None:
        return Untested(both.problem, change)
    own = _merge_tree(tip, change.head, git)
    if own.problem is not None:
        return Untested(own.problem, change)
    files = tuple(path for path in both.conflicts if path not in own.conflicts)
    return Clash(files, change, left_out=True) if files else None


# ---- the third clash ---------------------------------------------------------------


@dataclass(frozen=True)
class Resolved:
    """A merge of the base on the change's branch that resolved a clash: the merge,
    the files its parents conflict in, and the base's commits that brought the
    clash, each as its short id and subject."""

    merge: str
    files: tuple[str, ...]
    brought_by: tuple[str, ...] = ()


def resolved_merges(
    head: str,
    tip: str,
    since: datetime,
    went_on: Sequence[str] = (),
    *,
    git: Git = _git,
) -> tuple[Resolved, ...] | str:
    """The merges of the base on the branch's own line of commits that resolved a
    clash, made since the change's place ``since`` and after each head a person let
    it go on at (``went_on``); or why they could not be read (point 8). A merge of
    the base is a merge whose second parent is on the base; it resolved a clash where
    the test of its two parents conflicts."""
    listed = git("rev-list", "--first-parent", "--merges", "--format=%H %P %ct", head, f"^{tip}")
    if listed.returncode != 0:
        said = (listed.stderr or "").strip().splitlines()
        return "git could not list the branch's merges" + (f": {said[-1]}" if said else "")
    found: list[Resolved] = []
    for row in (listed.stdout or "").splitlines():
        fields = row.split()
        if row.startswith("commit ") or len(fields) < 4:
            continue
        merge, first, second, stamp = fields[0], fields[1], fields[2], fields[-1]
        if not stamp.isdigit() or datetime.fromtimestamp(int(stamp), timezone.utc) < since:
            continue
        if any(_is_ancestor(merge, at, git) for at in went_on):
            continue
        if not _is_ancestor(second, tip, git):
            continue
        parents = _merge_tree(first, second, git)
        if parents.problem is not None:
            return parents.problem
        if parents.conflicts:
            found.append(
                Resolved(merge, parents.conflicts, _brought(first, second, parents.conflicts, git))
            )
    return tuple(reversed(found))


def _is_ancestor(commit: str, of: str, git: Git) -> bool:
    return git("merge-base", "--is-ancestor", commit, of).returncode == 0


def _brought(first: str, second: str, files: Sequence[str], git: Git) -> tuple[str, ...]:
    """The base's commits the merge took in that changed ``files``, newest first."""
    proc = git("log", "--format=%h %s", f"{first}..{second}", "--", *files)
    if proc.returncode != 0:
        return ()
    return tuple(line for line in (proc.stdout or "").splitlines() if line.strip())


# ---- the check a command makes -----------------------------------------------------


@dataclass(frozen=True)
class Outcome:
    """How one check ended (:data:`OFF` to :data:`ASK`), with what it found, the
    lines to print, whether a person's bypass was posted, and each idle change ahead
    it returned to draft (DEC-092 point 2)."""

    kind: str
    lines: tuple[str, ...] = ()
    clash: Clash | None = None
    untested: Untested | None = None
    resolved: tuple[Resolved, ...] = ()
    bypassed: str = ""
    returned: tuple[int, ...] = ()

    @property
    def stops(self) -> bool:
        """Whether the command stops here: on a hold, a clash with the base or a
        third clash. An untested check stops only a merge, which its caller says."""
        return self.kind in (HELD, BASE, ASK)

    @property
    def holder(self) -> int | None:
        """The change ahead that holds this one, where one does."""
        if self.kind == HELD and self.clash is not None and self.clash.ahead is not None:
            return self.clash.ahead.number
        return None


def read_key(capability_root: Path) -> waits_key.Key:
    """The key :data:`KEY` as the default branch holds it, on where absent."""
    return waits_key.read_held(capability_root, KEY, absent=waits_key.ON)


def base_tip(base: str) -> tuple[str, str]:
    """The tip of ``base``, fetched first where it is a remote's, and no problem; or
    no tip and why not."""
    try:
        found = default_branch.check_base(base)
    except default_branch.Unanswered as exc:
        return "", str(exc)
    remote = pr_head.remote_branch(found)
    if remote is not None:
        proc = _git("fetch", "--quiet", "--no-tags", remote[0], remote[1], env=pr_head.NO_PROMPT)
        if proc.returncode != 0:
            said = (proc.stderr or "").strip().splitlines()
            return "", f"the base {found.ref} could not be fetched" + (
                f": {said[-1]}" if said else ""
            )
    try:
        tip = default_branch.branch(base).tip
    except default_branch.Unanswered as exc:
        return "", str(exc)
    return (tip, "") if tip else ("", f"the base {base} names no commit")


def fetch_head(change: Change, base: str) -> str | None:
    """Fetch the head of ``change`` where this clone lacks it, by the ref the base's
    repository keeps for its pull request; why it is still missing, or None."""
    if pr_head.has_commit(change.head):
        return None
    source = pr_head.Source(pr_head.base_remote(base), f"refs/pull/{change.number}/head")
    return pr_head.fetch_head(change.head, source)


def post_audit(number: int, key: str, body: str, config: dict[str, Any]) -> bool:
    """Post a person's bypass on pull request ``number``, once."""
    return comment.post_audit_once("pr", number, key, body, config)


def now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class Asked:
    """What a command asks of a check: the pull request, as the host gives it, with
    its ``number``, ``headRefOid``, ``baseRefName`` and ``isDraft``; where the check
    runs, :data:`REVIEW` or :data:`MERGE`; the command to run again; a person's
    bypass reason, where given; and whether the run is a dry run, which returns no
    idle change to draft and says which it would."""

    pr: Mapping[str, Any]
    phase: str
    again: str
    bypass: str | None = None
    dry_run: bool = False


def check(asked: Asked, capability_root: Path, config: dict[str, Any]) -> Outcome:
    """The check a command makes before its reviewers start or before it merges."""
    key = read_key(capability_root)
    if key.state == waits_key.OFF:
        return Outcome(OFF)
    pr = asked.pr
    number = pr.get("number")
    head = str(pr.get("headRefOid") or "")
    base = str(pr.get("baseRefName") or "")
    if pr.get("isDraft") is True:
        return Outcome(
            OUTSIDE, (f"clash: PR #{number} is a draft, so outside the line — not tested",)
        )
    if not isinstance(number, int) or not head or not base:
        return _untested(
            asked, Untested("the pull request's number, head or base could not be read")
        )
    if key.unread:
        print(f"  [warn] clash: {key.said}; the checks are on, as where the key is absent")
    line = read_line(base, config)
    if isinstance(line, str):
        return _untested(
            asked, Untested(f"the open pull requests into {base} could not be read ({line})")
        )
    me = line.find(number)
    if me is None:
        # Not yet in line as the host read it, such as just made ready: it holds
        # nothing, and is tested against every change in line.
        me = Change(number, head, now())
        line = replace(line, changes=(*line.changes, me))
    tip, problem = base_tip(base)
    if problem:
        return _untested(asked, Untested(problem))
    leaving = _Leaving(asked, me, lambda: _judge(line, tip, base, config, capability_root), config)
    outcome = _tested(asked, line, me, head, tip, base, config, capability_root, leaving)
    return replace(
        outcome, lines=(*leaving.lines, *outcome.lines), returned=tuple(leaving.returned)
    )


def read_days(capability_root: Path) -> idle_changes.Days:
    """The days of no work after which a change in line is idle, as the default
    branch holds them (DEC-092 point 1)."""
    return idle_changes.read_days(capability_root)


def _judge(
    line: Line, tip: str, base: str, config: dict[str, Any], capability_root: Path
) -> idle_changes.Judge | None:
    """Which changes of ``line`` are idle (DEC-092 point 1), each change tested
    against the live changes ahead of it as the commands test; None where idle
    changes do not return, the key at ``0`` or unread."""
    days = read_days(capability_root)
    if days.days is None:
        print(f"  [warn] clash: {days.said}; no idle change goes back to draft")
    if not days.on:
        return None
    return line_judge(line, base, days.days or 0, config, capability_root, tip=lambda: tip)


def line_judge(
    line: Line,
    base: str,
    days: int,
    config: dict[str, Any],
    capability_root: Path,
    *,
    tip: Callable[[], str],
) -> idle_changes.Judge:
    """Which changes of ``line``, into ``base``, are idle after ``days`` of no work
    (DEC-092 point 1), each change tested against the live changes ahead of it as the
    commands test. ``tip`` gives the base's tip, or nothing where it cannot be read,
    asked only once a test is to be made."""

    def held_by(number: int, live: Sequence[int]) -> bool | None:
        change = line.find(number)
        ahead = [found for n in live if (found := line.find(n)) is not None]
        if change is None:
            return None
        at = tip()
        if not at or any(fetch_head(c, base) is not None for c in (change, *ahead)):
            return None
        found = run_test(change.head, at, ahead)
        if isinstance(found, Untested):
            return None
        return found is not None and found.ahead is not None

    return idle_changes.Judge(
        order=[change.number for change in line.changes],
        signs={c.number: c.signs for c in line.changes if c.signs is not None},
        days=days,
        now=now(),
        held_by=held_by,
        approved=idle_changes.approved_by_gate(config, capability_root),
    )


@dataclass
class _Leaving:
    """The idle changes ahead that one check returns to draft, and what it says of
    each (DEC-092 points 2 and 3)."""

    asked: Asked
    me: Change
    make_judge: Callable[[], idle_changes.Judge | None]
    config: dict[str, Any]
    lines: list[str] = field(default_factory=list)
    returned: list[int] = field(default_factory=list)
    kept: set[int] = field(default_factory=set)
    _judge: idle_changes.Judge | None = None
    _made: bool = False

    @property
    def judge(self) -> idle_changes.Judge | None:
        """The judge of the line, made the first time a change ahead clashes, so a
        check that finds none reads nothing more."""
        if not self._made:
            self._judge, self._made = self.make_judge(), True
        return self._judge

    def leaves(self, found: Clash) -> bool:
        """Whether the change ahead ``found`` names is idle and has left the line:
        returned to draft, or, in a dry run, would be. A return that fails is said,
        and the change stays in line, holding as before."""
        ahead = found.ahead
        if ahead is None or ahead.signs is None or ahead.number in self.kept:
            return False
        judge = self.judge
        if judge is None or not judge.idle(ahead.number):
            return False
        notice = idle_changes.Notice(
            ahead.number, ahead.head, ahead.signs, self.me.number, found.files
        )
        idle = (
            f"PR #{ahead.number} is idle, with no commit, review or mark as ready for review "
            f"since {notice.since}"
        )
        if self.asked.dry_run:
            self.lines.append(
                f"clash: {idle}, and holds PR #{self.me.number} in {_files(found.files)}; "
                "a run that is not a dry run returns it to draft"
            )
            return True
        done = return_to_draft(notice, self.config)
        if not done.drafted:
            self.kept.add(ahead.number)
            self.lines.append(
                f"clash: {idle}, but could not go back to draft ({done.why}), so it stays in line"
            )
            return False
        told = "its author is told on it" if done.commented else done.why
        self.lines.append(
            f"clash: PR #{ahead.number} went back to draft — idle, with no commit, review or "
            f"mark as ready for review since {notice.since}, it held PR #{self.me.number} in "
            f"{_files(found.files)}; {told}"
        )
        self.returned.append(ahead.number)
        return True


def return_to_draft(notice: idle_changes.Notice, config: dict[str, Any]) -> idle_changes.Returned:
    """Return an idle change to draft, and post its comment once (DEC-092 point 3)."""
    return idle_changes.return_to_draft(notice, config)


def _tested(
    asked: Asked,
    line: Line,
    me: Change,
    head: str,
    tip: str,
    base: str,
    config: dict[str, Any],
    capability_root: Path,
    leaving: _Leaving,
) -> Outcome:
    bypassed = ""
    missing = fetch_head(replace(me, head=head), base)
    if missing is not None:
        return _untested(asked, Untested(missing))
    while True:
        ahead = line.ahead_of(me.number)
        for change in ahead:
            missing = fetch_head(change, base)
            if missing is not None:
                return _untested(asked, Untested(missing, change), bypassed)
        found = run_test(head, tip, ahead)
        if isinstance(found, Untested):
            return _untested(asked, found, bypassed)
        if found is not None and found.ahead is not None and leaving.leaves(found):
            line = line.without(found.ahead.number)
            continue
        if found is None:
            said = f"clash: none with {base} at {tip[:SHORT]} or the {_count(len(ahead))} ahead"
            unused = () if bypassed or not asked.bypass else (_UNUSED,)
            return Outcome(CLEAR, (said, *unused), bypassed=bypassed)
        resolved = resolved_merges(head, tip, me.place, line.go_ons.get(me.number, ()))
        if isinstance(resolved, str):
            return _untested(asked, Untested(resolved), bypassed)
        if len(resolved) >= RESOLVED_BEFORE_ASKING:
            if asked.bypass and not bypassed:
                bypassed = _go_on(asked, me.number, head, config, capability_root)
                if not bypassed:
                    return _untested(asked, Untested("the bypass could not be posted"))
                line = replace(
                    line, go_ons={**line.go_ons, me.number: (*line.go_ons.get(me.number, ()), head)}
                )
                continue
            return Outcome(
                ASK,
                _ask_lines(asked, me, base, tip, found, resolved),
                found,
                resolved=resolved,
                bypassed=bypassed,
            )
        if found.ahead is None:
            unused = () if bypassed or not asked.bypass else (_UNUSED,)
            lines = (*_base_lines(asked, me, base, tip, found), *unused)
            return Outcome(BASE, lines, found, bypassed=bypassed)
        if asked.bypass and not bypassed:
            bypassed = _go_ahead(asked, me.number, found.ahead, head, config, capability_root)
            if not bypassed:
                return _untested(asked, Untested("the bypass could not be posted"))
            line = line.moved(me.number, before=found.ahead.number)
            continue
        return Outcome(HELD, _held_lines(asked, me, found), found, bypassed=bypassed)


#: What a check says of a bypass it had no hold or third clash to use on.
_UNUSED = (
    f"  → {FLAG} lets a held change go first, or a change go on past a third clash; "
    "nothing here needs it, so nothing was posted"
)


def _count(changes: int) -> str:
    return f"{changes} change{'' if changes == 1 else 's'}"


@dataclass(frozen=True)
class Idle:
    """An idle change that holds another, which the next test of that change returns
    to draft (DEC-092 point 2): the date of its last activity, and each change it
    holds, by number."""

    since: str
    holds: tuple[int, ...]


@dataclass(frozen=True)
class Holds:
    """What the view of the work reads of the line (point 6): each held change, by
    its pull request's number, with the clash that holds it; each idle change that
    holds one, by its number; and each read or test that could not be made, a line
    each. A change held only by idle changes is not held."""

    held: Mapping[int, Clash] = field(default_factory=dict)
    reasons: tuple[str, ...] = ()
    idle: Mapping[int, Idle] = field(default_factory=dict)


def holds(config: dict[str, Any], capability_root: Path | None = None) -> Holds:
    """The test made, as the commands make it, of every change in line that has a
    change ahead of it: which are held, and by which change. With
    ``capability_root``, a change ahead that is idle is marked and left out, as the
    commands would return it to draft; nothing is returned."""
    lines = read_lines(config)
    if isinstance(lines, str):
        return Holds(reasons=(f"the open pull requests could not be read for clashes ({lines})",))
    held: dict[int, Clash] = {}
    idle: dict[int, Idle] = {}
    reasons: list[str] = []
    for base, line in lines.items():
        behind = [change for change in line.changes if line.ahead_of(change.number)]
        if not behind:
            continue
        tip, problem = base_tip(base)
        if problem:
            reasons.append(f"the changes into {base} could not be tested for clashes ({problem})")
            continue
        judge = (
            None if capability_root is None else _judge(line, tip, base, config, capability_root)
        )
        for change in behind:
            ahead = line.ahead_of(change.number)
            missing = next(
                (why for c in (change, *ahead) if (why := fetch_head(c, base)) is not None), None
            )
            found = Untested(missing) if missing is not None else run_test(change.head, tip, ahead)
            while _idle_ahead(found, judge):
                assert isinstance(found, Clash) and found.ahead is not None
                holder = found.ahead
                assert holder.signs is not None
                was = idle.get(holder.number)
                since = holder.signs.last_activity.astimezone(timezone.utc).date().isoformat()
                idle[holder.number] = Idle(since, (*(was.holds if was else ()), change.number))
                ahead = tuple(c for c in ahead if c.number != holder.number)
                found = run_test(change.head, tip, ahead)
            if isinstance(found, Untested):
                reasons.append(f"PR #{change.number} could not be tested for clashes ({found.why})")
            elif found is not None and found.ahead is not None:
                held[change.number] = found
    return Holds(held, tuple(reasons), idle)


def _idle_ahead(found: Clash | Untested | None, judge: idle_changes.Judge | None) -> bool:
    """Whether ``found`` is a clash with a change ahead that is idle."""
    if judge is None or not isinstance(found, Clash) or found.ahead is None:
        return False
    return found.ahead.signs is not None and judge.idle(found.ahead.number)


def _untested(asked: Asked, untested: Untested, bypassed: str = "") -> Outcome:
    against = (
        f"PR #{untested.against.number}, ahead of it"
        if untested.against is not None
        else "its base"
    )
    if asked.phase == REVIEW:
        said = f"clash: not tested against {against} — {untested.why}; the review goes on"
    else:
        said = (
            f"clash: not tested against {against} — {untested.why}. Nothing was merged: a merge "
            f"made untested is the one the test exists to prevent. Run `{asked.again}` again once "
            "it can be tested"
        )
    return Outcome(UNTESTED, (said,), untested=untested, bypassed=bypassed)


def _held_lines(asked: Asked, me: Change, found: Clash) -> tuple[str, ...]:
    ahead = found.ahead
    assert ahead is not None
    title = f" ({ahead.title})" if ahead.title else ""
    left = (
        ", left out of the stack as it clashes with what is ahead of it," if found.left_out else ""
    )
    what = "review" if asked.phase == REVIEW else "merge"
    return (
        f"clash: held — PR #{me.number} clashes with PR #{ahead.number}{title}, ahead of it in "
        f"line{left} ready for review for {_since(now() - ahead.place)}, in {_files(found.files)}",
        f"  → the {what} waits until PR #{ahead.number} lands or leaves the line. Then run "
        f"`{asked.again}` again: it takes nothing in itself, so merge the base into the "
        "branch, resolve the clash once, and push",
        f"  → a person may let PR #{me.number} go first, with a reason: "
        f'`{asked.again} {FLAG} "<reason>"`',
    )


def _base_lines(asked: Asked, me: Change, base: str, tip: str, found: Clash) -> tuple[str, ...]:
    what = "review" if asked.phase == REVIEW else "merge"
    return (
        f"clash: stopped — PR #{me.number} clashes with its base {base} at {tip[:SHORT]}, in "
        f"{_files(found.files)}",
        f"  → no {what} starts: merge {base} into the branch, resolve the clash, push, and run "
        f"`{asked.again}` again",
    )


def _ask_lines(
    asked: Asked,
    me: Change,
    base: str,
    tip: str,
    found: Clash,
    resolved: Sequence[Resolved],
) -> tuple[str, ...]:
    out = [
        f"clash: stopped — PR #{me.number} clashes a third time, and its branch already "
        f"holds {len(resolved)} merges of the base that each resolved a clash:",
    ]
    for merge in resolved:
        brought = f", brought by {'; '.join(merge.brought_by)}" if merge.brought_by else ""
        out.append(f"  - {merge.merge[:SHORT]} resolved a clash in {_files(merge.files)}{brought}")
    if found.ahead is not None:
        out.append(f"  - now: with PR #{found.ahead.number}, ahead of it, in {_files(found.files)}")
    else:
        out.append(f"  - now: with {base} at {tip[:SHORT]}, in {_files(found.files)}")
    out.append(
        "  → ask the person: hold other changes by turning them back into drafts, fold the "
        "Tasks, split the document they keep clashing in, or let the change go on: "
        f'`{asked.again} {FLAG} "<reason>"`'
    )
    return tuple(out)


def _go_ahead(
    asked: Asked, number: int, ahead: Change, head: str, config: dict[str, Any], root: Path
) -> str:
    reason = (asked.bypass or "").strip()
    key = audit_key(_AHEAD_WRITER, reason, str(ahead.number), head)
    said = (
        f"PR #{number} goes ahead of PR #{ahead.number} in line, at {head[:SHORT]}, so PR "
        f"#{ahead.number} waits behind it where they clash (project-management DEC-090 point 7)."
    )
    body = "\n".join(
        (render_audit_comment(root, reason), said, _AHEAD.format(of=ahead.number, head=head), key)
    )
    if not post_audit(number, key, body, config):
        return ""
    print(f"  clash: [bypass] {said}")
    return said


def _go_on(asked: Asked, number: int, head: str, config: dict[str, Any], root: Path) -> str:
    reason = (asked.bypass or "").strip()
    key = audit_key(_GO_ON_WRITER, reason, head)
    said = (
        f"PR #{number} goes on past a third clash, at {head[:SHORT]} (project-management "
        "DEC-090 point 8)."
    )
    body = "\n".join((render_audit_comment(root, reason), said, _GO_ON.format(head=head), key))
    if not post_audit(number, key, body, config):
        return ""
    print(f"  clash: [bypass] {said}")
    return said


def _files(files: Sequence[str]) -> str:
    return ", ".join(f"`{path}`" for path in files) or "no file git names"


def _since(delta: Any) -> str:
    seconds = max(int(delta.total_seconds()), 0)
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes = rest // 60
    if days:
        return f"{days}d {hours}h"
    if hours:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"


def _instant(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=timezone.utc)


def _dig(value: object, *keys: str) -> object:
    for key in keys:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value
