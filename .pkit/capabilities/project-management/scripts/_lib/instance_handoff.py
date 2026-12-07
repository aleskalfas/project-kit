"""The handoff of an issue between one person's instances (DEC-035 point 4).

``handoff-issue --to-instance <N>`` pushes an issue to another of the same
person's clones, ``--to-instance self`` reclaims it for this clone, and
``--recursive`` does either for the issue's whole open subtree. Between one
person's clones the assignee stays, and only the ownership marker moves
([project-management:DEC-026-work-ownership-lifecycle], refined by DEC-035).

Two halves:

- :func:`target` reads where the handoff goes, checks it, and names it. Outside a
  topology of seats an instance is any positive number. In a project with a
  topology a number is a seat's (DEC-059 point 6), and a handoff goes only to a
  seat a clone holds under this clone's account: the handoff names that seat,
  its number and its holder's key, and counts for it as a claim does (ADR-041
  point 7). A seat held under another account would void it, since a marker
  counts only from the assignee's account (DEC-043 point 3).
- :func:`hand` moves the owner of one issue. It reads the issue and folds its
  whole log through the ownership seam (``_lib/instance_ownership``), writes the
  marker for the new owner, reads the issue again, and writes the owner mirror
  or summary the fold then gives (DEC-086 point 3). Every write is the seam's:
  in ``comment`` mode a ``handoff`` event from the current owner, or from this
  clone where the issue has none, carrying the reason; in ``label`` mode the
  old owner's ``instance:N`` label removed and the target's added, created on
  first use, after a comment that records the reason. A handoff treats a write
  that landed as done, and backs off from no same-instant claim (ADR-041
  point 5): where the re-read finds another claim beside the target's, it says
  so, and the lowest instance wins as ever (DEC-035 point 6).

It refuses, writing nothing, an issue not assigned to this clone's account, an
issue the fold cannot judge or two instances claim, and an issue the target
already owns is a no-op. The clash guard does not run: a reclaim is the clean
way to take another instance's issue (DEC-035 point 6).

It reaches the helpers of ``_lib/instance_claims`` that read an issue for a
fold and write what the fold gives, which that module keeps for its claim and
release, so the handoff folds and writes as they do.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from _lib import audit
from _lib import instance_claims as claims
from _lib import instance_ownership as ownership
from _lib.comment import post_audit_once
from _lib.membership import format_unresolved

#: What ``--to-instance`` takes for this clone's own instance.
SELF = "self"

# Outcomes beside the claim's: the owner moved, the target owned it already, or
# the handoff was refused before any write. A failure is ``claims.FAILED``.
HANDED = "handed"
ALREADY = "already"
REFUSED = "refused"

#: The writer named in the key of the comment a ``label``-mode handoff posts.
LABEL_AUDIT_WRITER = "instance-handoff"


@dataclass(frozen=True)
class Target:
    """Where a handoff goes: the instance, and in a project with a topology the
    seat with that number and the key of the clone that holds it."""

    instance: int
    seat: str | None = None
    seat_number: int | None = None
    clone: str | None = None

    def named(self) -> str:
        """How a line names the target."""
        if self.seat is None:
            return f"instance {self.instance}"
        return f"seat {self.seat}, instance {self.instance}"


def parse_target(raw: str) -> str | int:
    """``self``, or the positive number ``--to-instance`` was given.
    ``ValueError`` on anything else."""
    text = raw.strip()
    if text == SELF:
        return SELF
    if not text.isdigit() or int(text) < 1:
        raise ValueError(f"--to-instance takes a positive instance number or `self`, not {raw!r}.")
    return int(text)


def refusal(clone: claims.Clone | None) -> str | None:
    """Why this clone hands nothing between instances, or None where it may.

    A clone that takes no part in instance ownership marks nothing (DEC-035
    point 1), one under a credential that names no user's account claims
    nothing (DEC-076 point 4), and one whose account pkit cannot tell cannot
    write a marker that counts (DEC-043 point 3)."""
    if clone is None:
        return (
            "this clone takes no part in instance ownership: set its instance id "
            "(`pkit pm set-instance <N>`), or, in a project with a topology of seats, take a "
            "seat (`pkit pm take-seat`) (DEC-035 point 1)"
        )
    if clone.reads_only:
        return (
            "a clone under a credential that names no user's account takes no part in "
            "instance ownership, so it hands nothing between instances (DEC-076 point 4)"
        )
    if not clone.login:
        return format_unresolved(clone.login_cause)
    return None


def target(wanted: str | int, clone: claims.Clone) -> Target | str:
    """The target ``wanted`` names for this clone, or why it cannot be one.

    ``self`` is this clone's instance, with its seat and key where it holds a
    seat. A number outside a topology is that instance. In a project with a
    topology it is the seat of that number, which must be in the topology, not
    retired, and held by a clone under this clone's account (ADR-041 point 7)."""
    if wanted == SELF or (clone.seat is None and wanted == clone.instance):
        if clone.seat is None:
            return Target(clone.instance)
        return Target(clone.instance, clone.seat.name, clone.seat.number, clone.key)
    assert isinstance(wanted, int)
    if clone.seat is None:
        return Target(wanted)
    seat = next((s for s in clone.seats if s.number == wanted), None)
    if seat is None:
        held = ", ".join(f"{s.number} ({s.name})" for s in clone.seats if not s.retired)
        return (
            f"the topology holds no seat numbered {wanted}, and an instance's number is its "
            f"seat's (DEC-059 point 6). Its seats are {held or 'none'}"
        )
    if seat.retired:
        return f"the seat {seat.name}, number {wanted}, is retired, and takes no work"
    holder = (clone.holders or {}).get(seat.name)
    if holder is None or holder.state == ownership.SEAT_UNREAD:
        return f"who holds the seat {seat.name}, number {wanted}, could not be read"
    if holder.state != ownership.SEAT_HELD or not holder.clone:
        return (
            f"no clone holds the seat {seat.name}, number {wanted}, and a handoff goes to a "
            "seat a clone holds, for which it counts as a claim (ADR-041 point 7)"
        )
    if holder.login is not None and holder.login != clone.login:
        return (
            f"the seat {seat.name}, number {wanted}, is held under @{holder.login}, and a "
            "handoff between instances keeps the assignee, whose account alone writes a "
            "marker that counts (DEC-043 point 3). Hand the issue to that account with "
            "`--to` instead"
        )
    return Target(wanted, seat.name, seat.number, holder.clone)


