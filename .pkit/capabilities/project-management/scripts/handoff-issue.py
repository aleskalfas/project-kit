#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
# ]
# ///
"""Project-management capability — handoff-issue (DEC-026 workflow wrapper).

Reassigns an in-flight issue from one team member to another without
changing the issue's lifecycle state. Per DEC-026:

    handoff-issue <N> --to @<new-assignee> --reason "<R>"

Or hands it between one person's instances, keeping the assignee (DEC-035
point 4, through `_lib/instance_handoff`):

    handoff-issue <N> --to-instance <M> --reason "<R>" [--recursive]
    handoff-issue <N> --to-instance self --reason "<R>" [--recursive]

`--to-instance <M>` pushes the issue to instance M, in a project with a
topology of seats the seat numbered M, which a clone holds under this clone's
account. `--to-instance self` reclaims it for this clone, from another instance
or from none. `--recursive` does the same for each open issue under it, its
whole subtree read through the containment seam first: a subtree that cannot be
read whole hands nothing. Each issue's ownership marker moves through the
ownership seam, as a `handoff` event that carries the reason in `comment` mode,
or the `instance:N` label after a comment that records the reason in `label`
mode, and its owner mirror or summary follows. No assignee changes, and no
DEC-026 audit comment is posted, since the event records the handoff. The clone
must take part in instance ownership, and each issue be assigned to its account.

Gates per DEC-026:
  - Current user is a team member (DEC-021); open-mode supports the
    operation as self-service ownership transfer.
  - Issue currently in `In Progress` or `Review`.

Side-effects, in order:
  - Posts audit comment: `Handoff: @<from> → @<to> (YYYY-MM-DD, reason: <text>)`,
    BEFORE the reassignment so the justification survives a failed edit. It
    closes with a hidden `<!-- pkit-audit-key: handoff-issue:<digest> -->`
    hashed from the from/to pair, the stripped reason, and the issue's count of
    assignment events (assigned + unassigned) read just before posting. A
    successful handoff adds at least one such event and a failed one adds
    none, so a retry of a failed attempt reproduces the comment exactly and
    posts nothing new, while a later handoff identical in from, to and reason
    (A→B, B→A, A→B again) renders a different comment and is recorded. The
    post-once rule is the shared `_lib.comment.post_audit_once` (#902): only a
    comment with exactly that body, posted unedited by the account `gh` posts
    as, counts.
  - `gh issue edit --add-assignee <to> --remove-assignee <from>`.
  - No `move-issue` call (no state transition).

Exit codes:
  0  handed off
  1  membership refusal
  2  usage error / gate failure / gh failure / the account to hand to refused,
     as a bot's account or one GitHub did not confirm as a user's (DEC-079
     point 1) / between instances: this clone takes no part in instance
     ownership, its seat could not be confirmed, the target is no instance it
     may hand to, the subtree could not be read whole, or an issue was refused
     or its handoff failed
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from ruamel.yaml import YAML

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import bootstrap_gate, containment, instance_claims, instance_handoff, session_guard
from _lib.assignees import refusal as assignee_refusal
from _lib.audit import audit_key

# The one fetch / scan / post-once wiring every audit writer shares (#902).
from _lib.comment import post_audit_once
from _lib.gh import gh_get_issue, gh_run, load_adopter_config
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)

# The handoff audit comment's first-line kind marker. It says WHAT the comment
# is; it is not what makes the post idempotent — the stamp this replaced
# (`<!-- pkit-hook: handoff-issue:<from>-><to> -->`, matched as a substring in
# anyone's comment) let any commenter suppress the record and let a later
# handoff identical in from/to find the first and record nothing (#902).
HANDOFF_AUDIT_MARKER = "<!-- pkit-hook: handoff-issue -->"
# The `_lib.audit.audit_key` writer name for the handoff audit.
HANDOFF_AUDIT_WRITER = "handoff-issue"

# One GraphQL round-trip for the issue's assignment-event count (a totalCount,
# so no pagination). `{owner}` / `{repo}` are `gh api` placeholders resolved from
# the current repository, the same repository `gh issue view` reads.
_ASSIGNMENT_EVENTS_QUERY = (
    "query($owner: String!, $name: String!, $number: Int!) {"
    " repository(owner: $owner, name: $name) {"
    " issue(number: $number) {"
    " timelineItems(itemTypes: [ASSIGNED_EVENT, UNASSIGNED_EVENT]) { totalCount }"
    " } } }"
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Reassign an in-flight issue from one team member to another. "
            "No state transition; audit comment records the handoff."
        ),
    )
    parser.add_argument("issue_number", type=int)
    to = parser.add_mutually_exclusive_group(required=True)
    to.add_argument(
        "--to",
        dest="new_assignee",
        help="New assignee (`@user` or `user`).",
    )
    to.add_argument(
        "--to-instance",
        dest="to_instance",
        help=(
            "Hand the issue to another of your instances, by its number, or reclaim it "
            "with `self`; the assignee stays (DEC-035 point 4)."
        ),
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="With --to-instance: hand each open issue of the subtree too.",
    )
    parser.add_argument(
        "--reason",
        required=True,
        help="Reason for the handoff — recorded in the audit comment.",
    )
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help=f"Default: <repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/.",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--yes", action="store_true")
    session_guard.add_override_argument(parser)
    args = parser.parse_args()

    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(f"error: {CAPABILITY_NAME} capability not found.", file=sys.stderr)
        return 2

    # Prerequisite gate (#747): refuse on an un-bootstrapped project rather
    # than operating on assumed defaults. See _lib/bootstrap_gate.py.
    if not bootstrap_gate.enforce("handoff-issue", capability_root=capability_root):
        return 2

    if args.recursive and args.to_instance is None:
        print(
            "error: --recursive hands a subtree between instances, with --to-instance.",
            file=sys.stderr,
        )
        return 2
    reason = args.reason.strip()
    if not reason:
        print(
            "error: --reason must be non-empty (per DEC-026 audit-trail discipline).",
            file=sys.stderr,
        )
        return 2

    yaml_loader = YAML(typ="safe")
    config = load_adopter_config(capability_root)
    members = _read_members(capability_root, yaml_loader)
    invoker = resolve_invoker_identity(config=config)
    membership = check_membership(members, invoker)
    if not membership.allowed:
        # Open-mode falls through; closed-mode refuses.
        print(membership.refusal_message, file=sys.stderr)
        return 1

    # Foreign-repo mutation guard (COR-039 / ADR-034) — gate before any gh
    # mutation: target repo (cwd) vs session anchor (CLAUDE_PROJECT_DIR).
    if not session_guard.enforce(override=args.allow_foreign_repo):
        return 1

    issue = _gh_get_issue(args.issue_number, config)
    if issue is None:
        return 2

    # Gate: issue is In Progress or Review (state inferred from milestone/labels
    # in the substrate; here we use a simple heuristic — issue must be open).
    state = str(issue.get("state", "")).lower()
    if state != "open":
        print(
            f"error: issue #{args.issue_number} is in state {state!r}; "
            "handoff only applies to open issues currently in In Progress or Review.",
            file=sys.stderr,
        )
        return 2

    if args.to_instance is not None:
        return _between_instances(args, reason, capability_root, config, invoker)
    return _to_person(args, issue, reason, config, invoker)


def _to_person(args: argparse.Namespace, issue: dict, reason: str, config: dict, invoker) -> int:
    """Hand the issue to another person's account (DEC-026)."""
    new_assignee = args.new_assignee.lstrip("@").strip()
    if not new_assignee:
        print("error: --to must name a non-empty assignee.", file=sys.stderr)
        return 2
    # Determine current assignee (for the audit comment + remove flag).
    assignees = issue.get("assignees") or []
    current_assignees = [
        a.get("login") for a in assignees if isinstance(a, dict) and a.get("login")
    ]
    from_assignee = current_assignees[0] if current_assignees else "(unassigned)"

    if from_assignee == new_assignee:
        print(f"  #{args.issue_number} is already assigned to @{new_assignee}; no-op.")
        return 0

    # A Task is handed from one person to another, never to a bot's account, and
    # to a bare login only where GitHub answers that it names a user's account
    # (DEC-079 point 1).
    refused = assignee_refusal(new_assignee, invoker, config)
    if refused:
        print(f"error: {refused}", file=sys.stderr)
        return 2

    print(f"handoff-issue: #{args.issue_number}")
    print(f"  from:   @{from_assignee}")
    print(f"  to:     @{new_assignee}")
    print(f"  reason: {reason}")

    if args.dry_run:
        print("(dry-run: would post audit comment + reassign.)")
        return 0

    if not args.yes and sys.stdin.isatty():
        reply = input("Proceed? [y/N] ").strip().lower()
        if reply not in ("y", "yes"):
            print("aborted.", file=sys.stderr)
            return 0

    # Audit comment, BEFORE the reassignment, posted at most once per handoff.
    if not _post_handoff_audit(args.issue_number, from_assignee, new_assignee, reason, config):
        return 2

    # Reassign.
    if not _reassign(args.issue_number, from_assignee, new_assignee, config):
        return 2

    print(f"\n[ok] handed off #{args.issue_number}: @{from_assignee} → @{new_assignee}")
    return 0


