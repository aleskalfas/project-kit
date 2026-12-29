"""An idle change that holds another goes back to draft
([project-management:DEC-092-idle-changes-leave-line]).

A change in line ([project-management:DEC-090-clashes-caught-before-review] point
1) is *idle* where its next move is its own author's, left unmade (point 1):

- **no work on it for the days** :data:`KEY` sets: its last activity, the latest of
  the last commit on its head, the last review or verdict given on it and the
  moment it was last marked ready for review, lies that many days or more in the
  past. No other comment counts, whoever posts it;
- **it is not held by a live change:** no change ahead of it that is not idle
  itself clashes with it. Read from the front of the line, so whether a change is
  idle rests only on the changes ahead of it;
- **it waits on no person:** no review the host shows requested from a person
  stands; no verdict at its head carries a finding for a person; and, where the
  merge gate requires verdicts, not every one it requires approves its head.

:func:`signs_of` reads the first and third from the host's read of the pull
request, and :class:`Judge` decides, given the test of a change against the
changes ahead of it, which the caller makes (``_lib/clashes``). Whatever cannot be
read leaves a change not idle: nothing is returned to draft on a guess.

:func:`return_to_draft` is the act (point 3): the pull request turned back into a
draft, then one comment on it. Its commits, reviews and verdicts stay.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from _lib import comment, waits_key
from _lib.agent_verdicts import (
    APPROVED,
    PATH_LOCAL,
    PATH_REMOTE,
    TAG_PERSON,
    gate_membership,
    gate_verdicts,
    marked_candidates,
    parse_verdict_line,
    pr_author,
    read_marker,
    tagged,
)
from _lib.audit import audit_key
from _lib.author_delta import author_delta, base_kept
from _lib.gh import gh_get_issue, gh_run
from _lib.pr_review import REVIEW_VIEW_FIELDS, remote_baseline, resolve_pr_review
from _lib.review_contributions import collect_contributions
from _lib.review_mode import resolve_mode

#: The key in this capability's project configuration that sets the days, and
#: turns this off at ``0`` (point 1).
KEY = "idle_change_days"
#: The days where the key is absent.
DEFAULT_DAYS = 7

#: The kinds of reviewer the host names that are a person: a user, or a team of
#: them. A bot or a placeholder account is none.
_PERSONS = ("User", "Team")
#: The writer the comment's idempotency key names.
_WRITER = "idle-return"
#: How the comment marks itself.
_MARKER = "<!-- pkit-idle-return -->"


# ---- the days ----------------------------------------------------------------------


@dataclass(frozen=True)
class Days:
    """The days :data:`KEY` sets, as the default branch holds it: ``days``, or None
    where it could not be read; and what was read, or why not, on one line."""

    days: int | None
    said: str

    @property
    def on(self) -> bool:
        """Whether idle changes return to draft: the key read, and not ``0``."""
        return bool(self.days)


def read_days(capability_root: Path) -> Days:
    """The key as the default branch holds it, :data:`DEFAULT_DAYS` where absent, read
    as the key of the checks of clashes is (point 1)."""
    held = waits_key.held_config(capability_root, KEY)
    if held.config is None:
        return Days(None, held.said)
    at = f"`{held.unborn}`, which has no commit yet," if held.unborn else held.said
    value = held.config.get(KEY)
    if value is None:
        return Days(DEFAULT_DAYS, f"`{KEY}` is absent at {at} so {DEFAULT_DAYS} days")
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return Days(
            None,
            f"`{KEY}` could not be read at {at}: it is {value!r}, not a whole number of days",
        )
    return Days(value, f"`{KEY}` is {value}, as {at} holds it")


# ---- what the host's read gives ----------------------------------------------------


@dataclass(frozen=True)
class Signs:
    """What the host's read of one open pull request says of whether it is idle: its
    last activity, whether a person's review is requested of it, whether a verdict at
    its head carries a finding for a person, and the labels of the issues it closes,
    which set the review mode."""

    last_activity: datetime
    asked_of_person: bool = False
    finding_for_person: bool = False
    labels: tuple[str, ...] = ()


#: The fields of the host's read of a pull request that :func:`signs_of` reads, for
#: the query of the line (``_lib/clashes``), and the number of each issue it closes,
#: which the gate on new work reads (``_lib/idle_gate``).
QUERY_FIELDS = """
        commits(last: 1) { nodes { commit { committedDate } } }
        reviews(last: 1, states: [APPROVED, CHANGES_REQUESTED, COMMENTED, DISMISSED]) {
          nodes { submittedAt }
        }
        reviewRequests(first: 20) { nodes { requestedReviewer { __typename } } }
        closingIssuesReferences(first: 10) {
          nodes { number labels(first: 50) { nodes { name } } }
        }
