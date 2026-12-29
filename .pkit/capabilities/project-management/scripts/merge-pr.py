#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
#   "pathspec>=0.12",
# ]
# ///
"""Project-management capability — merge-pr (verb-subject per DEC-020).

Merges a GitHub PR per the methodology's merge convention
(git-conventions.yaml's `merge` entry): one squash commit whose subject is
the PR title, no merge commits, head branch deleted on merge. Before the
merge:

  * Membership gate (DEC-021).
  * The merge queue (#1011, `_lib.merge_queue`), read before any gate so a
    run it would refuse stops before it posts anything: where the PR's base
    merges through a queue, the queue is the only path to it, so `--admin`
    and `--bypass-ci` are refused, and so are a queue that does not squash, a
    repository whose squash-commit defaults are not the PR title and body,
    and a head the queue already dropped (`--force` enqueues it again).
  * Checkbox close-gate (DEC-007) on every issue the PR closes —
    every `- [ ]` in any closing issue body must be ticked, else
    refuse. The PR body's own checkboxes also count.
  * PR title must match `titles.yaml`'s `pr` regex (Conventional
    Commits).
  * The waits gate ([project-management:DEC-085-issue-waits] points 8 and 9),
    once the project turns the checks of waits on with `waits_checks`, as the
    default branch holds it once fetched (`_lib/wait_gates`): a hard reject while
    a wait of a closing Task's own is open, save one on an issue the PR closes,
    while those cannot be read in full or the Task declares neither its waits nor
    that it waits for nothing; on a base other than the integration branch the
    Task names, or an integration branch where it names none; where the change
    rests on another issue's work that has not landed, citing a record that
    issue's change proposes or holding commits of its branch, and its Task waits
    on none of it; where the PR merges into the default branch and cites a record
    of the project's own that branch does not hold, unless it carries the record
    accepted (`_lib/change_waits`); and where the key cannot be read. No bypass
    clears it.
  * The claims gate ([project-management:DEC-087-deferred-builds-claimed] point
    4), with no key: where the PR merges into the default branch, a hard reject
    while its head owes a deferred build of the project's own that its base does
    not, no artefact marks it at the head, and no open issue the PR does not close
    claims it with a `Builds:` line; an issue the PR closes counts for a name the
    PR adds to a record the base holds accepted. Refused too where the backbone
    gives no answer of a state or the open issues cannot be read in full
    (`_lib/change_claims`). No bypass clears it.
  * The hold on a deferred build (DEC-087 point 5, `_lib.claim_closes`): an
    open issue the PR closes that claims a deferred build is held for the
    person unless an artefact marks each point it claims, at the PR's head or
    at the default branch's tip. Each point held is shown, with its start and
    the other open issues that claim it. The person goes ahead with
    `--close-unmarked <point>` for each, or a yes at a terminal to the question,
    which names them; a `--yes` without it, or a run off a terminal, was
    authorised before the hold was shown, and is refused (exit 2).
  * CI-status gate (#498): the PR's `statusCheckRollup` must be green.
    A failing or still-pending check refuses the merge, naming the
    offending checks, unless `--bypass-ci "<reason>"` is supplied — a
    bypassable-with-audit escape (validation-severity.yaml) dedicated to
    the CI gate that posts the audit-comment template to the PR before
    merging. The CI override is deliberately its own flag, separate from
    any general `--bypass`, so overriding another gate never silently
    clears a red CI. A rollup with no checks is what GitHub answers for a
    project that runs none, and for a head just pushed, before its checks
    started: it passes only where the PR's base branch requires no check,
    by its protection and its rulesets, and is refused as a pending check
    otherwise, naming the cause — the checks the base requires, or why
    they could not be read (#1965). A rollup the PR's answer leaves out,
    carries as null, or carries as anything but a list of checks is no
    answer, never one of no checks: the gate refuses (exit 2), names why
    and writes nothing, and `--bypass-ci` does not clear it (#1952).
  * The authorisation (#1760, DEC-055 point 3): `--yes`, or a yes to the
    question a run at a terminal asks, which names the PR and the head the
    merge is pinned to. A run with neither refuses once the gates have run
    (exit 2): nothing is posted or merged.

Side-effects, in order (the merge mechanic lives once in `_lib.pr_merge`,
shared with `done-work`; #882):
  - The CI-bypass audit comment on the PR, BEFORE the merge, if `--bypass-ci`
    overrode a non-green CI gate. It names the short PR head and closes with a
    hidden `<!-- pkit-audit-key: merge-pr-ci-bypass:<digest> -->` hashed from
    the reason and the PR head commit, and a re-run skips only when a comment
    with exactly that body was posted, unedited, by the account `gh` posts as
    (`_lib.comment.post_audit_once`, #902) — a retry posts nothing new, a
    different reason or new commits post their own record, and nobody else's
    comment can suppress it. A failed post aborts before the merge (exit 3).
  - `gh pr merge --squash --subject <PR title> --match-head-commit <head>` —
    pinned to the head the gates read, and WITHOUT `--delete-branch`: that
    flag makes gh check out the default branch locally and delete the local
    head, and the whole command exits non-zero when the working tree cannot
    do so (a detached HEAD; the head branch checked out in a worktree, #587)
    — after the remote merge has already landed.
  - Where the base merges through a queue, the queue makes the merge
    instead: `gh pr merge <N> --auto --match-head-commit <head>` enqueues the
    PR, and merge-pr prints its place and waits for the merge — as long as
    the queue estimates plus a margin, at most 30 minutes, or
    `--wait-minutes`. When the wait ends first, or `--no-wait` returns at
    once, the run exits 4; so does a direct merge gh accepted when GitHub
    cannot then be read to confirm it merged, and a merge or an enqueue that
    got no answer back when GitHub cannot then be read to tell what it came
    to — never taken for a failed one. A push after the enqueue takes
    the PR out of the queue (exit 3). The merge mechanic, queue included, is
    `_lib.pr_merge.land`, the one `done-work` runs.
  - `after_merge_pr` hooks (DEC-024) IMMEDIATELY after the merge — once
    GitHub reports the PR merged, never on an enqueue — so no best-effort
    step stands between the irreversible merge and them. That they fired is
    then recorded in the clone (below).
  - Best-effort branch cleanup: the head branch deleted on GitHub by the
    backbone (`pkit pull-request delete-branch <N> --expect <the head that
    merged>`), only while its tip is the head that merged — a branch kept,
    with why, gone, or not known to be deleted is said in one line, naming
    the command that deletes it later where it was not deleted, since a
    re-run of this verb does not retry it — then `git checkout
    <default_branch>`, `git pull --ff-only`, `git branch -D <head>`, the local
    delete only when the branch on GitHub was deleted or is gone and
    everything on the local one merged. Each step warns with its reason and
    continues; none can fail the run — a head branch checked out in a
    worktree simply leaves a warning where the local delete would have been.

A merged PR has nothing left to gate (#1011). `merge-pr <N>` on one runs only
the hooks and the clean-up above, and only for a merge whose after-merge steps
are still owed: one the merge queue made — the run that enqueued it returned
first — or one a run from this clone sent and did not see merged. The clean-up
keys on the head the PR merged at, as GitHub reports it. A record in the
clone's git directory (`pkit/merge-pr/<N>.json`) says which runs owe the steps
and which ran them: a run records the steps as owed whenever it returns with
the PR queued, or having sent a merge or an enqueue GitHub did not refuse and
did not see merged — accepted and unconfirmed (exit 4), or not seen made on
the backbone's two readings (exit 3), which the service may still apply. The
run that fires the hooks records that it did, replacing an owed record, so a
retry that merges the PR as a first run would clears what an earlier run
left owed, and a further run from this clone does nothing and says so. A PR
merged without a queue and with nothing owed from this clone — someone else
merged it — is refused, as before. The record is the clone's, not GitHub's:
another clone finds none, and completes a PR the queue merged by firing the
hooks again, which DEC-024's idempotent hooks allow.

Self-contained via PEP 723; runs via
  uv run --script .pkit/capabilities/project-management/scripts/merge-pr.py 99

Or via the dispatcher (per COR-021):
  pkit project-management merge-pr 99

Exit codes:
  0  merged (or dry-run reported); on a merged PR, what follows the merge ran,
     now or by an earlier run from this clone
  1  membership / merge-queue / checkbox / title / waits / CI-status refusal; a
     PR someone else merged without a queue
  2  usage error (PR not found); the PR or its checks could not be read, which
     merges nothing (#1952); a run with no `--yes` and no terminal to ask at,
     which merges nothing (#1760); a run held for a deferred build with no
     go-ahead on it, which merges nothing
  3  gh failure: the merge failed or the queue could not be read; the PR left
     the merge queue without merging, or was taken out of it because its head
     moved; or a merge or an enqueue got no answer and was not seen made on
     two readings — owed to a re-run from this clone, which completes it if
     the PR has merged since
  4  accepted, a re-run from this clone completes it: the PR is in the merge
     queue and has not been seen merged, or gh accepted the merge — or a
     merge or an enqueue got no answer back — and GitHub could not be read to
     confirm it
  5  held: the change clashes with a change ahead of it in line, so nothing
     was merged; run it again once that change lands (DEC-090 points 4 and 6)
  6  not tested: the test of the change on its base and the changes ahead of
     it could not be made, so nothing was merged (DEC-090 point 4)
  7  the change clashes a third time, after two merges of the base that each
     resolved a clash, so nothing was merged: ask the person (DEC-090 point 8)

Clashes between changes ([project-management:DEC-090-clashes-caught-before-review]):
before the merge, after the CI-status gate, the change is tested on its base and the
changes ahead of it in line (`_lib.clashes`), unless `clash_checks: false` turns the
checks off. A clash with the base refuses the merge (exit 1), naming the merge of the
base to make. `--bypass-clash "<reason>"` is a person's word: a held change goes ahead
of the one that holds it, and a change past a third clash goes on, each posted on the
PR as an audit comment. A dry run posts none. A change ahead that clashes and is idle
goes back to draft, with a comment, and the test runs again without it (DEC-092); a dry
run says which it would return.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import (
    bootstrap_gate,
    change_claims,
    claim_closes,
    clashes,
    merge_queue,
    pr_merge,
    session_guard,
    sync_switch,
    wait_gates,
)
from _lib.audit import bypass_audit_key, render_ci_bypass_audit_body

# DEC-007's checkbox close-gate — the ONE implementation (`_lib.checkbox_gate`),
# shared with close-issue, done-work and the engine predicate.
from _lib.checkbox_gate import unticked_boxes as _unticked_boxes
from _lib.ci_checks import RequiredChecks, evaluate_ci_gate, read_required_checks
from _lib.comment import post_audit_once
from _lib.escaped_output import escaping
from _lib.gh import gh_get_issue, gh_run, load_adopter_config
from _lib.hooks import fire_hooks
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)
from _lib.pr_head import pull_request_source

# The one closing-reference reader, shared with done-work, open-pr and
# validate-pr, so every verb agrees on which issues a PR closes (#1086).
from _lib.pr_validation import extract_closing_issues as _extract_closing_issues

# The CI-bypass audit comment's first-line kind marker. It says WHAT the comment
# is; it is not what makes the post idempotent — a fixed string recognised in
# anyone's comment let a second, distinct bypass record nothing and let any
# commenter suppress the record (#902). The `_lib.audit.audit_key` writer name
# below keys the specific bypass instead.
CI_BYPASS_AUDIT_MARKER = "<!-- pkit-hook: merge-pr-ci-bypass -->"
CI_BYPASS_AUDIT_WRITER = "merge-pr-ci-bypass"

# The exit of a run whose merge was accepted and not yet seen merged (#1011):
# the merge queue holds the PR, or GitHub could not be read to confirm a merge
# gh accepted. A re-run from this clone completes it.
EXIT_ACCEPTED = 4
# The exits of a merge the test of clashes stops (DEC-090 points 4 and 8): held
# behind a change ahead, not tested, or a third clash. Nothing merged.
EXIT_HELD = 5
EXIT_UNTESTED = 6
EXIT_CLASHED_TWICE = 7
_CLASH_EXITS = {
    clashes.HELD: EXIT_HELD,
    clashes.UNTESTED: EXIT_UNTESTED,
    clashes.ASK: EXIT_CLASHED_TWICE,
    clashes.BASE: 1,
}


@escaping
def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Merge a PR per the methodology's merge convention: one squash "
            "commit titled after the PR, head branch deleted on merge. "
            "Enforces the checkbox close-gate on every closing issue + the "
            "PR's own body."
        ),
    )
    parser.add_argument(
        "pr_number",
        type=int,
        help="GitHub PR number to merge.",
    )
    parser.add_argument(
        "--skip-checkbox-gate",
        action="store_true",
        help=(
            "Skip the DEC-007 checkbox close-gate on closing issues. "
            "Discouraged; only when you've manually validated each box."
        ),
    )
    parser.add_argument(
        "--admin",
        action="store_true",
        help=(
            "Pass --admin to gh pr merge (bypasses branch-protection "
            "checks). Use only when authorised. Refused where the base "
            "merges through a queue: it would merge around it."
        ),
    )
    parser.add_argument(
        "--bypass-ci",
        default=None,
        help=(
            "Override the CI-status gate with an explicit reason "
            "(bypassable-with-audit per validation-severity.yaml). Posts "
            "an audit comment to the PR before merging. Use for a "
            "deliberate override — e.g. an advisory check failing on a "
            "decision-only PR. Dedicated to the CI gate; no other bypass "
            "clears a red or pending CI check. Refused where the base merges "
            "through a queue, which waits for the required checks itself."
        ),
    )
    pr_merge.add_queue_arguments(parser)
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help=(
            "Path to the installed capability's directory "
            f"(default: <repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/)."
        ),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the plan; do not invoke gh.",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help=(
            "The authorisation to merge. Without it, merge-pr asks at a terminal, and off "
            "one it refuses (exit 2) once its gates have run, merging nothing. It does not "
            "cover a change that turns on `sync_board.adds_with_no_terminal`, which is merged "
            "only on the person's yes at a terminal (DEC-072 point 3)."
        ),
    )
    parser.add_argument(
        clashes.FLAG,
        default=None,
        metavar="REASON",
        help=(
            "A person's word on a clash (DEC-090 points 7 and 8): a change held behind a "
            "change ahead goes ahead of it, and a change stopped on a third clash goes on. "
            "Posted on the PR as an audit comment; a dry run posts none."
        ),
    )
    claim_closes.add_argument(parser)
    session_guard.add_override_argument(parser)
    args = parser.parse_args()

    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(
            f"error: {CAPABILITY_NAME} capability not found.",
            file=sys.stderr,
        )
        return 2

    # Prerequisite gate (#747): refuse on an un-bootstrapped project rather
    # than operating on assumed defaults. See _lib/bootstrap_gate.py.
    if not bootstrap_gate.enforce("merge-pr", capability_root=capability_root):
        return 2

    yaml_loader = YAML(typ="safe")
    config = load_adopter_config(capability_root)
    members = _read_members(capability_root, yaml_loader)
    invoker = resolve_invoker_identity(config=config)
    membership = check_membership(members, invoker)
    if not membership.allowed:
        print(membership.refusal_message, file=sys.stderr)
        return 1

    # Foreign-repo mutation guard (COR-039 / ADR-034) — gate before the PR
    # merge: target repo (cwd) vs session anchor (CLAUDE_PROJECT_DIR). The
    # backbone runs its own guard on the request, and is told the operator
    # confirmed exactly when they did here: the flag, or a yes at the prompt.
    guard = session_guard.enforce(override=args.allow_foreign_repo)
    if not guard:
        return 1

    titles = _read_yaml(capability_root / "schemas" / "titles.yaml", yaml_loader)

    pr = _gh_get_pr(args.pr_number, config)
    if pr is None:
        return 2

    pr_title = str(pr.get("title", ""))
    pr_body = str(pr.get("body") or "")
    pr_state = str(pr.get("state", "")).lower()
    pr_url = pr.get("url") or ""

    print(f"merge-pr: #{args.pr_number}")
    print(f"  title: {pr_title}")
    print(f"  state: {pr_state}")

    base = str(pr.get("baseRefName") or "") or "the base branch"
    if pr_state == "merged":
        # A PR the queue merged after the run that enqueued it returned, or one
        # a run from this clone left unconfirmed (#1011): what follows the merge
        # is all that may be left to do.
        return _complete_merge(
            args,
            pr,
            base,
            config,
            capability_root,
            allow_foreign_repo=session_guard.confirmed(guard),
        )
    if pr_state != "open":
        print(
            f"\n[refused] PR is not open (state: {pr_state}). Cannot merge.",
            file=sys.stderr,
        )
        return 1

    # Whether the base merges through a queue (#1011), read before any gate so
    # a run the queue would refuse stops before it posts anything. It is read
    # again just before the merge (`pr_merge.land`).
    try:
        queue = merge_queue.read(args.pr_number, config)
        queue_refusal = pr_merge.queue_refusal(
            queue,
            base=base,
            admin=args.admin,
            bypass_ci=bool(args.bypass_ci),
            force=args.force,
            config=config,
        )
    except merge_queue.Unreadable as exc:
        print(f"error: cannot tell how {base} merges: {exc}. Nothing was merged.", file=sys.stderr)
        return 3
    if queue_refusal:
        print(f"\n{queue_refusal}", file=sys.stderr)
        return 1
    if queue.has_queue:
        print(f"  queue: {base} merges through a queue; PR #{args.pr_number} {queue.describe()}")

    # Title validation.
    title_pattern = _pr_title_pattern(titles)
    if title_pattern and not re.match(title_pattern, pr_title):
        print(
            f"\n[refused] PR title does not match Conventional Commits "
            f"pattern: {title_pattern!r}.\n"
            "  → edit the PR title (e.g., `gh pr edit <N> --title "
            "'<type>(<scope>): <summary>'`).",
            file=sys.stderr,
        )
        return 1

    # Closing-issue + PR-body checkbox gate.
    closing_issues = _extract_closing_issues(pr_body)
    print(f"  closes: {', '.join(f'#{n}' for n in closing_issues) or '<none>'}")
    if not closing_issues:
        print(
            "\n[refused] PR body has no `Closes #N` / `Fixes #N` / "
            "`Resolves #N` reference (required by git-conventions.yaml).\n"
            "  → add a `Closes #<N>` line to the PR body and retry.",
            file=sys.stderr,
        )
        return 1

    if not args.skip_checkbox_gate:
        unticked_findings = _gather_unticked_findings(
            args.pr_number, pr_body, closing_issues, config
        )
        if unticked_findings:
            print("\n[refused] DEC-007 checkbox close-gate:")
            for src, lines in unticked_findings.items():
                print(f"  {src}:")
                for line in lines:
                    print(f"    - {line}")
            print(
                "\n  → tick or remove each unticked checkbox; re-run.",
                file=sys.stderr,
            )
            return 1

    # The waits gate (DEC-085 points 8 and 9), once the project turns the checks of
    # waits on: refused, as a hard reject, while a wait of a closing Task's own is
    # open, save one on an issue this PR closes, on a base its Task does not name,
    # where the change rests on unfinished work its Task waits on none of, and,
    # into the default branch, where it cites a record that branch does not hold.
    waits_stop = _waits_gate(args.pr_number, pr, closing_issues, capability_root, config)
    if waits_stop is not None:
        return waits_stop
    # The claims gate (DEC-087 point 4), with no key: refused, as a hard reject, where
    # a merge into the default branch makes a deferred build owed that no open issue
    # it does not close claims.
    claims_stop = _claims_gate(args.pr_number, pr, closing_issues, capability_root, config)
    if claims_stop is not None:
        return claims_stop

    # The hold on a completed close of an issue that claims a deferred build
    # (DEC-087 point 5): each point no artefact marks, at the head or at the
    # default branch's tip, waits for the person's go-ahead, asked for below.
    builds = _builds_held(args.pr_number, pr, closing_issues, capability_root, config)

    # CI-status gate (#498). A reviewer's APPROVED verdict is not evidence CI
    # passed — refuse to land a PR whose checks are red or still running. A
    # deliberate override goes through the dedicated --bypass-ci flag
    # (bypassable-with-audit): the audit comment lands on the PR first, then
    # the merge proceeds. Only --bypass-ci clears a non-green CI — no other
    # bypass silently lands a red check. Checks that cannot be read are no
    # answer, never an answer of no checks: the gate refuses before anything
    # is written, `--bypass-ci` or not (#1952). No check reported is also what
    # GitHub answers for a head just pushed, before its checks started, so it
    # passes only where the base requires none, and is pending otherwise (#1965).
    rollup = _read_rollup(pr)
    if rollup.problem:
        print(
            f"\n[refused] CI-status gate for PR #{args.pr_number}: its checks could not be "
            f"read ({rollup.problem}). Nothing was posted or merged.\n"
            "  → no answer is not an answer of no checks: the gate refuses rather than "
            "merge a head whose checks it never saw. Run merge-pr again once GitHub "
            "answers. --bypass-ci does not clear checks that were never read.",
            file=sys.stderr,
        )
        return 2
    required = (
        None if rollup.checks else _read_required_checks(str(pr.get("baseRefName") or ""), config)
    )
    ci_gate = evaluate_ci_gate(list(rollup.checks), required)
    if not ci_gate.passing:
        if not args.bypass_ci:
            cause = f"  {ci_gate.cause}.\n" if ci_gate.cause else ""
            print(
                "\n[refused] CI-status gate: the PR's checks are not all green.\n"
                f"  failing/pending: {', '.join(ci_gate.failing_checks)}\n"
                f"{cause}"
                "  → wait for the checks to pass, or override this CI gate "
                'explicitly with `--bypass-ci "<reason>"` (posts an audit '
                "comment).",
                file=sys.stderr,
            )
            return 1
        if not args.bypass_ci.strip():
            print(
                "\n[refused] --bypass-ci requires a non-empty reason.",
                file=sys.stderr,
            )
            return 1
        print(
            "  ci-status: [bypass-ci] checks not green "
            f"({', '.join(ci_gate.failing_checks)}); reason: {args.bypass_ci.strip()}"
        )
    elif ci_gate.no_checks:
        print(f"  ci-status: green (no check reported, and {base} requires none)")
    else:
        print("  ci-status: green")

    # Last before the merge, the test of the change on its base and the changes
    # ahead of it in line: a clash holds or stops the merge, and a test that cannot
    # be made stops it too (DEC-090 point 4).
    clash = _clash(args, pr, capability_root, config)
    if clash is not None:
        return clash

    head = str(pr.get("headRefOid") or "")
    if args.dry_run:
        note = ""
        if not ci_gate.passing:
            note = " (would post CI-bypass audit comment first)"
        if queue.has_queue:
            merge = (
                f"gh pr merge {args.pr_number} --auto --match-head-commit {head[:7]} would "
                f"enqueue it{note}, then {pr_merge.wait_phrase(pr_merge.wait_seconds(args))}"
                "; once it merges, the after-merge hooks fire,"
            )
        else:
            merge = f"gh pr merge --squash --subject {pr_title!r} would be invoked{note}, then"
        print(
            f"\n[dry-run] {merge} the remote head branch deleted while its tip is the head "
            "that merged, and the local checkout tidied; nothing written."
        )
        return 0
    # The merge is the person's to authorise, for the head it merges (DEC-055
    # point 3): `--yes`, or a yes to a question naming the head the merge is
    # pinned to. Off a terminal with no `--yes`, nobody can be asked (#1760).
    named = f"PR #{args.pr_number} at {head[:7] or 'unknown'}"
    # A change that turns on the sync's switch is held until the person
    # authorises this merge themselves, at a terminal: an authorisation given up
    # front does not cover it, and the person is told what turning it on means
    # ([project-management:DEC-072-sync-gives-missing-cards] point 3).
    switch = _switch_hold(head, str(pr.get("baseRefName") or ""), capability_root, config)
    if switch.held:
        if args.yes or not sys.stdin.isatty():
            print(switch.refusal(named, f"pkit pm merge-pr {args.pr_number}"), file=sys.stderr)
            return 2
        print(switch.said())
    # A deferred build a close is held for goes ahead only on the person's word
    # once shown it: each point named with `--close-unmarked`, or a yes at the
    # prompt below, which names them. A `--yes` without it was given before the
    # hold was shown (DEC-087 point 5).
    unmarked = builds.uncovered(args.close_unmarked)
    if unmarked.held and (args.yes or not sys.stdin.isatty()):
        closes = ", ".join(f"#{n}" for n in closing_issues)
        refusal = unmarked.refusal(
            f"merging {named}, which closes {closes} as completed,",
            f"pkit pm merge-pr {args.pr_number} --yes",
        )
        print(f"\n{refusal}", file=sys.stderr)
        return 2
    if not args.yes:
        if not sys.stdin.isatty():
            print(
                f"error: no authorisation to merge {named}. This run has no --yes, and no "
                "terminal to ask at. Nothing was posted or merged. Show the person what the "
                f"PR changes, and merge it on their authorisation with `merge-pr "
                f"{args.pr_number} --yes`.",
                file=sys.stderr,
            )
            return 2
        question = (
            f"Enqueue {named} and, once merged, delete the head branch?"
            if queue.has_queue
            else f"Squash-merge {named} and delete the head branch?"
        )
        if unmarked.held:
            question = f"{question[:-1]}, though nothing shows {', '.join(unmarked.points)} built?"
        reply = input(f"{question} [y/N] ").strip().lower()
        if reply not in ("y", "yes"):
            print("aborted.", file=sys.stderr)
            return 0

    # Post the CI-bypass audit comment before merging so the trail survives
    # even if the merge later fails (bypassable-with-audit; the comment lands
    # first per validation-severity.yaml).
    if not ci_gate.passing and args.bypass_ci:
        if not _post_ci_bypass_audit(
            args.pr_number,
            args.bypass_ci.strip(),
            ci_gate.failing_checks,
            config,
            head=head,
        ):
            print(
                "[warn] could not post CI-bypass audit comment; aborting before merge.",
                file=sys.stderr,
            )
            return 3

    # The merge — or, where the base merges through a queue (#1011), the
    # enqueue and the wait for the queue's merge: `_lib.pr_merge.land`, the one
    # landing `done-work` also makes. It squash-merges with the PR title as
    # the landed subject where there is no queue (DEC-013; #33), pins the merge
    # to the head the gates read, never passes `--delete-branch` (#882), and
    # reports the PR merged only once GitHub does.
    landing = pr_merge.land(
        pr_merge.MergeRequest(
            pr_number=args.pr_number,
            pr_title=pr_title,
            head_oid=head,
            base=base,
            admin=args.admin,
            bypass_ci=bool(args.bypass_ci),
            force=args.force,
            wait_seconds=pr_merge.wait_seconds(args),
            guard_passed=session_guard.how_passed(guard),
            allow_foreign_repo=session_guard.confirmed(guard),
        ),
        config,
    )
    if landing.outcome != pr_merge.MERGED and (
        landing.requested or landing.outcome in (pr_merge.STILL_QUEUED, pr_merge.UNCONFIRMED)
    ):
        # The run returns with what follows the merge owed: the PR is queued,
        # or this run sent a merge or an enqueue GitHub did not refuse and did
        # not see merged — not seen made, unconfirmed, or anything else — which
        # may yet merge it. Recorded, so a re-run from this clone completes it
        # however the PR merges, rather than refusing a merge it made.
        try:
            _write_record(args.pr_number, _OWED, head)
        except _Unrecorded as exc:
            print(
                f"[warn] could not record in this clone that PR #{args.pr_number}'s "
                f"after-merge steps are owed: {exc}. A later `merge-pr {args.pr_number}` "
                "completes them only if the PR merged through a merge queue.",
                file=sys.stderr,
            )
    if landing.outcome != pr_merge.MERGED:
        return _not_merged(args.pr_number, base, landing)
    print(f"\n[ok] merged: {pr_url}")
    merged_head = landing.reading.head_oid if landing.reading is not None else ""
    return _after_merge(
        args,
        pr,
        config,
        capability_root,
        merged_head=merged_head or head,
        allow_foreign_repo=session_guard.confirmed(guard),
    )


def _after_merge(
    args: argparse.Namespace,
    pr: dict,
    config: dict,
    capability_root: Path,
    *,
    merged_head: str,
    allow_foreign_repo: bool,
) -> int:
    """What follows the merge: the `after_merge_pr` hooks, then the
    best-effort branch clean-up. That the hooks fired is recorded in the clone
    as soon as they have, so a later run from it fires none of them again.
    The head branch on GitHub is deleted by the backbone only while its tip
    is `merged_head`, the head the PR merged at; `allow_foreign_repo`, the
    operator's confirmation at this verb, is passed on to the backbone's guard."""
    # Fire after_merge_pr hooks per DEC-024 — FIRST, before any best-effort
    # branch cleanup, so a cleanup warning can never stand between the
    # irreversible merge and the hooks.
    fire_hooks(
        "after_merge_pr",
        context={
            "pr": {
                "number": args.pr_number,
                "title": str(pr.get("title", "")),
            },
        },
        config=config,
        capability_root=capability_root,
    )
    try:
        _write_record(args.pr_number, _RAN, merged_head)
    except _Unrecorded as exc:
        print(
            f"[warn] could not record in this clone that PR #{args.pr_number}'s after-merge "
            f"hooks fired: {exc}. A later `merge-pr {args.pr_number}` from it does not "
            "know they did.",
            file=sys.stderr,
        )

    # Branch cleanup — never fatal, after the hooks. The head branch on GitHub
    # is the backbone's to delete, only at the head that merged; the local
    # steps warn and continue. They switch only a clone on the head branch
    # with a clean working tree, fast-forward a clean one on the default
    # branch, and leave any other where it is (#2183), so a head branch checked
    # out in another worktree (#587) is kept, not a failed merge. The record
    # above says the hooks ran, so a re-run of this verb returns before the
    # deletion: the command the line names is the only way to retry it.
    remote = pr_merge.delete_branch(
        args.pr_number,
        merged_head,
        config,
        allow_foreign_repo=allow_foreign_repo,
        rerun_note=(
            f"A re-run of `merge-pr {args.pr_number}` does not retry it: that command is "
            "the only way to."
        ),
    )
    head_branch = str(pr.get("headRefName") or "")
    if head_branch:
        # A fork PR's head name is chosen by the fork's author; never act on
        # a local branch of that name.
        cross = bool(pr.get("isCrossRepository"))
        pr_merge.cleanup_local(
            head_branch,
            config,
            cross_repository=cross,
            merged_head=merged_head,
            remote=remote,
        )
    else:
        print(
            "[warn] PR reports no head branch; skipping the local clean-up.",
            file=sys.stderr,
        )
    pr_merge.clone_cleanup()

    return 0


# ---- merging through a queue (#1011) ---------------------------------


def _not_merged(pr_number: int, base: str, landing: pr_merge.Landing) -> int:
    """Report a landing that did not end merged; the run's exit code.

    Accepted (exit 4) are a PR the queue was handed, and a merge GitHub could
    not then confirm — one gh accepted, or a merge or an enqueue that got no
    answer back: the run recorded the after-merge steps as owed, so
    `merge-pr` run again from this clone completes them once the PR has
    merged. A request not seen made (exit 3) is owed too, said so: the
    service may still apply it. Everything else merged nothing.
    """
    reading = landing.reading
    where = f" ({reading.describe()})" if reading is not None else ""
    if landing.outcome == pr_merge.STILL_QUEUED:
        if landing.message:
            print(f"[warn] {landing.message}", file=sys.stderr)
        if reading is None:
            stands = (
                f"was handed to the merge queue for {base}, and whether it has merged "
                "since could not be read"
            )
        else:
            stands = f"is in the merge queue for {base}{where} and has not merged yet"
        print(
            f"\n[queued] PR #{pr_number} {stands}. Run `merge-pr {pr_number}` again once "
            "it has merged: it fires the after-merge hooks and cleans up the branch."
        )
        return EXIT_ACCEPTED
    if landing.outcome == pr_merge.UNCONFIRMED:
        print(
            f"\n[unconfirmed] {landing.message}. Nothing after the merge has run. Run "
            f"`merge-pr {pr_number}` again from this clone once GitHub answers: if the PR "
            "merged, it fires the after-merge hooks and cleans up the branch; if it did "
            "not, it merges it."
        )
        return EXIT_ACCEPTED
    if landing.outcome == pr_merge.REFUSED:
        print(f"\n{landing.message}", file=sys.stderr)
        return 1
    if landing.outcome == pr_merge.UNREADABLE:
        print(f"error: {landing.message}. Nothing was merged.", file=sys.stderr)
        return 3
    if landing.outcome == pr_merge.FAILED and landing.requested:
        print(
            f"error: the merge of PR #{pr_number} was not seen made (the backbone's reason is "
            "above), and may still show. Nothing after the merge has run. Run "
            f"`merge-pr {pr_number}` again from this clone: if the PR has merged by then, it "
            "fires the after-merge hooks and cleans up the branch; if not, it merges it.",
            file=sys.stderr,
        )
        return 3
    if landing.outcome == pr_merge.HEAD_MOVED:
        print(
            f"error: {landing.message} Once the new commits have been checked, re-run "
            f"`merge-pr {pr_number}`.",
            file=sys.stderr,
        )
    elif landing.outcome == pr_merge.LEFT:
        print(
            f"error: PR #{pr_number} has not merged, as far as GitHub reports{where}: "
            f"if the merge queue for {base} dropped it, its checks may have failed on "
            "the merge it was about to make, or it no longer merged cleanly onto what "
            f"merged ahead of it. Nothing after the merge ran; fix the branch if it "
            f"needs it, then re-run `merge-pr {pr_number}`.",
            file=sys.stderr,
        )
    return 3


def _complete_merge(
    args: argparse.Namespace,
    pr: dict,
    base: str,
    config: dict,
    capability_root: Path,
    *,
    allow_foreign_repo: bool,
) -> int:
    """What follows the merge, for a PR that has merged already (#1011).

    The run that merged or enqueued it returned before it saw the merge
    (exit 4), so its gates ran then and only the hooks and the clean-up are
    left — once. They are owed for a PR the merge queue merged, and for one
    this clone's record says a run left owed; the clean-up keys on the head the
    PR merged at, as GitHub reports it. Once this clone's record says the hooks
    fired, the run does nothing and says so. A PR merged without a queue and
    owed nothing here was merged by someone else, and is refused as before.
    """
    number = args.pr_number
    record = _read_record(number)
    if record is not None and record.state == _RAN:
        when = f" at {record.at}" if record.at else ""
        print(
            f"\n[ok] PR #{number} has merged, and its after-merge hooks already fired "
            f"from this clone{when}; nothing is left to do."
        )
        return 0
    try:
        reading = merge_queue.read(number, config)
    except merge_queue.Unreadable as exc:
        print(
            f"error: cannot tell how PR #{number} merged: {exc}. Nothing was changed.",
            file=sys.stderr,
        )
        return 3
    if reading.ever_queued:
        print(
            f"  PR #{number} merged through the merge queue for {base} "
            f"({reading.describe()}); completing what follows the merge"
        )
    elif record is not None and record.state == _OWED:
        print(
            f"  PR #{number} merged ({reading.describe()}), and a run from this clone "
            "returned before it saw the merge; completing what follows the merge"
        )
    else:
        print(
            f"\n[refused] PR #{number} merged without going through a merge queue, by "
            "someone else as far as this clone knows: no run from it left anything after "
            "that merge to complete. Nothing was run.",
            file=sys.stderr,
        )
        return 1
    if args.dry_run:
        print(
            "\n[dry-run] the after-merge hooks would fire, then the remote head branch "
            "be deleted while its tip is the head that merged, and the local checkout "
            "tidied; nothing written."
        )
        return 0
    if not args.yes and sys.stdin.isatty():
        reply = input("Fire the after-merge hooks and delete the head branch? [y/N] ")
        if reply.strip().lower() not in ("y", "yes"):
            print("aborted.", file=sys.stderr)
            return 0
    return _after_merge(
        args,
        pr,
        config,
        capability_root,
        merged_head=reading.head_oid or str(pr.get("headRefOid") or ""),
        allow_foreign_repo=allow_foreign_repo,
    )


# ---- the clone's record of what follows a merge (#1011) ----------------
#
# GitHub records whether a PR merged and whether it went through a queue, but
# not whether merge-pr's after-merge steps ran, nor that a run of it left them
# owed. The clone keeps that, one small file per PR in its git directory. A
# comment on the PR would be a governed act's projection, which the default
# audit level does not post (DEC-049).

# The record's two states: a run returned with the after-merge steps owed
# (exit 4); a run fired the after-merge hooks.
_OWED = "owed"
_RAN = "ran"


@dataclass(frozen=True)
class _Record:
    state: str
    #: The PR head the run gated (owed) or the PR merged at (ran).
    head_oid: str = ""
    #: When it was recorded, UTC, ISO 8601.
    at: str = ""


class _Unrecorded(Exception):
    """The record could not be written; the message says why."""


def _record_path(pr_number: int) -> Path | None:
    """Where the clone keeps PR `pr_number`'s record, under its common git
    directory so every worktree of the clone shares it; None outside a clone."""
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--git-common-dir"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    common = proc.stdout.strip()
    if proc.returncode != 0 or not common:
        return None
    return Path(common).resolve() / "pkit" / "merge-pr" / f"{pr_number}.json"


def _read_record(pr_number: int) -> _Record | None:
    """The clone's record for PR `pr_number`, or None when it has none it can read."""
    path = _record_path(pr_number)
    if path is None:
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("state") not in (_OWED, _RAN):
        return None
    return _Record(str(data["state"]), str(data.get("head") or ""), str(data.get("at") or ""))


def _write_record(pr_number: int, state: str, head_oid: str) -> None:
    """Record `state` for PR `pr_number` in the clone. Raises
    :class:`_Unrecorded` when it cannot be written."""
    path = _record_path(pr_number)
    if path is None:
        raise _Unrecorded("not inside a git clone")
    at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"state": state, "head": head_oid, "at": at}) + "\n",
            encoding="utf-8",
        )
    except OSError as exc:
        raise _Unrecorded(str(exc)) from exc