def _between_instances(
    args: argparse.Namespace, reason: str, capability_root: Path, config: dict, invoker
) -> int:
    """Hand the issue, and with --recursive its open subtree, to another of the
    person's instances, or reclaim it for this clone (DEC-035 point 4)."""
    n = args.issue_number
    try:
        wanted = instance_handoff.parse_target(args.to_instance)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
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
        instance_claims.say_unconfirmed("handoff-issue", n, exc)
        return 2
    refused = instance_handoff.refusal(clone)
    if refused is None:
        assert clone is not None
        to = instance_handoff.target(wanted, clone)
        if isinstance(to, str):
            refused = to
    if refused is not None:
        print(f"[refused] handoff-issue #{n}: {refused}. Nothing was written.", file=sys.stderr)
        return 2
    assert clone is not None and isinstance(to, instance_handoff.Target)
    issues, notes = [n], []
    if args.recursive:
        walked = _subtree(n, config)
        if isinstance(walked, str):
            print(f"[refused] handoff-issue #{n}: {walked}. Nothing was written.", file=sys.stderr)
            return 2
        issues, notes = walked

    print(f"handoff-issue: #{n}" + (f" and {len(issues) - 1} under it" if args.recursive else ""))
    print(f"  to:     {to.named()} (this clone is {clone.named()}); the assignee stays")
    print(f"  reason: {reason}")
    for note in notes:
        print(note)
    if not args.dry_run and not args.yes and sys.stdin.isatty():
        reply = input("Proceed? [y/N] ").strip().lower()
        if reply not in ("y", "yes"):
            print("aborted.", file=sys.stderr)
            return 0

    code = 0
    for number in issues:
        result = instance_handoff.hand(
            number, clone, to, config, reason=reason, dry_run=args.dry_run
        )
        stopped = result.outcome in (instance_handoff.REFUSED, instance_claims.FAILED)
        print(result.line, file=sys.stderr if stopped else sys.stdout)
        for line in result.notes:
            print(line, file=sys.stderr)
        if stopped:
            code = 2
    return code