"""


def signs_of(node: Mapping[str, Any], place: datetime) -> Signs | None:
    """The signs of the pull request ``node``, as the line's query reads it, whose
    place in line is ``place``; None where its head's commit gives no moment, so its
    last activity cannot be told. No I/O."""
    committed = instant(_last(dig(node, "commits", "nodes"), "commit", "committedDate"))
    if committed is None:
        return None
    moments = [place, committed]
    reviewed = instant(_last(dig(node, "reviews", "nodes"), "submittedAt"))
    if reviewed is not None:
        moments.append(reviewed)
    comments = nodes_of(dig(node, "comments", "nodes"))
    for said in comments:
        body = str(said.get("body") or "")
        token, _path, _name = parse_verdict_line(body.split("\n", 1)[0].strip())
        posted = instant(said.get("createdAt"))
        if token is not None and read_marker(body)[0] and posted is not None:
            moments.append(posted)
    head = str(node.get("headRefOid") or "")
    requests = nodes_of(dig(node, "reviewRequests", "nodes"))
    labels = [
        str(label.get("name") or "")
        for issue in nodes_of(dig(node, "closingIssuesReferences", "nodes"))
        for label in nodes_of(dig(issue, "labels", "nodes"))
    ]
    return Signs(
        last_activity=max(moments),
        asked_of_person=any(
            dig(request, "requestedReviewer", "__typename") in _PERSONS for request in requests
        ),
        finding_for_person=any(
            verdict.sha in ("", head) and tagged(verdict.body, TAG_PERSON)
            for verdict in marked_candidates(comments)
        ),
        labels=tuple(label for label in labels if label),
    )


# ---- the judgement -----------------------------------------------------------------


#: Whether the change numbered first is held by one of the changes numbered second,
#: ahead of it and live, as the test finds; None where the test could not be made.
HeldBy = Callable[[int, Sequence[int]], "bool | None"]
#: Whether every verdict the merge gate requires of the change numbered approves its
#: head, where the gate requires verdicts; False where it requires none; None where
#: it cannot be told.
Approved = Callable[[int, Signs], "bool | None"]


@dataclass
class Judge:
    """Which changes of one line are idle, decided from the front and each decided
    once (point 1).

    ``order`` is the line's changes by number, in line order; ``signs`` what the
    host's read gives of each, a change it gives none for never idle. ``held_by``
    makes the test of a change against the live changes ahead of it, and
    ``approved`` asks the merge gate."""

    order: Sequence[int]
    signs: Mapping[int, Signs]
    days: int
    now: datetime
    held_by: HeldBy
    approved: Approved
    _decided: dict[int, bool] = field(default_factory=dict)

    def idle(self, number: int) -> bool:
        """Whether change ``number`` is idle; False where any part cannot be told."""
        if number not in self._decided:
            self._decided[number] = self._judge(number)
        return self._decided[number]

    def _judge(self, number: int) -> bool:
        signs = self.signs.get(number)
        if signs is None or not self.days or number not in self.order:
            return False
        if self.now - signs.last_activity < timedelta(days=self.days):
            return False
        if signs.asked_of_person or signs.finding_for_person:
            return False
        ahead = self.order[: list(self.order).index(number)]
        live = [other for other in ahead if not self.idle(other)]
        if live and self.held_by(number, live) is not False:
            return False
        return self.approved(number, signs) is False


def approved_by_gate(config: dict[str, Any], capability_root: Path) -> Approved:
    """The merge gate's answer, read as ``done-work``'s gate reads it: in agent review
    mode, whether each required reviewer's current verdict, on a path it is
    registered on, approves and is fresh at the head; False in human mode, whose
    gate requires no verdict."""

    def approved(number: int, signs: Signs) -> bool | None:
        if resolve_mode(config, issue_labels=list(signs.labels)).mode != "agent":
            return False
        return _all_approve(number, config, capability_root)

    return approved


def _all_approve(number: int, config: dict[str, Any], capability_root: Path) -> bool | None:
    proc = gh_run(
        ["gh", "pr", "view", str(number), "--json", ",".join(("author", *REVIEW_VIEW_FIELDS))],
        config,
        check=False,
    )
    if proc.returncode != 0:
        return None
    try:
        data = json.loads(proc.stdout or "null")
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    review = resolve_pr_review(
        number,
        config,
        capability_root.parent.parent.parent,
        gh_run=gh_run,
        gh_get_issue=gh_get_issue,
        collect_contributions=collect_contributions,
        author_delta=author_delta,
        base_kept=base_kept,
    )
    if not review.resolution.ok:
        return None
    remote = set(remote_baseline(config))
    local = set(review.resolution.required_local)
    author = pr_author(data)
    # With the author unread, no remote verdict counts (#1485), so a reviewer only a
    # remote verdict can satisfy cannot be told approved: `done-work`'s gate refuses
    # here, and the answer is that it cannot be told.
    if not author and remote - local:
        return None
    remote_ok, local_ok = gate_membership(
        remote_baseline=remote, required_local=local, author_login=author
    )
    verdicts = gate_verdicts(
        data.get("comments") or [],
        is_fresh=review.freshness_rule(data).is_fresh,
        local_reviewer_ok=local_ok,
        remote_reviewer_ok=remote_ok,
    )
    current = {(verdict.path, verdict.reviewer): verdict for verdict in verdicts}
    required = dict.fromkeys([*remote_baseline(config), *review.resolution.required_local])
    if not required:
        return False
    for name in required:
        paths = [(PATH_LOCAL, name)] if name in local else []
        paths += [(PATH_REMOTE, name)] if name in remote else []
        if not any(
            (verdict := current.get(path)) is not None and verdict.token == APPROVED
            for path in paths
        ):
            return False
    return True


# ---- the act -----------------------------------------------------------------------


@dataclass(frozen=True)
class Returned:
    """What a return to draft did: ``drafted`` where the pull request is a draft now,
    ``commented`` where its comment is on it, and why either failed."""

    drafted: bool
    commented: bool = False
    why: str = ""


@dataclass(frozen=True)
class Notice:
    """One return to draft (point 3): the idle change ``number``, at ``head``, with
    its ``signs``, and the change ``held`` it held, which clashes with it in
    ``files``."""

    number: int
    head: str
    signs: Signs
    held: int
    files: tuple[str, ...]

    @property
    def since(self) -> str:
        """The date of its last activity."""
        return self.signs.last_activity.astimezone(timezone.utc).date().isoformat()

    @property
    def key(self) -> str:
        """The comment's idempotency key: the same return writes the same words."""
        moment = self.signs.last_activity.isoformat()
        return audit_key(_WRITER, str(self.number), str(self.held), moment, self.head)

    @property
    def body(self) -> str:
        """The comment posted on it: the date of its last activity, the change it held,
        and how to come back."""
        named = ", ".join(f"`{path}`" for path in self.files) or "a file git names"
        return "\n".join(
            (
                _MARKER,
                "This pull request went back to draft: it had no commit, review or mark as "
                f"ready for review since {self.since}, and it held PR #{self.held}, behind it "
                f"in line, which clashes with it in {named} (project-management DEC-092).",
                "",
                "Its commits, reviews and verdicts stay. Mark it ready for review again once "
                "you take it up: it then takes a new place at the end of the line.",
                self.key,
            )
        )