# ---- closing-issue checkbox sweep ----------------------------------


def _gather_unticked_findings(
    pr_number: int, pr_body: str, closing_issues: list[int], config: dict
) -> dict[str, list[str]]:
    """Return a mapping of source label → unticked-box lines.

    Sources: 'PR body' for the PR's own body, '#<N>' for each closing
    issue.
    """
    findings: dict[str, list[str]] = {}
    pr_unticked = _unticked_boxes(pr_body)
    if pr_unticked:
        findings["PR body"] = pr_unticked
    for n in closing_issues:
        issue = _gh_get_issue(n, config)
        if issue is None:
            findings[f"#{n}"] = ["(could not fetch issue body)"]
            continue
        body = str(issue.get("body") or "")
        unticked = _unticked_boxes(body)
        if unticked:
            findings[f"#{n}"] = unticked
    return findings


# ---- schema helpers ------------------------------------------------


def _pr_title_pattern(titles: dict) -> str | None:
    formats = titles.get("formats") or {}
    entry = formats.get("pr")
    if isinstance(entry, dict):
        p = entry.get("pattern")
        if isinstance(p, str):
            return p
    return None


# ---- CI-bypass audit -------------------------------------------------


def _ci_bypass_audit_key(reason: str, head: str) -> str:
    """The CI-bypass idempotency key (#902) — the shared
    `_lib.audit.bypass_audit_key`: the stripped reason and the PR head commit."""
    return bypass_audit_key(CI_BYPASS_AUDIT_WRITER, reason, head)