def _subtree(root: int, config: dict) -> tuple[list[int], list[str]] | str:
    """The open issues under ``root``, each once, parents before children, with
    ``root`` first, and a note for each child in another repository; or why the
    subtree could not be read whole. Read through the containment seam over one
    listing of every issue (DEC-005)."""
    corpus = containment.fetch_issue_corpus(config, fields="number,state,body")
    if corpus is None:
        return "the issue list could not be read, so the subtree is not known"
    states = corpus.states
    order, notes, seen, queue = [root], [], {root}, [root]
    while queue:
        parent = queue.pop(0)
        children = containment.resolve_children(
            config, parent_number=parent, corpus=corpus.bodies, corpus_complete=corpus.complete
        )
        if not children.complete:
            why = children.incomplete_reason
            return f"the children of #{parent} could not be read whole ({why})"
        for child in children.foreign:
            notes.append(
                f"[note] ownership: {child.ref}, a child of #{parent}, lies in another "
                "repository, and is not handed."
            )
        for number in children.numbers:
            if number in seen:
                continue
            seen.add(number)
            queue.append(number)
            if states.get(number) == "open":
                order.append(number)
    return order, notes


# ---- helpers -----------------------------------------------------------


def _gh_get_issue(issue_number: int, config: dict) -> dict | None:
    return gh_get_issue(
        issue_number,
        config,
        fields="title,state,assignees,labels,milestone",
    )