def hand(
    issue_number: int,
    clone: claims.Clone,
    to: Target,
    config: dict,
    *,
    reason: str,
    dry_run: bool = False,
    run: claims.Run | None = None,
) -> claims.Result:
    """Make ``to`` the owner of ``issue_number``, in place of its owner.

    Reads the issue and folds its whole log, refuses where it must, writes the
    marker, reads the issue again, and writes the owner mirror or summary.
    ``dry_run`` reads and says what it would write, and writes nothing. Never
    raises on a ``gh`` failure: the result says what happened."""
    gh = run or claims._runner(config)
    n = issue_number
    issue, unread = claims._read(gh, n)
    if issue is None:
        return claims.Result(claims.FAILED, f"[warn] ownership: {unread}, so it is not handed.")
    assignees = claims._assignees(issue)
    if clone.login not in assignees:
        who = ", ".join(f"@{a}" for a in assignees) or "nobody"
        return claims.Result(
            REFUSED,
            f"[refused] ownership: #{n} is assigned to {who}, not to @{clone.login}, this "
            "clone's account. A handoff between instances keeps the assignee, whose account "
            "alone writes a marker that counts (DEC-043 point 3): hand the issue to your "
            "account with `--to` first.",
        )
    before = claims._resolve(issue, clone.login, clone)
    if before.unjudged:
        claimant = claims.owner_named(before, min(before.claimants))
        return claims.Result(
            REFUSED,
            f"[refused] ownership: #{n} is claimed by {claimant}, so whose it is cannot be "
            "told, and it is not handed.",
        )
    if len(before.owners) > 1:
        both = " and ".join(claims.owner_named(before, i) for i in sorted(before.owners))
        return claims.Result(
            REFUSED,
            f"[refused] ownership: #{n} is claimed by {both} at once. The higher instance "
            "withdraws at its next command (DEC-035 point 6); hand the issue once one holds it.",
        )
    owner = before.winner
    if owner == to.instance:
        return claims.Result(
            ALREADY, f"[ok] ownership: #{n} is already owned by {to.named()}.", winner=owner
        )
    source = f"from {claims.owner_named(before, owner)}" if owner is not None else "from no owner"
    if dry_run:
        return claims.Result(
            HANDED, f"[dry-run] ownership: #{n} would be handed {source} to {to.named()}."
        )
    failure = _write(gh, n, clone, to, before, reason)
    if failure is not None:
        return claims.Result(
            claims.FAILED,
            f"[warn] ownership: the handoff of #{n} to {to.named()} failed: {failure}",
        )
    return _after(gh, n, clone, to, source)