def _ci_bypass_audit_body(
    reason: str,
    failing_checks: tuple[str, ...],
    key: str,
    head: str = "",
) -> str:
    """Render the CI-bypass audit comment — the shape shared with `done-work`
    (`_lib.audit.render_ci_bypass_audit_body`) under this script's kind marker."""
    return render_ci_bypass_audit_body(
        CI_BYPASS_AUDIT_MARKER,
        reason,
        failing_checks,
        head,
        key,
    )


def _post_ci_bypass_audit(
    pr_number: int,
    reason: str,
    failing_checks: tuple[str, ...],
    config: dict,
    *,
    head: str = "",
) -> bool:
    """Post the CI-bypass audit comment to the PR, once per (reason, head).

    Returns True on success (or when this exact comment is already present),
    False on gh failure. The post-once rule is the shared
    `_lib.comment.post_audit_once` (#902).
    """
    key = _ci_bypass_audit_key(reason, head)
    return post_audit_once(
        "pr",
        pr_number,
        key,
        _ci_bypass_audit_body(reason, failing_checks, key, head),
        config,
        run=gh_run,
        present_note="ci-bypass audit comment already present; idempotent skip",
        posted_note="ci-bypass audit comment posted",
    )


# ---- gh wrappers ----------------------------------------------------