def return_to_draft(
    notice: Notice, config: dict[str, Any], *, run: Callable[..., Any] | None = None
) -> Returned:
    """Turn the pull request back into a draft, then post its comment once, each
    through ``run``, `gh` where none is given."""
    run = run or gh_run
    proc = run(["gh", "pr", "ready", str(notice.number), "--undo"], config, check=False)
    if proc.returncode != 0:
        said = [line for line in (proc.stderr or "").strip().splitlines() if line]
        why = f"gh exited {proc.returncode}" + (f" ({said[-1]})" if said else "")
        return Returned(False, why=why)
    if not comment.post_audit_once("pr", notice.number, notice.key, notice.body, config, run=run):
        return Returned(True, why="its comment could not be posted")
    return Returned(True, commented=True)


# ---- helpers -----------------------------------------------------------------------


def instant(value: object) -> datetime | None:
    """The moment the host's read gives as ``value``, in UTC where it names no zone;
    None where it gives none."""
    if not isinstance(value, str) or not value:
        return None
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=timezone.utc)


def dig(value: object, *keys: str) -> object:
    """What the host's read ``value`` holds under ``keys``, one in another; None
    where it holds nothing there."""
    for key in keys:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def nodes_of(value: object) -> list[dict[str, Any]]:
    """The objects of the host's list ``value``; none where it is no list."""
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _last(nodes: object, *keys: str) -> object:
    items = nodes_of(nodes)
    return dig(items[-1], *keys) if items else None