def _write(
    gh: claims.Run,
    n: int,
    clone: claims.Clone,
    to: Target,
    before: ownership.OwnershipResolution,
    reason: str,
) -> str | None:
    """Write the marker that makes ``to`` the owner, on this clone's substrate;
    the failure, or None. The issue is handed from its owner, or, where it has
    none, by this clone's instance, which the event names as its source."""
    if clone.substrate == "label":
        return _write_labels(gh, n, clone, to, before, reason)
    source = before.winner if before.winner is not None else clone.instance
    proc = gh(
        ownership.ownership_event_comment_args(
            issue_number=n,
            versions=claims._versions(clone),
            event="handoff",
            instance=source,
            to=to.instance,
            seat=to.seat,
            seat_number=to.seat_number,
            clone=to.clone,
            reason=reason.strip(),
        )
    )
    return None if claims._ok(proc) else claims._said(proc)


def _write_labels(
    gh: claims.Run,
    n: int,
    clone: claims.Clone,
    to: Target,
    before: ownership.OwnershipResolution,
    reason: str,
) -> str | None:
    """In ``label`` mode, record the reason first, then move the label: the
    target's ``instance:N`` added, created on its first use (DEC-035 point 2),
    and the old owner's removed. A label carries no actor, so the comment is
    the handoff's record (DEC-026)."""
    source = before.winner
    key = audit.audit_key(
        LABEL_AUDIT_WRITER, str(n), str(source or ""), str(to.instance), reason.strip()
    )
    body = label_audit_body(source, to, reason, dt.date.today().isoformat(), key)
    if not post_audit_once("issue", n, key, body, {}, run=lambda args, _c, **_k: gh(args)):
        return "the comment that records the handoff's reason could not be posted"
    add = ownership.instance_label_args(issue_number=n, instance=to.instance)
    proc = gh(add)
    if not claims._ok(proc):
        create = gh(ownership.instance_label_create_args(instance=to.instance))
        if not claims._ok(create):
            return f"{claims._said(proc)}, and creating the label failed: {claims._said(create)}"
        proc = gh(add)
        if not claims._ok(proc):
            return claims._said(proc)
    if source is None or before.substrate != "label":
        return None
    proc = gh(ownership.instance_label_args(issue_number=n, instance=source, remove=True))
    return None if claims._ok(proc) else claims._said(proc)


def label_audit_body(source: int | None, to: Target, reason: str, today: str, key: str) -> str:
    """The comment a ``label``-mode handoff posts: the handoff line and its key.
    ``source`` is the owner it is handed from, or None where it had none."""
    who = f"instance {source}" if source is not None else "no owner"
    return (
        f"Handoff: {who} → {to.named()} ({today}, reason: {reason.strip()}). "
        "The assignee stays (DEC-035 point 4).\n\n"
        f"{key}"
    )


def _after(gh: claims.Run, n: int, clone: claims.Clone, to: Target, source: str) -> claims.Result:
    """Read the issue again, write the owner mirror or summary its fold gives,
    and say whether the target holds it."""
    issue, _unread = claims._read(gh, n)
    if issue is None:
        return claims.Result(
            claims.FAILED,
            f"[warn] ownership: #{n} was handed to {to.named()}, but it could not be read "
            "again to check. Run this again.",
        )
    notes = claims._strip_residual_labels(gh, n, issue, clone)
    notes.extend(claims._record_owner(gh, n, clone, issue, clone.login))
    after = claims._resolve(issue, clone.login, clone)
    if to.instance not in after.owners:
        return claims.Result(
            claims.FAILED,
            f"[warn] ownership: the handoff of #{n} to {to.named()} did not show when the "
            "issue was read again.",
            winner=after.winner,
            notes=tuple(notes),
        )
    line = f"[ok] ownership: #{n} handed {source} to {to.named()}; the assignee stays."
    others = sorted(after.claimants - {to.instance})
    if others:
        rivals = ", ".join(claims.owner_named(after, i) for i in others)
        notes.append(
            f"[warn] ownership: #{n} is claimed by {rivals} too, from the same instant; the "
            "lowest instance wins (DEC-035 point 6)."
        )
    return claims.Result(HANDED, line, winner=after.winner, notes=tuple(notes))