def _clash(args: argparse.Namespace, pr: dict, capability_root: Path, config: dict) -> int | None:
    """The test of clashes before the merge (DEC-090 point 4): the exit code where it
    stops the merge, None where the merge goes on. A dry run posts no bypass."""
    asked = clashes.Asked(
        {**pr, "number": args.pr_number},
        clashes.MERGE,
        f"pkit pm merge-pr {args.pr_number}",
        None if args.dry_run else args.bypass_clash,
        dry_run=bool(args.dry_run),
    )
    if args.dry_run and args.bypass_clash:
        print(f"  (dry-run: {clashes.FLAG} would be posted where a clash needs it)")
    outcome = clashes.check(asked, capability_root, config)
    stop = _CLASH_EXITS.get(outcome.kind)
    for line in outcome.lines:
        print(f"  {line}", file=sys.stderr if stop is not None else sys.stdout)
    return stop


def _switch_hold(head: str, base: str, capability_root: Path, config: dict) -> sync_switch.Hold:
    """Whether merging ``head`` into ``base`` turns on the sync's switch, read
    from the host, which holds both whether or not this clone does."""
    return sync_switch.on_host(head, base, capability_root, config)


def _waits_gate(
    pr_number: int, pr: dict, closes: list[int], capability_root: Path, config: dict
) -> int | None:
    """The waits gate on the merge (DEC-085 points 8 and 9): the exit code of its
    refusal, said on standard error, or None where it passes or the key is off."""
    gate = wait_gates.change_gate(
        capability_root,
        config,
        phase=wait_gates.MERGE,
        pr=pr_number,
        base=str(pr.get("baseRefName") or ""),
        head=str(pr.get("headRefOid") or ""),
        head_branch=str(pr.get("headRefName") or ""),
        cross_repository=bool(pr.get("isCrossRepository")),
        closes=closes,
    )
    for warning in gate.warnings:
        print(f"  [warn] waits: {warning}", file=sys.stderr)
    if gate.refusals:
        print(
            wait_gates.refusal_lines(
                f"\n[refused] waits gate: PR #{pr_number} does not merge while what it "
                "rests on has not landed (DEC-085 points 8 and 9):",
                gate.refusals,
            ),
            file=sys.stderr,
        )
        return 1
    if gate.note is not None:
        print(gate.note)
    return None


