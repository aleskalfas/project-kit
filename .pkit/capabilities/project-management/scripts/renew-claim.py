#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
#   "pathspec>=0.12",
# ]
# ///
"""Project-management capability — renew-claim (DEC-059 point 9, DEC-086 point 5).

In a project with a topology, a worker checks its claim on the Task before it
writes as the Task's owner, and a claim on a Task In Progress that its work has
not renewed within the topology's limit lapses, so the Task returns to the pool.
A worker's loop runs this command before each push, and at least once within a
part of the limit, which the line it prints names. It is the check before
writing, and it renews the claim that passes it:

    renew-claim <N> [--dry-run]

- **This clone's seat is confirmed first,** on the seat's state issue (DEC-059
  point 6). A clone that holds no seat renews nothing.
- **The Task is folded** from its whole comment log, each claim judged against the
  seats' holders and its lapse judged by the topology's limit and GitHub's time of
  reading (`_lib/claim_lapse`, ADR-041 point 7). Its owner summary decides
  nothing (DEC-086 point 1).
- **The check** (`_lib/claim_check`), whatever the Task's state:
  - **Where this clone's claim no longer counts,** since it lapsed or its seat no
    longer holds it, or the Task holds no claim of this clone's, nothing is
    posted, and the command exits 4: push nothing, park the work, and tell the
    person (DEC-059 point 9). A renewal would revive a claim another clone may
    have taken over.
  - **Where a claim on the Task cannot be judged,** this clone's or another's,
    nothing is written beside it, and the command exits 3 (ADR-108 point 2).
  - **Where another seat's claim of a lower number counts beside this clone's,**
    this clone lost a race its take did not see: it posts an abandon naming its
    seat, its number and the clone's key, mends the Task's owner summary to name
    the winner where summaries are kept, and exits 4 (DEC-086 point 5).
- **Where this clone's claim holds a Task In Progress,** a renewal is posted: an
  ownership event naming the claim's seat, its number and the clone's key, which
  reads as one line (`_lib/claim_renewal`). A Task in any other state needs no
  renewal, since only a claim on a Task In Progress lapses: the command says so,
  and posts nothing.

The membership gate (DEC-021), the bootstrap gate and the foreign-repo guard run
first.

Exit codes:
  0  the claim holds the Task, and was renewed or needs no renewal, or a dry run
     said what it would do
  1  membership refusal / foreign-repo refusal / this clone's seat could not be
     confirmed
  2  usage error / the capability is not found or not bootstrapped / this clone
     holds no seat of a topology
  3  the Task, or its comment log, could not be read, a claim on it could not be
     judged, or the renewal or the abandon could not be posted
  4  this clone's claim no longer holds the Task, or another claim of a lower
     number beats it, so nothing but an abandon was posted
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import (
    bootstrap_gate,
    claim_check,
    claim_renewal,
    instance_claims,
    provenance,
    session_guard,
    summary_retries,
)
from _lib import instance_ownership as ownership
from _lib.gh import load_adopter_config
from _lib.members_file import read_members
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)

VERB = "renew-claim"

EXIT_NO_SEAT = 2
EXIT_GITHUB = 3
EXIT_NOT_HELD = 4

#: The exit code of each outcome of the renewal.
_EXITS = {
    claim_renewal.RENEWED: 0,
    claim_renewal.NO_LAPSE: 0,
    claim_renewal.NOT_HELD: EXIT_NOT_HELD,
    claim_renewal.UNJUDGED: EXIT_GITHUB,
    claim_renewal.FAILED: EXIT_GITHUB,
}

Gh = Callable[[list[str]], Any]


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Renew this clone's claim on a Task In Progress, so it does not lapse "
            "(DEC-059 point 9)."
        ),
    )
    parser.add_argument("issue_number", type=int, help="The Task whose claim is renewed.")
    parser.add_argument(
        "--dry-run", action="store_true", help="Say what it would do; post nothing."
    )
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help=f"Default: <repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/.",
    )
    session_guard.add_override_argument(parser)
    args = parser.parse_args()

    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(f"error: {CAPABILITY_NAME} capability not found.", file=sys.stderr)
        return 2
    if not bootstrap_gate.enforce("renew-claim", capability_root=capability_root):
        return 2
    config = load_adopter_config(capability_root)
    invoker = resolve_invoker_identity(config=config)
    membership = check_membership(read_members(capability_root), invoker)
    if not membership.allowed:
        print(membership.refusal_message, file=sys.stderr)
        return 1
    if not session_guard.enforce(override=args.allow_foreign_repo):
        return 1
    try:
        clone = instance_claims.this_clone(
            capability_root,
            invoker.github_login,
            config,
            dry_run=args.dry_run,
            login_cause=invoker.unresolved_cause,
            credential=instance_claims.credential_of(invoker),
        )
    except instance_claims.Unconfirmed as exc:
        return instance_claims.say_unconfirmed(VERB, args.issue_number, exc)
    return renew(
        args.issue_number,
        clone,
        config,
        gh=lambda argv: ownership.gh_call(argv, config),
        dry_run=args.dry_run,
    )


def renew(
    issue_number: int,
    clone: instance_claims.Clone | None,
    config: dict[str, Any],
    *,
    gh: Gh,
    dry_run: bool = False,
) -> int:
    """Renew ``clone``'s claim on Task ``issue_number`` where it holds the Task,
    print what happened, and return the exit code. ``gh`` runs each call."""
    n = issue_number
    seat, lapse = (clone.seat, clone.lapse) if clone is not None else (None, None)
    if clone is None or seat is None or lapse is None or clone.key is None:
        print(
            f"[refused] {VERB} #{n}: this clone holds no seat of a topology, so it holds no "
            "claim that lapses, and renews none (DEC-059 point 9). Nothing was written.",
            file=sys.stderr,
        )
        return EXIT_NO_SEAT
    resolution = instance_claims.read_owner(n, clone, config, run=gh)
    if resolution is None:
        print(
            f"[failed] {VERB} #{n}: the Task, or its whole comment log, could not be read, so "
            "whose claim holds it cannot be told. Nothing was written.",
            file=sys.stderr,
        )
        return EXIT_GITHUB
    check = claim_check.judge(resolution, clone.instance, n)
    if check.outcome == claim_check.LOST:
        return _withdraw(n, clone, config, resolution, check, gh=gh, dry_run=dry_run)
    if check.outcome != claim_check.HOLDS:
        print(check.line, file=sys.stderr)
        if check.outcome == claim_check.NOT_HELD:
            _say_park(n)
            return EXIT_NOT_HELD
        return EXIT_GITHUB
    decided = claim_renewal.decide(resolution, clone.instance, n, only_when_due=False)
    if decided.outcome != claim_renewal.RENEW:
        _say(decided)
        if decided.outcome == claim_renewal.NOT_HELD:
            _say_park(n)
        return _EXITS[decided.outcome]
    if dry_run:
        print(f"[dry-run] {VERB} #{n}: would renew the claim of seat {seat.name}.")
        return 0
    posted = claim_renewal.post(
        gh,
        n,
        instance=clone.instance,
        seat=seat.name,
        seat_number=seat.number,
        key=clone.key,
        limit=lapse.limit,
        versions=provenance.read_versions(clone.capability_root),
    )
    _say(posted)
    return _EXITS[posted.outcome]


def _withdraw(
    n: int,
    clone: instance_claims.Clone,
    config: dict[str, Any],
    resolution: ownership.OwnershipResolution,
    check: claim_check.Check,
    *,
    gh: Gh,
    dry_run: bool,
) -> int:
    """This clone lost the Task to a claim of a lower number: post its abandon,
    mend the owner summary to name the winner where summaries are kept, and
    return the exit code (DEC-086 point 5)."""
    print(check.line, file=sys.stderr)
    seat = clone.seat.name if clone.seat is not None else None
    if dry_run:
        print(f"[dry-run] {VERB} #{n}: would post an abandon of the claim of seat {seat}.")
        return EXIT_NOT_HELD
    failure = claim_check.abandon(
        gh,
        n,
        resolution,
        clone.instance,
        versions=provenance.read_versions(clone.capability_root),
    )
    if failure is not None:
        print(
            f"[warn] ownership: the abandon of the claim of seat {seat} on #{n} failed: "
            f"{failure}. Run this again; push nothing meanwhile.",
            file=sys.stderr,
        )
        return EXIT_GITHUB
    print(
        f"[ok] ownership: posted an abandon of the claim of seat {seat} on #{n}, naming its "
        "seat and this clone's key, so it never holds the Task once the winner's claim ends.",
        file=sys.stderr,
    )
    after = instance_claims.read_owner(n, clone, config, run=gh, mend=True)
    if after is None and clone.summary is not None:
        _list_summary(clone, n)
    _say_park(n)
    return EXIT_NOT_HELD


def _list_summary(clone: instance_claims.Clone, n: int) -> None:
    """List ``n`` for this clone's next command to write its owner summary from
    its comments, since it could not be read again after the abandon (ADR-108
    point 5)."""
    head = f"[warn] ownership: #{n} could not be read again after the abandon"
    try:
        summary_retries.add(clone.capability_root, [summary_retries.Entry(n)])
    except (OSError, summary_retries.Unreadable) as exc:
        print(f"{head}, and its owner summary could not be listed ({exc}).", file=sys.stderr)
        return
    print(f"{head}: this clone's next command writes its owner summary.", file=sys.stderr)


def _say_park(n: int) -> None:
    """Say that the session pushes nothing to the Task's branch (DEC-059 point 9)."""
    print(
        f"  Push nothing to #{n}'s branch, keep the work on a branch of its own, and "
        "tell the person (DEC-059 point 9).",
        file=sys.stderr,
    )


def _say(renewal: claim_renewal.Renewal) -> None:
    """Print a renewal's line: on standard output where it went well, else on
    standard error."""
    fine = renewal.outcome in (claim_renewal.RENEWED, claim_renewal.NO_LAPSE)
    print(renewal.line, file=sys.stdout if fine else sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
