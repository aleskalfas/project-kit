#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
#   "pathspec>=0.12",
# ]
# ///
"""Project-management capability — renew-claim (DEC-059 point 9).

In a project with a topology, a claim on a Task In Progress that its work has not
renewed within the topology's limit lapses, so the Task returns to the pool. A
worker's loop renews its claim with this command before each push, and at least
once within a part of the limit, which the line it prints names:

    renew-claim <N> [--dry-run]

- **This clone's seat is confirmed first,** on the seat's state issue (DEC-059
  point 6). A clone that holds no seat renews nothing.
- **The Task is folded** from its whole comment log, each claim judged against the
  seats' holders and its lapse judged by the topology's limit and GitHub's time of
  reading (`_lib/claim_lapse`, ADR-041 point 7).
- **Where this clone's claim holds the Task,** a Task In Progress, a renewal is
  posted: an ownership event naming the claim's seat, its number and the clone's
  key, which reads as one line (`_lib/claim_renewal`).
- **Where it no longer holds,** since it lapsed, its seat no longer holds it, or
  another claim of a lower number beats it, nothing is posted, and the command
  exits 4: push nothing, park the work, and tell the person (DEC-059 point 9). A
  renewal would revive a claim another clone may have taken over.
- **A Task in any other state** needs no renewal, since only a claim on a Task In
  Progress lapses: the command says so, and posts nothing.

The membership gate (DEC-021), the bootstrap gate and the foreign-repo guard run
first.

Exit codes:
  0  the claim was renewed, needs no renewal, or a dry run said what it would do
  1  membership refusal / foreign-repo refusal / this clone's seat could not be
     confirmed
  2  usage error / the capability is not found or not bootstrapped / this clone
     holds no seat of a topology
  3  the Task, or its comment log, could not be read, the claim could not be
     judged, or the renewal could not be posted
  4  this clone's claim no longer holds the Task, so nothing was posted
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import bootstrap_gate, claim_renewal, instance_claims, provenance, session_guard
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
    decided = claim_renewal.decide(resolution, clone.instance, n, only_when_due=False)
    if decided.outcome != claim_renewal.RENEW:
        _say(decided)
        if decided.outcome == claim_renewal.NOT_HELD:
            print(
                f"  Push nothing to #{n}'s branch, keep the work on a branch of its own, and "
                "tell the person (DEC-059 point 9).",
                file=sys.stderr,
            )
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


def _say(renewal: claim_renewal.Renewal) -> None:
    """Print a renewal's line: on standard output where it went well, else on
    standard error."""
    fine = renewal.outcome in (claim_renewal.RENEWED, claim_renewal.NO_LAPSE)
    print(renewal.line, file=sys.stdout if fine else sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