def _claims_gate(
    pr_number: int, pr: dict, closes: list[int], capability_root: Path, config: dict
) -> int | None:
    """The claims gate on the merge (DEC-087 point 4): the exit code of its refusal,
    said on standard error, or None where it passes."""
    gate = change_claims.gate(
        capability_root,
        config,
        pr=pr_number,
        base=str(pr.get("baseRefName") or ""),
        head=str(pr.get("headRefOid") or ""),
        head_branch=str(pr.get("headRefName") or ""),
        cross_repository=bool(pr.get("isCrossRepository")),
        closes=closes,
    )
    for warning in gate.warnings:
        print(f"  [warn] deferred builds: {warning}", file=sys.stderr)
    if gate.refusals:
        print(
            wait_gates.refusal_lines(
                f"\n[refused] claims gate: PR #{pr_number} does not merge while it makes a "
                "deferred build owed that no open issue claims (DEC-087 point 4):",
                gate.refusals,
            ),
            file=sys.stderr,
        )
        return 1
    if gate.note is not None:
        print(gate.note)
    return None


def _builds_held(
    pr_number: int, pr: dict, closes: list[int], capability_root: Path, config: dict
) -> claim_closes.Hold:
    """The deferred builds the open issues this merge closes claim that no artefact
    marks, asked at the PR's head, fetched where this clone lacks it, and at the
    default branch's tip (DEC-087 point 5, `_lib.claim_closes`), each shown. An
    issue that is closed already, or whose body cannot be read, asks nothing: the
    checkbox gate refuses one it could not read."""
    closing: list[claim_closes.Closing] = []
    for number in closes:
        issue = _gh_get_issue(number, config)
        if issue is None or str(issue.get("state") or "").lower() == "closed":
            continue
        closing.append(claim_closes.Closing(number, str(issue.get("body") or "")))
    if not claim_closes.claims(closing):
        return claim_closes.Hold()
    hold = claim_closes.find(
        closing,
        root=sync_switch.repo_root(capability_root),
        claimants=lambda: claim_closes.open_claimants(config),
        head=str(pr.get("headRefOid") or "") or None,
        source=pull_request_source(
            str(pr.get("headRefName") or ""),
            pr_number,
            cross_repository=bool(pr.get("isCrossRepository")),
            base=str(pr.get("baseRefName") or ""),
        ),
    )
    for line in hold.lines():
        print(f"  {line}")
    return hold


