#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
#   "pathspec>=0.12",
# ]
# ///
"""Project-management capability — start-work (DEC-026 workflow wrapper).

Transitions an issue Backlog → In Progress by creating the feature
branch + setting the assignee. Per DEC-026:

    start-work <N> [--bypass "<reason>"] [--bypass-waits "<reason>"]
               [--bypass-idle "<reason>" [--bypass-idle-for <days>]]

Gates per DEC-026:
  - Current user is a team member (DEC-021); open-mode degrades to no-op.
  - Issue not assigned to someone else (hard refusal points at handoff-issue).
    "Someone else" is told apart from the person whose work this is, as the
    backbone compares accounts (ADR-094 point 3): the user's account GitHub
    answers the credential acts as, or, under a credential that names no
    user's account, the person the agent works for, `PM_INVOKER_LOGIN`
    (DEC-076 points 3 and 4). Where neither names a person, start-work
    refuses, saying why and how the session names one.
  - Under a credential that names no user's account (DEC-076 points 4 and 6):
    in a project with a topology, start-work refuses, since such a clone holds
    no seat that builds; under an unresolved identity, a clone that holds an
    instance id refuses, and is run again once GitHub answers. Otherwise the
    clone claims nothing, and the clash guard reads the owner for it, whatever
    id it holds.
  - Issue's current state can move to In Progress per workflow.yaml (or is
    already there). Checked before any mutation, so a refused move leaves no
    branch or assignee behind (#942). From Todo, move to Backlog first. The
    state is read from the issue's labels and milestone
    (`_lib/issue_position`, shared with review-work, #1242); move-issue
    reads it itself when it moves.
  - If a branch exists, matches `<type>/<N>-<slug>` (idempotent). Of several
    matching, the issue's is the one with its open PR; with none or more than
    one open, it refuses, naming each (`_lib/issue_branch`, #1608). A branch
    naming the issue in another shape is refused only when no branch matches.
  - The clash guard (DEC-035 point 6), with an instance id set or a seat of
    a topology held: an issue another instance owns is refused, before
    anything is written, at bypassable-with-audit (DEC-014). `--bypass
    "<reason>"` posts the reason on the issue as an audit comment and starts
    the work unclaimed, and the composed move-issue is handed the same
    reason. In a project with a topology, a claim whose clone no longer holds
    its seat is no claim, and one that cannot be judged refuses (DEC-059
    point 9).
  - Code that cannot read the topology in full (DEC-061 point 9): a clone
    that holds a seat starts no work, and the refusal, before anything is
    written, says what this code did not understand.
  - Where the topology records where owner summaries live (DEC-086), a
    clone whose take of its seat has not cleared every summary of the seat
    yet starts no work, and the refusal names each issue left (point 6). The
    guard and the claim decide from the issue's comments, never its summary,
    and each writes the summary its fold gives: the claim that wins, or the
    seat whose claim holds the issue where the summary does not name it.
  - The start gate on the Task's waits ([project-management:DEC-085-issue-waits]
    point 8), once the project turns the checks of waits on with `waits_checks`,
    as the default branch holds it once fetched: a Task is refused, before
    anything is written, while one of its waits is open, its own or an
    ancestor's, while its waits cannot be read in full, or while it declares
    neither its waits nor that it waits for nothing, and where the key cannot be
    read (`_lib/wait_gates`). Bypassable-with-audit (DEC-014): `--bypass-waits
    "<reason>"` posts the reason on the issue as an audit comment, and the
    composed move-issue is handed the same reason, so it posts no second one.
    A Task built in one change with the issue it waits on starts by the bypass,
    with that as its reason (DEC-085, Rationale).
  - The gate on new work (DEC-094 point 1), before anything is written:
    while the account that runs it has an idle pull request of its own
    (`_lib/idle_gate`), the start is refused, listing each with how long it has
    been idle and the ways to deal with it. Where the project runs seats, only
    those that close a Task this clone's seat owns count. Bypassable-with-audit
    (DEC-014): `--bypass-idle "<reason>"`, for `--bypass-idle-for` whole days
    (one where not given, at most seven), posts its audit on the Task once the
    run is confirmed, before the branch is cut, naming each pull request passed
    over and when the bypass ends; later starts by the account pass those over
    until then. `idle_change_days: 0` turns it off (point 3).
  - The take's own check of the Task's pool (DEC-061 point 5), where the
    topology declares pools of workers and the clone's seat builds: a Task
    outside the seat's pools, or one whose Milestone's pool cannot be read,
    is warned of and started as directed. A warning, never a gate.

Side-effects:
  - Creates branch `<type>/<N>-<kebab-slug>` (type from issue's type:*
    label; slug from the issue title).
  - Sets the assignee to the person whose work this is, where the issue has
    none (DEC-076 point 4), confirmed as any assignee is (DEC-079 point 1).
  - With an instance id set (`set-instance`, DEC-035 point 1), claims the
    issue for this clone once the assignee is set, where no instance owns it
    (DEC-035 point 3), through `_lib/instance_claims`. The claim re-reads the
    issue: where a lower-numbered instance claimed in the same instant, this
    clone withdraws its claim and stops before the move, naming the branch it
    left (DEC-035 point 6). It stops there too when the withdrawal could not
    be written, and when the claim finds another instance's claim made first,
    after the clash guard passed: the first claim holds, so two clones that
    run `next-task` at once never both start one task (DEC-059 point 7). Any
    other claim that fails is a warning, and the work starts
    unclaimed. After a bypass it claims nothing, whichever account's instance
    owned the issue. With no id set, nothing of this runs. In a project with a
    topology, a clone claims for the seat it holds, its number the seat's, and
    a clone that holds no seat claims nothing (DEC-059 points 6 and 7). A
    clone that took a seat confirms it on the seat's state issue before
    anything is written, and the start refuses where it cannot (point 6).
  - Composes over `move-issue.py --to in-progress`. If that move still fails
    after the branch / assignee were written (a network error, or a state
    that changed since the check so the move is no longer legal), the run
    ends on a failure naming what it left behind.

Exit codes:
  0  in-progress
  1  membership refusal
  2  usage error / gate failure / illegal transition / gh failure / where the
     board carries the state, a card whose Status does not place the issue, or
     a board that cannot be read / another
     instance claimed the issue in the same instant and keeps it, or claimed
     it first, so this clone did not move the issue / the start gate refused a
     Task its waits hold back, or the key of waits could not be read / the clash guard refused
     an issue another instance owns / this clone's seat could not be confirmed
     / this code cannot read the topology in full (DEC-061 point 9) / the
     account it would assign refused, as a bot's account or one GitHub did not
     confirm as a user's (DEC-079 point 1) / no person is named whose work this
     is, or, under a credential that names no user's account, the project has
     a topology (DEC-076 points 3 and 6) / this clone's take of its seat has not
     cleared every owner summary of the seat yet (DEC-086 point 6) / the account
     has an idle pull request of its own no bypass passes over, or the audit of
     `--bypass-idle` could not be posted (DEC-094)
  *  a failed composed move-issue passes its exit code through
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

from ruamel.yaml import YAML

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import (
    accounts,
    axis_labels,
    bootstrap_gate,
    classification_rules,
    composed_move,
    default_branch,
    idle_gate,
    instance_claims,
    issue_branch,
    issue_position,
    pools,
    session_guard,
    wait_gates,
)
from _lib import lifecycle_inference as infer
from _lib.assignees import refusal as assignee_refusal
from _lib.gh import gh_get_issue, gh_run, load_adopter_config
from _lib.membership import (
    CAPABILITY_NAME,
    Identity,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)

TARGET_STATE = "in-progress"

#: Another instance claimed the issue in the same instant and keeps it, or
#: claimed it first, after the clash guard read it: a gate this clone does not
#: pass, so the exit code of a gate failure.
EXIT_CLAIM_LOST = 2

#: The claim's outcomes that stop the run before the move, where another
#: instance holds the issue: a lost same-instant claim, its withdrawal failed,
#: and a claim that found the issue owned since the guard read it (DEC-035
#: point 6, DEC-059 point 7).
_OUTCOMES_THAT_STOP = (
    instance_claims.LOST,
    instance_claims.FAILED,
    instance_claims.ELSEWHERE,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Start work on an issue: create the feature branch, set "
            "assignee, transition Backlog → In Progress. Composes over "
            "move-issue (per DEC-026)."
        ),
    )
    parser.add_argument("issue_number", type=int)
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help=f"Default: <repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/.",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--yes", action="store_true")
    parser.add_argument(
        "--bypass",
        default=None,
        metavar="REASON",
        help=(
            "Bypass the clash guard, which refuses an issue another instance owns "
            "(bypassable-with-audit per DEC-014, DEC-035 point 6): the reason is "
            "posted on the issue as an audit comment before anything is written, "
            "and the work starts unclaimed."
        ),
    )
    parser.add_argument(
        wait_gates.START_BYPASS,
        dest="bypass_waits",
        default=None,
        metavar="REASON",
        help=(
            "Bypass the start gate, which refuses a Task while its waits hold it back, "
            "once the project turns the checks of waits on (bypassable-with-audit per "
            "DEC-014, DEC-085 point 8): the reason is posted on the issue as an audit "
            "comment before anything is written, and handed to the move."
        ),
    )
    idle_gate.add_arguments(parser)
    session_guard.add_override_argument(parser)
    args = parser.parse_args()
    wrong = idle_gate.argument_error(args)
    if wrong is not None:
        parser.error(wrong)

    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(f"error: {CAPABILITY_NAME} capability not found.", file=sys.stderr)
        return 2

    # Prerequisite gate (#747): refuse on an un-bootstrapped project rather
    # than operating on assumed defaults. See _lib/bootstrap_gate.py.
    if not bootstrap_gate.enforce("start-work", capability_root=capability_root):
        return 2

    yaml_loader = YAML(typ="safe")
    config = load_adopter_config(capability_root)
    classification = _read_classification(capability_root, yaml_loader)
    workflow = _read_schema(capability_root, "workflow.yaml", yaml_loader)
    issue_types = _read_schema(capability_root, "issue-types.yaml", yaml_loader)
    members = _read_members(capability_root, yaml_loader)
    invoker = resolve_invoker_identity(config=config)
    membership = check_membership(members, invoker)
    if not membership.allowed:
        print(membership.refusal_message, file=sys.stderr)
        return 1

    # Foreign-repo mutation guard (COR-039 / ADR-034) — gate before the branch
    # create / assignee write / composed move-issue. A confirmed override is
    # threaded into move-issue so the gate is confirmed once, not twice.
    if not session_guard.enforce(override=args.allow_foreign_repo):
        return 1

    # Fetch issue.
    issue = _gh_get_issue(args.issue_number, config)
    if issue is None:
        return 2

    # Whose work this is: the user's account GitHub answered, or, under a
    # credential that names no user's account, the person the agent works for.
    # Without one, start-work refuses (DEC-076 point 3).
    person = invoker.person
    if person is None:
        print(
            f"[refused] start-work #{args.issue_number}: {invoker.no_person()}. "
            "Nothing was written.",
            file=sys.stderr,
        )
        return 2

    # Gate: not assigned to someone else, told apart from the person as the
    # backbone compares accounts; one it cannot tell apart counts as another.
    assignees = issue.get("assignees") or []
    logins = [a.get("login") for a in assignees if isinstance(a, dict) and a.get("login")]
    other_assignees, already_assigned = _others(logins, person)
    if other_assignees:
        print(_assigned_refusal(args.issue_number, other_assignees, invoker), file=sys.stderr)
        return 2

    title = str(issue.get("title", ""))
    labels = [
        lbl.get("name", "") if isinstance(lbl, dict) else str(lbl)
        for lbl in (issue.get("labels") or [])
    ]
    substrate_map = axis_labels.load_substrate_map(capability_root)

    # Gate: the move to In Progress is legal from where the issue is (#942).
    # Asked before the branch create / assignee write, so a refusal changes
    # nothing. The state is read as review-work's gate reads it (#1242): where
    # the board carries it, from the card's Status, and a Status that does not
    # place the issue refuses (DEC-051 point 6).
    status = issue_position.read_status(args.issue_number, issue, config, substrate_map, workflow)
    current = issue_position.current_state(issue, labels, substrate_map, status)
    if current == infer.UNDETERMINED:
        print(
            issue_position.unplaced_refusal(
                "start-work", args.issue_number, status, untouched="no branch, no assignee"
            ),
            file=sys.stderr,
        )
        return 2
    refusal = composed_move.transition_refusal(
        "start-work",
        args.issue_number,
        issue,
        labels,
        current,
        target=TARGET_STATE,
        untouched="no branch, no assignee",
        workflow=workflow,
        issue_types=issue_types,
        classification=classification,
    )
    if refusal is not None:
        print(refusal, file=sys.stderr)
        return 2

    # Derive branch name from issue title + type axis. The type value resolves
    # through the ADR-026 read seam — a greenfield `type:*` label OR a brownfield
    # `[Prefix]` title — so the branch prefix is correct on both substrates.
    prefix = _derive_branch_prefix(labels, title, classification, substrate_map)
    if prefix is None:
        print(
            f"error: could not derive a branch prefix for issue #{args.issue_number}: "
            "no recognised type:* label and no known [Prefix] title. Expected a "
            "type value classification.yaml maps to a conv-type (via pr_type_mapping).",
            file=sys.stderr,
        )
        return 2
    slug = _slug_from_title(title)
    branch_name = f"{prefix}/{args.issue_number}-{slug}"

    # Idempotence: if the issue's branch already exists locally, no-op. Of
    # several matching, it is the one with the issue's open PR (#1608).
    reading = issue_branch.read(args.issue_number, config)
    if reading.refusal:
        print(f"error: {reading.refusal}", file=sys.stderr)
        return 2
    existing = reading.branch
    if existing is not None:
        if existing == branch_name:
            print(f"  branch {branch_name!r} already exists; idempotent skip")
        else:
            print(f"  branch {existing!r} exists with valid shape; using it")
            branch_name = existing
    elif reading.misshapen:
        print(
            f"error: branch {reading.misshapen[0]!r} exists for #{args.issue_number} "
            f"but doesn't match the expected shape `<type>/{args.issue_number}-<slug>`. "
            "Rename or delete the branch and re-run.",
            file=sys.stderr,
        )
        return 2

    # Branch base (#835): the default branch, or a DEC-013 integration branch when
    # the issue is marked — never the incidental HEAD. Shared with the PR-opening
    # verbs so the PR targets the branch this one was cut from (#903).
    try:
        base = infer.resolve_base_branch(config, str(issue.get("body") or ""))
    except default_branch.Unanswered as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    # Instance ownership (DEC-035): None unless this clone set an instance id,
    # or holds a seat of a topology (DEC-059), and then nothing below changes.
    # A seat is confirmed on its state issue before anything is written.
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
        instance_claims.say_unconfirmed("start-work", args.issue_number, exc)
        return 2
    # The claim that starts a Task uses the authority the topology grants, so
    # code that cannot read the topology in full makes none (DEC-061 point 9).
    if clone is not None and clone.refusal is not None:
        print(
            f"[refused] start-work #{args.issue_number}: {clone.refusal} Nothing was written.",
            file=sys.stderr,
        )
        return 2
    # A seat's take clears the seat's owner summaries, and its clone takes no
    # work until each clear has landed (DEC-086 point 6, ADR-108 point 5).
    if clone is not None and clone.summary is not None:
        pending = instance_claims.clears_pending(capability_root)
        if pending is not None:
            print(
                f"[refused] start-work #{args.issue_number}: {pending} Nothing was written.",
                file=sys.stderr,
            )
            return 2
    # Under a credential that names no user's account, a clone in a project
    # with a topology starts no Task: it holds no seat that builds, and a Task
    # it started would stand In Progress with no claim that counts (DEC-076
    # point 6).
    if clone is not None and clone.holders is not None and not invoker.names_user:
        print(
            f"[refused] start-work #{args.issue_number}: the project has a topology of "
            "seats, and a clone under a credential that names no user's account holds no "
            "seat that builds, so it starts no Task (DEC-076 point 6). Nothing was written.",
            file=sys.stderr,
        )
        return 2
    # The take's own check of the Task's pool: a warning, never a gate (DEC-061 point 5).
    if clone is not None and not clone.reads_only:
        for line in pools.check_take(issue, clone, config):
            print(f"[warn] start-work #{args.issue_number}: {line}", file=sys.stderr)

    # The gate on new work (DEC-094 point 1), before anything is written: the author's
    # own idle pull requests refuse the start, unless a bypass passes them over, whose
    # audit is posted once the run is confirmed, before the branch is cut.
    idle = idle_gate.check(capability_root, config, clone=clone, person=person)
    for note in idle.notes:
        print(f"[warn] idle: {note}; the gate passes", file=sys.stderr)
    if idle.refuses and args.bypass_idle is None:
        again = f"pkit pm start-work {args.issue_number}"
        print(
            idle_gate.refusal("start-work", args.issue_number, idle, again=again), file=sys.stderr
        )
        return 2

    # The start gate (DEC-085 point 8), before anything is written, so a refusal
    # leaves no branch or assignee behind: a Task is refused while its waits hold
    # it back, once the project turns the checks of waits on. A bypass posts its
    # reason, and is handed to the move, which finds the comment posted.
    waits_bypass: str | None = None
    if current == "backlog":
        start = wait_gates.start_gate(
            capability_root,
            config,
            args.issue_number,
            verb="start-work",
            bypass=args.bypass_waits,
            dry_run=args.dry_run,
        )
        if start.refusal is not None:
            print(f"{start.refusal}\n  Nothing was written.", file=sys.stderr)
            return 2
        if start.note is not None:
            print(start.note, file=sys.stderr if start.bypassed else sys.stdout)
        if start.bypassed:
            waits_bypass = args.bypass_waits

    # The clash guard (DEC-035 point 6), before anything is written: an issue
    # another instance owns is refused, unless a bypass posts its reason.
    owner_bypass: str | None = None
    if clone is not None:
        decision = instance_claims.guard(
            args.issue_number,
            clone,
            config,
            verb="start-work",
            flag="--bypass",
            bypass=args.bypass,
            dry_run=args.dry_run,
        )
        instance_claims.say_guard(decision)
        if decision.refused:
            return 2
        if decision.bypassed:
            owner_bypass = args.bypass

    # The person this run would assign names a person: never a bot's account,
    # and a bare login only where GitHub answers that it names a user's account
    # (DEC-079 point 1). Asked before anything is written.
    assignee = person if not already_assigned else f"{person} (already assigned)"
    if not already_assigned:
        refused = assignee_refusal(person, invoker, config)
        if refused:
            print(f"error: {refused}", file=sys.stderr)
            return 2
    print(f"start-work: #{args.issue_number}")
    print(f"  branch:    {branch_name}")
    print(f"  base:      {base}")
    print(f"  assignee:  {assignee}")
    if clone is not None and owner_bypass is not None:
        print("  ownership: not claimed, since --bypass starts the work unclaimed")
    elif clone is not None and not clone.quiet:
        # A clone that claims nothing says why in its plan.
        claims = clone.login is not None and not clone.reads_only
        where = ", where no instance owns it" if claims else ""
        print(f"  ownership: {instance_claims.claim_plan(clone)}{where}")
    for line in idle.passed_lines():
        print(line)
    if args.bypass_idle is not None and not idle.refuses:
        print(
            f"  idle:      no idle pull request to pass over, so {idle_gate.BYPASS} posts nothing"
        )

    if args.dry_run:
        if idle.refuses:
            print(
                f"  idle:      {idle_gate.BYPASS} would post its audit on #{args.issue_number}, "
                f"passing over {'; '.join(idle.listed())}"
            )
        assigning = "" if already_assigned else " set assignee,"
        print(
            f"(dry-run: would create branch off {base},{assigning} and call move-issue --to "
            "in-progress.)"
        )
        return 0

    if not args.yes and sys.stdin.isatty():
        reply = input("Proceed? [y/N] ").strip().lower()
        if reply not in ("y", "yes"):
            print("aborted.", file=sys.stderr)
            return 0

    # The bypass of the gate on new work posts its audit on the Task, before the
    # branch is cut (DEC-094 point 2, DEC-014).
    if idle.refuses and args.bypass_idle is not None:
        until = idle_gate.post_bypass(
            capability_root, config, args.issue_number, args.bypass_idle, args.bypass_idle_for, idle
        )
        if until is None:
            print(
                f"[refused] start-work #{args.issue_number}: the audit comment "
                f"{idle_gate.BYPASS} posts could not be written, so nothing was done.",
                file=sys.stderr,
            )
            return 2
        print(
            f"[warn] idle: {idle_gate.BYPASS} passed over {'; '.join(idle.listed())} until "
            f"{idle_gate.stamp(until)}. The reason is on #{args.issue_number}.",
            file=sys.stderr,
        )

    # Create branch (idempotent — git checkout -b on existing branch fails;
    # we check existence first).
    branch_created = False
    if existing is None:
        if not _create_branch(branch_name, base):
            return 2
        branch_created = True
    else:
        print(f"  branch {branch_name!r} already in repo; skipping creation")

    # Set assignee. "Written" means this run added it: a person who was
    # already assigned is not something this run left behind.
    assignee_written = False
    if not already_assigned:
        if _set_assignee(args.issue_number, person, config):
            assignee_written = True
        else:
            print(
                "[warn] branch created but failed to set assignee. "
                "Run `gh issue edit --add-assignee` manually and re-run move-issue.",
                file=sys.stderr,
            )

    # Claim the issue for this clone (DEC-035 point 3), once the assignee is
    # set: a marker counts only from the assignee's account (DEC-043 point 3).
    # Ahead of the move, so a clone that lost a same-instant claim stops there,
    # whether or not its withdrawal could be written. A bypass claims nothing,
    # though this run made its account an assignee: the issue was another
    # instance's, of this account or another, and the work starts unclaimed.
    if clone is not None and owner_bypass is not None:
        print(
            f"[note] ownership: #{args.issue_number} is not claimed: --bypass starts the "
            "work unclaimed."
        )
    elif clone is not None:
        claimed = instance_claims.claim(args.issue_number, clone, config)
        instance_claims.say(claimed)
        if claimed.outcome in _OUTCOMES_THAT_STOP and claimed.winner not in (None, clone.instance):
            print(
                _claim_lost_message(
                    args.issue_number,
                    claimed.winner,
                    branch_name=branch_name if branch_created else None,
                    base=base,
                    first=claimed.outcome == instance_claims.ELSEWHERE,
                ),
                file=sys.stderr,
            )
            return EXIT_CLAIM_LOST

    # Compose over move-issue.
    rc = composed_move.invoke_move_issue(
        args.issue_number,
        TARGET_STATE,
        capability_root_arg=args.capability_root,
        allow_foreign_repo=args.allow_foreign_repo,
        **({"bypass_owner": owner_bypass} if owner_bypass else {}),
        **({"bypass_waits": waits_bypass} if waits_bypass else {}),
    )
    if rc != 0:
        print(
            composed_move.late_failure_message(
                "start-work",
                args.issue_number,
                TARGET_STATE,
                rc,
                left=_left_behind(
                    args.issue_number,
                    branch_name=branch_name if branch_created else None,
                    base=base,
                    assignee=person if assignee_written else None,
                ),
                nothing_left="This run created no branch and wrote no assignee.",
                reuses="the branch",
            ),
            file=sys.stderr,
        )
        return rc

    print(f"\n[ok] started work on #{args.issue_number} (branch: {branch_name})")
    return 0


# ---- helpers -----------------------------------------------------------


def _gh_get_issue(issue_number: int, config: dict) -> dict | None:
    """The issue, with the fields the early check reads its card by
    (`issue_position.ISSUE_FIELDS`)."""
    fields = f"title,labels,assignees,state,body,milestone,{issue_position.ISSUE_FIELDS}"
    return gh_get_issue(issue_number, config, fields=fields)


def _others(logins: list[str], person: str) -> tuple[list[str], bool]:
    """The assignees ``logins`` that are someone other than ``person``, and
    whether ``person`` is among them. Each is compared with the person as the
    backbone compares accounts, in one call (ADR-094 point 3): an assignee from
    the issue's assignees, a field of users' accounts, against the person as a
    value pkit holds. Only *one account* is the person; an assignee the
    comparison cannot tell apart counts as someone else, which refuses."""
    if not logins:
        return [], False
    asked = accounts.ask(
        pairs=[(accounts.users_field(login), accounts.entry(person)) for login in logins]
    )
    answers = zip(logins, asked.pairs, strict=True)
    others = [login for login, answer in answers if answer != accounts.ONE]
    return others, len(others) < len(logins)


def _assigned_refusal(issue_number: int, others: list[str], invoker: Identity) -> str:
    """The refusal of an issue assigned to ``others``, accounts other than the
    person whose work this is, pointing at `handoff-issue` (DEC-026). Under a
    credential that names no user's account, it names the person the agent
    works for, against whom it compared (DEC-076 point 4)."""
    named = ", ".join(f"@{login}" for login in others)
    against = (
        ""
        if invoker.names_user
        else f", not to @{invoker.person}, the person the agent works for (DEC-076 point 4)"
    )
    return (
        f"error: issue #{issue_number} is assigned to {named}{against}. "
        f"Use `handoff-issue {issue_number}` to take ownership."
    )


def _claim_lost_message(
    issue_number: int,
    winner: int | None,
    *,
    branch_name: str | None,
    base: str,
    first: bool = False,
) -> str:
    """The stop after a lost claim (DEC-035 point 6): the issue is the winning
    instance's, so this clone does not move it. ``first`` says the claim found
    the winner's claim before it wrote its own, though the clash guard had
    passed. The branch it cut is named with its undo. The assignee stays: it is
    this account's, as it is the winning clone's."""
    when = "first, and the first claim holds" if first else "in the same instant and keeps it"
    lines = [
        f"[stopped] start-work #{issue_number}: instance {winner} claimed it {when}, "
        "so this clone did not move it.",
    ]
    if branch_name is not None:
        lines.append(
            f"  left: branch {branch_name!r} (created and checked out); "
            f"undo: git checkout {base} && git branch -D {branch_name}"
        )
    return "\n".join(lines)


def _left_behind(
    issue_number: int,
    *,
    branch_name: str | None,
    base: str,
    assignee: str | None,
) -> list[tuple[str, str]]:
    """What this run changed before the composed move-issue failed, each with
    its undo: the branch it created and the assignee it wrote, where it did."""
    left: list[tuple[str, str]] = []
    if branch_name is not None:
        left.append(
            (
                f"branch {branch_name!r} (created and checked out)",
                f"git checkout {base} && git branch -D {branch_name}",
            )
        )
    if assignee is not None:
        left.append(
            (
                f"assignee @{assignee}",
                f"gh issue edit {issue_number} --remove-assignee {assignee}",
            )
        )
    return left


def _derive_branch_prefix(
    labels: list[str],
    title: str,
    classification: dict,
    substrate_map: axis_labels.SubstrateMap | None,
) -> str | None:
    """The conventional-commit branch prefix for an issue's type axis.

    Resolves the kit type *value* through the ADR-026 read seam, then maps it to
    the conv-type via classification.yaml's `pr_type_mapping` (the same table
    open-pr's PR-title derivation reads — one source, per COR-007):

    * label substrate ⇒ the value off the issue's labels, read THROUGH the map
      (`axis_labels.resolve_read("type", labels, substrate_map)`): the kit's own
      `type:*` label in greenfield, the adopter's remapped label where the map
      binds `type` to a label remap (#910);
    * brownfield `title-prefix` substrate ⇒ the value off the `[Prefix]` title
      (`classification_rules.kind_from_title`), where no `type:*` label exists.

    The label arm is tried first so greenfield stays byte-identical; the title
    arm is the fallback that fixes the brownfield break. `None` when neither arm
    resolves a value the mapping recognises (caller reports the error)."""
    kind = axis_labels.resolve_read("type", labels, substrate_map)
    if kind is None:
        kind = classification_rules.kind_from_title(title, classification)
    if kind is None:
        return None
    return classification_rules.conv_type_for_kind(kind, classification)


def _slug_from_title(title: str) -> str:
    """Derive a kebab-case slug from an issue title.

    Strips the `[Type]` prefix, removes punctuation, lowercases, joins
    words with hyphens. Trims to 5 words for branch-name readability.
    """
    # Strip [Type] prefix
    title = re.sub(r"^\[[^\]]+\]\s*", "", title)
    # Lowercase + replace non-alphanumeric with spaces, then collapse
    cleaned = re.sub(r"[^a-zA-Z0-9]+", " ", title).strip().lower()
    words = cleaned.split()[:5]  # cap at 5 words
    return "-".join(words) if words else "untitled"


def _create_branch(name: str, base: str) -> bool:
    """Create `name` off `base` — the default branch or a DEC-013 integration
    branch (#835) — NOT off the incidental `HEAD`. It is cut from the commit the
    backbone resolves `base` to, as it resolves every branch named as a base
    (COR-054 point 2): the remote-tracking reference of its upstream, else
    `origin/<base>`, and the local branch only when there is no remote. The
    remote's copy is fetched first, best-effort, so the cut is up to date; a base
    that resolves nowhere refuses with the backbone's reason and fix — the branch
    is never cut from a guess."""
    _fetch("origin", base)
    try:
        found = default_branch.branch(base)
        remote, slash, _rest = found.ref.partition("/")
        if found.tip is not None and slash and remote != "origin" and _fetch(remote, base):
            found = default_branch.branch(base)  # the upstream is another remote's: fetched too
    except default_branch.Unanswered as exc:
        print(f"error: {exc}", file=sys.stderr)
        return False
    if found.tip is None:
        print(f"error: cannot cut {name!r} from {base!r}: {found.problem}", file=sys.stderr)
        return False
    proc = subprocess.run(
        ["git", "checkout", "-b", name, found.tip],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        print(
            f"error: git checkout -b {name!r} off {found.ref!r} failed: {proc.stderr.strip()}",
            file=sys.stderr,
        )
        return False
    print(f"  created branch: {name} (off {found.ref} at {found.tip[:12]})")
    return True


def _fetch(remote: str, branch: str) -> bool:
    """Fetch `branch` from `remote`, best-effort: whether it was fetched."""
    return (
        subprocess.run(
            ["git", "fetch", remote, branch],
            capture_output=True,
            text=True,
            check=False,
        ).returncode
        == 0
    )


def _set_assignee(issue_number: int, login: str, config: dict) -> bool:
    proc = gh_run(
        ["gh", "issue", "edit", str(issue_number), "--add-assignee", login],
        config,
        check=False,
    )
    if proc.returncode != 0:
        print(
            f"error: gh issue edit --add-assignee failed: {proc.stderr.strip()}",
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


def _read_classification(capability_root: Path, yaml_loader: YAML) -> dict:
    """The parsed classification.yaml, or {} when absent/unparseable.

    Feeds the type-value → conv-type lookup (`pr_type_mapping`) and the
    title-prefix reverse read the branch-prefix derivation goes through. A thin
    or missing schema degrades to {} — `_derive_branch_prefix` then resolves no
    prefix and the caller reports the derivation failure."""
    return _read_schema(capability_root, "classification.yaml", yaml_loader)


def _read_schema(capability_root: Path, name: str, yaml_loader: YAML) -> dict:
    """A parsed capability schema (`schemas/<name>`), or {} when absent or
    unparseable. A missing workflow.yaml therefore declares no legal moves and
    the transition gate refuses, as move-issue would."""
    path = capability_root / "schemas" / name
    if not path.is_file():
        return {}
    try:
        data = yaml_loader.load(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


if __name__ == "__main__":
    sys.exit(main())
