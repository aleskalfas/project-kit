#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
#   "pathspec>=0.12",
# ]
# ///
"""Project-management capability — list-issues (DEC-035 point 7).

Lists the open issues of work, each signed by its owner:

    list-issues [--mine] [--limit N]

Each issue is signed `mine`, `other instance`, naming that instance, its seat
where its claim names one and the account where it is not this clone's, or
`unclaimed` (`_lib/signed_listing`). The owner comes from the ownership seam's
fold of the issue's whole log, read for each issue it lists, as the clash guard
reads it (`_lib/instance_claims.read_owner`, ADR-041 point 1, DEC-043
Implications). An issue whose owner could not be read is signed `unread`.
`--mine` narrows the listing to this instance's own issues, and keeps those whose
owner could not be read, since they may be its own.

A clone that takes part in no instance ownership, with no instance id and no
seat, signs nothing (DEC-035 point 1): the listing names the open issues
unsigned and says why, and `--mine` refuses. In a project with a topology of
seats, the clone's seat is confirmed on its state issue first, as a dry run
confirms it, releasing no retired seat (DEC-059 point 6). A clone under a
credential that names no user's account signs, and owns nothing, so it signs
nothing `mine` (DEC-076 point 4).

The open issues come from the capability's one read of its issues, which leaves
the state issues out (`_lib/issue_list`, DEC-058 point 3), newest first, up to
`--limit`. A listing that reaches its limit says so: the issues past it were not
read. Owner summaries are not read yet: each issue's log is folded, whatever the
topology records (DEC-086 point 7 leaves that to #3606).

A read of a seat's state issue restores a marker a hand removed from its
description, the one write a read makes (ADR-071 point 5), so the foreign-repo
guard runs first, after the membership gate (DEC-021) and the bootstrap gate.

Exit codes:
  0  listed
  1  membership refusal / foreign-repo refusal
  2  usage error / `--mine` from a clone that takes part in no instance
     ownership / this clone's seat could not be confirmed
  3  the open issues could not be read, the listing reached its limit, or an
     issue's owner could not be read
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import bootstrap_gate, instance_claims, issue_list, session_guard, signed_listing
from _lib.gh import load_adopter_config
from _lib.members_file import read_members
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)

VERB = "list-issues"

#: The fields the listing reads of each open issue.
LIST_FIELDS = "number,title,assignees"

#: How many open issues the listing reads by default.
DEFAULT_LIMIT = 100


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "List the open issues, each signed mine, other instance or unclaimed by its "
            "owner (DEC-035 point 7)."
        ),
    )
    parser.add_argument(
        "--mine", action="store_true", help="Narrow the listing to this instance's own issues."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=DEFAULT_LIMIT,
        help=f"How many open issues to read, newest first (default {DEFAULT_LIMIT}).",
    )
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help=f"Default: <repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/.",
    )
    session_guard.add_override_argument(parser)
    args = parser.parse_args()
    if args.limit < 1:
        print("error: --limit must be a positive number.", file=sys.stderr)
        return 2

    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(f"error: {CAPABILITY_NAME} capability not found.", file=sys.stderr)
        return 2
    if not bootstrap_gate.enforce("list-issues", capability_root=capability_root):
        return 2
    config = load_adopter_config(capability_root)
    invoker = resolve_invoker_identity(config=config)
    membership = check_membership(read_members(capability_root), invoker)
    if not membership.allowed:
        print(membership.refusal_message, file=sys.stderr)
        return 1
    # Confirming a seat reads its state issue, which restores a missing marker.
    if not session_guard.enforce(override=args.allow_foreign_repo):
        return 1

    try:
        clone = instance_claims.this_clone(
            capability_root,
            invoker.github_login,
            config,
            dry_run=True,
            login_cause=invoker.unresolved_cause,
            credential=instance_claims.credential_of(invoker),
        )
    except instance_claims.Unconfirmed as exc:
        print(f"[refused] {VERB}: {exc}", file=sys.stderr)
        return 2
    signs = clone is not None and not clone.quiet
    if args.mine and not signs:
        print(
            f"[refused] {VERB} --mine: this clone takes part in no instance ownership, so no "
            "issue is its instance's own. Set its instance id (`pkit pm set-instance <N>`), "
            "or take a seat (`pkit pm take-seat`) (DEC-035 point 1).",
            file=sys.stderr,
        )
        return 2

    listing = issue_list.list_issues(
        config, ["--state", "open", "--limit", str(args.limit)], fields=LIST_FIELDS
    )
    if listing.rows is None:
        print(f"[error] {VERB}: the open issues could not be read: {listing.why}.", file=sys.stderr)
        return 3
    rows = [row for row in listing.rows if isinstance(row, dict)]
    partial = listing.returned >= args.limit
    code = 3 if partial else 0
    if not signs:
        print(
            f"{VERB}: {len(rows)} open issue(s), unsigned: this clone takes part in no instance "
            "ownership (DEC-035 point 1)."
        )
        for row in rows:
            print(signed_listing.unsigned(row))
    else:
        assert clone is not None
        lines = [
            signed_listing.signed(row, instance_claims.read_owner(n, clone, config), clone)
            for row in rows
            for n in [row.get("number")]
            if isinstance(n, int)
        ]
        if any(line.sign == signed_listing.UNREAD for line in lines):
            code = 3
        shown = signed_listing.narrowed(lines) if args.mine else lines
        scope = "this instance's own of " if args.mine else ""
        print(f"{VERB}: {scope}{len(rows)} open issue(s), signed for {clone.named()}.")
        for line in shown:
            print(line.line())
    if partial:
        print(
            f"warn: the listing reached its limit of {args.limit}, so the open issues past it "
            "were not read. Pass a higher --limit.",
            file=sys.stderr,
        )
    return code


if __name__ == "__main__":
    sys.exit(main())