def _gh_get_pr(pr_number: int, config: dict) -> dict | None:
    try:
        proc = gh_run(
            [
                "gh",
                "pr",
                "view",
                str(pr_number),
                "--json",
                "title,body,state,url,headRefName,headRefOid,baseRefName,statusCheckRollup,isCrossRepository,isDraft",
            ],
            config,
            check=False,
        )
    except FileNotFoundError:
        print("error: `gh` not on PATH.", file=sys.stderr)
        return None
    if proc.returncode != 0:
        print(
            f"error: gh pr view {pr_number} failed.\nstderr: {proc.stderr.strip()}",
            file=sys.stderr,
        )
        return None
    try:
        pr = json.loads(proc.stdout)
    except json.JSONDecodeError:
        pr = None
    if not isinstance(pr, dict):
        print(
            f"error: gh pr view {pr_number} gave an answer that is not a PR's JSON. "
            "Nothing was merged.",
            file=sys.stderr,
        )
        return None
    return pr


@dataclass(frozen=True)
class _RollupReading:
    """The PR's checks, as `gh pr view` answered them — none where no check has
    reported — or, in `problem`, why the answer carries none, which is not an
    answer of no checks (#1952, as done-work's since #1946)."""

    checks: tuple[dict, ...] = ()
    problem: str = ""