def _assignment_event_count(issue_number: int, config: dict) -> int | None:
    """How many assigned + unassigned events the issue's timeline holds, or None
    when that cannot be read.

    It is the handoff audit key's "has a handoff landed since?" component: a
    successful `gh issue edit --add-assignee/--remove-assignee` adds at least one
    event, a failed one adds none. Assignments made outside pkit also add events,
    which only ever makes a later handoff post again. An unreadable count
    contributes an empty key component, which differs from every key minted with
    a readable one, so a retry across that boundary posts again.
    """
    try:
        proc = gh_run(
            [
                "gh",
                "api",
                "graphql",
                "-F",
                "owner={owner}",
                "-F",
                "name={repo}",
                "-F",
                f"number={issue_number}",
                "-f",
                f"query={_ASSIGNMENT_EVENTS_QUERY}",
            ],
            config,
            check=False,
        )
    except FileNotFoundError:
        return None
    if proc.returncode != 0:
        return None
    try:
        data = json.loads(proc.stdout)
        count = data["data"]["repository"]["issue"]["timelineItems"]["totalCount"]
    except (TypeError, ValueError, KeyError):
        return None
    return count if isinstance(count, int) and not isinstance(count, bool) else None


def _post_handoff_audit(
    issue_number: int,
    from_assignee: str,
    to_assignee: str,
    reason: str,
    config: dict,
) -> bool:
    """Post the handoff audit comment unless that exact comment is already there.

    Reads the assignment-event count, renders the keyed body, and posts it
    through the shared `_lib.comment.post_audit_once` (#902). The count grows
    only when a handoff lands, so a retry of a failed attempt reproduces the
    comment exactly and skips, while a later handoff identical in from, to and
    reason posts its own. True when posted or already present; False when a
    needed post failed (the caller then aborts before reassigning).
    """
    key = _handoff_audit_key(
        from_assignee,
        to_assignee,
        reason,
        _assignment_event_count(issue_number, config),
    )
    body = _handoff_audit_body(
        from_assignee,
        to_assignee,
        reason,
        dt.date.today().isoformat(),
        key,
    )
    return post_audit_once(
        "issue",
        issue_number,
        key,
        body,
        config,
        run=gh_run,
        present_note="handoff audit comment already present; idempotent skip",
    )


def _handoff_audit_key(
    from_assignee: str, to_assignee: str, reason: str, assignment_events: int | None
) -> str:
    """The idempotency key for one handoff (#902): from, to, the stripped reason,
    and the assignment-event count read before posting (see
    `_assignment_event_count`)."""
    return audit_key(
        HANDOFF_AUDIT_WRITER,
        from_assignee,
        to_assignee,
        reason.strip(),
        "" if assignment_events is None else str(assignment_events),
    )


def _handoff_audit_body(
    from_assignee: str, to_assignee: str, reason: str, today: str, key: str
) -> str:
    """The handoff audit comment: kind marker, the handoff line, idempotency key."""
    return (
        f"{HANDOFF_AUDIT_MARKER}\n\n"
        f"Handoff: @{from_assignee} → @{to_assignee} "
        f"({today}, reason: {reason.strip()})\n\n"
        f"{key}"
    )


def _reassign(issue_number: int, from_assignee: str, to_assignee: str, config: dict) -> bool:
    cmd = ["gh", "issue", "edit", str(issue_number), "--add-assignee", to_assignee]
    if from_assignee and from_assignee != "(unassigned)":
        cmd += ["--remove-assignee", from_assignee]
    proc = gh_run(cmd, config, check=False)
    if proc.returncode != 0:
        print(
            f"error: gh issue edit reassignment failed: {proc.stderr.strip()}",
            file=sys.stderr,
        )
        return False
    return True


def _read_members(capability_root: Path, yaml_loader: YAML) -> list[dict]:
    path = capability_root / "project" / "members.yaml"
    if not path.is_file():
        return []
    try:
        data = yaml_loader.load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        return []
    members = data.get("members") if isinstance(data, dict) else None
    return members if isinstance(members, list) else []


if __name__ == "__main__":
    sys.exit(main())
