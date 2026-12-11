#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
#   "pathspec>=0.12",
# ]
# ///
"""Project-management capability — done-work (DEC-026 workflow wrapper).

Transitions Review → Done by squash-merging the PR (an issue still In Progress
goes through Review first, #1162). Per DEC-026:

    done-work <N> [--bypass "<reason>"] [--bypass-ci "<reason>"]
                  [--skip-checkbox-gate] [--bypass-owner "<reason>"]
                  [--bypass-reviewer <name> ... --bypass-reviewer-reason "<r>"]

The clash guard (DEC-035 point 6) does not refuse the merge, nor the moves after
it, on an issue another instance owns: the person's authorisation decides the
merge ([project-management:DEC-093-landing-anywhere-without-ci] point 1). Each
move after the merge names the PR with move-issue's `--for-merge`, which keeps it
outside move-issue's guard too. A run `land-work` composes (`run(...,
pinned_head=…)` or `merged_only=True`) is outside the guard whole, its move ahead
of the merge included. The guard stays on what else a run of its own posts, where
this clone set an instance id or holds a seat of a topology: a run that posts a
bypass's audit comment (`--bypass`, `--bypass-ci`, `--bypass-reviewer`,
`--bypass-clash`) on an issue another instance owns is refused at
bypassable-with-audit (DEC-014), through `_lib/instance_claims`, before anything
is posted, and so is its move ahead of the merge (#1162), by move-issue's own
guard. `--bypass-owner "<reason>"` posts the reason on the issue as an audit
comment, and hands it to that move, whose guard finds the comment posted. In a
project with a topology, a claim whose clone no longer holds its seat is no
claim, and one that cannot be judged refuses (DEC-059 point 9). Before the
guard, a clone that took a seat confirms it on the seat's state issue, and the
landing refuses where it cannot (DEC-059 point 6).

The merge comment (DEC-093 point 1): where this clone takes part in instance
ownership and another instance owns the issue, as read before the merge, the
run posts on the issue, after the moves and closes, a comment that names that
owner and the seat this clone holds, or that it holds none, never a path on its
machine. It is keyed, so a run that completes the merge posts it once. One that
cannot be posted is a warning, and changes how the run ended in nothing.

Authorisation (#1760): the merge is the person's to authorise
([project-management:DEC-006-state-machine-and-cascade],
[project-management:DEC-055-pr-lists-answers] point 3) — `--yes`, or a yes at
the prompt a run at a terminal asks, which names the PR and the head the merge
is pinned to. A run with neither, no `--yes` and no terminal, runs every gate
and then refuses (exit 2), naming that head: nothing is posted, moved or
merged. `--yes` names no head: it merges the head the gates read when the run
starts. A merge authorised for a named head goes through `land-work --yes
--expect-head <sha>`, which hands that head on as `run`'s `pinned_head`.
Completing a PR that has merged already merges nothing, so that path asks at
a terminal and goes on without one, as before.

Approval gate (human-mode three-way OR per DEC-026):
  1. Latest review on the PR is APPROVED, OR
  2. The PR's last non-author comment starts with `Approved`, OR
  3. `--bypass "<reason>"` is supplied (writes an audit comment).
A PR whose author cannot be read counts no comment in 2, and in agent mode no
remote verdict: no such commenter or reviewer is known to be someone else. A
local verdict, which DEC-028 checks without author exclusion, counts as
before (#1485).

Checkbox close-gate (DEC-007, #734): a pre-flight in front of the merge —
every `- [ ]` in the body of every issue the PR closes must be ticked, else
refuse at the first issue that fails, naming it and listing each unticked
line. It runs BEFORE the squash-merge is authorised because GitHub's
`Closes #N` auto-closes each named issue *on* merge, so a check afterwards
would report a gate it had already let through. The issues are the one
`done-work` runs for, first, then every closing reference the PR body
carries (#1086), read with the reader `open-pr` and `validate-pr` use
(`_lib.pr_validation.extract_closing_issues`). An issue already closed before
the merge is skipped with a note: the merge does not close it, so it is
neither gated nor closed again. An issue with no checkboxes at all is
unaffected (the rule applies only when boxes exist); an issue body — or the
PR body naming the issues — that cannot be read fails closed. Overridable
with `--skip-checkbox-gate` (discouraged), mirroring `close-issue`'s flag.
The rule itself lives once in `_lib.checkbox_gate`, shared with
`close-issue`, `merge-pr` and the engine's `gate-checkboxes-ticked`
predicate.

Waits gate ([project-management:DEC-085-issue-waits] points 8 and 9): in front of
the merge, once the project turns the checks of waits on with `waits_checks`, as
the default branch holds it once fetched (`_lib/wait_gates`), a hard reject while a
wait of a closing Task's own is open, save one on an issue the PR closes, while
those cannot be read in full or the Task declares neither its waits nor that it
waits for nothing; on a base other than the integration branch the Task names, or
an integration branch where it names none; where the change rests on another
issue's work that has not landed and its Task waits on none of it; where the PR
merges into the default branch and cites a record of the project's own that branch
does not hold, unless it carries the record accepted (`_lib/change_waits`); and
where the key cannot be read. No bypass clears it.

Claims gate ([project-management:DEC-087-deferred-builds-claimed] point 4): in
front of the merge, with no key, where the PR merges into the default branch, a
hard reject while its head owes a deferred build of the project's own that its base
does not, no artefact marks it at the head, and no open issue the PR does not close
claims it with a `Builds:` line; an issue the PR closes counts for a name the PR
adds to a record the base holds accepted. Refused too where the backbone gives no
answer of a state or the open issues cannot be read in full (`_lib/change_claims`).
No bypass clears it.

Deferred builds (DEC-087 point 5, `_lib/claim_closes`): an issue the merge
closes that claims a deferred build is held for the person unless an artefact
marks each point it claims, at the PR's head or at the default branch's tip.
Each point held is shown with its start and the other open issues that claim
it. The person goes ahead with `--close-unmarked <point>` for each, or with a
yes at a terminal to the question, which names them; a `--yes` without it, or a
run off a terminal, was authorised before the hold was shown, and is refused
(exit 2) with the run that goes ahead, nothing posted or merged. The go-ahead is
handed to each close after the merge, so an issue the merge leaves open is not
held again. An issue that claims nothing asks the backbone nothing.

CI-status gate (#498): in front of the merge, the PR's `statusCheckRollup`
must be green — a failing or still-pending check refuses the merge (an
APPROVED verdict is not evidence CI passed). A rollup with no checks is what
GitHub answers for a project that runs none, and for a head just pushed,
before its checks started: it passes only where the PR's base branch requires
no check, by its protection and its rulesets, and is refused as a pending
check otherwise, naming the cause — the checks the base requires, or why they
could not be read (#1965). A rollup that cannot be
read, or that GitHub's answer does not carry, is no answer, never one of no
checks: the gate refuses, names why and writes nothing, and `--bypass-ci` does
not clear it (#1946). The general `--bypass` NEVER
clears a red or pending CI check; the CI gate is overridable only by the
dedicated `--bypass-ci "<reason>"`, which posts a distinct CI-bypass audit
comment to the PR before merging (bypassable-with-audit per
validation-severity.yaml). The two overrides are independent deliberate
acts: a merge blocked on both the approval gate and red CI needs both flags.

Per-reviewer override (DEC-050): in agent mode, `--bypass-reviewer <name>`
(repeatable, with a required `--bypass-reviewer-reason`; the bare
`--bypass-reason`, its deprecated alias from project-management 0.54.0, is
refused, naming the current flag) satisfies ONE named
required reviewer's slot as `satisfied-by-override` — a first-class state
DISTINCT from a fresh APPROVED — while every other required reviewer still
gates. It is a member of DEC-046's `--bypass` family (audited, reason-required),
NOT the whole-gate `--bypass` (which discards the entire approval gate);
combining the two is refused as incoherent, since the whole-gate bypass already
subsumes waiving one slot. The override is ephemeral and merge-time: evaluated
once against the currently-resolved set and current HEAD, never persisted for a
later run to read back. `satisfied-by-override` is a separate gate-checker
input, never a synthetic APPROVED verdict — so it never corrupts the DEC-028
verdict record or the ADR-042 read surface. A name not in the freshly-resolved
required set is a hard error; overriding every slot warns and points at
`--bypass`.

The gate resolves each required reviewer's standing ONCE into a `_Slot`, and
every surface that reports the outcome — the `passed_via` label, the refusal
listing, and the audit comment — reads those records rather than re-deriving
"was this slot overridden?" for itself. For a DEC whose purpose is an honest
override trail, that reporting is the feature: a reviewer with a genuine fresh
APPROVED that is ALSO named in `--bypass-reviewer` reads APPROVED (the override
was redundant) on all three, never `satisfied-by-override`.

Before merging it posts one audit comment per overridden reviewer: the canonical
DEC-049 audit line (the schema's `audit_comment_template`, `<!-- pkit-audit -->`
marker) plus additive prose recording who/which/why, the reviewer's state at
override time, and what the override did to the rest of the gate. Keyed per
(reviewer, reason, HEAD) for idempotency, so a re-run after new commits
re-audits against the current state (DEC-050 Decision 3) rather than reusing a
stale record.

Audit-comment idempotence (#902). Every audit comment this script posts closes
with a hidden `<!-- pkit-audit-key: <writer>:<digest> -->` line hashed from what
identifies the specific act — the reason and the PR head commit for `--bypass`
and `--bypass-ci`; the reviewer, the reason and HEAD for `--bypass-reviewer` —
so two distinct acts render two distinct bodies. A re-run skips a post only
when a comment on the subject has EXACTLY the body it is about to post AND was
posted, unedited, by the account `gh` posts as (GitHub's `viewerDidAuthor`) —
`_lib.comment.post_audit_once`, over `_lib.audit.own_audit_posted`. So a retry
of the same act posts nothing new, a distinct act posts its own record, and
neither a comment anyone else writes nor a same-account comment that merely
contains the key can suppress one. Every doubt resolves toward posting again.
For a gate override the comment is the only record: the engine journal has no
entry for it.

Phase D (DEC-027 mode resolution) wires the per-PR mode lookup that
chooses between this human-mode gate and DEC-028's agent-verdict gate.
v1 ships with the human-mode gate as the default.

Side-effects, in order (#878; the merge mechanic itself lives once in
`_lib.pr_merge`, shared with `merge-pr`):
  - Audit comments, all BEFORE the merge, so each justification survives a
    failed merge (DEC-014's bypassable-with-audit). In order: "Approved by
    bypass: <reason>" on the issue if `--bypass` is used; one
    per-reviewer-override comment per overridden reviewer on the PR if
    `--bypass-reviewer` is used (prose, verdict-grammar-distinct, DEC-050);
    the CI-bypass comment on the PR if `--bypass-ci` overrode a non-green CI
    gate. Each is keyed and posted at most once per act (above). A post that
    fails aborts the run before the merge (exit 2).
  - Only when the issue never reached Review (#1162) — a Task still In
    Progress, its PR opened without `review-work` — `move-issue.py --to
    review`, the last step before the merge. workflow.yaml declares no In
    Progress → Done for a Task; its move to done is Review → Done, the one the
    merge makes below, so the issue goes through Review in two declared moves
    rather than ending on a refused one. It runs before the merge because once
    the merge lands GitHub may close the issue at any moment, and a closed
    issue reads as done. The PR is open and ready here, which is what Review
    means, so the move holds if the merge fails; if the move itself fails, the
    run stops without merging.
  - `gh pr merge --squash --subject <PR title> --match-head-commit <head>` —
    pinned to the head the gate checked (the agent gate's own read, else the
    head this run started from), so a push since fails the merge rather than
    land unchecked commits; WITHOUT `--delete-branch`: that flag makes gh
    check out the default branch locally and delete the local head, and the
    whole `gh pr merge` exits non-zero when the working tree cannot do so
    (detached HEAD; the default branch checked out in another worktree) —
    after the remote merge has already landed.
  - Where the PR's base merges through a queue (#1011, `_lib.merge_queue`),
    the queue makes the merge: `gh pr merge <N> --auto --match-head-commit
    <head>` enqueues the PR, and the queue runs the base's required checks on
    the merge it is about to make and merges once they pass. The queue is
    read before any gate, so a run it would refuse stops before it posts or
    moves anything, and again just before the merge, so a queue switched on
    or a PR dropped meanwhile is seen. The queue is the only path then:
    `--admin` and `--bypass-ci` are refused, and so are a queue that does not
    squash, a repository whose squash-commit defaults are not the PR title and
    body, and a head the queue already dropped (`--force` enqueues it again).
    done-work prints the PR's place in the queue and waits for the merge — as
    long as the queue estimates plus a margin, at most 30 minutes, or
    `--wait-minutes`; every step below runs once the queue has merged it. When
    the wait ends first, or `--no-wait` returns at once, the issue stays in
    Review (exit 4); a later `done-work <N>` finds the PR merged and runs those
    steps. A push after the enqueue takes the PR out of the queue (exit 3).
    A direct merge counts only once GitHub reports the PR merged: on a base
    that requires a queue gh exits 0 having only enqueued, and such a PR is
    waited for like any queued one. When GitHub cannot be read after gh
    accepted the merge — or after a merge or an enqueue that got no answer
    back, which is never taken for a failed one — the run says so and exits
    4 with the issue in Review; a later `done-work <N>` finds the PR merged,
    or still open, and finishes.
  - Composes over `move-issue.py --to done --merged-pr <PR>` IMMEDIATELY
    after the merge, so no best-effort step can stand between the
    irreversible merge and the lifecycle transition. Naming the PR journals
    the move with the reason close-issue gives the other issues it closed.
    A failure is a warning naming the re-run, and the run exits 5 after
    cleanup.
  - Then composes over `close-issue.py <M> --mode pr-merge --pr <PR>` for
    every issue the merge closed, the primary first (#1086): each is closed
    as completed if the merge left it open (a base branch other than the
    default one, where GitHub does not auto-close), its state label is
    reconciled to done, and its closure cascade runs (DEC-006). A failure is
    a warning naming the re-run, and the run exits 6 after cleanup, unless
    the move to Done failed too.
    Where this clone set an instance id, that close-issue also releases each
    issue's instance ownership (DEC-035 point 4): done-work releases through
    it and writes no ownership marker itself.
  - Best-effort branch cleanup, after the transition and the closes: the
    head branch deleted on GitHub by the backbone (`pkit pull-request
    delete-branch <PR> --expect <the head that merged>`), only while its tip
    is the head that merged — a branch kept, with why, gone, or not known to
    be deleted is said in one line, naming the command that deletes it later
    where it was not deleted — then `git checkout <default_branch>`, `git
    pull --ff-only`, `git branch -D <branch>`, the last only when the branch
    on GitHub was deleted or is gone and everything on the local one merged.
    Each step warns with its reason and continues; none can fail the run.
  - `done-work` does NOT roll back the merge if a downstream step
    fails — merge irreversibility is the architectural constraint per
    DEC-026 failure semantics.

A PR already merged — the queue merged it after a run returned — has nothing
left to gate. A run that finds no open PR for the issue's branch, or no local
branch at all, looks for the merged PR that closes the issue (the branch's,
and the issue's own closing references) and runs only the steps after the
merge, the move ahead of the move to Done included, so any clone can complete
it whatever its local branch holds. It refuses only when the issue was
reopened after that merge: work since then needs a PR of its own.

The issue's branch is read as every verb that finds it by name reads it
(`_lib.issue_branch`, #1608): of several local branches matching
`<type>/<N>-<slug>`, the one with the issue's open PR. With several and none
open, the run looks for the merged PR from the issue's own closing references,
as with no branch, and refuses naming each branch when there is none. With
more than one open, or when gh does not say, it refuses before anything else.

Exit codes:
  0  merged + done
  1  membership refusal / approval, checkbox or CI gate fails / the clash
     guard refused an issue another instance owns; a queue the run may not go
     around or through
  2  usage error / gh failure, the PR's checks that could not be read among
     them; a run with no `--yes` and no terminal to ask at, or one held for a
     deferred build with no go-ahead on it, which merges nothing
  3  the merge failed, or was not seen made; the PR left the merge queue
     without merging; its head moved while the queue held it, and it was
     taken out, merged before it could be, or may still merge; or, called
     with a pinned head (`run(argv, pinned_head=…)`, as `land-work` calls
     it), the PR's head is not that one
  4  accepted, a re-run completes it: the PR is in the merge queue and has
     not been seen merged, or gh accepted the merge — or a merge or an
     enqueue got no answer back — and GitHub could not be read to confirm it
  5  merged, and the move to Done failed, or, completing a PR that had
     merged, the move ahead of it: running done-work again completes it, and
     any close that failed as well
  6  merged and the issue moved to Done, and the close of an issue the merge
     closed failed: running done-work again completes it
  7  held: the change clashes with a change ahead of it in line, so nothing
     was merged; run it again once that change lands (DEC-090 points 4 and 6)
  8  not tested: the test of the change on its base and the changes ahead of
     it could not be made, so nothing was merged (DEC-090 point 4)
  9  the change clashes a third time, after two merges of the base that each
     resolved a clash, so nothing was merged: ask the person (DEC-090 point 8)

Clashes between changes ([project-management:DEC-090-clashes-caught-before-review]):
before the merge, after the other gates, the change is tested again on its base and
the changes ahead of it in line (`_lib.clashes`), unless `clash_checks: false` turns
the checks off. A clash with the base refuses the merge (exit 1), naming the merge of
the base to make. `--bypass-clash "<reason>"` is a person's word: a held change goes
ahead of the one that holds it, and a change past a third clash goes on, each posted
on the PR as an audit comment. A dry run posts none. A change ahead that clashes and is
idle goes back to draft, with a comment, and the test runs again without it (DEC-092);
a dry run says which it would return.

A step after the merge never exits 1, 2 or 3, which end a run that runs no
step after a merge (#3207). The verbs it runs report a board that did not
answer, and their other failures, with those codes, so their code is not
passed on. 1 and 2 say that the run merged nothing. So does 3, save three
cases, each of which the output names:
  - the PR merged before it could be taken out of the queue, after its head
    moved, so that merge may hold commits nobody checked;
  - taking the PR out of the queue failed or gave no answer, so it may still
    merge;
  - a merge request was not seen made, and may still show: done-work run
    again reads the PR first and completes a merge that shows.

One exit code covers several ends — 0 is a merge, a dry run and a declined
prompt alike — and one end several codes: no authorisation is 0 for a
declined prompt and 2 for a run with no terminal to ask at. So a verb that
composes done-work (`land-work`, #1203) calls `run`, which returns how the
run ended (`DoneWorkRun`: merged, merged with a step after the merge owed,
queued, unconfirmed, declined, planned, head moved, refused — saying whether
running again unchanged can help — or unreadable), and decides on that. The
exit codes above are what `main` returns for each.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from ruamel.yaml import YAML

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import (
    approvals,
    axis_labels,
    bootstrap_gate,
    change_claims,
    claim_closes,
    clashes,
    comment_log,
    instance_claims,
    issue_branch,
    merge_queue,
    pr_merge,
    pr_review,
    session_guard,
    sync_switch,
    wait_gates,
)

# The position and transition-table readers move-issue and start-work use, so
# the move done-work makes ahead of the merge (#1162) and the move it leads to
# cannot disagree about where the issue is or what it may do.
from _lib import lifecycle_inference as infer
from _lib.agent_verdicts import (
    APPROVED,
    CHANGES_REQUESTED,
    PATH_LOCAL,
    PATH_REMOTE,
    Verdict,
    gate_candidates,
    gate_membership,
    gate_verdicts,
    pr_author,
)

# DEC-049's canonical audit-comment format + projection knob — the ONE
# definition (`_lib.audit`), shared with `move-issue`'s transition audit.
from _lib.audit import (
    audit_key,
    bypass_audit_key,
    render_audit_comment,
    render_ci_bypass_audit_body,
    short_sha,
)
from _lib.author_delta import author_delta, base_kept

# DEC-007's checkbox close-gate — the ONE implementation (`_lib.checkbox_gate`),
# shared with close-issue, merge-pr and the engine's gate-checkboxes-ticked
# predicate.
from _lib.checkbox_gate import refusal_message as _checkbox_refusal
from _lib.checkbox_gate import unticked_box_lines
from _lib.ci_checks import RequiredChecks, evaluate_ci_gate, read_required_checks

# The one fetch / scan / post-once wiring every audit writer shares (#902).
from _lib.comment import fetch_comments, post_audit_once
from _lib.criteria import checkbox_headings, tick_hints
from _lib.escaped_output import escaping
from _lib.gh import gh_get_issue, gh_run, load_adopter_config
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)
from _lib.placeholder_detection import (
    PHASE_TRANSITION,
    detect_placeholder_residuals,
)

# Where a PR's head is fetched from, where this clone lacks it, for the hold on a
# claimed deferred build (DEC-087 point 5).
from _lib.pr_head import pull_request_source

# The one wiring of the required reviewers and the freshness rule (#1195),
# shared with review-pr's skip and show-pr's stale marking.
from _lib.pr_review import REVIEW_VIEW_FIELDS, PrReview, resolve_pr_review
from _lib.pr_review import remote_baseline as remote_baseline_of

# The closing-reference reader `open-pr` and `validate-pr` use, so all three
# agree on which issues a PR closes (#1086).
from _lib.pr_validation import extract_closing_issues
from _lib.required_reviewers import (
    ERROR_CHANGED_FILES,
    ERROR_CLOSING_ISSUES,
    ERROR_COLLECTION,
    ERROR_NOT_CODE,
    ERROR_OPT_OUT,
    ERROR_RULED_ARTEFACTS,
    ERROR_TOO_MANY_CHANGED_FILES,
    NOT_CODE_PATH,
    Resolution,
)
from _lib.review_contributions import collect_contributions
from _lib.review_mode import resolve_mode
from _lib.review_opt_outs import OPT_OUT_PATH
from _lib.ruled_artefacts import ruled_altered
from _lib.structural_type import infer_structural_type
from _lib.verdict_freshness import FreshnessRule, head_sha


def _gh_get_issue(issue_number: int, config: dict) -> dict | None:
    """Fetch the issue's labels (review-mode resolution, DEC-027), body (the
    DEC-007 checkbox pre-flight), state and closing time (an issue already
    closed is not gated, #1086, nor closed again after a queued merge, #1011),
    and title and milestone (with the labels and state, where the issue is in
    its lifecycle and what it may move to, #1162) in one round-trip."""
    return gh_get_issue(
        issue_number,
        config,
        fields="title,labels,body,state,closedAt,milestone",
    )


# The whole-gate and CI-bypass audit comments' first-line kind markers. They
# say WHAT the comment is; they are NOT what makes a post idempotent — a fixed
# string recognised in anyone's comment let a second, distinct bypass find the
# first and record nothing, and let any commenter suppress the record (#902).
BYPASS_AUDIT_MARKER = "<!-- pkit-hook: done-work-bypass -->"
CI_BYPASS_AUDIT_MARKER = "<!-- pkit-hook: done-work-ci-bypass -->"

# The `_lib.audit.audit_key` writer names. Each audit comment closes with a key
# hashed from what identifies the specific act, so distinct acts render distinct
# bodies, and a re-run skips only when the exact body is already there, posted
# unedited by the account `gh` posts as (`_lib.comment.post_audit_once`):
#   * whole-gate bypass — the reason and the PR head commit;
#   * CI bypass         — the reason and the PR head commit;
#   * reviewer override — the reviewer, the reason and HEAD (DEC-050 D3/D4), so
#     a different reviewer, a different reason, or the same override after new
#     commits each posts its own audit, while re-running the identical override
#     on an unchanged HEAD is a no-op.
BYPASS_AUDIT_WRITER = "done-work-bypass"
CI_BYPASS_AUDIT_WRITER = "done-work-ci-bypass"
REVIEWER_OVERRIDE_AUDIT_WRITER = "done-work-reviewer-override"

# The first-class satisfaction state DEC-050 adds beside a fresh APPROVED. One
# spelling, used by every surface that reports a slot's status.
STATE_SATISFIED_BY_OVERRIDE = "satisfied-by-override"

# The spelling of --bypass-reviewer-reason that done-work took as an alias
# until project-management's next major, and now refuses (DEC-050 point 1).
RETIRED_REASON_FLAG = "--bypass-reason"

# The exit of a run whose merge was accepted and not yet seen merged (#1011):
# the merge queue holds the PR, or GitHub could not be read to confirm a merge
# gh accepted. A re-run completes it.
EXIT_ACCEPTED = 4

# The exits of a run whose merge GitHub reports made, with a step after it
# owed (#3207). The merge cannot be undone (DEC-026), and a re-run completes
# the step. The code names the first step that failed: the move to Done, or
# the close of an issue the merge closed. The verbs' own codes are not passed
# on, since 1, 2 and 3 end a run that runs no step after a merge. They say
# that the run merged nothing, but for the three exit 3s the module's
# docstring names, which can follow a merge.
EXIT_MERGED_MOVE_OWED = 5
EXIT_MERGED_CLOSE_OWED = 6
# The exits of a merge the test of clashes stops (DEC-090 points 4 and 8): held
# behind a change ahead, not tested, or a third clash. Nothing merged.
EXIT_HELD = 7
EXIT_UNTESTED = 8
EXIT_CLASHED_TWICE = 9


# ---- how a run ended, for a verb that composes done-work (#1203) ----------
#
# A composing verb decides on these kinds, never on the exit code, because one
# code covers several of them: 0 is a merge, a dry run and a declined prompt
# alike, and 3 a moved head and a PR the queue let go (ADR-061 point 7). The
# exit codes a direct run returns are unchanged.

#: GitHub reports the PR merged, and every step after the merge ran.
MERGED = "merged"
#: GitHub reports the PR merged, and a step after the merge failed: running
#: done-work again completes it.
FOLLOW_UP_OWED = "follow-up-owed"
#: The PR is in the merge queue and has not been seen merged.
QUEUED = "queued"
#: Whether the PR merged, or entered the queue, could not be read after a
#: merge request that may have been made.
UNCONFIRMED = "unconfirmed"
#: No authorisation to merge: the confirmation prompt was declined, or there
#: was no `--yes` and no terminal to ask at (#1760). Nothing was posted, moved
#: or merged.
DECLINED = "declined"
#: A dry run printed what it would do.
PLANNED = "planned"
#: The PR's head is not the one the run was handed, or it moved while the
#: merge queue held the PR: nothing merged, unless the queue merged the PR
#: before it could be taken out, and where taking it out failed or gave no
#: answer, the queue may merge it still. The reason says which.
HEAD_MOVED = "head-moved"
#: Nothing merged: a gate, the queue, GitHub or a step before the merge said
#: no — save a merge request that was not seen made, which may still show.
#: `DoneWorkRun.retry` tells whether running again unchanged can help.
REFUSED = "refused"
#: Nothing merged: what the run needed to read could not be read, or the run
#: could not start (no capability, an un-bootstrapped project). Where the
#: reading that failed is the one just before the merge, what the run posted
#: or moved ahead of it stands.
UNREADABLE = "unreadable"
#: Nothing merged: the change clashes with a change ahead of it in line, and
#: waits until that change lands (DEC-090 point 4).
HELD = "held"
#: Nothing merged: the test of clashes could not be made (DEC-090 point 4).
UNTESTED = "untested"
#: Nothing merged: a third clash, which asks the person (DEC-090 point 8).
CLASHED_TWICE = "clashed-twice"


@dataclass(frozen=True)
class DoneWorkRun:
    """How one done-work run ended (`run`), for a verb that composes it."""

    #: One of the kinds above.
    kind: str
    #: What a direct run exits with (`main`).
    exit_code: int
    #: The line done-work opened its report of this end with; empty for a
    #: merge and a plan.
    reason: str = ""
    #: For :data:`REFUSED`: running again unchanged can help — a request that
    #: failed, checks still running — where otherwise something must change.
    retry: bool = False


def _ended(
    kind: str, exit_code: int, message: str = "", *, reason: str = "", retry: bool = False
) -> DoneWorkRun:
    """End the run as `kind`: `message` is printed on standard error and its
    first line kept as the reason; `reason` is for a report printed already."""
    if message:
        print(message, file=sys.stderr)
    first = next((line.strip() for line in message.splitlines() if line.strip()), "")
    return DoneWorkRun(kind, exit_code, reason=first or reason, retry=retry)


def _reviewer_override_key(reviewer: str, reason: str, head: str) -> str:
    """The per-(reviewer, reason, HEAD) idempotency key for an override audit.

    The three key components are hashed into one digest (`_lib.audit.audit_key`)
    rather than interpolated, for two reasons:

      * **Well-formedness.** A hex digest cannot contain `-->`, so the marker
        stays a single HTML comment whatever the inputs are. The reviewer name
        comes from adopter config and the reason from the command line; a name
        containing `-->` would otherwise close the comment early and break every
        later idempotency match against it.
      * **Scope (DEC-050 Decision 3).** The override is evaluated against the
        currently-resolved set and *current HEAD*. Keying it to HEAD too
        means a re-run after new commits posts a FRESH audit carrying the
        freshly-computed state, instead of reusing a record made against a HEAD
        that no longer exists — which could leave the merge with an audit denying
        the block it waived. Re-running the identical override on an unchanged
        HEAD stays the intended no-op.

    The name and reason are stripped first, so cosmetic whitespace does not
    defeat the no-op. The digest is opaque by design: the reviewer, the reason
    and the state are all in the comment's readable prose below the marker. It
    is predictable, so it does not by itself stop suppression: what does is that
    only an own, unedited comment with the exact body counts
    (`_lib.audit.own_audit_posted`, #902).
    """
    return audit_key(REVIEWER_OVERRIDE_AUDIT_WRITER, reviewer.strip(), reason.strip(), head)


def _bypass_audit_key(writer: str, reason: str, head: str) -> str:
    """The idempotency key for a whole-gate or CI bypass (#902) — the shared
    `_lib.audit.bypass_audit_key`: the stripped reason and the PR head commit."""
    return bypass_audit_key(writer, reason, head)


@escaping
def main(argv: list[str] | None = None) -> int:
    """Run done-work on `argv` (default: the command line); its exit code."""
    return run(argv).exit_code


def run(
    argv: list[str] | None = None,
    *,
    pinned_head: str | None = None,
    merged_only: bool = False,
    branch_reading: issue_branch.Reading | None = None,
    switch: sync_switch.Hold | None = None,
    builds: claim_closes.Hold | None = None,
    again: str = "",
) -> DoneWorkRun:
    """Run done-work on `argv` (default: the command line), and say how it
    ended (`DoneWorkRun`) — for a verb that composes this one (`land-work`,
    #1203), which decides on that and never on the exit code.

    A composing verb hands it one of two things. `pinned_head` is the head of
    the open PR it waited for the checks on and had reviewed: the run lands
    that head or nothing, stopping before any gate when the PR's head is
    another and before anything is posted or merged when the head the agent
    gate judged is another (:data:`HEAD_MOVED`). `merged_only` says the verb
    found no open PR: the run only completes a PR that has merged, and is
    refused when it finds an open one, which the verb has not checked. Either
    way the PR lookups tell an answer of "none" from no answer, which ends the
    run :data:`UNREADABLE` before anything is changed. It may also hand over
    `branch_reading`, the issue's branch as it read it (`_lib.issue_branch`,
    #1608), so the run neither reads it again nor finds another, and `switch`,
    what it found of whether the change turns on the sync's switch
    (`_lib.sync_switch`), so the run does not read it from the host again, and
    `builds`, the deferred builds it found the closes held for and showed the
    person (`_lib.claim_closes`), so the run neither asks the backbone again nor
    shows them twice. `again` is the command a held merge names to run again, the
    verb's own, by default `pkit pm done-work <N>` (DEC-090 point 6).
    """
    if pinned_head is not None and not pinned_head:
        raise ValueError("pinned_head names no head: pass the PR head to land, or None")
    if pinned_head is not None and merged_only:
        raise ValueError("a pinned head lands an open PR; merged_only completes a merged one")
    composed = pinned_head is not None or merged_only
    parser = argparse.ArgumentParser(
        # No prefix abbreviation: a flag is taken only as spelled, so a shortened
        # flag never binds one the caller did not name in full.
        allow_abbrev=False,
        description=(
            "Squash-merge the PR for an issue + transition Review → Done. "
            "Per DEC-026 with the human-mode three-way OR approval gate."
        ),
    )
    parser.add_argument("issue_number", type=int)
    parser.add_argument(
        "--bypass",
        default=None,
        help=(
            "Bypass the approval gate with a reason. Writes an audit comment "
            "'Approved by bypass: <reason>' on the issue before merging. Does "
            "NOT clear the CI-status gate (#498) — a red or pending CI still "
            "refuses; override CI separately with --bypass-ci."
        ),
    )
    parser.add_argument(
        "--bypass-ci",
        default=None,
        help=(
            "Override the CI-status gate (#498) with a reason "
            "(bypassable-with-audit per validation-severity.yaml). Records a "
            "distinct CI-bypass audit comment on the PR before merging. "
            "Independent of --bypass: a merge blocked on both the approval "
            "gate and red CI needs both flags. Refused where the base merges "
            "through a queue, which waits for the required checks itself."
        ),
    )
    parser.add_argument(
        "--bypass-owner",
        default=None,
        metavar="REASON",
        help=(
            "Bypass the clash guard on an issue another instance owns "
            "(bypassable-with-audit per DEC-014, DEC-035 point 6). The guard leaves "
            "the merge and the moves after it alone (DEC-093 point 1), and refuses a "
            "run that posts another bypass's audit comment, and the move ahead of the "
            "merge: the reason is posted on the issue as an audit comment first. "
            "Independent of --bypass and --bypass-ci."
        ),
    )
    parser.add_argument(
        "--skip-checkbox-gate",
        action="store_true",
        help=(
            "Skip the DEC-007 checkbox close-gate. Discouraged; only use "
            "when you have just removed all open boxes by hand."
        ),
    )
    parser.add_argument(
        "--bypass-reviewer",
        action="append",
        default=None,
        metavar="NAME",
        help=(
            "Satisfy ONE required reviewer's slot on the agent-mode approval "
            "gate by audited override, leaving every other required reviewer "
            "gating (DEC-050). Repeatable to override several named reviewers. "
            "Distinct from the whole-gate --bypass, which discards the entire "
            "approval gate: this waives one named reviewer and keeps the rest "
            "(supplying both is refused as incoherent). Requires "
            "--bypass-reviewer-reason. A name not in the freshly-resolved "
            "required set is a hard error. Overriding every slot warns and "
            "steers you to --bypass (the one honest whole-gate audit). Posts a "
            "verdict-distinct audit comment recording who/which/why + the "
            "reviewer's state at override time, before merging."
        ),
    )
    parser.add_argument(
        "--bypass-reviewer-reason",
        default=None,
        metavar="REASON",
        help=(
            "The required reason paired with --bypass-reviewer (DEC-050). "
            "Applies to every reviewer named by --bypass-reviewer this "
            "invocation; recorded in each per-reviewer audit comment. Named for "
            "its flag rather than spelled --bypass-reason, because done-work "
            "carries three bypass-family flags and on move-issue/promote-issue "
            "--bypass-reason is the reason for the whole-gate --bypass."
        ),
    )
    # The retired spelling is parsed, with or without a value, only so that a
    # call passing it is refused naming the current flag, rather than told the
    # flag is unknown.
    parser.add_argument(
        RETIRED_REASON_FLAG,
        dest="retired_reason",
        nargs="?",
        const="",
        default=None,
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--admin",
        action="store_true",
        help=(
            "Pass --admin to `gh pr merge` (bypass branch protection). Refused "
            "where the base merges through a queue: it would merge around it."
        ),
    )
    pr_merge.add_queue_arguments(parser)
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help=f"Default: <repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/.",
    )
    parser.add_argument("--dry-run", action="store_true")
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
    parser.add_argument(
        "--yes",
        action="store_true",
        help=(
            "The authorisation to merge. Without it, done-work asks at a terminal, and "
            "off one it refuses (exit 2) once its gates have run, merging nothing. It does "
            "not cover a change that turns on `sync_board.adds_with_no_terminal`, which is "
            "merged only on the person's yes at a terminal (DEC-072 point 3)."
        ),
    )
    claim_closes.add_argument(parser)
    session_guard.add_override_argument(parser)
    args = parser.parse_args(argv)
    if branch_reading is not None and branch_reading.issue != args.issue_number:
        raise ValueError(
            f"branch_reading is #{branch_reading.issue}'s branch, not #{args.issue_number}'s"
        )
    if args.retired_reason is not None:
        return _ended(
            REFUSED,
            1,
            f"[refused] done-work no longer takes {RETIRED_REASON_FLAG}: give the reason "
            "for --bypass-reviewer as --bypass-reviewer-reason (DEC-050 point 1).",
        )

    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        return _ended(UNREADABLE, 2, f"error: {CAPABILITY_NAME} capability not found.")

    # Prerequisite gate (#747): refuse on an un-bootstrapped project rather
    # than operating on assumed defaults. See _lib/bootstrap_gate.py.
    if not bootstrap_gate.enforce("done-work", capability_root=capability_root):
        return _ended(UNREADABLE, 2, reason="the project is not bootstrapped (see above)")

    yaml_loader = YAML(typ="safe")
    config = load_adopter_config(capability_root)
    members = _read_members(capability_root, yaml_loader)
    invoker = resolve_invoker_identity(config=config)
    membership = check_membership(members, invoker)
    if not membership.allowed:
        return _ended(REFUSED, 1, membership.refusal_message)

    # Foreign-repo mutation guard (COR-039 / ADR-034) — gate before the PR
    # merge / state transition: target repo (cwd) vs session anchor. The
    # operator's confirmation here — the flag, or a yes at the prompt — goes
    # with every change this run hands on: the merge, to the backbone's own
    # guard, and the moves and closes it starts, to theirs; so a confirmed
    # landing is not refused, or asked about again, halfway. Nothing else is
    # confirmed for them.
    guard = session_guard.enforce(override=args.allow_foreign_repo)
    if not guard:
        return _ended(REFUSED, 1, reason="the foreign-repository guard refused (see above)")
    confirmed = session_guard.confirmed(guard)

    # The clash guard (DEC-035 point 6), before anything is posted or merged. The
    # merge and the moves after it are outside it, since the person's authorisation
    # decides the merge, and so is every step of a run land-work composes (DEC-093
    # point 1). It stays on what else this run posts, a bypass's audit comment, and
    # refuses it on an issue another instance owns unless a bypass of the guard
    # posts its reason. The move ahead of the merge outside land-work is guarded by
    # move-issue, handed the same reason. A seat is confirmed on its state issue
    # first (DEC-059 point 6).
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
        return _ended(
            REFUSED, 1, f"[refused] done-work #{args.issue_number}: {exc} Nothing was written."
        )
    if clone is not None and not composed and _posts_a_bypass(args):
        owner_guard = instance_claims.guard(
            args.issue_number,
            clone,
            config,
            verb="done-work",
            flag="--bypass-owner",
            bypass=args.bypass_owner,
            dry_run=args.dry_run,
        )
        if owner_guard.refused:
            return _ended(REFUSED, 1, owner_guard.line)
        instance_claims.say_guard(owner_guard)
    # Whose the issue is, where another instance owns it: the merge comment names
    # the clone that landed it (DEC-093 point 1). A dry run reads nothing for it.
    landed = None if clone is None or args.dry_run else _owned_elsewhere(args, clone, config)

    # The issue's local branch (#1608): of several, the one with its open PR. A
    # composing verb hands its reading on. With several and none open, the run
    # looks for a merged PR from the issue itself, as with no branch at all.
    reading = (
        branch_reading
        if branch_reading is not None
        else issue_branch.read(args.issue_number, config)
    )
    if reading.refusal and not reading.none_open:
        if reading.unread:
            return _ended(UNREADABLE, 2, f"error: {reading.refusal}")
        return _ended(REFUSED, 2, f"error: {reading.refusal}")
    branch = reading.branch
    if composed and branch is not None:
        # A composing verb decides on what this lookup finds, so "gh did not
        # answer" must not read as "no open PR" (#1203).
        lookup = _lookup_prs(branch, "open", _OPEN_PR_FIELDS, config)
        if lookup.problem:
            return _ended(
                UNREADABLE,
                2,
                f"error: whether {branch!r} has an open PR could not be read: "
                f"{lookup.problem}. Nothing was changed.",
            )
        pr = lookup.first
    else:
        pr = _find_pr_for_branch(branch, config) if branch is not None else None
    if pr is not None and merged_only:
        return _ended(
            REFUSED,
            1,
            f"error: PR #{pr.get('number')} for {branch!r} is open, and this run was asked "
            "only to complete a PR that has merged. Nothing was changed.",
            retry=True,
        )
    if pr is None or branch is None:
        # A merge queue may have merged the PR after an earlier run returned
        # (#1011): what follows the merge is all that is left to do. The PR is
        # found from the issue as well as from the branch, so a clone whose
        # branch is gone or stale completes it too.
        issue_merges = _read_issue_merges(args.issue_number, config)
        if composed and branch is not None:
            merged_lookup = _lookup_prs(branch, "merged", _MERGED_PR_FIELDS, config)
            if merged_lookup.problem:
                return _ended(
                    UNREADABLE,
                    2,
                    f"error: whether {branch!r} has a merged PR could not be read: "
                    f"{merged_lookup.problem}. Nothing was changed.",
                )
            branch_merged = merged_lookup.merged_last
        else:
            branch_merged = (
                _find_merged_pr_for_branch(branch, config) if branch is not None else None
            )
        merged_pr = _latest_merged([branch_merged, *issue_merges.prs])
        if merged_pr is not None:
            return _complete_merged_pr(
                args,
                merged_pr,
                issue_merges,
                capability_root=capability_root,
                yaml_loader=yaml_loader,
                config=config,
                confirmed=confirmed,
                landed=landed,
            )
        if composed and issue_merges.problem:
            return _ended(
                UNREADABLE,
                2,
                f"error: no open PR is left for #{args.issue_number}, and whether a merged PR "
                f"closes it could not be read: {issue_merges.problem}. Nothing was changed.",
            )
        if reading.none_open:
            merged = (
                f"whether a merged PR closes #{args.issue_number} could not be read: "
                f"{issue_merges.problem}"
                if issue_merges.problem
                else f"no merged PR closes #{args.issue_number}"
            )
            return _ended(REFUSED, 2, f"error: {merged}. {reading.refusal}")
        if branch is None:
            return _ended(
                REFUSED,
                2,
                f"error: no local branch matching `*/{args.issue_number}-*` found, and no "
                f"merged PR closes #{args.issue_number}.",
            )
        return _ended(
            REFUSED,
            2,
            f"error: no OPEN PR found for branch {branch!r}. Run `review-work` first.",
        )

    pr_number = pr.get("number")
    pr_title = pr.get("title") or ""
    if pr.get("isDraft"):
        return _ended(
            REFUSED,
            2,
            f"error: PR #{pr_number} is still draft. Run `review-work` "
            "to flip it ready before `done-work`.",
        )
    if pinned_head is not None and str(pr.get("headRefOid") or "") != pinned_head:
        return _ended(
            HEAD_MOVED,
            3,
            _head_not_pinned(
                args.issue_number, pr_number, str(pr.get("headRefOid") or ""), pinned_head
            ),
        )

    # Whether the base merges through a queue (#1011), read before any gate so
    # a run the queue would refuse stops before it posts or moves anything. It
    # is read again just before the merge (`pr_merge.land`).
    base = str(pr.get("baseRefName") or "") or "the base branch"
    try:
        queue = merge_queue.read(pr_number, config)
        queue_refusal = pr_merge.queue_refusal(
            queue,
            base=base,
            admin=args.admin,
            bypass_ci=bool(args.bypass_ci),
            force=args.force,
            config=config,
        )
    except merge_queue.Unreadable as exc:
        return _ended(
            UNREADABLE,
            2,
            _queue_unreadable(args.issue_number, f"cannot tell how {base} merges: {exc}"),
        )
    if queue_refusal:
        return _ended(REFUSED, 1, queue_refusal)

    # Resolve review mode per DEC-027 (issue labels read from the PR view above).
    issue = _gh_get_issue(args.issue_number, config)
    mode_resolution = resolve_mode(config, issue_labels=_label_names(issue))
    print(f"  mode: {mode_resolution.mode} ({mode_resolution.source})")

    # Per-reviewer override (DEC-050) — a --bypass-family member. Reason is
    # required and paired via --bypass-reviewer-reason (not inline). Names are
    # stripped so a stray shell-quoting space does not hard-error as an unknown
    # reviewer; blanks drop out entirely. Validate the pairing before any gate
    # work.
    override_reviewers = tuple(
        name for name in (raw.strip() for raw in (args.bypass_reviewer or ())) if name
    )
    override_reason = (args.bypass_reviewer_reason or "").strip()
    if override_reviewers and not override_reason:
        return _ended(
            REFUSED,
            1,
            "[refused] --bypass-reviewer requires "
            '--bypass-reviewer-reason "<reason>" (DEC-050: a per-reviewer '
            "override is audited, reason-required).",
        )
    if override_reason and not override_reviewers:
        print(
            "[warn] --bypass-reviewer-reason was supplied without "
            "--bypass-reviewer; a reason applies only to a per-reviewer "
            "override, so it is ignored.",
            file=sys.stderr,
        )
    if args.bypass and override_reviewers:
        # The two flags are incoherent together, so refuse rather than let one
        # silently swallow the other (which is what happened: the whole-gate
        # branch short-circuited, so the names were never validated and no
        # per-reviewer audit was posted — a typo'd name was silently accepted,
        # exactly the no-op DEC-050 Decision 5 forbids).
        #
        # Refusing, rather than validating-then-accepting-both: validating the
        # names requires RESOLVING the required set, and escaping an
        # unresolvable set is precisely what the whole-gate --bypass is for
        # (DEC-050 Decision 5). Validating under --bypass would make the
        # escape hatch itself refusable. Refusing costs nothing — the operator
        # re-runs with one flag — and leaves --bypass unconditional.
        return _ended(
            REFUSED,
            1,
            "[refused] --bypass and --bypass-reviewer cannot be combined.\n"
            "          --bypass discards the ENTIRE approval gate, which "
            "already subsumes waiving one reviewer's slot; --bypass-reviewer "
            "waives the named slot(s) and keeps the rest gating (DEC-050).\n"
            "          → Keep --bypass alone to discard the whole gate (one "
            "honest audit), or drop --bypass to waive only "
            f"{', '.join(override_reviewers)}.",
        )

    # Mode-conditional gate per DEC-026 + DEC-027 + DEC-028.
    if args.bypass:
        # --bypass overrides any mode; same audit-comment shape applies. It
        # cannot silently swallow a --bypass-reviewer: combining the two is
        # refused above, so reaching here means no per-reviewer override was
        # supplied and there is no slot left to satisfy.
        gate_result = _GateResult(passed=True, passed_via=f"--bypass: {args.bypass}")
    elif mode_resolution.mode == "human":
        # The per-reviewer override targets the agent-mode reviewer set; human
        # mode has no named required-reviewer set to override.
        if override_reviewers:
            return _ended(
                REFUSED,
                1,
                "[refused] --bypass-reviewer applies to the agent-mode "
                "reviewer gate, but this PR resolved to human mode "
                f"(source: {mode_resolution.source}).\n"
                '          → Use --bypass "<reason>" for a whole-gate override '
                "in human mode, or set the PR to agent mode.",
            )
        gate_result = _check_approval_gate(pr_number, pr, args.bypass, config)
    else:
        # agent mode — DEC-028 gate, with DEC-032's per-PR resolved set and
        # DEC-050's satisfied-by-override OR-branch.
        gate_result = _check_agent_gate(
            pr_number,
            pr,
            config,
            mode_resolution.source,
            capability_root,
            override_reviewers=override_reviewers,
            issue_number=args.issue_number,
        )

    for warning in gate_result.warnings:
        print(warning, file=sys.stderr)

    # A gate that read another head than the pinned one judged that head:
    # whether it passed or refused, it says nothing of the head to land.
    if pinned_head is not None and gate_result.head_oid and gate_result.head_oid != pinned_head:
        return _ended(
            HEAD_MOVED,
            3,
            _head_not_pinned(args.issue_number, pr_number, gate_result.head_oid, pinned_head),
        )
    if not gate_result.passed:
        return _ended(REFUSED, 1, gate_result.refusal_message)

    # Residual-placeholder check per DEC-031 — hard-reject at the merge gate.
    # Fetch the PR body (not fetched earlier; _find_pr_for_branch only
    # retrieves number/isDraft/headRefName).
    pr_body = _gh_get_pr_body(pr_number, config)
    if pr_body is not None:
        pr_placeholder_findings = _check_pr_placeholder(pr_body, pr_number, capability_root)
        hard_reject = [f for f in pr_placeholder_findings if f[0] == "hard-reject"]
        if hard_reject:
            return _ended(
                REFUSED,
                1,
                "\n".join(
                    [
                        f"[hard-reject] merge of PR #{pr_number} blocked: "
                        "PR body has not been authored (DEC-031).",
                        *(f"  [{sev}] {label}: {detail}" for sev, label, detail in hard_reject),
                        "  → Fill in the required sections of the PR body before merging.",
                    ]
                ),
            )

    # Every issue the PR closes (#1086): `Closes #N` closes each of them on
    # merge, so each is gated before it and closed + cascaded after it. The PR
    # body names them; when it cannot be read the set is unknown, which fails
    # closed like an unreadable issue body — unless the checkbox gate is
    # skipped, in which case only the primary is known to close.
    if pr_body is None:
        if not args.skip_checkbox_gate:
            return _ended(UNREADABLE, 1, _pr_body_unreadable_refusal(pr_number))
        print(
            f"[warn] PR #{pr_number}'s body could not be read, so any issue it "
            f"closes besides #{args.issue_number} is unknown and is not closed "
            "or cascaded here.",
            file=sys.stderr,
        )
    closing = _read_closing_issues(args.issue_number, issue, pr_body or "", config)
    print(f"  closes: {_issue_list(c.number for c in closing)}")

    # Checkbox close-gate (DEC-007, #734) and the state check, on each closing
    # issue in turn — the PR-merge closure path. Runs BEFORE the merge is
    # authorised: `Closes #N` auto-closes the issue *on* merge, so a check
    # afterwards gates nothing. Refuses at the first issue that fails, with the
    # refusal naming it and each unticked box. The primary's body was fetched
    # above, so it costs no extra round-trip.
    criteria_headings = _criteria_headings(capability_root, yaml_loader)
    for closing_issue in closing:
        if closing_issue.already_closed:
            print(
                f"  #{closing_issue.number}: already closed, skipped (not gated, not closed again)"
            )
            continue
        checkbox_gate = _check_checkbox_gate(
            closing_issue.number,
            closing_issue.issue,
            skip=args.skip_checkbox_gate,
            criteria_headings=criteria_headings,
        )
        if not checkbox_gate.passed:
            return _ended(REFUSED, 1, checkbox_gate.refusal_message)
        # Report the outcome even when it passes: a gate nobody can see run is
        # how this one went missing for as long as it did (#734).
        print(f"  checkbox-gate: {checkbox_gate.passed_via} (#{closing_issue.number})")
    to_close = [c.number for c in closing if not c.already_closed]

    # The hold on a completed close of an issue that claims a deferred build
    # (DEC-087 point 5): each point no artefact marks, at the head or at the
    # default branch's tip, waits for the person's go-ahead, asked for below.
    if builds is None:
        builds = _builds_held(closing, pr, pr_number, capability_root, config)

    # The waits gate (DEC-085 points 8 and 9), once the project turns the checks of
    # waits on: a hard reject, which no bypass clears, while a wait of a closing
    # Task's own is open, save one on an issue this PR closes, on a base its Task
    # does not name, where the change rests on unfinished work its Task waits on
    # none of, and, into the default branch, where it cites a record that branch
    # does not hold.
    waits_gate = wait_gates.change_gate(
        capability_root,
        config,
        phase=wait_gates.MERGE,
        pr=pr_number,
        base=str(pr.get("baseRefName") or ""),
        head=str(pr.get("headRefOid") or ""),
        head_branch=str(pr.get("headRefName") or ""),
        cross_repository=bool(pr.get("isCrossRepository")),
        closes=[c.number for c in closing],
    )
    for warning in waits_gate.warnings:
        print(f"  [warn] waits: {warning}", file=sys.stderr)
    if waits_gate.refusals:
        return _ended(
            REFUSED,
            1,
            wait_gates.refusal_lines(
                f"[refused] waits gate: PR #{pr_number} does not merge while what it rests on "
                "has not landed (DEC-085 points 8 and 9):",
                waits_gate.refusals,
            ),
        )
    if waits_gate.note is not None:
        print(waits_gate.note)

    # The claims gate (DEC-087 point 4), with no key: a hard reject, which no bypass
    # clears, where a merge into the default branch makes a deferred build owed that
    # no open issue it does not close claims.
    claims_gate = change_claims.gate(
        capability_root,
        config,
        pr=pr_number,
        base=str(pr.get("baseRefName") or ""),
        head=str(pr.get("headRefOid") or ""),
        head_branch=str(pr.get("headRefName") or ""),
        cross_repository=bool(pr.get("isCrossRepository")),
        closes=[c.number for c in closing],
    )
    for warning in claims_gate.warnings:
        print(f"  [warn] deferred builds: {warning}", file=sys.stderr)
    if claims_gate.refusals:
        return _ended(
            REFUSED,
            1,
            wait_gates.refusal_lines(
                f"[refused] claims gate: PR #{pr_number} does not merge while it makes a "
                "deferred build owed that no open issue claims (DEC-087 point 4):",
                claims_gate.refusals,
            ),
        )
    if claims_gate.note is not None:
        print(claims_gate.note)

    # The declared move the issue makes before the merge when it never reached
    # Review (#1162), so that the merge's own move to done is a declared one.
    lead_in = _lead_in_to_done(issue, capability_root, yaml_loader)

    # CI-status gate (#498). A satisfied approval gate is not evidence CI
    # passed — refuse to land a PR whose checks are red or still running. The
    # general `--bypass` (approval gate) does NOT clear this one: overriding a
    # flaky reviewer must never silently land a red CI (#498's whole point).
    # The CI gate is overridable only by the dedicated `--bypass-ci`, a
    # separate deliberate act, posting a distinct CI-bypass audit comment to
    # the PR before merging (bypassable-with-audit per validation-severity).
    # Checks that cannot be read are no answer, never an answer of no checks:
    # the gate refuses before anything is written, `--bypass-ci` or not (#1946).
    # No check reported is also what GitHub answers for a head just pushed,
    # before its checks started, so it passes only where the base requires
    # none, and is pending otherwise (#1965).
    rollup = _gh_get_status_rollup(pr_number, config)
    if rollup.problem:
        return _ended(UNREADABLE, 2, _ci_unreadable_refusal(pr_number, rollup.problem))
    required = (
        None if rollup.checks else _gh_get_required_checks(str(pr.get("baseRefName") or ""), config)
    )
    ci_gate = evaluate_ci_gate(list(rollup.checks), required)
    if not ci_gate.passing:
        if not args.bypass_ci:
            # Checks still running are a wait, which a re-run can outlast; a
            # failed check needs a change.
            cause = f"          {ci_gate.cause}.\n" if ci_gate.cause else ""
            return _ended(
                REFUSED,
                1,
                f"[refused] CI-status gate for PR #{pr_number}: checks are "
                "not all green.\n"
                f"          failing/pending: {', '.join(ci_gate.failing_checks)}\n"
                f"{cause}"
                "          → wait for the checks to pass, or override this CI "
                'gate explicitly with `--bypass-ci "<reason>"` (--bypass does '
                "not clear a red CI).",
                retry=not ci_gate.failed,
            )
        if not args.bypass_ci.strip():
            return _ended(REFUSED, 1, "[refused] --bypass-ci requires a non-empty reason.")
        print(
            "  ci-status: [bypass-ci] checks not green "
            f"({', '.join(ci_gate.failing_checks)}); reason: {args.bypass_ci.strip()}"
        )
    elif ci_gate.no_checks:
        print(f"  ci-status: green (no check reported, and {base} requires none)")
    else:
        print("  ci-status: green")

    # Last before the merge, the test of the change on its base and the changes
    # ahead of it in line, made again: a clash holds or stops the merge, and a test
    # that cannot be made stops it too (DEC-090 point 4).
    clash = _clash(args, pr, again, capability_root, config)
    if clash is not None:
        return clash

    print(f"done-work: #{args.issue_number}")
    print(f"  PR:      #{pr_number}")
    print(f"  gate:    {gate_result.passed_via}")
    if lead_in is not None:
        print(f"  lead-in: {lead_in.describe()}")
    if queue.has_queue:
        print(f"  queue:   {base} merges through a queue; PR #{pr_number} {queue.describe()}")

    # The head commit the whole-gate and CI bypasses are keyed on (#902): the
    # same bypass re-run on an unchanged head is a retry, after new commits it
    # is a new act that gets its own record.
    pr_head = str(pr.get("headRefOid") or "")

    if args.dry_run:
        lead_in_step = (
            f"move #{args.issue_number} to {lead_in.to_state}, " if lead_in is not None else ""
        )
        merge_step = (
            f"enqueue (--auto, pinned to {short_sha(gate_result.head_oid or pr_head)}; "
            "the queue squashes with the PR title and body) and "
            f"{pr_merge.wait_phrase(pr_merge.wait_seconds(args))}, then "
            if queue.has_queue
            else f"squash-merge --subject {pr_title!r}, "
        )
        print(
            f"(dry-run: would post bypass audit (if any), {lead_in_step}{merge_step}"
            f"call move-issue, close and cascade "
            f"{_issue_list(to_close) or 'no issue'} through close-issue, then "
            f"best-effort cleanup: delete remote branch {branch!r} while its tip is the "
            "head that merged, checkout main + pull, delete the local branch if everything "
            "on it merged.)"
        )
        return _ended(PLANNED, 0)

    # The merge is the person's to authorise (DEC-055 point 3): `--yes`, or a yes
    # at the prompt. Off a terminal with no `--yes` nobody is there to ask, and a
    # run that merged anyway would merge unasked, so it refuses (#1760).
    # The head named is the one the merge is pinned to, so a push after the
    # question fails the merge rather than land a head nobody named.
    merging = gate_result.head_oid or pr_head
    # A change that turns on the sync's switch is held until the person
    # authorises this merge themselves, at a terminal: an authorisation given up
    # front does not cover it, and the person is told what turning it on means
    # ([project-management:DEC-072-sync-gives-missing-cards] point 3).
    if switch is None:
        switch = _switch_hold(merging, str(pr.get("baseRefName") or ""), capability_root, config)
    if switch.held:
        if args.yes or not sys.stdin.isatty():
            named = f"PR #{pr_number} at {short_sha(merging)}"
            refusal = switch.refusal(named, f"pkit pm done-work {args.issue_number}")
            return _ended(DECLINED, 2, refusal)
        print(switch.said())
    # A deferred build a close is held for goes ahead only on the person's word
    # once shown it: each point named with `--close-unmarked`, or a yes at the
    # prompt below, which names them. A `--yes` without it was given before the
    # hold was shown (DEC-087 point 5).
    unmarked = builds.uncovered(args.close_unmarked)
    if unmarked.held and (args.yes or not sys.stdin.isatty()):
        closes = _issue_list(to_close)
        refusal = unmarked.refusal(
            f"merging PR #{pr_number}, which closes {closes} as completed,",
            f"pkit pm done-work {args.issue_number} --yes",
        )
        return _ended(DECLINED, 2, refusal)
    if not args.yes:
        if not sys.stdin.isatty():
            return _ended(DECLINED, 2, _no_authorisation(args.issue_number, pr_number, merging))
        named = f"PR #{pr_number} at {short_sha(merging)}"
        question = (
            f"Enqueue {named} + close once merged?"
            if queue.has_queue
            else f"Squash-merge {named} + close?"
        )
        if unmarked.held:
            question = f"{question[:-1]}, though nothing shows {', '.join(unmarked.points)} built?"
        reply = input(f"{question} [y/N] ").strip().lower()
        if reply not in ("y", "yes"):
            return _ended(DECLINED, 0, "aborted.")

    # Post bypass audit comment if applicable.
    if args.bypass:
        if not _post_bypass_audit_idempotent(args.issue_number, args.bypass, config, head=pr_head):
            return _ended(
                REFUSED,
                2,
                "[warn] could not post bypass audit comment; aborting before merge.",
                retry=True,
            )

    # Post per-reviewer-override audit comment(s) before the merge (DEC-050).
    # Prose, verdict-grammar-distinct, keyed per (reviewer, reason, HEAD) so a
    # re-run of the same override on an unchanged HEAD is a no-op while a
    # different reviewer / reason / HEAD posts anew. The trail lands before the
    # merge so it survives a partial failure (mirroring the CI-bypass audit).
    if gate_result.override_audits:
        # One comment fetch for all of them: each audit looks for its own
        # distinct body, so a list read before the first post is still correct
        # for the last.
        pr_comments = fetch_comments("pr", pr_number, config, run=gh_run)
        for audit in gate_result.override_audits:
            if not _post_reviewer_override_audit(
                pr_number,
                audit,
                override_reason,
                config,
                capability_root=capability_root,
                comments=pr_comments,
            ):
                return _ended(
                    REFUSED,
                    2,
                    "[warn] could not post reviewer-override audit comment; aborting before merge.",
                    retry=True,
                )

    # When --bypass-ci overrode a red/pending CI gate, record that explicitly
    # on the PR (bypassable-with-audit; the comment lands before the merge so
    # the trail survives a partial failure).
    if args.bypass_ci and not ci_gate.passing:
        if not _post_ci_bypass_audit(
            pr_number,
            args.bypass_ci.strip(),
            ci_gate.failing_checks,
            config,
            head=pr_head,
        ):
            return _ended(
                REFUSED,
                2,
                "[warn] could not post CI-bypass audit comment; aborting before merge.",
                retry=True,
            )

    # The lead-in move (#1162), last before the merge, so only the merge stands
    # between it and the move to done. It is made before the merge rather than
    # after it: once the merge lands GitHub may close the issue at any moment,
    # and a closed issue reads as done, from which there is no move to review.
    # A failure stops the run here, while nothing irreversible has happened.
    if lead_in is not None:
        lead_in_rc = _invoke_move_issue(
            args.issue_number,
            lead_in.to_state,
            args.capability_root,
            confirmed=confirmed,
            # Under land-work the whole run is outside the clash guard; on its own
            # the move ahead of the merge stays under it (DEC-093 point 1).
            for_merge=pr_number if composed else None,
            **_owner_bypass(args),
        )
        if lead_in_rc != 0:
            return _ended(
                REFUSED,
                lead_in_rc,
                f"error: move-issue exited {lead_in_rc} moving "
                f"#{args.issue_number} {lead_in.from_state} → {lead_in.to_state} "
                f"ahead of the merge, so PR #{pr_number} was NOT merged. Fix "
                "what move-issue reported, then re-run `done-work "
                f"{args.issue_number}`.",
            )

    # The merge — or, where the base merges through a queue (#1011), the
    # enqueue and the wait for the queue's merge. `pr_merge.land` is the one
    # landing `merge-pr` also makes: it reads the queue again just before the
    # decision, pins the merge to the head the gate checked — the agent gate's
    # own read, else the head this run started from — so a push since lands
    # nothing unchecked, and squash-merges with the PR title as the subject
    # where there is no queue (DEC-013; fixes #33). What follows the merge runs
    # only once GitHub reports the PR merged.
    landing = pr_merge.land(
        pr_merge.MergeRequest(
            pr_number=pr_number,
            pr_title=pr_title,
            head_oid=gate_result.head_oid or pr_head,
            base=base,
            admin=args.admin,
            bypass_ci=bool(args.bypass_ci),
            force=args.force,
            wait_seconds=pr_merge.wait_seconds(args),
            guard_passed=session_guard.how_passed(guard),
            allow_foreign_repo=confirmed,
        ),
        config,
    )
    if landing.outcome != pr_merge.MERGED:
        return _not_merged(args.issue_number, pr_number, base, landing)
    return _after_merge(
        args,
        pr_number=pr_number,
        to_close=to_close,
        branch=branch,
        cross=bool(pr.get("isCrossRepository")),
        merged_head=_merged_head(landing, gate_result.head_oid or pr_head),
        config=config,
        confirmed=confirmed,
        went_ahead=builds.points,
        landed=landed,
    )


def _after_merge(
    args: argparse.Namespace,
    *,
    pr_number: int,
    to_close: list[int],
    branch: str,
    cross: bool,
    merged_head: str,
    config: dict,
    confirmed: bool,
    went_ahead: tuple[str, ...] = (),
    landed: _Landed | None = None,
) -> DoneWorkRun:
    """Everything that follows the merge: issue N to Done, each issue the
    merge closed closed and cascaded, the merge comment where another instance
    owned issue N (`landed`), then the best-effort branch cleanup.

    The merge is durable by now, so nothing here rolls it back: a failed step
    warns with the command that finishes it, and the run ends after the
    cleanup (:data:`FOLLOW_UP_OWED`), exiting with the code that names the
    first step that failed (:data:`EXIT_MERGED_MOVE_OWED`,
    :data:`EXIT_MERGED_CLOSE_OWED`). `branch` is the PR's head branch and
    `merged_head` the head it merged at: the branch on GitHub is deleted only
    while its tip is that head, the local branch only when the one on GitHub
    was deleted or is gone and nothing on it is missing from the merge.
    `confirmed` is the operator's confirmation of a change in another
    repository, which the moves and closes are handed (:func:`_run_sibling`),
    and the backbone's deletion of the branch. `went_ahead` names each deferred
    build the person went ahead on before the merge, handed to each close, so a
    close of an issue the merge left open does not hold it again (DEC-087 point
    5).
    """
    # The first step that failed, as its warning says it.
    owed = ""
    # Compose over move-issue for the state transition + cascade — FIRST,
    # before any branch cleanup. The merge is irreversible and GitHub's
    # `Closes #N` has already closed the issue, so a best-effort step failing
    # ahead of this call would strand the pm state at Review (#878). The merged
    # PR is named, so the move is journaled with the reason close-issue gives the
    # other issues it closed (#1296).
    # The move is the merge's, so it is outside the clash guard (DEC-093 point 1).
    move_rc = _invoke_move_issue(
        args.issue_number,
        "done",
        args.capability_root,
        confirmed=confirmed,
        merged_pr=pr_number,
        for_merge=pr_number,
    )
    if move_rc != 0:
        owed = (
            f"[warn] PR merged but move-issue exited {move_rc}. The merge is "
            f"durable; re-run `move-issue {args.issue_number} --to done` to complete "
            "the lifecycle transition."
        )
        print(owed, file=sys.stderr)

    # Close every issue the merge closed as completed and run its closure
    # cascade (#1086), still ahead of the best-effort cleanup. `close-issue`'s
    # pr-merge close through this PR is the one implementation: it closes an
    # issue the merge left open (a non-default base, where GitHub does not
    # auto-close), reconciles the state label, and walks the parents (DEC-006).
    close_failed = False
    for number in to_close:
        rc = _invoke_close_issue(
            number,
            pr_number,
            args.capability_root,
            skip_checkbox_gate=args.skip_checkbox_gate,
            confirmed=confirmed,
            went_ahead=went_ahead,
        )
        if rc != 0:
            warning = (
                f"[warn] PR merged but close-issue exited {rc} for #{number}. "
                "The merge is durable; re-run `close-issue "
                f"{number} --mode pr-merge --pr {pr_number}` to close and "
                "cascade it."
            )
            print(warning, file=sys.stderr)
            owed = owed or warning
            close_failed = True

    # The issue another instance owned says who landed it, since the clash guard did
    # not refuse the merge (DEC-093 point 1). A comment that cannot be posted is a
    # warning: the merge and the moves stand, and nothing waits on it.
    if landed is not None and not instance_claims.post_merge_comment(
        args.issue_number, pr_number, landed.owner, landed.clone, config
    ):
        print(
            f"[warn] ownership: the merge comment on #{args.issue_number}, naming "
            f"{instance_claims.landed_from(landed.clone)} as the one that landed it, could "
            "not be posted.",
            file=sys.stderr,
        )

    # Branch cleanup — never fatal, after the steps above. The head branch on
    # GitHub is the backbone's to delete, only while its tip is the head that
    # merged. The local steps switch only a clone on the head branch with a
    # clean working tree, fast-forward a clean one on the default branch, and
    # leave any other where it is (#2183). They warn and continue when the
    # switch fails (the default branch held by another worktree).
    remote = pr_merge.delete_branch(pr_number, merged_head, config, allow_foreign_repo=confirmed)
    pr_merge.cleanup_local(
        branch, config, cross_repository=cross, merged_head=merged_head, remote=remote
    )
    pr_merge.clone_cleanup()

    if move_rc != 0:
        return _ended(FOLLOW_UP_OWED, EXIT_MERGED_MOVE_OWED, reason=owed)
    if close_failed:
        return _ended(FOLLOW_UP_OWED, EXIT_MERGED_CLOSE_OWED, reason=owed)
    also = _issue_list(n for n in to_close if n != args.issue_number)
    print(
        f"\n[ok] merged + closed #{args.issue_number}" + (f" (also closed: {also})" if also else "")
    )
    return _ended(MERGED, 0)


# ---- merging through a queue (#1011) -----------------------------------


def _clash(
    args: argparse.Namespace, pr: dict, again: str, capability_root: Path, config: dict
) -> DoneWorkRun | None:
    """The test of clashes before the merge (DEC-090 point 4): how the run ends where
    it stops the merge, None where the merge goes on. A dry run posts no bypass."""
    asked = clashes.Asked(
        pr,
        clashes.MERGE,
        again or f"pkit pm done-work {args.issue_number}",
        None if args.dry_run else args.bypass_clash,
        dry_run=bool(args.dry_run),
    )
    if args.dry_run and args.bypass_clash:
        print(f"  (dry-run: {clashes.FLAG} would be posted where a clash needs it)")
    outcome = clashes.check(asked, capability_root, config)
    message = "\n".join(outcome.lines)
    if outcome.kind == clashes.HELD:
        return _ended(HELD, EXIT_HELD, message)
    if outcome.kind == clashes.UNTESTED:
        return _ended(UNTESTED, EXIT_UNTESTED, message)
    if outcome.kind == clashes.ASK:
        return _ended(CLASHED_TWICE, EXIT_CLASHED_TWICE, message)
    if outcome.kind == clashes.BASE:
        return _ended(REFUSED, 1, message)
    for line in outcome.lines:
        print(f"  {line}")
    return None


def _queue_unreadable(issue_number: int, reason: str) -> str:
    return (
        f"error: {reason}. Nothing was merged; re-run `done-work {issue_number}` once `gh` answers."
    )


def _head_not_pinned(issue_number: int, pr_number: object, head: str, pinned_head: str) -> str:
    """The refusal when the PR's head is not the one the run was asked to land
    (`run`'s `pinned_head`)."""
    return (
        f"error: PR #{pr_number}'s head is {short_sha(head)}, not "
        f"{short_sha(pinned_head)}, the head this run was asked to land: its checks "
        f"and review were for that head. Nothing was posted or merged, and "
        f"#{issue_number} stays where it is."
    )


def _switch_hold(head: str, base: str, capability_root: Path, config: dict) -> sync_switch.Hold:
    """Whether merging ``head`` into ``base`` turns on the sync's switch, read
    from the host, which holds both whether or not this clone does."""
    return sync_switch.on_host(head, base, capability_root, config)


def _no_authorisation(issue_number: int, pr_number: object, head: str) -> str:
    """The refusal of a run with no `--yes` and no terminal to ask at (#1760): the
    merge is the person's to authorise (DEC-055 point 3), so it is never guessed."""
    return (
        f"error: no authorisation to merge PR #{pr_number} at {short_sha(head)}. This run "
        "has no --yes, and no terminal to ask at. Nothing was posted, moved or merged, "
        f"and #{issue_number} stays where it is. Show the person what the PR changes, "
        f"and merge it on their authorisation with `done-work {issue_number} --yes`. "
        f"`land-work {issue_number}`, run without --yes, stops on a `ready:` line that "
        "names the head to authorise."
    )


def _not_merged(
    issue_number: int, pr_number: int, base: str, landing: pr_merge.Landing
) -> DoneWorkRun:
    """Report a landing that did not end merged, and how the run ended.

    Accepted (exit 4) are a PR the queue was handed, and a merge GitHub could
    not then confirm — one gh accepted, or a merge or an enqueue that got no
    answer back: a later run finds the PR merged, or still open, and
    finishes. Everything else runs nothing after a merge and leaves the issue
    where it is. It merged nothing, but for three ends of exit 3, each of
    whose messages says so: the queue merged the PR before it could be taken
    out, taking it out failed or gave no answer, and a merge request was not
    seen made.
    """
    reading = landing.reading
    if landing.outcome == pr_merge.STILL_QUEUED:
        if landing.message:
            print(f"[warn] {landing.message}", file=sys.stderr)
        note = _still_queued_note(issue_number, pr_number, base, reading)
        print(note)
        return _ended(QUEUED, EXIT_ACCEPTED, reason=note.strip().splitlines()[0])
    if landing.outcome == pr_merge.UNCONFIRMED:
        print(
            f"\n[unconfirmed] {landing.message}. Nothing after the merge has run, and "
            f"#{issue_number} stays in Review. Run `done-work {issue_number}` again once "
            f"GitHub answers: if the PR merged, it moves #{issue_number} to Done, closes and "
            "cascades the issues the PR closes, and cleans up the branch; if it did not, it "
            "merges it on the authorisation that run is given (--yes, or a yes at a "
            "terminal)."
        )
        return _ended(UNCONFIRMED, EXIT_ACCEPTED, reason=f"[unconfirmed] {landing.message}")
    if landing.outcome == pr_merge.REFUSED:
        return _ended(REFUSED, 1, landing.message)
    if landing.outcome == pr_merge.UNREADABLE:
        return _ended(UNREADABLE, 2, _queue_unreadable(issue_number, landing.message))
    if landing.outcome == pr_merge.HEAD_MOVED:
        return _ended(
            HEAD_MOVED,
            3,
            f"error: {landing.message} #{issue_number} stays in Review; once the new "
            f"commits have been reviewed, re-run `done-work {issue_number}`.",
        )
    if landing.outcome == pr_merge.FAILED and landing.requested:
        # The backbone's two readings did not see the request made, and said
        # so (`pr_merge`); the service may still apply it.
        return _ended(
            REFUSED,
            3,
            reason=f"the merge request for PR #{pr_number} was not seen made (the backbone's "
            f"reason is above), and may still show; run `done-work {issue_number}` again: it "
            "reads the PR first, and completes it if it has merged",
            retry=True,
        )
    if landing.outcome == pr_merge.FAILED:
        # gh's reason is printed already (`pr_merge`); whether a push since is
        # what made it fail is for the caller to read.
        return _ended(
            REFUSED,
            3,
            reason=f"the merge request for PR #{pr_number} did not go through (gh's reason "
            "is above); nothing merged",
            retry=True,
        )
    if landing.outcome == pr_merge.LEFT:
        where = f" ({reading.describe()})" if reading is not None else ""
        if reading is None or reading.has_queue or reading.ever_queued:
            what = (
                f"PR #{pr_number} left the merge queue for {base} without merging, as far "
                f"as the queue reports{where}: its checks may have failed on the merge it "
                "was about to make, or the PR no longer merged cleanly onto what merged "
                "ahead of it"
            )
        else:
            what = f"PR #{pr_number} has not merged, as far as GitHub reports{where}"
        return _ended(
            REFUSED,
            3,
            f"error: {what}. Nothing after the merge ran and #{issue_number} stays in "
            f"Review; look at the PR, fix the branch if it needs it, then re-run "
            f"`done-work {issue_number}`.",
        )
    return _ended(REFUSED, 3, reason=f"PR #{pr_number} did not merge ({landing.outcome})")


def _merged_head(landing: pr_merge.Landing, gated_head: str) -> str:
    """The head the PR merged at, as GitHub reports it, else the one gated."""
    if landing.reading is not None and landing.reading.head_oid:
        return landing.reading.head_oid
    return gated_head


def _still_queued_note(
    issue_number: int,
    pr_number: int,
    base: str,
    reading: merge_queue.Reading | None,
) -> str:
    if reading is None:
        stands = (
            f"was handed to the merge queue for {base}, and whether it has merged since "
            "could not be read"
        )
    else:
        stands = f"is in the merge queue for {base} ({reading.describe()}) and has not merged yet"
    return (
        f"\n[queued] PR #{pr_number} {stands}; #{issue_number} stays in Review until it "
        f"merges. Run `done-work {issue_number}` again once it has merged: it moves "
        f"#{issue_number} to Done, closes and cascades the issues the PR closes, and cleans "
        "up the branch."
    )


# The PRs that close an issue, as GitHub links them, and when the issue was
# last reopened — one read for a run that finds no open PR (#1011), or no local
# branch to find one through (#3795).
_ISSUE_MERGES_QUERY = """\
query($owner: String!, $repo: String!, $number: Int!) {
  repository(owner: $owner, name: $repo) {
    issue(number: $number) {
      closedByPullRequestsReferences(first: 25, includeClosedPrs: true) {
        nodes {
          number state mergedAt headRefName headRefOid isCrossRepository baseRefName body
        }
      }
      timelineItems(itemTypes: [REOPENED_EVENT], last: 1) {
        nodes { ... on ReopenedEvent { createdAt } }
      }
    }
  }
}
"""


@dataclass(frozen=True)
class _IssueMerges:
    """What an issue says about the PRs that closed it (#1011)."""

    #: The merged PRs GitHub links to the issue as closing it — those whose
    #: base is the default branch; a PR into another base is found from the
    #: branch instead.
    prs: list[dict]
    #: When the issue was last reopened; empty when it never was.
    reopened_at: str = ""
    #: Why the issue could not be read; empty when it was.
    problem: str = ""
    #: The open PRs GitHub links to the issue as closing it, with the same
    #: limit as `prs`: what `land-work` finds with no local branch (#3795).
    open_prs: list[dict] = field(default_factory=list)


def _read_issue_merges(issue_number: int, config: dict) -> _IssueMerges:
    """The merged and the open PRs that close the issue, and when it was last reopened."""
    try:
        proc = gh_run(
            [
                "gh",
                "api",
                "graphql",
                "-f",
                f"query={_ISSUE_MERGES_QUERY}",
                "-F",
                "owner={owner}",
                "-F",
                "repo={repo}",
                "-F",
                f"number={issue_number}",
            ],
            config,
            check=False,
        )
    except FileNotFoundError:
        return _IssueMerges([], problem="`gh` not on PATH")
    try:
        payload = json.loads(proc.stdout or "null")
    except ValueError:
        payload = None
    issue = _dig(payload, "data", "repository", "issue")
    if proc.returncode != 0 or not isinstance(issue, dict):
        reason = proc.stderr.strip() or f"gh answered no issue #{issue_number}"
        return _IssueMerges([], problem=reason)
    nodes = _dig(issue, "closedByPullRequestsReferences", "nodes")
    linked = [
        pr
        for pr in (nodes if isinstance(nodes, list) else [])
        if isinstance(pr, dict) and pr.get("number")
    ]
    reopened = _dig(issue, "timelineItems", "nodes")
    last = reopened[-1] if isinstance(reopened, list) and reopened else None
    return _IssueMerges(
        [pr for pr in linked if pr.get("state") == "MERGED"],
        reopened_at=str(_dig(last, "createdAt") or ""),
        open_prs=[pr for pr in linked if pr.get("state") == "OPEN"],
    )


def _dig(value: object, *keys: str) -> object:
    """`value[k1][k2]…`, or None where any step is not a mapping holding the key."""
    for key in keys:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def _latest_merged(candidates: list[dict | None]) -> dict | None:
    """The PR among `candidates` that merged last, or None."""
    merged = [
        pr for pr in candidates if isinstance(pr, dict) and pr.get("number") and pr.get("mergedAt")
    ]
    return max(merged, key=lambda pr: str(pr.get("mergedAt")), default=None)


def _complete_merged_pr(
    args: argparse.Namespace,
    merged_pr: dict,
    issue_merges: _IssueMerges,
    *,
    capability_root: Path,
    yaml_loader: YAML,
    config: dict,
    confirmed: bool,
    landed: _Landed | None = None,
) -> DoneWorkRun:
    """What follows the merge, for a PR already merged (#1011).

    The queue merged it after the run that enqueued it returned, so every gate
    ran then and only the steps after the merge are left: the move ahead of
    the move to Done when the issue still needs it (#1162), the move to Done,
    the close and cascade, and the clean-up of the PR's head branch. They key
    on the PR — the head it merged at and the issues it closes — and not on
    this clone's branch, so any clone completes it: the local branch is
    deleted only when nothing on it is missing from the merge.

    It is the issue's merge only while the issue has not been reopened since:
    work after a reopen needs a PR of its own, and closing the issue through
    the old merge would be wrong. When that cannot be read, nothing is done.

    The issues to close are those the PR body names that were not closed
    before the merge — GitHub closes the rest as it merges, and close-issue's
    pr-merge close reconciles and cascades them either way. `confirmed` as for
    :func:`_after_merge`.
    """
    pr_number = int(merged_pr["number"])
    merged_at = str(merged_pr.get("mergedAt") or "")
    issue_number = args.issue_number
    if issue_merges.problem:
        return _ended(
            UNREADABLE,
            2,
            f"error: no OPEN PR is left for #{issue_number} and PR #{pr_number} merged at "
            f"{merged_at}, but whether #{issue_number} was reopened since cannot be read: "
            f"{issue_merges.problem}. Nothing was changed; re-run `done-work "
            f"{issue_number}` once `gh` answers.",
        )
    if issue_merges.reopened_at > merged_at:
        return _ended(
            REFUSED,
            2,
            f"error: no OPEN PR is left for #{issue_number}. PR #{pr_number} merged at "
            f"{merged_at}, but #{issue_number} was reopened at {issue_merges.reopened_at}, "
            "after it: work since that merge needs a PR of its own (`review-work`). If "
            f"the merge is what you are completing, run `close-issue {issue_number} "
            f"--mode pr-merge --pr {pr_number}`.",
        )

    issue = _gh_get_issue(issue_number, config)
    closing = _read_closing_issues(
        issue_number,
        issue,
        str(merged_pr.get("body") or ""),
        config,
    )
    to_close = [c.number for c in closing if not c.closed_before(merged_at)]
    lead_in = _lead_in_to_done(issue, capability_root, yaml_loader)
    print(f"done-work: #{issue_number}")
    print(f"  PR:      #{pr_number}, merged at {merged_at}; completing what follows the merge")
    print(f"  closes:  {_issue_list(to_close) or 'no issue'}")
    if lead_in is not None:
        print(
            f"  lead-in: {lead_in.from_state} → {lead_in.to_state}, then "
            f"{lead_in.to_state} → {DONE_STATE}"
        )

    head_branch = str(merged_pr.get("headRefName") or "")
    if args.dry_run:
        lead_in_step = f"move #{issue_number} to {lead_in.to_state}, " if lead_in else ""
        print(
            f"(dry-run: would {lead_in_step}call move-issue, close and cascade "
            f"{_issue_list(to_close) or 'no issue'} through close-issue, then "
            f"best-effort cleanup: delete remote branch {head_branch!r} while its tip is the "
            "head that merged, checkout main + pull, delete the local branch if everything "
            "on it merged.)"
        )
        return _ended(PLANNED, 0)
    if not args.yes and sys.stdin.isatty():
        reply = input("Close + clean up? [y/N] ").strip().lower()
        if reply not in ("y", "yes"):
            return _ended(DECLINED, 0, "aborted.")
    if lead_in is not None:
        # After the merge, the move is the merge's, outside the clash guard (DEC-093
        # point 1).
        lead_in_rc = _invoke_move_issue(
            issue_number,
            lead_in.to_state,
            args.capability_root,
            confirmed=confirmed,
            for_merge=pr_number,
        )
        if lead_in_rc != 0:
            # The move ahead of the move to Done: that move is owed, as
            # after a failed move to Done.
            return _ended(
                FOLLOW_UP_OWED,
                EXIT_MERGED_MOVE_OWED,
                f"error: move-issue exited {lead_in_rc} moving #{issue_number} "
                f"{lead_in.from_state} → {lead_in.to_state}. PR #{pr_number} has merged; "
                f"fix what move-issue reported, then re-run `done-work {issue_number}`.",
            )
    return _after_merge(
        args,
        pr_number=pr_number,
        to_close=to_close,
        branch=head_branch,
        cross=bool(merged_pr.get("isCrossRepository")),
        merged_head=str(merged_pr.get("headRefOid") or ""),
        config=config,
        confirmed=confirmed,
        landed=landed,
    )


# ---- approval gate ---------------------------------------------------


class _GateResult:
    def __init__(
        self,
        passed: bool,
        passed_via: str = "",
        refusal_message: str = "",
        override_audits: list[_OverrideAudit] | None = None,
        warnings: list[str] | None = None,
        head_oid: str = "",
    ):
        self.passed = passed
        self.passed_via = passed_via
        self.refusal_message = refusal_message
        # Per-reviewer-override audit records the caller posts before merging
        # (DEC-050) — empty unless the gate passed WITH one or more overrides.
        self.override_audits = override_audits or []
        # Soft, non-refusing notices the caller prints to stderr (e.g. the
        # all-slots override nudge, DEC-050).
        self.warnings = warnings or []
        # The PR head the gate judged its verdicts against (#1179); the merge
        # is pinned to it. Empty when the gate read no head of its own.
        self.head_oid = head_oid


@dataclass(frozen=True)
class _Slot:
    """One required reviewer's slot on the resolved gate — the SINGLE record of
    how that slot stands, computed once per gate run.

    Every surface that *reports* the gate's decision reads this record: the
    `passed_via` label, the refusal listing, and the DEC-050 audit comment.
    Before it existed each of the three re-derived "was this slot overridden?"
    independently and they disagreed — a reviewer with a genuine fresh APPROVED
    that was *also* named in `--bypass-reviewer` was reported APPROVED by one
    surface and satisfied-by-override by another, telling the operator review had
    been waived when it had not. For a DEC whose whole purpose is an honest
    override trail, that reporting IS the feature. One record, one answer.
    """

    #: The reviewer's identity — its local registered name, or its remote login.
    reviewer: str
    #: The human label with provenance, exactly as every surface prints it.
    label: str
    #: A genuine fresh APPROVED on a path this reviewer is registered on
    #: (DEC-032 D3's per-reviewer OR-across-paths). Independent of any override.
    approved: bool
    #: Named in `--bypass-reviewer` this invocation (DEC-050).
    overridden: bool
    #: The reviewer's most-blocking GATE-COUNTABLE verdict (marker-carrying, from
    #: a required identity, PR author excluded, fresh), or None when
    #: the gate counted none. The evidence behind `approved` and `status`.
    verdict: Verdict | None

    @property
    def satisfied(self) -> bool:
        """DEC-032 D3 as widened by DEC-050: a fresh APPROVED **or** an
        operator's audited override satisfies this conjunct."""
        return self.approved or self.overridden

    @property
    def satisfied_by_override(self) -> bool:
        """True only when the override is what satisfied this slot.

        A *redundant* override — one naming a reviewer that had a genuine fresh
        APPROVED anyway — is deliberately NOT this: review happened, so every
        surface must report APPROVED.
        """
        return self.overridden and not self.approved

    @property
    def status(self) -> str:
        """The one status string every surface prints for this slot."""
        if self.approved:
            return APPROVED
        if self.overridden:
            return STATE_SATISFIED_BY_OVERRIDE
        return self.verdict.token if self.verdict is not None else "none"


@dataclass(frozen=True)
class _OverrideAudit:
    """One overridden reviewer's audit record (DEC-050 Decision 4).

    Carries what the audit comment must record beyond the operator identity +
    reason (both supplied at post time): the overridden reviewer, its
    provenance (the contributing capability, or `None` for a baseline
    reviewer), a human-readable description of the reviewer's *state at
    override time* (`none` / a fresh `CHANGES_REQUESTED` / a stale `APPROVED`,
    per the DEC), a link to the block comment when one exists, and the HEAD the
    override was evaluated against (DEC-050 Decision 3 — it is in the key).

    It also carries what the comment needs to describe the override's SCOPE
    truthfully — whether this override was redundant, and which other required
    slots approved or were themselves overridden. Without those the comment could
    only assert a fixed "every other required reviewer still gated", which is
    reachably false: on a redundant override the slot was satisfied by review,
    and on an all-slots override no other reviewer gated at all. A comment stays
    on the PR forever, so it must not assert either.
    """

    reviewer: str
    capability: str | None
    state: str
    block_comment_url: str | None
    head: str = ""
    redundant: bool = False
    others_approved: tuple[str, ...] = ()
    others_overridden: tuple[str, ...] = ()


def _check_approval_gate(
    pr_number: int | None, pr: dict, bypass_reason: str | None, config: dict
) -> _GateResult:
    """Human-mode three-way OR: APPROVED review OR `Approved`-prefix
    non-author comment OR --bypass.

    Only a person's approval counts (DEC-079 point 3): the reviews and the
    comments are read with each author's kind (`_lib.approvals`), so no
    approval counts from a bot's account or one of a kind unknown, nor as an
    approving review that carries a reviewer agent's verdict marker. Such an
    approval is left out of the order of reviews, and a request for changes
    stays in it whoever made it."""
    if bypass_reason:
        if not bypass_reason.strip():
            return _GateResult(
                passed=False,
                refusal_message="error: --bypass requires a non-empty reason.",
            )
        return _GateResult(passed=True, passed_via=f"--bypass: {bypass_reason}")

    if pr_number is None:
        return _GateResult(
            passed=False,
            refusal_message="error: cannot resolve PR number.",
        )

    # The PR's author, as gh writes it.
    proc = gh_run(
        ["gh", "pr", "view", str(pr_number), "--json", "author"],
        config,
        check=False,
    )
    if proc.returncode != 0:
        return _GateResult(
            passed=False,
            refusal_message=(f"error: gh pr view failed: {proc.stderr.strip()}"),
        )
    try:
        data = json.loads(proc.stdout)
    except (ValueError, json.JSONDecodeError):
        return _GateResult(
            passed=False,
            refusal_message="error: gh pr view returned malformed JSON.",
        )
    author_login = pr_author(data)

    def gh(argv: list[str]) -> subprocess.CompletedProcess[str]:
        return gh_run(argv, config, check=False)

    # The reviews and the comments, each author with its kind. Either read
    # cut short could miss the request for changes or the approval that
    # decides, so the gate refuses rather than judge a part.
    reviews = approvals.read_reviews(pr_number, gh)
    if not reviews.complete:
        return _GateResult(
            passed=False,
            refusal_message=_approvals_unread(pr_number, "reviews", reviews.cause),
        )
    comments = comment_log.read_log(pr_number, gh)
    if not comments.complete:
        return _GateResult(
            passed=False,
            refusal_message=_approvals_unread(pr_number, "comments", comments.cause),
        )

    # Each approver compared with the PR's author and with each account the
    # project registers as a reviewer agent's, in one call of the backbone's
    # comparison (DEC-079 point 3, ADR-094 point 3).
    standing = approvals.compare_approvers(
        approvals.approvers_of(reviews.reviews, comments.comments),
        data.get("author") if author_login else None,
        pr_review.remote_baseline(config),
    )

    # Path 1: the latest review that approves, requests changes or was
    # dismissed, an approval that counts as no person's left out.
    deciding, reviews_left_out = approvals.deciding_review(reviews.reviews, author_login, standing)
    if deciding is not None and deciding.state == approvals.APPROVED:
        return _GateResult(passed=True, passed_via="APPROVED review")

    # Path 2: the last `Approved`-prefix comment (case-sensitive) that counts
    # as a person's. With the PR's author unread, no commenter is known to be
    # a non-author, so no such comment counts (#1485); GitHub keeps the author
    # from approving a review itself, so path 1 stands without the read.
    approving, comments_left_out = approvals.approving_comment(
        comments.comments, author_login, standing
    )
    if approving is not None:
        return _GateResult(
            passed=True,
            passed_via=f"`Approved` comment from @{approving.author}",
        )

    # Refused.
    if author_login:
        comment_line = "          → No `Approved`-prefix comment from a non-author.\n"
        comment_remedy = (
            "            - Have a non-author commenter post a comment starting with `Approved`.\n"
        )
    else:
        comment_line = (
            "          → The PR's author could not be read, so no "
            "`Approved`-prefix comment counts: none can be told from the "
            "author's own.\n"
        )
        comment_remedy = (
            "            - Run `done-work` again once `gh pr view` returns the PR's author.\n"
        )
    left_out = _unspelled_lines(standing)
    left_out += _left_out_lines("an APPROVED review", reviews_left_out)
    if author_login:
        # With the author unread, the line above already says why no comment
        # counts.
        left_out += _left_out_lines("an `Approved` comment", comments_left_out)
    return _GateResult(
        passed=False,
        refusal_message=(
            f"[refused] approval gate not satisfied for PR #{pr_number}.\n"
            "          → No APPROVED review present (latest state: "
            f"{deciding.state if deciding is not None else 'none'}).\n"
            f"{comment_line}"
            f"{left_out}"
            "          → No --bypass supplied.\n"
            "          Remediations:\n"
            "            - Request a review and have it approved.\n"
            f"{comment_remedy}"
            '            - Re-run with `--bypass "<reason>"`.'
        ),
    )


def _unspelled_lines(standing: approvals.Standing) -> str:
    """One refusal line for each entry of the registered reviewer agents with no
    spelling, which stops every approval until a person mends it (DEC-079
    point 3)."""
    return "".join(
        f"          → The entry `{entry}` of {approvals.REGISTERED_KEY} names no account "
        f"({why}), so no approval counts as a person's until it is mended.\n"
        for entry, why in standing.unspelled
    )


def _left_out_lines(what: str, left_out: tuple[approvals.Approval, ...]) -> str:
    """One refusal line for each approval left out as no person's (DEC-079
    point 3), named by its author where one is read."""
    lines = ""
    for approval in left_out:
        by = f"@{approval.author}" if approval.author else "a deleted account"
        lines += (
            f"          → Left out, as no person's approval: {what} by {by}: {approval.left_out}.\n"
        )
    return lines


def _approvals_unread(pr_number: int, what: str, cause: str | None) -> str:
    """The refusal where the PR's reviews or comments could not be read whole."""
    return (
        f"[refused] approval gate not satisfied for PR #{pr_number}.\n"
        f"          → The PR's {what} could not be read whole: {cause or 'no cause given'}.\n"
        "          → The gate does not judge a part of them, since the part left "
        "unread could hold the request for changes or the approval that decides.\n"
        "          Remediations:\n"
        "            - Run `done-work` again once GitHub answers.\n"
        '            - Re-run with `--bypass "<reason>"`.'
    )


# ---- checkbox close-gate (DEC-007) -----------------------------------


@dataclass(frozen=True)
class _ClosingIssue:
    """One issue the PR closes, as read before the merge (#1086)."""

    number: int
    #: The fetched issue (labels, body, state), or None when the read failed —
    #: which the checkbox gate refuses rather than merge unverified.
    issue: dict | None

    @property
    def already_closed(self) -> bool:
        """Closed before the merge, so the merge does not close it: it is
        neither gated nor closed again. An unreadable issue is not known to be
        closed, so it stays gated (and fails closed there)."""
        return self.issue is not None and str(self.issue.get("state") or "").lower() == "closed"

    def closed_before(self, moment: str) -> bool:
        """Closed before `moment` (an ISO timestamp, a merge's), so that merge
        did not close it (#1011). An issue closed with no time read is taken
        as closed by the merge: close-issue then reconciles it, which costs
        nothing, where skipping it could leave its label and cascade undone."""
        closed_at = str((self.issue or {}).get("closedAt") or "")
        return self.already_closed and bool(closed_at) and bool(moment) and closed_at < moment


def _read_closing_issues(
    primary: int,
    primary_issue: dict | None,
    pr_body: str,
    config: dict,
) -> list[_ClosingIssue]:
    """Every issue the PR closes, the one done-work runs for first (#1086).

    The PR body's closing references are read with the reader `open-pr` and
    `validate-pr` use, so the three agree on what a PR closes. The primary leads
    even when the body does not name it — done-work has always gated and
    transitioned the issue it runs for — and its already-fetched issue is
    reused rather than read twice.
    """
    numbers = dict.fromkeys([primary, *extract_closing_issues(pr_body)])
    return [
        _ClosingIssue(n, primary_issue if n == primary else _gh_get_issue(n, config))
        for n in numbers
    ]


def _builds_held(
    closing: list[_ClosingIssue],
    pr: dict,
    pr_number: int,
    capability_root: Path,
    config: dict,
) -> claim_closes.Hold:
    """The deferred builds the issues this merge closes claim that no artefact
    marks, asked at the PR's head, fetched where this clone lacks it, and at the
    default branch's tip (DEC-087 point 5, `_lib.claim_closes`), each shown.
    An issue the merge does not close, or whose body could not be read, asks
    nothing: the checkbox gate refuses one it could not read."""
    closes = [
        claim_closes.Closing(c.number, str(c.issue.get("body") or ""))
        for c in closing
        if c.issue is not None and not c.already_closed
    ]
    if not claim_closes.claims(closes):
        return claim_closes.Hold()
    hold = claim_closes.find(
        closes,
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


def _pr_body_unreadable_refusal(pr_number: int | None) -> str:
    """Refusal text when the PR body naming the closing issues cannot be read.

    Every issue the body names is closed by the merge, so without it the
    checkbox gate cannot know which issues to check (#1086). The gate fails
    closed, as it does on an unreadable issue body.
    """
    return (
        f"[refused] DEC-007 checkbox close-gate for PR #{pr_number}: the PR "
        "body could not be read.\n"
        "          → `gh pr view` failed, so which issues the merge closes is "
        "unknown; the gate refuses rather than merge closing issues it has not "
        "checked (the merge auto-closes them and cannot be undone).\n"
        "          Remediation:\n"
        "            - Transient gh failure — retry `done-work`.\n"
        "            - If persistent, re-run with --skip-checkbox-gate "
        "(discouraged) after checking every closing issue's boxes by hand."
    )


def _check_checkbox_gate(
    issue_number: int,
    issue: dict | None,
    *,
    skip: bool,
    criteria_headings: frozenset[str] | None = None,
) -> _GateResult:
    """DEC-007's checkbox close-gate on one issue this merge closes.

    Markdown checkboxes are lifecycle-gating: an issue with an unticked box
    cannot reach Done. On the PR-merge path the check has to happen BEFORE the
    squash-merge is authorised — GitHub's `Closes #N` auto-closes the issue on
    merge, so a post-merge check could only report a gate it had already let
    through (DEC-007, "Task close via PR merge").

    An issue whose body carries no checkboxes at all passes: the rule applies
    only when boxes exist. A body that could NOT be read fails closed — an
    unverifiable gate is not a satisfied one, and the merge it guards is
    irreversible (the same posture as the agent gate's DEC-032 D5 refusals).

    Skippable with `--skip-checkbox-gate` (discouraged), mirroring
    `close-issue`'s flag of the same name and semantics.
    """
    if skip:
        return _GateResult(passed=True, passed_via="--skip-checkbox-gate")

    if issue is None:
        return _GateResult(
            passed=False,
            refusal_message=(
                f"[refused] DEC-007 checkbox close-gate for #{issue_number}: "
                "the issue body could not be read.\n"
                "          → `gh issue view` failed, so whether every checkbox "
                "is ticked is unknown; the gate refuses rather than merge on an "
                "unverified body (the merge auto-closes the issue and cannot be "
                "undone).\n"
                "          Remediation:\n"
                "            - Transient gh failure — retry `done-work`.\n"
                "            - If persistent, re-run with --skip-checkbox-gate "
                "(discouraged) after checking the boxes by hand."
            ),
        )

    body = str(issue.get("body") or "")
    located = unticked_box_lines(body)
    if not located:
        return _GateResult(passed=True, passed_via="all checkboxes ticked")

    # Name the verb that ticks each box (#1015): `check-criterion` for the
    # criteria and the Doc impact section, a body edit for any other section.
    hints = tick_hints(issue_number, body, [line_no for line_no, _ in located], criteria_headings)
    return _GateResult(
        passed=False,
        refusal_message=_checkbox_refusal(
            [text for _, text in located],
            scope=f"#{issue_number}, pre-merge",
            hints=hints,
            remedy=(
                "tick each box with the command under it (or remove it) before "
                "merging, or pass --skip-checkbox-gate (discouraged). The merge "
                "auto-closes the issue, so this cannot be fixed afterwards."
            ),
        ),
    )


# ---- agent-mode gate (DEC-028) ---------------------------------------


def _check_agent_gate(
    pr_number: int | None,
    pr: dict,
    config: dict,
    mode_source: str,
    capability_root: Path,
    *,
    override_reviewers: tuple[str, ...] = (),
    issue_number: int | None = None,
) -> _GateResult:
    """DEC-028's gate-checker, generalised by DEC-032 to a per-PR resolved set.

    The resolved required local-reviewer set is the baseline
    (`review.agents.local_registered:`) UNIONED with every contributed
    reviewer whose match-predicate matches the classification of any issue
    the PR closes (DEC-032 D1), de-duplicated by reviewer name. The gate is
    satisfied iff *every* reviewer in the resolved set is satisfied — by a fresh
    APPROVED on any path it is registered on, OR by an operator's audited
    per-reviewer override (DEC-050's `satisfied-by-override`). That is
    per-reviewer OR-across-paths-and-the-override, AND-across-the-set — DEC-032
    D3 as widened by DEC-050, replacing DEC-028's steps 6–7; steps 1–5 below
    stand unchanged.

    A contribution the project opts out of (`review.agents.contributed_opt_out`,
    #148) is withdrawn by the shared resolver before matching, so it is never
    in the resolved set — the gate neither requires nor lists it as a slot; a
    refusal names it, with its reason, so its absence is visible.

    Fail-closed (DEC-032 D5): if the contribution collection has any
    blocking error (a malformed declaration or a contributed reviewer whose
    agent is undeployed) or the opt-out list is invalid, the gate REFUSES
    rather than silently proceeding on the baseline — an unsatisfiable
    required reviewer cannot be dropped.

    For a project with only the static baseline and no contributions this is
    equivalent to the single-baseline case (DEC-032 D3: the per-reviewer-OR /
    across-set-AND rule coincides with DEC-028's cross-path OR when the
    resolved set has one reviewer).

    The set is worked out before the gate judges whether any reviewer is
    required (#1979), so a contributed reviewer satisfies the gate in a
    project that registers no remote or local reviewer of its own. A set
    that holds no reviewer refuses, never passes: either nothing is
    registered, or the entries under `review.agents.*` name no reviewer, and
    the refusal says which.

    Per-reviewer override (DEC-050): `override_reviewers` names reviewers the
    operator waived this invocation with `--bypass-reviewer`. Each named
    reviewer's conjunct is ALSO satisfied by the override — a first-class
    `satisfied-by-override` state, a SEPARATE gate-checker input (never a
    synthetic APPROVED, so the DEC-028 verdict record / ADR-042 surface stay
    uncorrupted); AND-across-the-set is unchanged. Names are validated against
    the freshly-resolved required set (an unknown name is a hard error naming
    the set); overriding every slot warns and steers to `--bypass`. When the
    gate passes with one or more overrides, the result carries an
    `_OverrideAudit` per overridden REVIEWER — one per slot, so a repeated flag
    does not audit twice — for the caller to post before merging. The override is
    ephemeral: evaluated once here against the current set + HEAD, never
    persisted.

    Every reviewer's standing is resolved into ONE `_Slot` record, and the three
    surfaces that report this gate's decision — `passed_via`, the refusal
    listing, and the audit comment — all read those records. They used to
    re-derive "was this slot overridden?" independently and disagreed: a genuine
    fresh APPROVED on a reviewer also named in `--bypass-reviewer` read APPROVED
    on the pass path and `satisfied-by-override` on the refusal path. A redundant
    override now reads as APPROVED on all three.

    `issue_number` is the issue `done-work` was run for. The refusal names
    `review-pr` with it, since that command reads its argument as an issue's
    number (DEC-028's refusal template, #1935).
    """
    if pr_number is None:
        return _GateResult(
            passed=False,
            refusal_message="error: cannot resolve PR number.",
        )

    # Baseline required remote reviewer names (DEC-028's static list); the
    # local baseline is read with the resolution, below.
    remote_baseline = remote_baseline_of(config)

    # --- DEC-032 D1: resolve the required-local set for this PR. -----------
    # Baseline ∪ contributed, de-duped, through the ONE wiring `review-pr`
    # and `show-pr` also call (`_lib.pr_review`) — so the set this gate
    # checks == the set `review-pr` invokes (invoke-set == gate-set, the
    # whole point of owning resolution once), and the freshness rule below
    # is the one `show-pr` marks stale verdicts by. Recomputed at gate time
    # (D5) from the current manifest + the PR's current closing-issue
    # classifications. Fail closed on any blocking error (D5): a malformed
    # declaration, an undeployed contributed agent, or an unresolvable
    # closing-issue lookup is never silently dropped.
    review = _resolve_review(pr_number, config, capability_root.parent.parent.parent)
    resolution = review.resolution
    if not resolution.ok:
        # An unresolvable set (broken contribution / undeployed agent) cannot
        # be helped by a per-reviewer override — the override operates WITHIN a
        # resolved set (DEC-050 Decision 5). Name that when overrides were
        # supplied so the operator reaches for the whole-gate --bypass instead.
        return _resolution_refusal(resolution, override_requested=bool(override_reviewers))
    required_local = list(resolution.required_local)
    # Provenance for the refusal message: reviewer name → contributing
    # capability (baseline reviewers have no contributing capability).
    contributed_by = dict(resolution.contributed_by)
    slot_labels = _required_slot_labels(remote_baseline, required_local, contributed_by)

    # The gate never passes with no reviewer (#1979). The set is worked out
    # above before this refusal, so a reviewer a capability contributes
    # satisfies the gate though the project registers none of its own
    # (DEC-032 D3). An empty set has no slot to check, and would pass.
    if not slot_labels:
        return _GateResult(
            passed=False,
            refusal_message=_no_reviewer_refusal(
                config,
                mode_source=mode_source,
                opted_out=resolution.opted_out,
                override_requested=bool(override_reviewers),
            ),
        )

    # --- DEC-050: validate the per-reviewer override against the freshly-
    # resolved required set. A name not in the set is a HARD ERROR naming the
    # set (a typo, or a name dropped by reclassification/uninstall) — never a
    # silent no-op. The set spans the remote baseline plus the resolved local
    # set (a baseline reviewer may be remote).
    override_set = set(override_reviewers)
    required_set_all = {name for name, _label in slot_labels}
    unknown_overrides = [n for n in override_reviewers if n not in required_set_all]
    if unknown_overrides:
        return _GateResult(
            passed=False,
            refusal_message=_unknown_override_refusal(unknown_overrides, slot_labels),
        )

    # Soft all-slots nudge (DEC-050 Decision 6): overriding EVERY required slot
    # equals the whole-gate bypass by other means — allowed (it is audited),
    # but steer the operator to --bypass (one honest audit vs N per-reviewer
    # bypasses). A warning, not a refusal.
    gate_warnings: list[str] = []
    if override_set and override_set == required_set_all:
        gate_warnings.append(_all_slots_override_warning(required_set_all))

    def refuse(message: str, head_oid: str = "") -> _GateResult:
        """A refusal carrying whatever soft warnings have accrued.

        Every refusal from here on goes through this, so a nudge computed BEFORE
        a later failure is still surfaced — a transient `gh` hiccup used to
        swallow the all-slots steer toward `--bypass` on three of the paths.
        `head_oid` is the head a refusal judged the verdicts against, so a run
        with a pinned head can tell a refusal of another head (#1203).
        """
        return _GateResult(
            passed=False,
            refusal_message=message,
            warnings=gate_warnings,
            head_oid=head_oid,
        )

    # Fetch comments + author + the head and base the freshness rule reads
    # (one round-trip).
    proc = gh_run(
        [
            "gh",
            "pr",
            "view",
            str(pr_number),
            "--json",
            ",".join(("author", *REVIEW_VIEW_FIELDS)),
        ],
        config,
        check=False,
    )
    if proc.returncode != 0:
        return refuse(f"error: gh pr view failed: {proc.stderr.strip()}")
    try:
        data = json.loads(proc.stdout)
    except (ValueError, json.JSONDecodeError):
        return refuse("error: gh pr view returned malformed JSON.")
    author_login = pr_author(data)
    comments = data.get("comments") or []

    # The PR's head — what every verdict is judged against (DEC-028
    # "Stale-verdict handling"), the key of an override's audit (DEC-050 D3)
    # and the head the merge is pinned to. If `gh pr view` names none (no
    # `headRefOid`, and no listed commit with an oid), the gate REFUSES
    # rather than judge any verdict against it. Fail-closed per DEC-032 D5;
    # an unknown head is not "no freshness check". When the head arrived is
    # read later, by the freshness rule, for a verdict that names no head.
    head = head_sha(data)
    if not head:
        return refuse(_head_unresolvable_refusal(pr_number))

    # The PR's author, which a remote verdict must not come from (DEC-028
    # step 3). One that cannot be read leaves no remote reviewer known to be
    # someone else, so `gate_membership` counts no remote verdict (#1485); a
    # local verdict, checked with no author exclusion, counts as before. The
    # gate REFUSES here, saying why, for each reviewer on the remote path it
    # would have to judge: one only a remote verdict can satisfy, which then
    # cannot be satisfied, and one a per-reviewer override names, whose audit
    # could not record the remote verdict the override waives (DEC-050).
    # Otherwise it decides below as it does with the author read, save that a
    # reviewer on both paths is satisfied only by its local verdict.
    unjudged = [
        name for name in remote_baseline if name not in required_local or name in override_set
    ]
    if not author_login and unjudged:
        return refuse(_author_unread_refusal(pr_number, unjudged), head_oid=head)

    # The one freshness rule (#1179), shared with `review-pr`'s skip and
    # `show-pr`'s stale marker: a verdict naming its reviewed head stands
    # until the author's changes since reach what its reviewer is required
    # for; one naming no head stands only when it was posted after the head
    # arrived on the host, and is stale where that arrival cannot be read.
    freshness = review.freshness_rule(data)

    # --- Steps 1–5: latest verdict per agent per path, selected by TIMESTAMP
    # (DEC-028 step 5) and counted only when fresh, via the SHARED verdict
    # selection (`_lib.agent_verdicts`) that `show-pr --field review` also
    # consumes — so the two never diverge on which comment is a reviewer's
    # current verdict (COR-007). The gate goes through the strict
    # `gate_verdicts` wrapper, whose freshness + membership filters are
    # REQUIRED args — the read-surface primitive's permissive fail-open default
    # is unreachable from here. The gate scopes the selection to its concern by
    # injecting:
    #   * freshness — `is_fresh` judges each reviewer's latest verdict, after
    #     the reduction: a stale latest verdict leaves the reviewer with none
    #     that counts, and an older verdict it superseded never stands in;
    #   * membership — remote verdicts count only from a baseline login that is
    #     not the PR author (DEC-028 step 2/3); local verdicts only from a name
    #     in the resolved required set (DEC-032 D1).
    # The membership + author-exclusion predicates are defined ONCE
    # (`gate_membership`, which land-work's hold on `[person]` findings reads
    # too) and shared by both reads below, so the gate and the audit can never
    # disagree about *whose* verdicts count — the divergence that let a PR
    # author's own self-approval, which the gate correctly refuses, describe
    # the audit's state at override time.
    remote_baseline_set = set(remote_baseline)
    required_local_set = set(required_local)
    remote_reviewer_ok, local_reviewer_ok = gate_membership(
        remote_baseline=remote_baseline_set,
        required_local=required_local_set,
        author_login=author_login,
    )

    verdicts = gate_verdicts(
        comments,
        is_fresh=freshness.is_fresh,
        remote_reviewer_ok=remote_reviewer_ok,
        local_reviewer_ok=local_reviewer_ok,
    )

    # --- DEC-032 D3 composition (per-reviewer OR-across-paths, AND-across-set)
    # as widened by DEC-050's satisfied-by-override branch — resolved ONCE into
    # one `_Slot` per required reviewer. Every surface that reports the outcome
    # (`passed_via`, the refusal listing, the audit comment) reads these records
    # rather than re-deriving the answer.
    slots = _build_slots(
        slot_labels=slot_labels,
        remote_baseline=remote_baseline_set,
        required_local=required_local_set,
        override_set=override_set,
        verdicts=verdicts,
        freshness=freshness,
    )

    if any(not slot.satisfied for slot in slots):
        return refuse(
            head_oid=head,
            message=_agent_gate_refusal(
                issue_number=issue_number,
                mode_source=mode_source,
                slots=slots,
                opted_out=resolution.opted_out,
                # A reviewer registered on both paths, which only its local
                # verdict can satisfy while the author is unread (#1485).
                remote_uncounted=[
                    f"remote agent (@{slot.reviewer})"
                    for slot in slots
                    if not author_login
                    and not slot.satisfied
                    and slot.reviewer in remote_baseline_set
                ],
                stale=_stale_verdicts(
                    slots=slots,
                    comments=comments,
                    freshness=freshness,
                    remote_baseline=remote_baseline_set,
                    required_local=required_local_set,
                    remote_reviewer_ok=remote_reviewer_ok,
                    local_reviewer_ok=local_reviewer_ok,
                ),
            ),
        )

    return _GateResult(
        passed=True,
        passed_via="; ".join(f"{slot.label} {slot.status}" for slot in slots),
        # Per-reviewer audit records (state at override time) for the caller to
        # post before merging (DEC-050 Decision 4). Only when the gate actually
        # passes — a refused merge posts no audit.
        override_audits=_build_override_audits(
            slots=slots,
            comments=comments,
            freshness=freshness,
            head=head,
            contributed_by=contributed_by,
            remote_reviewer_ok=remote_reviewer_ok,
            local_reviewer_ok=local_reviewer_ok,
        ),
        warnings=gate_warnings,
        head_oid=head,
    )


def _resolve_review(pr_number: int, config: dict, repo_root: Path) -> PrReview:
    """The PR's required-local set and freshness rule (DEC-032 D1, #1179).

    Through `_lib.pr_review.resolve_pr_review` — the ONE wiring `review-pr`
    and `show-pr` call too — handing it this module's `gh` helpers,
    `collect_contributions`, author-change readers and the ruled-artefact reader. They are module
    globals, looked up at call time, so the agent-gate tests' monkeypatches
    of them on this module stay effective. The caller maps a non-ok
    resolution to a `_GateResult` refusal (fail-closed, DEC-032 D5).
    """
    return resolve_pr_review(
        pr_number,
        config,
        repo_root,
        gh_run=gh_run,
        gh_get_issue=gh_get_issue,
        collect_contributions=collect_contributions,
        author_delta=author_delta,
        base_kept=base_kept,
        ruled_altered=ruled_altered,
    )


def _resolution_refusal(resolution: Resolution, *, override_requested: bool = False) -> _GateResult:
    """Shape a fail-closed `_GateResult` from a non-ok `Resolution` (D5).

    A collection error names the malformed declaration / undeployed agent; an
    unresolvable closing-issue lookup or unreadable changed files name what
    could not be determined. All refuse rather than proceed on a partial
    (fail-open) set.

    When `override_requested` (the operator passed `--bypass-reviewer`), append
    a note that a per-reviewer override cannot help an unresolvable set — it
    operates WITHIN a resolved set, so the whole-gate `--bypass` is the tool
    here (DEC-050 Decision 5).
    """
    error = resolution.error
    assert error is not None  # `not resolution.ok` guarantees this.
    if error.kind == ERROR_COLLECTION and error.collection is not None:
        message = _contribution_error_refusal(error.collection)
    elif error.kind == ERROR_CLOSING_ISSUES:
        message = _closing_issue_unresolvable_refusal(error.message)
    elif error.kind in (ERROR_CHANGED_FILES, ERROR_TOO_MANY_CHANGED_FILES):
        message = _changed_files_unresolvable_refusal(
            error.message,
            too_many=error.kind == ERROR_TOO_MANY_CHANGED_FILES,
        )
    elif error.kind == ERROR_RULED_ARTEFACTS:
        message = _ruled_artefacts_unresolvable_refusal(error.message)
    elif error.kind == ERROR_OPT_OUT:
        message = _opt_out_invalid_refusal(error.details)
    elif error.kind == ERROR_NOT_CODE:
        message = _not_code_invalid_refusal(error.details)
    else:
        # Defensive: any other (unexpected) kind still fails closed.
        message = error.message
    if override_requested:
        message += (
            "\n            Note: --bypass-reviewer cannot help here — a "
            "per-reviewer override operates within a RESOLVED required set, "
            "and the set could not be resolved. Use the whole-gate "
            '--bypass "<reason>" (DEC-050).'
        )
    return _GateResult(passed=False, refusal_message=message)


def _reviewer_label(name: str, contributed_by: dict[str, str]) -> str:
    """Human label for a resolved local reviewer, with provenance.

    A contributed reviewer names the capability that required it; a baseline
    reviewer is unqualified.
    """
    capability = contributed_by.get(name)
    if capability:
        return f"local agent ({name}, required by capability `{capability}`)"
    return f"local agent ({name})"


def _required_slot_labels(
    remote_baseline: list[str],
    required_local: list[str],
    contributed_by: dict[str, str],
) -> list[tuple[str, str]]:
    """The resolved required set as ordered `(reviewer, label)` pairs.

    One definition of "who is required, in what order, under what label", shared
    by the slot build, the override-name validation and the unknown-name refusal
    — so the set a refusal names is literally the set the gate checked.

    Remote-only baseline reviewers come first, then the resolved local set. A
    name on BOTH paths is listed once, on the local side, because the local entry
    is the one that carries contribution provenance (DEC-032 D1's de-duplication
    by reviewer name).
    """
    pairs = [
        (name, f"remote agent (@{name})") for name in remote_baseline if name not in required_local
    ]
    pairs += [(name, _reviewer_label(name, contributed_by)) for name in required_local]
    return pairs


def _build_slots(
    *,
    slot_labels: list[tuple[str, str]],
    remote_baseline: set[str],
    required_local: set[str],
    override_set: set[str],
    verdicts: list[Verdict],
    freshness: FreshnessRule,
) -> list[_Slot]:
    """One `_Slot` per required reviewer — the gate's decision, resolved once.

    `verdicts` is `gate_verdicts`' output: already freshness-filtered,
    membership-scoped and author-excluded, so a slot's `approved` can only ever
    rest on a verdict the gate itself counts (ADR-042 D1 — the gate path never
    reaches the permissive primitive).

    Only the paths a reviewer is actually *registered* on are consulted, which is
    what makes DEC-032 D3's per-reviewer OR-across-paths correct rather than
    merely permissive. When a reviewer posted on both, the slot keeps its
    MOST-BLOCKING verdict so an active block is never masked in anything a
    surface prints; `approved` is still the OR across paths, since either path's
    fresh APPROVED satisfies the conjunct.
    """
    by_path = {(verdict.path, verdict.reviewer): verdict for verdict in verdicts}
    slots: list[_Slot] = []
    for name, label in slot_labels:
        candidates = _registered_verdicts(
            by_path,
            name,
            remote_baseline=remote_baseline,
            required_local=required_local,
        )
        slots.append(
            _Slot(
                reviewer=name,
                label=label,
                approved=any(verdict.token == APPROVED for verdict in candidates),
                overridden=name in override_set,
                verdict=_most_blocking(candidates, freshness),
            )
        )
    return slots


def _registered_verdicts(
    by_path: dict[tuple[str, str], Verdict],
    name: str,
    *,
    remote_baseline: set[str],
    required_local: set[str],
) -> list[Verdict]:
    """A reviewer's verdicts on the paths it is registered on, local first."""
    registered = [
        by_path.get((PATH_LOCAL, name)) if name in required_local else None,
        by_path.get((PATH_REMOTE, name)) if name in remote_baseline else None,
    ]
    return [verdict for verdict in registered if verdict is not None]


def _stale_verdicts(
    *,
    slots: list[_Slot],
    comments: list,
    freshness: FreshnessRule,
    remote_baseline: set[str],
    required_local: set[str],
    remote_reviewer_ok,
    local_reviewer_ok,
) -> dict[str, tuple[Verdict, str]]:
    """For each unsatisfied slot whose latest verdict went stale, that verdict
    and why — what a refusal names (#1179): the head it reviewed and what
    changed since.

    Read on the refusal path only, from the gate's own candidates
    (`gate_candidates`) with the SAME membership and author-exclusion
    predicates the gate used — so a refusal names exactly the verdict the gate
    judged stale.
    """
    latest = gate_candidates(
        comments,
        remote_reviewer_ok=remote_reviewer_ok,
        local_reviewer_ok=local_reviewer_ok,
    )
    by_path = {(verdict.path, verdict.reviewer): verdict for verdict in latest}
    stale: dict[str, tuple[Verdict, str]] = {}
    for slot in slots:
        if slot.satisfied or slot.verdict is not None:
            continue
        verdict = _most_blocking(
            _registered_verdicts(
                by_path,
                slot.reviewer,
                remote_baseline=remote_baseline,
                required_local=required_local,
            ),
            freshness,
        )
        if verdict is None:
            continue
        assessment = freshness.assess(verdict)
        if not assessment.fresh:
            stale[slot.reviewer] = (verdict, assessment.reason)
    return stale


def _contribution_error_refusal(collection) -> str:
    """Refusal text when contribution collection fails closed (DEC-032 D5)."""
    lines = [
        "[refused] agent-mode approval gate cannot be resolved — a reviewer "
        "contribution is unsatisfiable.",
    ]
    for err in collection.errors:
        where = f"capability `{err.capability}`" if err.capability else "manifest"
        lines.append(f"            → [{err.kind}] {where}: {err.message}")
    lines.append(
        "            The required-reviewer set cannot be resolved, so the "
        "gate refuses rather than merge on a partial set (fail-closed, "
        "DEC-032 D5)."
    )
    lines.append("            Remediation:")
    lines.append(
        "              a) Redeploy the contributing capability's agents "
        "(`pkit ... deploy-agents`), or"
    )
    lines.append(
        "              b) If its gate is not wanted, opt out of the "
        f"contribution in `{OPT_OUT_PATH}` or uninstall the contributing "
        "capability, or"
    )
    lines.append("              c) Fix the malformed contribution declaration, or")
    lines.append('              d) Merge with `done-work --bypass "<reason>"`.')
    return "\n".join(lines)


def _no_reviewer_refusal(
    config: dict,
    *,
    mode_source: str,
    opted_out: tuple = (),
    override_requested: bool = False,
) -> str:
    """Refusal text when the PR's required set holds no reviewer (#1979).

    The gate never passes with no reviewer: an empty set has no slot to
    check. The cause is one of two, and the text names which. Either the
    project registers no reviewer, or its entries under `review.agents.*`
    name none, such as a `local_registered:` entry without a `name`. In both,
    no installed capability contributes a reviewer this PR requires, and each
    contribution the project opts out of is named with its reason.
    """
    review = config.get("review") if isinstance(config, dict) else None
    agents = review.get("agents") if isinstance(review, dict) else None
    if not isinstance(agents, dict):
        agents = {}
    remote = agents.get("remote_registered")
    local = agents.get("local_registered")
    configured = bool(remote) or bool(local)
    if configured:
        cause = "the entries under `review.agents.*` name no reviewer"
    else:
        cause = "no agents configured"
    lines = [
        f"[refused] agent-mode approval gate cannot be satisfied — {cause}, and "
        "no installed capability contributes a reviewer this PR requires.",
        f"            → resolved mode: agent (source: {mode_source})",
        "            → review.agents.remote_registered: "
        f"{_registered_entries(remote, 'github_login')}",
        f"            → review.agents.local_registered: {_registered_entries(local, 'name')}",
    ]
    lines.extend(
        f"            → opted out ({OPT_OUT_PATH}): {opt_out.reviewer} "
        f"(capability `{opt_out.capability}`) — {opt_out.reason}"
        for opt_out in opted_out
    )
    lines.append(
        "            The gate never passes with no reviewer, so it refuses rather "
        "than merge unreviewed (DEC-032 D3)."
    )
    lines.append("            Remediation:")
    if configured:
        lines.append(
            "              a) Give each local entry its `name` and each remote one its "
            "`github_login`: `pkit project-management pre-check` names each "
            "malformed entry, or"
        )
    else:
        lines.append(
            "              a) Configure a registered agent in `project/config.yaml` "
            "under `review.agents.*`, or"
        )
    lines.append("              b) Set `review.mode: human` if you want human review instead, or")
    lines.append('              c) Merge with `done-work --bypass "<reason>"`.')
    if override_requested:
        lines.append(
            "            Note: --bypass-reviewer cannot help here — a per-reviewer "
            "override waives one reviewer of the required set, and this PR's set "
            'holds none. Use the whole-gate --bypass "<reason>" (DEC-050).'
        )
    return "\n".join(lines)


def _registered_entries(entries: object, key: str) -> str:
    """What one `review.agents.*` list holds, for `_no_reviewer_refusal`.

    Reached only when the required set is empty, so no entry of a list
    names a reviewer under `key`.
    """
    if not entries:
        return "(none)"
    if not isinstance(entries, list):
        return "not a list, so it names no reviewer"
    count = len(entries)
    return f"{count} {'entry' if count == 1 else 'entries'}, none with a `{key}`"


def _opt_out_invalid_refusal(details: tuple[str, ...]) -> str:
    """Refusal text when the contribution opt-out list is invalid (#148).

    A malformed opt-out, or one naming a capability / reviewer no installed
    capability contributes, leaves the adopter's intent unknown — the gate
    refuses rather than guess which requirements they meant to withdraw.
    """
    lines = [
        "[refused] agent-mode approval gate cannot be resolved — the "
        "reviewer-contribution opt-out list is invalid.",
    ]
    lines.extend(f"            → {detail}" for detail in details)
    lines.extend(
        [
            "            Remediation:",
            f"              a) Fix or remove the entry in `{OPT_OUT_PATH}` "
            "(project/config.yaml) — each names an installed capability, a "
            "reviewer it contributes, and a reason, or",
            '              b) Merge with `done-work --bypass "<reason>"`.',
        ]
    )
    return "\n".join(lines)


def _not_code_invalid_refusal(details: tuple[str, ...]) -> str:
    """Refusal text when the not-code list is invalid (#1178).

    A malformed `review.floors.not_code` leaves unknown which paths the adopter
    meant to leave out of the diff-property floors — the gate refuses rather
    than guess which floor reviewers the PR requires.
    """
    lines = [
        "[refused] agent-mode approval gate cannot be resolved — the not-code list is invalid.",
    ]
    lines.extend(f"            → {detail}" for detail in details)
    lines.extend(
        [
            "            Remediation:",
            f"              a) Fix `{NOT_CODE_PATH}` (project/config.yaml) — a "
            "list of path patterns, or remove it for the default, or",
            '              b) Merge with `done-work --bypass "<reason>"`.',
        ]
    )
    return "\n".join(lines)


def _head_unresolvable_refusal(pr_number: int | None) -> str:
    """Refusal text when the PR's head cannot be read.

    DEC-028 judges a verdict against the PR's head: the changes since the head
    it reviewed, or — for a verdict naming no head — when the head arrived on
    the host. If the head is unknown, the gate refuses rather than accept a
    possibly-stale APPROVED as fresh (fail-closed, DEC-032 D5).
    """
    return "\n".join(
        [
            f"[refused] agent-mode approval gate cannot be resolved for PR "
            f"#{pr_number} — the PR's head is unknown.",
            "            → `gh pr view` named no headRefOid and no commit with an oid.",
            "            Verdict freshness is judged against the PR's head "
            "(DEC-028); without it a stale APPROVED cannot be distinguished from "
            "a fresh one, so the gate refuses (fail-closed, DEC-032 D5).",
            "            Remediation:",
            "              a) Transient gh failure — retry `done-work`.",
            '              b) If persistent, merge with `done-work --bypass "<reason>"`.',
        ]
    )


def _author_unread_refusal(pr_number: int | None, unjudged: list[str]) -> str:
    """Refusal text when the PR's author cannot be read and the gate would
    have to judge a reviewer on the remote path (#1485): one only a remote
    verdict can satisfy, or one a per-reviewer override names.

    A remote verdict counts only from a reviewer who is not the PR's author
    (DEC-028 step 3). With no author read, no remote reviewer is known to be
    someone else, so the gate counts no remote verdict: a reviewer only a
    remote verdict can satisfy cannot be satisfied, and an override's audit
    could not record the remote verdict it waives (DEC-050). The gate refuses
    (fail-closed, DEC-032 D5) — never counting a remote reviewer as
    independent of an author it could not read. A local verdict counts as
    before; the refusal says so, so the operator does not re-run local
    reviewers to no end.
    """
    reviewers = ", ".join(f"remote agent (@{name})" for name in unjudged)
    return "\n".join(
        [
            f"[refused] agent-mode approval gate cannot be resolved for PR "
            f"#{pr_number} — the PR's author could not be read.",
            "            → `gh pr view` named no author: no login, a blank one, or `app/` alone.",
            f"            → remote reviewers the gate would have to judge: {reviewers}",
            "            A remote verdict counts only from a reviewer who is not "
            "the PR's author (DEC-028 step 3); with no author read, the gate "
            "cannot tell a remote reviewer from the author, so it counts no "
            "remote verdict. A reviewer only a remote verdict can satisfy "
            "cannot be satisfied, and an override's audit could not record "
            "the remote verdict it waives (DEC-050): the gate refuses "
            "(fail-closed, DEC-032 D5). A local verdict counts as before.",
            "            Remediation:",
            "              a) Transient gh failure — retry `done-work`.",
            "              b) If persistent — GitHub itself returns no author for the "
            'PR — merge with `done-work --bypass "<reason>"`; a per-reviewer '
            "override does not get past this refusal.",
        ]
    )


def _closing_issue_unresolvable_refusal(reason: str) -> str:
    """Refusal text when the PR's closing-issue classification is unknown.

    A transient gh failure resolving what the PR closes (or reading a closing
    issue's labels) leaves the contributed-reviewer set *unknown*. The gate
    refuses rather than proceed on the baseline alone (DEC-032 D5) — the same
    fail-closed posture the verdict-fetch uses on a gh failure.
    """
    return "\n".join(
        [
            "[refused] agent-mode approval gate cannot be resolved — the PR's "
            "closing-issue classification is unknown.",
            f"            → {reason}",
            "            The contributed-reviewer set cannot be determined, so "
            "the gate refuses rather than merge on a possibly-incomplete set "
            "(fail-closed, DEC-032 D5).",
            "            Remediation:",
            "              a) Transient gh failure resolving closing issues — retry `done-work`.",
            '              b) If persistent, merge with `done-work --bypass "<reason>"`.',
        ]
    )


def _ruled_artefacts_unresolvable_refusal(reason: str) -> str:
    """Refusal text when the ruled artefacts the PR altered or brought under a rule cannot be read
    (DEC-032 D1, #1386).

    Reached only while a contribution names `touches-ruled-artefact`: without
    the backbone's answer the gate cannot
    tell whether that floor's reviewer is required, so it refuses. The reason
    names the cause — a commit origin could not provide, a shallow checkout,
    the backbone's command failing or missing — each with its own fix.
    """
    return "\n".join(
        [
            "[refused] agent-mode approval gate cannot be resolved — which ruled "
            "artefacts the PR alters or brings under a rule cannot be read.",
            f"            → {reason}",
            "            A reviewer of the touches-ruled-artefact floor may be required, so "
            "the gate refuses rather than merge on a possibly-incomplete set "
            "(fail-closed, DEC-032).",
            "            Remediation:",
            "              a) Fix what the reason names — fetch the full history, upgrade "
            "pkit — and retry `done-work`, or",
            '              b) Merge with `done-work --bypass "<reason>"`.',
        ]
    )


def _changed_files_unresolvable_refusal(reason: str, *, too_many: bool) -> str:
    """Refusal text when the PR's changed files cannot be read (DEC-032 D5).

    Reached only while a diff-floor contribution is installed: without the
    complete changed-file set the gate cannot tell whether a floor reviewer is
    required, so it refuses rather than merge on a possibly-incomplete set.
    `too_many` is the listing that reached GitHub's ceiling — not transient,
    so the remediation is to split the PR rather than retry.
    """
    if too_many:
        first_remedy = (
            "              a) Split the PR — not transient: a retry reads the "
            "same cut-short list, or"
        )
    else:
        first_remedy = (
            "              a) Transient gh failure reading the PR's changed "
            "files — retry `done-work`, or"
        )
    return "\n".join(
        [
            "[refused] agent-mode approval gate cannot be resolved — the PR's "
            "changed files cannot be read in full.",
            f"            → {reason}",
            "            A diff-floor reviewer may be required, so the gate "
            "refuses rather than merge on a possibly-incomplete set (fail-closed, "
            "DEC-032 D5).",
            "            Remediation:",
            first_remedy,
            '              b) Merge with `done-work --bypass "<reason>"`.',
        ]
    )


def _agent_gate_refusal(
    *,
    issue_number: int | None = None,
    mode_source: str,
    slots: list[_Slot],
    opted_out: tuple = (),
    stale: dict[str, tuple[Verdict, str]] | None = None,
    remote_uncounted: list[str] | None = None,
) -> str:
    """Refusal text naming the full resolved required set + who is unsatisfied.

    Names every required reviewer (baseline + contributed, with provenance) and
    its status, so the operator sees exactly which members of the AND-composed
    set still need to approve (DEC-032 D3). A reviewer whose latest verdict went
    stale (`stale`, from `_stale_verdicts`) has it named beside its status, with
    the head it reviewed and what changed since (#1179). A local reviewer whose
    CHANGES_REQUESTED is still fresh is one `review-pr` skips, so the refusal
    names `review-pr <N> --force` as the way to have it re-review the PR as it
    stands. `<N>` is `issue_number`, the issue's number that `review-pr` takes,
    never the PR's (DEC-028, #1935). Contributions the project opts out of
    (#148) are named after the set with their reasons, so a reviewer missing
    from it reads as withdrawn, not forgotten. `remote_uncounted` names the
    unsatisfied reviewers whose remote verdict does not count because the PR's
    author could not be read (#1485), so a remote approval the gate passed over
    is not a mystery.

    It reads the same `_Slot` records the pass path's `passed_via` reads, which
    is what keeps the two honest with each other: a reviewer with a genuine fresh
    APPROVED reads `APPROVED` here too, even when it was also named in
    `--bypass-reviewer`. This path used to test the override set FIRST and so
    reported a real approval as `satisfied-by-override` — telling the operator
    review had been waived when it had not.
    """
    lines = [
        "[refused] agent-mode approval required but the resolved reviewer set "
        "is not fully satisfied.",
        f"            → resolved mode: agent (source: {mode_source})",
        "            → required reviewers (all must have a fresh APPROVED, or "
        "an operator override):",
    ]
    stale = stale or {}
    for slot in slots:
        line = f"                  {slot.label}: {slot.status}"
        if slot.reviewer in stale:
            verdict, reason = stale[slot.reviewer]
            line += f" (stale {verdict.token} — {reason})"
        lines.append(line)
    for opt_out in opted_out:
        lines.append(
            f"            → opted out ({OPT_OUT_PATH}): {opt_out.reviewer} "
            f"(capability `{opt_out.capability}`) — {opt_out.reason}"
        )
    if remote_uncounted:
        lines.append(
            "            → the PR's author could not be read, so no remote verdict "
            f"counts (DEC-028 step 3) for: {', '.join(remote_uncounted)}"
        )
    missing = ", ".join(slot.label for slot in slots if not slot.satisfied)
    lines.append(f"            → still missing a fresh APPROVED: {missing}")
    number = issue_number if issue_number is not None else "<N>"
    lines.append("            Remediation:")
    lines.append("              a) Wait for / trigger each remote agent to post APPROVED.")
    lines.append(f"              b) Run `review-pr {number}` to re-invoke the local agent(s).")
    rejecting = [
        slot.label
        for slot in slots
        if not slot.satisfied
        and slot.verdict is not None
        and slot.verdict.token == CHANGES_REQUESTED
        and slot.verdict.path == PATH_LOCAL
    ]
    if rejecting:
        lines.append(
            f"                 It skips a fresh CHANGES_REQUESTED ({', '.join(rejecting)}): "
            "push the fix it asks for, or have it re-review the PR as it stands "
            f"with `review-pr {number} --force`."
        )
    lines.append(
        "              c) Override a false block on ONE reviewer with "
        "`done-work --bypass-reviewer <name> "
        '--bypass-reviewer-reason "<r>"`.'
    )
    lines.append('              d) Merge with `done-work --bypass "<reason>"`.')
    lines.append(
        "              e) If no agent is configured, set `review.mode: human` or use --bypass."
    )
    return "\n".join(lines)


# ---- per-reviewer override (DEC-050) ---------------------------------


def _unknown_override_refusal(unknown: list[str], slot_labels: list[tuple[str, str]]) -> str:
    """Refusal text for a `--bypass-reviewer <name>` not in the resolved set.

    A hard error (DEC-050 Decision 5) — a typo, or a name dropped by
    reclassification/uninstall, must not silently no-op. Names the offending
    name(s) AND the full freshly-resolved required set so the operator sees
    exactly what is overridable this invocation.
    """
    resolved = [label for _name, label in slot_labels]
    return "\n".join(
        [
            "[refused] --bypass-reviewer named a reviewer not in the freshly-"
            "resolved required set (DEC-050).",
            f"            → not required: {', '.join(unknown)}",
            f"            → resolved required set: {', '.join(resolved) or '(none)'}",
            "            A per-reviewer override must name a reviewer this PR "
            "actually requires — check for a typo, or a reviewer dropped by "
            "reclassification / a capability uninstall / a contribution opt-out.",
            "            Remediation:",
            "              a) Re-run naming a reviewer from the resolved set above.",
            '              b) Merge with `done-work --bypass "<reason>"` for a '
            "whole-gate override.",
        ]
    )


def _all_slots_override_warning(required_set_all: set[str]) -> str:
    """Warning text when `--bypass-reviewer` covers EVERY required slot (D6).

    Overriding every slot equals the whole-gate bypass by other means —
    allowed (it is audited), but N per-reviewer audits are noisier than one
    honest `--bypass`. A warning, not a refusal.
    """
    return (
        "[warn] --bypass-reviewer covers EVERY required reviewer "
        f"({', '.join(sorted(required_set_all))}) — this equals a whole-gate "
        'bypass. Consider `done-work --bypass "<reason>"` instead (one honest '
        "audit rather than N per-reviewer overrides). Proceeding (DEC-050)."
    )


def _build_override_audits(
    *,
    slots: list[_Slot],
    comments: list,
    freshness: FreshnessRule,
    head: str,
    contributed_by: dict[str, str],
    remote_reviewer_ok,
    local_reviewer_ok,
) -> list[_OverrideAudit]:
    """One `_OverrideAudit` per overridden slot, with its state at override time
    (DEC-050 Decision 4).

    Driven by the `_Slot` records, so it inherits their properties: exactly ONE
    audit per overridden reviewer however many times `--bypass-reviewer` named it
    (a repeated flag used to post the same waiver twice), and a redundant
    override is recorded AS redundant rather than claiming a waiver that did not
    happen.

    Returns immediately when nothing was overridden, so the ordinary merge pays
    no comment re-parse at all.

    The state records why the reviewer's fresh-APPROVED slot was empty when
    overridden — the three states the DEC names (`none` / a fresh
    `CHANGES_REQUESTED` / a stale `APPROVED`). Telling a *stale* APPROVED apart
    from no verdict at all needs the reviewer's latest verdict irrespective of
    freshness, which the gate's read drops by design; so this reads the gate's
    own candidates (`gate_candidates`) — before freshness, with the SAME
    membership and author-exclusion predicates the gate used (passed in, never
    re-derived). The freshness difference is the point; a membership difference
    would not be — an unfiltered read here let the PR author's own
    self-approval, which the gate correctly refuses to count, describe what the
    override waived (ADR-042's named anti-pattern). This read never feeds the
    gate DECISION, which is already settled in `slots`.
    """
    overridden = [slot for slot in slots if slot.overridden]
    if not overridden:
        return []
    latest = gate_candidates(
        comments,
        remote_reviewer_ok=remote_reviewer_ok,
        local_reviewer_ok=local_reviewer_ok,
    )
    # `latest` is sorted local-before-remote, so `_most_blocking`'s first-seen
    # tie-break keeps the prior local-first preference on a severity tie.
    by_name: dict[str, list[Verdict]] = {}
    for verdict in latest:
        by_name.setdefault(verdict.reviewer, []).append(verdict)

    approved_labels = [slot.label for slot in slots if slot.approved]
    audits: list[_OverrideAudit] = []
    for slot in overridden:
        state, url = _describe_override_state(
            _most_blocking(by_name.get(slot.reviewer, []), freshness),
            freshness,
        )
        audits.append(
            _OverrideAudit(
                reviewer=slot.reviewer,
                capability=contributed_by.get(slot.reviewer),
                state=state,
                block_comment_url=url,
                head=head,
                redundant=slot.approved,
                others_approved=tuple(label for label in approved_labels if label != slot.label),
                others_overridden=tuple(
                    other.label for other in overridden if other.reviewer != slot.reviewer
                ),
            )
        )
    return audits


def _most_blocking(verdicts: list[Verdict], freshness: FreshnessRule) -> Verdict | None:
    """The verdict that best describes a slot: the most blocking one.

    Used wherever a reviewer posted on both registered paths and a surface must
    report ONE verdict — the refusal's status token and the DEC-050 audit's state
    at override time. Most-blocking is the faithful choice: an active block must
    never be masked by an APPROVED (or a stale verdict) from the other path.
    Ties keep the first-seen verdict, so the caller's ordering decides.
    """
    best: Verdict | None = None
    for verdict in verdicts:
        if best is None or (
            _verdict_severity(verdict, freshness) > _verdict_severity(best, freshness)
        ):
            best = verdict
    return best


def _verdict_severity(verdict: Verdict, freshness: FreshnessRule) -> int:
    """Rank a verdict by how much it blocks the gate. Higher = more blocking:

        0  a fresh APPROVED           — satisfies the gate; override redundant
        1  a stale APPROVED           — no longer counts
        2  a stale CHANGES_REQUESTED  — a recorded block, now stale
        3  a fresh CHANGES_REQUESTED  — an active block

    Freshness is the gate's own rule (`freshness`, #1179). `Verdict.token` is
    `APPROVED` or `CHANGES_REQUESTED` by construction — `parse_verdict_line`
    recognises no third token — so there is no other case to rank.
    """
    fresh = freshness.is_fresh(verdict)
    if verdict.token == CHANGES_REQUESTED:
        return 3 if fresh else 2
    return 0 if fresh else 1


def _describe_override_state(
    verdict: Verdict | None, freshness: FreshnessRule
) -> tuple[str, str | None]:
    """Human description + block-comment URL for a reviewer's state at override.

    Returns `(state, block_comment_url)`. `verdict` is the reviewer's
    most-blocking marker-carrying verdict from a gate-countable identity, or
    `None` when there was none. Freshness is the gate's own rule (`freshness`,
    #1179); a stale verdict's state carries the rule's reason — the head it
    reviewed and what changed since. `Verdict.token` is `APPROVED` or
    `CHANGES_REQUESTED` by construction, so those are the only cases to
    describe.
    """
    if verdict is None:
        # "Nothing the gate counts" rather than "nothing posted": this also
        # covers a verdict the gate discarded on identity (the PR author's own
        # self-approval, DEC-028 step 3). Reporting that as the reviewer's state
        # would misdescribe what the override actually waived.
        return "none (no verdict the gate counts)", None
    assessment = freshness.assess(verdict)
    fresh = assessment.fresh
    if verdict.token == CHANGES_REQUESTED:
        url = verdict.url or None
        if fresh:
            return "a fresh CHANGES_REQUESTED (an active block)", url
        return f"a stale CHANGES_REQUESTED ({assessment.reason})", url
    if fresh:
        # Overriding an already-fresh-APPROVED reviewer is redundant but
        # allowed — record it honestly rather than pretend it was blocked.
        return "a fresh APPROVED (override redundant)", None
    return f"a stale APPROVED ({assessment.reason})", None


# ---- side-effects ----------------------------------------------------


def _bypass_audit_body(reason: str, head: str, key: str) -> str:
    """The whole-gate bypass audit comment: kind marker, reason, the short PR head
    the bypass was made against (two bypasses with the same reason either side
    of a force-push would otherwise read identically), idempotency key."""
    return (
        f"{BYPASS_AUDIT_MARKER}\n\n"
        f"Approved by bypass: {reason.strip()}\n\n"
        f"Approval gate bypassed at PR head {short_sha(head)}.\n\n"
        f"{key}"
    )


def _post_bypass_audit_idempotent(
    issue_number: int, reason: str, config: dict, *, head: str = ""
) -> bool:
    """Post the whole-gate bypass audit to the issue, once per (reason, head)."""
    key = _bypass_audit_key(BYPASS_AUDIT_WRITER, reason, head)
    return post_audit_once(
        "issue",
        issue_number,
        key,
        _bypass_audit_body(reason, head, key),
        config,
        run=gh_run,
        present_note="bypass audit comment already present; idempotent skip",
    )


@dataclass(frozen=True)
class _RollupReading:
    """What `gh pr view --json statusCheckRollup` answered: the PR's checks —
    none where no check has reported — or, in `problem`, why there is no
    answer, which is not an answer of no checks (#1946)."""

    checks: tuple[dict, ...] = ()
    problem: str = ""


def _gh_get_status_rollup(pr_number: int | None, config: dict) -> _RollupReading:
    """Read the PR's `statusCheckRollup` for the CI-status gate (#498).

    GitHub answers an empty rollup for a PR no check reported on, which the
    gate passes only where the PR's base requires no check (#1965). A call
    that fails, an answer that is not JSON, and one that carries no list of
    checks are no answer: `problem` names which, and the gate refuses on it
    (#1946).
    """
    if pr_number is None:
        return _RollupReading(problem="the PR has no number to read its checks by")
    try:
        proc = gh_run(
            ["gh", "pr", "view", str(pr_number), "--json", "statusCheckRollup"],
            config,
            check=False,
        )
    except OSError as exc:
        return _RollupReading(problem=f"`gh` could not be run ({exc})")
    if proc.returncode != 0:
        return _RollupReading(
            problem=" ".join((proc.stderr or "").split()) or f"gh exited {proc.returncode}"
        )
    try:
        data = json.loads(proc.stdout)
    except ValueError:
        return _RollupReading(problem="gh's answer is not JSON")
    rollup = data.get("statusCheckRollup") if isinstance(data, dict) else None
    if not isinstance(rollup, list) or not all(isinstance(check, dict) for check in rollup):
        return _RollupReading(problem="gh's answer carries no statusCheckRollup")
    return _RollupReading(tuple(rollup))


def _gh_get_required_checks(base: str, config: dict) -> RequiredChecks:
    """Read the checks the PR's base branch requires, for a rollup with no
    check (#1965), through the pm `gh` helper (`_lib.ci_checks`)."""
    return read_required_checks(base, config, gh_run)


def _ci_unreadable_refusal(pr_number: int | None, problem: str) -> str:
    """Refusal text when the PR's checks cannot be read (#1946)."""
    return (
        f"[refused] CI-status gate for PR #{pr_number}: its checks could not be read "
        f"({problem}). Nothing was changed.\n"
        "          → no answer is not an answer of no checks: the gate refuses rather "
        "than merge a head whose checks it never saw. Run done-work again once GitHub "
        "answers. --bypass-ci does not clear checks that were never read."
    )


def _ci_bypass_audit_body(
    reason: str,
    failing_checks: tuple[str, ...],
    key: str,
    head: str = "",
) -> str:
    """Render the CI-bypass audit comment — the shape shared with `merge-pr`
    (`_lib.audit.render_ci_bypass_audit_body`) under this script's kind marker."""
    return render_ci_bypass_audit_body(
        CI_BYPASS_AUDIT_MARKER,
        reason,
        failing_checks,
        head,
        key,
    )


def _post_ci_bypass_audit(
    pr_number: int | None,
    reason: str,
    failing_checks: tuple[str, ...],
    config: dict,
    *,
    head: str = "",
) -> bool:
    """Post the CI-bypass audit comment to the PR, once per (reason, head)."""
    key = _bypass_audit_key(CI_BYPASS_AUDIT_WRITER, reason, head)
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


def _override_scope_sentence(audit: _OverrideAudit) -> str:
    """The one sentence stating what this override actually did to the gate.

    Derived from the gate's own slot records rather than asserted, because a
    fixed claim ("every other required reviewer still gated") is reachably FALSE
    in two states: a *redundant* override, where the slot was satisfied by review
    and this record's own state line says so; and an *all-slots* override, where
    no other reviewer gated at all — the case whose stderr nudge evaporates while
    this comment stays on the PR forever.
    """
    if audit.redundant:
        return (
            f"`{audit.reviewer}` had a fresh APPROVED anyway, so this override "
            "was REDUNDANT — the slot was satisfied by review, not by this "
            "override (project-management:DEC-050)."
        )
    if audit.others_overridden and not audit.others_approved:
        return (
            "Every required reviewer's slot was overridden for this merge (also: "
            f"{', '.join(audit.others_overridden)}), so no reviewer gated it. "
            'That equals a whole-gate bypass, for which `--bypass "<reason>"` is '
            "the one honest audit (project-management:DEC-050)."
        )
    if audit.others_approved:
        also = (
            f" (also overridden: {', '.join(audit.others_overridden)})"
            if audit.others_overridden
            else ""
        )
        return (
            "This reviewer's slot is satisfied-by-override for this merge; "
            f"{', '.join(audit.others_approved)} still gated it on a genuine "
            f"APPROVED{also} (project-management:DEC-050)."
        )
    return (
        f"`{audit.reviewer}` was the ONLY required reviewer, so this override "
        "waived the whole approval gate (project-management:DEC-050)."
    )


def _reviewer_override_audit_body(
    audit: _OverrideAudit,
    reason: str,
    capability_root: Path | None = None,
) -> str:
    """Render one per-reviewer-override audit comment (DEC-050 Decision 4).

    The headline is the ONE canonical audit line DEC-049 fixes — rendered from
    `validation-severity.yaml`'s `audit_comment_template` through the shared
    `_lib.audit` helper, carrying the uniform `<!-- pkit-audit -->` marker — so
    this writer does not fork the format. The per-reviewer detail DEC-050
    requires (which reviewer, its provenance, its state at override time, the
    block link, and what the override did to the rest of the gate) is additive
    prose BELOW that line: the template carries the reason and has no fields
    for the rest. It names nobody beside the account that posts it (DEC-078
    point 2). The DEC-050 idempotency key closes the comment.

    PROSE and verdict-grammar-distinct by construction: the first line is the
    `<!-- pkit-audit -->` marker (an HTML comment), no line matches the DEC-028
    verdict grammar (`Reviewer agent: …` / `Reviewer agent (local, <name>): …`),
    and the DEC-028 verdict marker (`<!-- pkit-verdict -->`) is never emitted —
    so neither the gate's verdict reader nor ADR-042's read surface counts it.
    """
    provenance = (
        f"required by capability `{audit.capability}`" if audit.capability else "baseline reviewer"
    )
    reason = reason.strip()
    lines = [
        render_audit_comment(capability_root, reason),
        "",
        f"Overridden reviewer `{audit.reviewer}` ({provenance}).",
        f"Reviewer state at override time: {audit.state}.",
    ]
    if audit.block_comment_url:
        lines.append(f"Block comment: {audit.block_comment_url}")
    lines.append(_override_scope_sentence(audit))
    lines.append("")
    lines.append(_reviewer_override_key(audit.reviewer, reason, audit.head))
    return "\n".join(lines)


def _post_reviewer_override_audit(
    pr_number: int | None,
    audit: _OverrideAudit,
    reason: str,
    config: dict,
    *,
    capability_root: Path | None = None,
    comments: list | None = None,
) -> bool:
    """Post one per-reviewer-override audit comment to the PR, idempotently.

    Idempotency is keyed by the per-(reviewer, reason, HEAD) key (DEC-050): a
    re-run of the identical override on an unchanged HEAD is a no-op, while
    overriding a DIFFERENT reviewer, the same reviewer for a DIFFERENT reason, or
    the same override after NEW COMMITS carries a distinct key and posts its own
    audit against the freshly-computed state. Only an own, unedited comment
    with the exact body counts, so no other commenter can suppress it (#902).

    This comment is posted regardless of the DEC-049 `audit.projection` level.
    That knob controls how much of the *engine journal* is projected onto GitHub,
    and the journal has no shape for a gate override — its entries are state
    moves (`pkit process move`), and a per-reviewer waiver is not one. So this
    comment is not a projection of a canonical record; it IS the record, and
    `off` would delete the DEC-050 trail rather than quieten it. Wiring the knob
    here needs the journal to carry the event first — a DEC-049 question, not a
    call this writer can make.
    """
    return post_audit_once(
        "pr",
        pr_number,
        _reviewer_override_key(audit.reviewer, reason, audit.head),
        _reviewer_override_audit_body(audit, reason, capability_root),
        config,
        run=gh_run,
        comments=comments,
        present_note=(
            f"reviewer-override audit for `{audit.reviewer}` already present; idempotent skip"
        ),
        posted_note=f"reviewer-override audit posted for `{audit.reviewer}`",
    )


# ---- PR-placeholder helpers ------------------------------------------

# Body-format descriptor for the PR placeholder check (mirrors the
# issue-side body-format.yaml structure).  ## Test plan is the only
# required checkbox section in PR.md.
_PR_BODY_FORMAT: dict = {
    "bodies": {
        "pr": {
            "required_sections": [
                {
                    "heading": "## Test plan",
                    "has_checkboxes": True,
                    "severity": "[validation-severity:hard-reject]",
                    "purpose": (
                        "Checkboxes describing the testing strategy. "
                        "Omit the section entirely for trivial changes; "
                        "when present, at least one authored item is required."
                    ),
                },
            ],
        },
    },
}


def _gh_get_pr_body(pr_number: int | None, config: dict) -> str | None:
    """Fetch the PR body via `gh pr view`.  Returns None on failure."""
    if pr_number is None:
        return None
    try:
        proc = gh_run(
            ["gh", "pr", "view", str(pr_number), "--json", "body"],
            config,
            check=False,
        )
    except FileNotFoundError:
        return None
    if proc.returncode != 0:
        return None
    try:
        data = json.loads(proc.stdout)
        body = data.get("body")
        return str(body) if body is not None else ""
    except (json.JSONDecodeError, KeyError):
        return None


def _check_pr_placeholder(
    pr_body: str,
    pr_number: int | None,
    capability_root: Path,
) -> list[tuple[str, str, str]]:
    """Run residual-placeholder detection on *pr_body* at PHASE_TRANSITION.

    Returns a list of ``(severity, label, detail)`` tuples — empty when clean.
    """
    return detect_placeholder_residuals(
        body=pr_body,
        structural_type="pr",
        body_format=_PR_BODY_FORMAT,
        capability_root=capability_root,
        phase=PHASE_TRANSITION,
    )


# ---- lead-in to done (#1162) -------------------------------------------

# The state the merge moves the issue done-work runs for into.
DONE_STATE = "done"

# The command whose declared transition is the merge's move to done.
MERGE_COMMAND = "done-work"


@dataclass(frozen=True)
class _LeadIn:
    """The declared move the issue makes ahead of the merge (#1162)."""

    from_state: str
    to_state: str

    def describe(self) -> str:
        return (
            f"{self.from_state} → {self.to_state} before the merge, "
            f"{self.to_state} → {DONE_STATE} after it (workflow.yaml declares the "
            f"merge's move to {DONE_STATE} from {self.to_state}, not from "
            f"{self.from_state}, for this issue's type)"
        )


def _lead_in_to_done(
    issue: dict | None,
    capability_root: Path,
    yaml_loader: YAML,
) -> _LeadIn | None:
    """The move the issue must make before the merge's move to done, or None.

    After the merge done-work runs `move-issue --to done`, and workflow.yaml
    says which states may make that move: the merge's move is the transition
    to done that done-work makes (:func:`_merge_moves_to_done`). For a Task it
    is Review → Done; its In Progress → Done is close-issue's, the close of a
    Task completed without a pull request (DEC-006). A Task whose PR was opened
    without `review-work` (from a worktree, say) is still In Progress when
    done-work runs. So done-work first makes the declared move that leads to
    the merge's move, In Progress → Review, and the merge then makes the
    declared Review → Done. The PR is open and ready by then (a draft is refused
    earlier), which is what Review means, so the move holds even if the merge
    that follows fails.

    Where the issue is, what type it is and what it may move to are read with
    the readers move-issue and start-work use, so this cannot disagree with the
    move it precedes. None when the issue needs no lead-in (it is done already,
    or the merge's move is declared from where it is), when no single declared
    move leads to the merge's move, or when the issue or its type cannot be
    read. The move to done then runs as it always has and reports what it finds.
    """
    if issue is None:
        return None
    labels = _label_names(issue)
    structural_type = infer_structural_type(
        str(issue.get("title") or ""),
        _read_schema(capability_root, "issue-types.yaml", yaml_loader),
        classification=_read_schema(
            capability_root,
            "classification.yaml",
            yaml_loader,
        ),
        labels=labels,
    )
    if structural_type is None:
        return None
    current = infer.infer_current_state(
        state=str(issue.get("state") or "").lower(),
        milestone=issue.get("milestone") or {},
        labels=labels,
        substrate_map=axis_labels.load_substrate_map(capability_root),
    )
    if current == DONE_STATE:
        return None
    workflow = _read_schema(capability_root, "workflow.yaml", yaml_loader)
    if _merge_moves_to_done(workflow, current, structural_type):
        return None
    for target in infer.legal_targets(workflow, current, structural_type):
        if target != current and _merge_moves_to_done(workflow, target, structural_type):
            return _LeadIn(from_state=current, to_state=target)
    return None


def _merge_moves_to_done(workflow: dict, state: str, structural_type: str) -> bool:
    """Whether workflow.yaml declares the merge's move to done — a transition
    done-work makes — from ``state`` for ``structural_type``.

    Another move to done from the same state, such as close-issue's close of a
    Task completed without a pull request, is not the merge's (DEC-006)."""
    type_token = f"[issue-types:{structural_type}]"
    return any(
        isinstance(t, dict)
        and t.get("from") == state
        and t.get("to") == DONE_STATE
        and t.get("command") == MERGE_COMMAND
        and type_token in (t.get("applies_to") or [])
        for t in infer.workflow_process(workflow).get("transitions") or []
    )


# ---- helpers -----------------------------------------------------------


# The fields each PR lookup asks for: an open PR's, to gate and merge it; a
# merged one's, to complete what follows its merge (#1011).
_OPEN_PR_FIELDS = (
    "number,isDraft,headRefName,headRefOid,title,isCrossRepository,baseRefName,"
    "headRepository,headRepositoryOwner"
)
_MERGED_PR_FIELDS = "number,headRefName,headRefOid,mergedAt,isCrossRepository,body"


@dataclass(frozen=True)
class _PrLookup:
    """What `gh pr list --head <branch>` answered: the branch's own PRs in the
    state asked for — or, in `problem`, why there is no answer, which is not an
    answer of none (#1203)."""

    prs: tuple[dict, ...] = ()
    problem: str = ""

    @property
    def first(self) -> dict | None:
        """The branch's PR: an open one, of which a branch has at most one."""
        return self.prs[0] if self.prs else None

    @property
    def merged_last(self) -> dict | None:
        """Of the branch's merged PRs, the one that merged last."""
        numbered = [pr for pr in self.prs if pr.get("number")]
        return max(numbered, key=lambda pr: str(pr.get("mergedAt") or ""), default=None)


def _lookup_prs(branch: str, state: str, fields: str, config: dict) -> _PrLookup:
    """The PRs from `branch` in `state` (`open`, `merged`), as gh lists them."""
    proc = gh_run(
        ["gh", "pr", "list", "--head", branch, "--state", state, "--json", fields],
        config,
        check=False,
    )
    if proc.returncode != 0:
        return _PrLookup(problem=(proc.stderr or "").strip() or f"gh exited {proc.returncode}")
    try:
        prs = json.loads(proc.stdout)
    except ValueError:
        return _PrLookup(problem="gh's answer is not JSON")
    if not isinstance(prs, list):
        return _PrLookup(problem="gh's answer is not a list of pull requests")
    return _PrLookup(
        tuple(pr for pr in prs if isinstance(pr, dict) and pr.get("headRefName") == branch)
    )


def _find_pr_for_branch(branch: str, config: dict) -> dict | None:
    """The open PR from `branch`, or None — when there is none, and when gh
    did not answer (a direct run's reading; a composing verb's tells the two
    apart through `_lookup_prs`)."""
    return _lookup_prs(branch, "open", _OPEN_PR_FIELDS, config).first


def _find_merged_pr_for_branch(branch: str, config: dict) -> dict | None:
    """The PR from `branch` merged last, or None (#1011): what a run finds when
    a merge queue merged the PR after the run that enqueued it returned."""
    return _lookup_prs(branch, "merged", _MERGED_PR_FIELDS, config).merged_last


def _issue_list(numbers) -> str:
    """`#1, #2` — how done-work's output names a set of issues."""
    return ", ".join(f"#{n}" for n in numbers)


def _posts_a_bypass(args: argparse.Namespace) -> bool:
    """Whether this run posts a bypass's audit comment: a write that is neither the
    merge nor a move after it, so the clash guard stays on it (DEC-093 point 1)."""
    return bool(args.bypass or args.bypass_ci or args.bypass_reviewer or args.bypass_clash)


@dataclass(frozen=True)
class _Landed:
    """The clone that lands an issue another instance owns, and that owner as a line
    names it: what the merge comment says (DEC-093 point 1)."""

    clone: instance_claims.Clone
    owner: str


def _owned_elsewhere(
    args: argparse.Namespace, clone: instance_claims.Clone, config: dict
) -> _Landed | None:
    """Whose the issue is, read before the merge, where another instance owns it;
    None where none does, or where it cannot be told, which a note says."""
    found = instance_claims.owned_elsewhere(args.issue_number, clone, config)
    if found.unread:
        print(
            f"[note] ownership: {found.unread}, so whose it is cannot be told, and a merge "
            "posts no comment naming who landed it.",
            file=sys.stderr,
        )
        return None
    return _Landed(clone, found.owner) if found.owner else None


def _owner_bypass(args: argparse.Namespace) -> dict[str, str]:
    """The reason this run's clash guard was bypassed with, for a move it
    composes, where one was given (DEC-035 point 6)."""
    reason = getattr(args, "bypass_owner", None)
    return {"bypass_owner": reason} if reason else {}


def _invoke_move_issue(
    issue_number: int,
    target: str,
    capability_root_arg: Path | None,
    *,
    confirmed: bool,
    merged_pr: int | None = None,
    bypass_owner: str | None = None,
    for_merge: int | None = None,
) -> int:
    """Move the issue to `target` through move-issue. `merged_pr` names the
    merged PR a move to done follows, so its journal entry carries the reason
    close-issue gives every other issue that PR closed. `bypass_owner` is the
    reason this run's clash guard was bypassed with: move-issue's guard finds
    its audit comment posted, and posts none of its own. `for_merge` names the PR
    a move outside the clash guard lands: one after the merge, or one before it
    under land-work (DEC-093 point 1)."""
    argv = [str(issue_number), "--to", target]
    if merged_pr is not None:
        argv += ["--merged-pr", str(merged_pr)]
    if for_merge is not None:
        argv += ["--for-merge", str(for_merge)]
    elif bypass_owner:
        argv += ["--bypass-owner", bypass_owner]
    return _run_sibling("move-issue.py", argv, capability_root_arg, confirmed=confirmed)


def _invoke_close_issue(
    issue_number: int,
    pr_number: int,
    capability_root_arg: Path | None,
    *,
    skip_checkbox_gate: bool,
    confirmed: bool,
    went_ahead: tuple[str, ...] = (),
) -> int:
    """Close one issue the merge closed, through the merged PR (#1086).

    `close-issue --mode pr-merge --pr <PR>` is the closure path for a Task whose
    work landed in a merged PR: an issue the merge left open is closed as
    completed (PR verified merged, checkbox gate, a reference comment), one
    GitHub already closed has its state label reconciled, and both run the
    closure cascade over their parents (DEC-006). An operator's
    `--skip-checkbox-gate` carries through, so the close does not refuse what
    the merge gate was told to let pass, and so does the go-ahead on each
    deferred build in `went_ahead` (DEC-087 point 5).
    """
    argv = [str(issue_number), "--mode", "pr-merge", "--pr", str(pr_number)]
    if skip_checkbox_gate:
        argv.append("--skip-checkbox-gate")
    for point in went_ahead:
        argv += [claim_closes.GO_AHEAD, point]
    return _run_sibling("close-issue.py", argv, capability_root_arg, confirmed=confirmed)


def _run_sibling(
    script: str,
    argv: list[str],
    capability_root_arg: Path | None,
    *,
    confirmed: bool,
) -> int:
    """Run a sibling pm verb non-interactively (`--yes`), passing the capability
    root through; its output streams into this run's. Returns its exit code.

    `confirmed` is this run's confirmation of a change in another repository
    — the operator's flag, or a yes at its prompt — which the sibling is
    handed as `--allow-foreign-repo`, so its own guard neither refuses nor
    asks again what the operator confirmed here; and it is handed nothing
    else."""
    cmd = [sys.executable, str(_HERE / script), *argv, "--yes"]
    if capability_root_arg is not None:
        cmd += ["--capability-root", str(capability_root_arg)]
    if confirmed:
        cmd.append("--allow-foreign-repo")
    proc = subprocess.run(cmd, check=False)
    return proc.returncode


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


def _label_names(issue: dict | None) -> list[str]:
    """The names of a fetched issue's labels; none for an unread issue."""
    return [
        lbl.get("name", "") if isinstance(lbl, dict) else str(lbl)
        for lbl in ((issue or {}).get("labels") or [])
    ]


def _read_schema(capability_root: Path, name: str, yaml_loader: YAML) -> dict:
    """A capability schema from `schemas/<name>`, or an empty mapping when it is
    missing or cannot be read — each caller says what an empty one means."""
    path = capability_root / "schemas" / name
    try:
        data = yaml_loader.load(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except Exception:
        data = {}
    return data if isinstance(data, dict) else {}


def _criteria_headings(capability_root: Path, yaml_loader: YAML) -> frozenset[str]:
    """The criteria-section headings from `schemas/body-format.yaml`, so the
    checkbox gate numbers boxes as `check-criterion` does. Fail-open to the
    historical literal when the schema cannot be read (`checkbox_headings`)."""
    return checkbox_headings(_read_schema(capability_root, "body-format.yaml", yaml_loader))


if __name__ == "__main__":
    sys.exit(main())