def _read_rollup(pr: dict) -> _RollupReading:
    """Read the PR's `statusCheckRollup` for the CI-status gate (#498).

    GitHub answers an empty rollup for a PR no check reported on, which the
    gate passes only where the PR's base requires no check (#1965). A rollup
    the answer leaves out, carries as null, or carries as anything but a list
    of checks is no answer: `problem` names it, and the gate refuses on it
    (#1952).
    """
    rollup = pr.get("statusCheckRollup")
    if not isinstance(rollup, list) or not all(isinstance(check, dict) for check in rollup):
        return _RollupReading(problem="gh's answer carries no statusCheckRollup")
    return _RollupReading(tuple(rollup))


def _read_required_checks(base: str, config: dict) -> RequiredChecks:
    """Read the checks the PR's base branch requires, for a rollup with no
    check (#1965), through the pm `gh` helper (`_lib.ci_checks`)."""
    return read_required_checks(base, config, gh_run)


def _gh_get_issue(issue_number: int, config: dict) -> dict | None:
    return gh_get_issue(issue_number, config, fields="title,body,state")


def _read_yaml(path: Path, yaml_loader: YAML) -> dict:
    if not path.is_file():
        return {}
    try:
        data = yaml_loader.load(path.read_text(encoding="utf-8"))
    except (OSError, YAMLError):
        return {}
    return data if isinstance(data, dict) else {}


def _read_members(capability_root: Path, yaml_loader: YAML) -> list[dict]:
    data = _read_yaml(capability_root / "project" / "members.yaml", yaml_loader)
    members = data.get("members") or []
    return members if isinstance(members, list) else []


if __name__ == "__main__":
    sys.exit(main())
