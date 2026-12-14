#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
#   "pathspec>=0.12",
# ]
# ///
"""Project-management capability — edit-issue (verb-subject per DEC-020).

Methodology-aware body edit. Fetches the current issue body via
`gh issue view --json body`, applies the requested change (--body /
--body-file / --append / --title), validates the new state against
`body-format.yaml` + `titles.yaml` + `issue-types.yaml`, and writes
back via `gh issue edit --body-file`.

Validation is scoped to the field(s) being edited (#583): a title-only
edit validates the new title but not the untouched body (which may
predate the current body schema), and a body-only edit validates the new
body but not the untouched title. This lets a legacy issue take a clean
title edit without a full body rewrite.

`--milestone <number|title>` moves the issue to an OPEN milestone, resolved
exactly as `create-issue --milestone` resolves it; `--clear-milestone`
detaches it (#1049). The native Milestone field is written through the
substrate-write seam, and a first body line naming the old milestone as the
parent is rewritten to the new one (or removed, where the type's parent-ref
is optional), so the textual record and the native field keep agreeing. A
milestone edit never moves the issue in the lifecycle: where the issue's
state is read from its milestone alone (it carries no state label), a change
that would move it — scheduling a Todo issue, unscheduling a Backlog one — is
refused and the verb that owns that transition is named. A milestone change
takes `--reason` and posts an audit comment (from, to, why) before it writes,
and the issue's type must be one `issue-types.yaml` lets sit under a
milestone (#1016). Where the move brings a Task into a pool of workers, or
moves it from one pool to another, it is the person's act (DEC-061 point 6):
asked at a terminal, or `--yes` on their word, refused off a terminal without
it, and recorded in that audit comment. A move out of a pool, or within one,
asks nothing.

What the issue waits on ([project-management:DEC-085-issue-waits], [pkit:ADR-109]
points 8 and 9) is written through the waits seam's writer, apart from any other
edit: `--add-wait <N>` checks the wait and writes it, `--remove-wait <N>` removes
one, and `--waits-on-nothing` writes the declaration that a Task waits for
nothing, alone or with the removal of its last wait. The writer refuses a wait on
the issue itself, on an issue that is no issue of this repository, or on its own
ancestor, and, once the project turns the checks on, the removal of a Task's last
wait without the declaration. The whole edit is checked before anything is
written, so one refusal writes nothing of it; adds run before removals.

A body edit writes the body as given. Each typed `Blocked by: #N` line it adds that
the writer would refuse, or that lies in the form the project did not select, is
reported, a line reworded reporting nothing anew. An edit that leaves a Task
declaring neither a wait nor that it waits for nothing is a hard-reject finding
once the project turns the checks on with `waits_checks` as the default branch holds
it, and a warning before then; text that places a Task after an open issue no wait
names, or cites a record its branch does not hold as accepted, is a warning.

A body edit checks the body's claims on deferred builds and its watch
([project-management:DEC-087-deferred-builds-claimed] points 1 to 3), read through
`_lib/build_claims` and checked by `_lib/claim_filing`: a `Builds:` line whose point
is not in the form DEC-087 point 1 gives, a `Watches:` line with no start or beside a
`Builds:` line, and a watch issue with a parent, an issue or a milestone, whether its
first line, its native parent or its milestone, are hard-reject findings. A watch
issue needs no parent-ref first line. A claim of a point the default branch does not
hold as a deferred build owed, where the issue records no open wait on another issue,
and a claim that records no wait on a watch issue, are warnings. `--milestone` on a
watch issue is refused, exit 1.

A body edit may not take the issue off an integration branch that has not merged
(DEC-085 point 8): until a merged pull request brings `integration/<slug>` into the
default branch, or its owner closes as not planned, an edit that removes the
branch's marker from any issue, the owner's own among them, or whose first line
moves an issue that names the branch under a parent outside the branch's owner, or
under no issue, a first line that named one naming a milestone or going, is
a hard-reject finding once the project turns the checks on, which `--force` does not
clear, and a warning where the key could not be read. So is an edit where it cannot
be told whether the branch still holds the issue. A Task leaves its integration
branch only by being closed as not planned and filed anew outside it. With the key
off, nothing of this is read.

A body edit that removes the `Integration:` marker from a child of the branch's
owner, an issue under the one whose body first names the branch, is refused at
the severity `body-format.yaml`'s `removal_authorisation_severity` gives it,
bypassable-with-audit: a child leaves the branch's scope only on the person's
word (`git-conventions.yaml`'s `propagation_rule`). An issue whose owner cannot
be told is taken for a child. `--bypass-marker "<reason>"` writes it, posting
the reason on the issue as an audit comment first
([project-management:DEC-103-comments-read-alike] point 5). Where the refusal
above, of an edit that takes the issue off a branch that has not merged,
applies, no flag clears it.

Refuses on hard-reject validation findings, and on any a schema declares
bypassable-with-audit; warns on warning-level findings. `--force` is the
operator override of a hard-reject finding (the `--force` layer per DEC-046
point 2), recording an audit comment, save the refusal of an edit that takes the
issue off an integration branch, which it does not clear. `--bypass "<reason>"`
is the override of a bypassable-with-audit finding of the title and body checks,
the marker's removal aside: the reason is posted on the issue as an audit
comment before the edit (DEC-046 point 1, DEC-103 point 5). `--force` clears no
such finding.

Membership gate per DEC-021 runs at startup.

The clash guard (DEC-035 point 6) runs before anything is written, where this
clone set an instance id or holds a seat of a topology: an edit of an issue
another instance owns is refused at bypassable-with-audit (DEC-014), through
`_lib/instance_claims`. `--bypass-owner "<reason>"` posts the reason on the
issue as an audit comment first. In a project with a topology, a claim whose
clone no longer holds its seat is no claim, and one that cannot be judged
refuses (DEC-059 point 9). Before the guard, a clone that took a seat confirms
it on the seat's state issue, and the edit refuses where it cannot (DEC-059
point 6).

Self-contained via PEP 723; runs via
  uv run --script .pkit/capabilities/project-management/scripts/edit-issue.py 42 --body-file new-body.md

Or via the dispatcher (per COR-021):
  pkit project-management edit-issue 42 --append "Additional context..."

Exit codes:
  0  edited (or dry-run reported, or nothing to change)
  1  membership refusal / validation refusal, a bypassable finding with no
     bypass among them / a milestone edit that would
     move the issue in the lifecycle or orphan its parent-ref / the clash
     guard refused an issue another instance owns / this clone's seat could
     not be confirmed / a move into a pool off a terminal without --yes / the
     writer refused a wait or its removal
  2  usage error (issue not found; no mode specified; milestone matches no
     open milestone)
  3  gh failure, an audit comment a bypass posts among them, or a write of a
     wait failed or was cut short
"""  # noqa: E501 — a usage line is a command, kept whole

from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
import contextlib

from _lib import (
    axis_labels,
    body_parent_ref,
    body_rules,
    bootstrap_gate,
    build_claims,
    bypass_audit,
    claim_filing,
    containment,
    decision_ids,
    instance_claims,
    integration_marker,
    pools,
    provenance,
    session_guard,
    sync_switch,
    title_rules,
    use_case_citations,
    wait_filing,
    wait_gates,
    wait_writes,
    waits,
    waits_key,
)
from _lib import lifecycle_inference as infer
from _lib.audit import audit_key
from _lib.comment import post_audit_once
from _lib.gh import gh_get_issue, gh_run, load_adopter_config
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)
from _lib.milestone import Milestone, list_open_milestones, resolve_milestone
from _lib.structural_type import infer_structural_type
from _lib.substrate_writes import clear_milestone, write_milestone

SEVERITY_HARD_REJECT = "hard-reject"
SEVERITY_BYPASSABLE = "bypassable-with-audit"
SEVERITY_WARNING = "warning"

# The milestone-change audit comment (#1016): its kind marker (the shape
# handoff-issue's audit uses) and the writer name in its idempotency key.
MILESTONE_AUDIT_MARKER = "<!-- pkit-hook: edit-issue-milestone -->"
MILESTONE_AUDIT_WRITER = "edit-issue-milestone"


@dataclass(frozen=True)
class Finding:
    severity: str
    label: str
    detail: str


@dataclass(frozen=True)
class MilestoneEdit:
    """A requested milestone change: the issue's milestone now, and after.

    ``None`` on either side means no milestone — so a ``target`` of ``None``
    is a `--clear-milestone`.
    """

    current: Milestone | None
    target: Milestone | None

    @property
    def changed(self) -> bool:
        return _milestone_number(self.current) != _milestone_number(self.target)

    def describe(self) -> str:
        return f"{_milestone_label(self.current)} → {_milestone_label(self.target)}"


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Edit a GitHub issue's body or title. Validates the new state "
            "against the methodology's body + title rules before writing."
        ),
    )
    parser.add_argument(
        "issue_number",
        type=int,
        help="GitHub issue number.",
    )
    g = parser.add_mutually_exclusive_group()
    g.add_argument(
        "--body",
        default=None,
        help=("Replace the body with the supplied text. Pass `-` to read from stdin."),
    )
    g.add_argument(
        "--body-file",
        type=Path,
        default=None,
        help="Replace the body with the contents of this file.",
    )
    g.add_argument(
        "--append",
        default=None,
        help="Append the supplied text to the existing body (with a blank line separator).",
    )
    parser.add_argument(
        "--title",
        default=None,
        help="Replace the title (passed to `gh issue edit --title`).",
    )
    milestone_group = parser.add_mutually_exclusive_group()
    milestone_group.add_argument(
        "--milestone",
        default=None,
        metavar="M",
        help=(
            "Move the issue to this OPEN milestone — its number (e.g. `6`) or "
            "exact title, validated as `create-issue --milestone` validates it. "
            "A first body line naming the old milestone is rewritten to the "
            "new one. Refused when it would move the issue in the lifecycle "
            "(scheduling a Todo issue is `promote-issue --milestone`)."
        ),
    )
    milestone_group.add_argument(
        "--clear-milestone",
        action="store_true",
        help=(
            "Detach the issue from its milestone. Refused when the body's "
            "first line names that milestone as the issue's required parent, "
            "or when it would move the issue in the lifecycle."
        ),
    )
    parser.add_argument(
        "--add-wait",
        type=int,
        action="append",
        default=None,
        metavar="N",
        help=(
            "Write a wait of the issue on issue N through the waits writer (DEC-085): "
            "checked, then written in the project's form. Repeat for more. Edits "
            "waits only: no other change goes with it."
        ),
    )
    parser.add_argument(
        "--remove-wait",
        type=int,
        action="append",
        default=None,
        metavar="N",
        help=(
            "Remove the issue's wait on issue N through the waits writer. Repeat for "
            "more. With the checks on, the removal of a Task's last wait carries "
            "--waits-on-nothing."
        ),
    )
    parser.add_argument(
        "--waits-on-nothing",
        action="store_true",
        help=(
            "Declare that the Task waits for nothing (DEC-085 point 6): alone, on a "
            "Task with no wait, or with the removal of its last wait."
        ),
    )
    parser.add_argument(
        "--reason",
        default=None,
        help=(
            "Why the milestone changes — required with --milestone / "
            "--clear-milestone and recorded in the audit comment the change "
            "posts (who scheduled what, and why, as promote-issue records it)."
        ),
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help=(
            "Operator override of the hard-reject validation findings that refuse "
            "an edit, with an audit comment (the `--force` layer per DEC-046 point "
            "2 — a hard-reject is force-overridable out of band). It clears no "
            "bypassable-with-audit finding, which --bypass or --bypass-marker "
            "clears, and no edit that takes the issue off an integration branch "
            "that has not merged (DEC-085 point 8)."
        ),
    )
    parser.add_argument(
        "--bypass-owner",
        default=None,
        metavar="REASON",
        help=(
            "Bypass the clash guard, which refuses an edit of an issue another "
            "instance owns (bypassable-with-audit per DEC-014, DEC-035 point 6): "
            "the reason is posted on the issue as an audit comment before the edit. "
            "Qualified per DEC-046, since --bypass is the validation stop's."
        ),
    )
    parser.add_argument(
        "--bypass",
        default=None,
        metavar="REASON",
        help=(
            "Write past the bypassable-with-audit findings of the title and body "
            "checks, the marker's removal aside (DEC-014, DEC-046 point 1): the "
            "reason is posted on the issue as an audit comment before the edit "
            "(DEC-103 point 5). Pass it on the person's word."
        ),
    )
    parser.add_argument(
        "--bypass-marker",
        default=None,
        metavar="REASON",
        help=(
            "Remove the `Integration:` marker from a child of the branch's owner, "
            "which is refused otherwise (bypassable-with-audit; a child leaves the "
            "branch's scope only on the person's word): the reason is posted on the "
            "issue as an audit comment before the edit (DEC-103 point 5). It does "
            "not clear an edit that takes the issue off a branch that has not merged "
            "(DEC-085 point 8)."
        ),
    )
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
        help="Print the plan + findings; do not invoke gh.",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip the confirmation prompt.",
    )
    session_guard.add_override_argument(parser)
    args = parser.parse_args()

    milestone_requested = args.milestone is not None or args.clear_milestone
    waits_requested = bool(args.add_wait or args.remove_wait or args.waits_on_nothing)
    others_requested = (
        args.body is not None
        or args.body_file is not None
        or args.append is not None
        or args.title is not None
        or milestone_requested
    )
    if not others_requested and not waits_requested:
        print(
            "error: nothing to edit. Pass --body, --body-file, --append, "
            "--title, --milestone, --clear-milestone, --add-wait, --remove-wait "
            "or --waits-on-nothing.",
            file=sys.stderr,
        )
        return 2
    if waits_requested and others_requested:
        print(
            "error: --add-wait, --remove-wait and --waits-on-nothing edit the issue's "
            "waits alone; make any other edit apart.",
            file=sys.stderr,
        )
        return 2
    reason = (args.reason or "").strip()
    if milestone_requested and not reason:
        print(
            "error: a milestone change records why it was made: pass --reason "
            '"<why>" (the audit comment carries it).',
            file=sys.stderr,
        )
        return 2
    if reason and not milestone_requested:
        print(
            "error: --reason goes with --milestone / --clear-milestone; a title "
            "or body edit carries none.",
            file=sys.stderr,
        )
        return 2

    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(
            f"error: {CAPABILITY_NAME} capability not found.",
            file=sys.stderr,
        )
        return 2

    # Prerequisite gate (#747): refuse on an un-bootstrapped project rather
    # than operating on assumed defaults. See _lib/bootstrap_gate.py.
    if not bootstrap_gate.enforce("edit-issue", capability_root=capability_root):
        return 2

    yaml_loader = YAML(typ="safe")
    config = load_adopter_config(capability_root)
    members = _read_members(capability_root, yaml_loader)
    invoker = resolve_invoker_identity(config=config)
    membership = check_membership(members, invoker)
    if not membership.allowed:
        print(membership.refusal_message, file=sys.stderr)
        return 1

    # Foreign-repo mutation guard (COR-039 / ADR-034) — gate before any gh
    # mutation: target repo (cwd) vs session anchor (CLAUDE_PROJECT_DIR).
    if not session_guard.enforce(override=args.allow_foreign_repo):
        return 1

    issue_types = _read_yaml(capability_root / "schemas" / "issue-types.yaml", yaml_loader)
    titles = _read_yaml(capability_root / "schemas" / "titles.yaml", yaml_loader)
    body_format = _read_yaml(capability_root / "schemas" / "body-format.yaml", yaml_loader)
    classification = _read_yaml(capability_root / "schemas" / "classification.yaml", yaml_loader)

    issue = _gh_get_issue(args.issue_number, config)
    if issue is None:
        return 2

    if waits_requested:
        return _edit_waits(
            args,
            capability_root=capability_root,
            config=config,
            invoker=invoker,
            issue_types=issue_types,
            classification=classification,
            title=str(issue.get("title", "")),
        )

    current_title = str(issue.get("title", ""))
    # Work footer-free internally: strip any provenance region on read so
    # the edit, validation, and --append all operate on real body content;
    # the seam re-stamps exactly one footer on write (ADR-037).
    current_body = provenance.strip_footer(str(issue.get("body") or ""))

    # Compute the new title + body.
    new_title = args.title if args.title is not None else current_title
    new_body = _compute_new_body(current_body, args)
    if new_body is None:
        return 2  # error already printed

    # Scope validation to the field(s) actually being edited (#583). A
    # title-only edit validates the new title but not the untouched body (which
    # may predate the current body schema); a body-only edit validates the new
    # body but not the untouched title.
    title_changed = args.title is not None
    body_changed = args.body is not None or args.body_file is not None or args.append is not None

    # A milestone move (#1049): resolved and checked before anything is shown
    # as a plan, and the first line follows it. Rewriting that line is not a
    # body edit for validation's purposes — the form is preserved — so it does
    # not pull an untouched legacy body into validation.
    milestone_edit: MilestoneEdit | None = None
    first_line_moved = False
    if milestone_requested:
        planned = _plan_milestone(
            args,
            issue,
            config=config,
            substrate_map=axis_labels.load_substrate_map(capability_root),
            structural_type=infer_structural_type(
                new_title, issue_types, classification=classification
            ),
            issue_types=issue_types,
        )
        if isinstance(planned, int):
            return planned
        milestone_edit = planned
        # A watch issue sits under no parent, a milestone among them (DEC-087 point 2).
        if milestone_edit.target is not None and build_claims.read(new_body).is_watch:
            print(
                f"error: #{args.issue_number} is a watch issue, whose `## "
                f"{build_claims.SECTION}` section states a build's start, and a watch issue "
                "has no parent, a milestone among them (DEC-087 point 2); nothing was written.",
                file=sys.stderr,
            )
            return 1
        followed = _follow_milestone_in_first_line(
            new_body,
            milestone_edit,
            issue_number=args.issue_number,
            parent_ref_optional=_parent_ref_optional(new_title, issue_types, classification),
        )
        if followed is None:
            return 1
        first_line_moved = followed != new_body
        new_body = followed

    writes_issue = title_changed or body_changed or first_line_moved
    writes_milestone = milestone_edit is not None and milestone_edit.changed

    # A Task brought into a pool, or moved between pools, is the person's act
    # (DEC-061 point 6); one taken out of a pool asks nothing.
    pool_move = pools.Move(False)
    if (
        writes_milestone
        and milestone_edit is not None
        and _is_task(new_title, issue_types, classification)
    ):
        pool_move = pools.move(
            _milestone_number(milestone_edit.current),
            _milestone_number(milestone_edit.target),
            rows=list_open_milestones(config, gh=lambda argv: gh_run(argv, config, check=False)),
            capability_root=capability_root,
        )

    print(f"edit-issue: #{args.issue_number}")
    print(f"  current title: {current_title}")
    if args.title is not None:
        print(f"  new title:     {new_title}")
    if writes_issue:
        print(f"  body change:   {len(current_body)} → {len(new_body)} chars")
    if milestone_edit is not None:
        print(f"  milestone:     {milestone_edit.describe()}")
    if pool_move.asks:
        print(f"  pool:          {pool_move.said()}  (the person's consent, DEC-061 point 6)")
    if first_line_moved:
        target_number = _milestone_number(milestone_edit.target) if milestone_edit else None
        print(
            "  first line:    "
            + (
                body_parent_ref.milestone_line(target_number)
                if target_number is not None
                else "(milestone parent-ref removed)"
            )
        )

    if not writes_issue and not writes_milestone:
        # Only a milestone flag can get here: every other flag writes the issue.
        print(
            f"\n[noop] #{args.issue_number}'s milestone is already "
            f"{_milestone_label(milestone_edit.target if milestone_edit else None)}; "
            "nothing to change."
        )
        return 0

    # Validate the new state, scoped to the edited axes.
    findings: list[Finding] = []
    # The records a body cites, looked up once for the check of the ids it cites and
    # for the waits' hints.
    cited_records = decision_ids.once()
    if title_changed or body_changed:
        findings = _validate(
            title=new_title,
            body=new_body,
            issue_types=issue_types,
            titles=titles,
            body_format=body_format,
            classification=classification,
            check_title=title_changed,
            check_body=body_changed,
            # The use-case point (DEC-054): read only for a body edit whose
            # Feature or Task body cites a use case.
            use_cases=use_case_citations.read_point if body_changed else None,
            # The records (DEC-010): asked of the backbone only for a body
            # edit whose body cites a decision id.
            records=cited_records if body_changed else None,
        )
        if body_changed:
            # What the body's waits say (DEC-085, ADR-109 point 8): the typed lines
            # it adds, its declaration, and its hints.
            findings += _waits_findings(
                args.issue_number,
                before=current_body,
                body=new_body,
                title=new_title,
                capability_root=capability_root,
                config=config,
                issue_types=issue_types,
                classification=classification,
                records=cited_records,
            )
            # What the body claims of deferred builds, and what it watches (DEC-087
            # points 1 to 3).
            findings += _claims_findings(
                args.issue_number,
                issue,
                body=new_body,
                title=new_title,
                capability_root=capability_root,
                config=config,
                issue_types=issue_types,
                classification=classification,
            )
            # An edit that takes the issue off an integration branch not merged
            # (DEC-085 point 8).
            findings += _leave_findings(
                args.issue_number,
                before=current_body,
                after=new_body,
                capability_root=capability_root,
                config=config,
                issue_types=issue_types,
                classification=classification,
            )
            # An edit that removes a child's integration marker (DEC-103 point 5).
            findings += _marker_findings(
                args.issue_number,
                before=current_body,
                after=new_body,
                capability_root=capability_root,
                config=config,
                issue_types=issue_types,
                classification=classification,
                body_format=body_format,
            )
        _print_findings(findings)

    has_hard_reject = any(f.severity == SEVERITY_HARD_REJECT for f in findings)

    # An edit that takes the issue off an integration branch not merged is refused
    # whatever the flags: DEC-085 point 8 rejects the audited way off a branch while
    # the checks are on, so --force writes nothing past it.
    if any(f.severity == SEVERITY_HARD_REJECT and f.label == LEAVES_BRANCH for f in findings):
        print(
            "\n[refused] the edit takes the issue off an integration branch that has not "
            "merged, a hard reject --force does not clear (DEC-085 point 8).",
            file=sys.stderr,
        )
        return 1

    if has_hard_reject and not args.force:
        print(
            "\n[refused] validation surfaced hard-reject findings. "
            "Pass --force to write anyway (records an audit comment).",
            file=sys.stderr,
        )
        return 1

    # Each bypassable finding refuses unless its own flag gives the person's reason
    # (DEC-046 point 1, DEC-103 point 5): --bypass-marker the marker's removal,
    # --bypass the rest. Each reason is posted on the issue before the edit.
    bypasses = _bypasses(findings, args)
    unbypassed = [bypass for bypass in bypasses if not bypass.why]
    if unbypassed:
        _refuse_unbypassed(unbypassed)
        return 1

    # The clash guard (DEC-035 point 6), before anything is written: an edit of
    # an issue another instance owns is refused, unless a bypass posts its reason.
    # A seat is confirmed on its state issue first (DEC-059 point 6).
    stop = _clash_guard(args, capability_root=capability_root, config=config, invoker=invoker)
    if stop is not None:
        return stop

    for bypass in bypasses:
        print(f"  bypass:        {bypass.flag} posts its reason on the issue before the edit")

    if args.dry_run:
        print("\n[dry-run] gh would be invoked; nothing written.")
        return 0
    if pool_move.asks:
        stop = pools.authorise(
            pool_move, subject=f"#{args.issue_number}", yes=args.yes, verb="edit-issue"
        )
        if stop is not None:
            return stop
    elif not args.yes and sys.stdin.isatty():
        reply = input("Write the edit? [y/N] ").strip().lower()
        if reply not in ("y", "yes"):
            print("aborted.", file=sys.stderr)
            return 0

    # Audit comment on --force.
    if has_hard_reject and args.force:
        audit_lines = [
            "[audit] edit applied despite validation findings (--force):",
        ]
        for f in findings:
            if f.severity == SEVERITY_HARD_REJECT:
                audit_lines.append(f"  - [{f.severity}] {f.label}: {f.detail}")
        if not _gh_comment(args.issue_number, "\n".join(audit_lines), config):
            return 3

    # Each bypass's audit comment, before anything of the edit is written.
    for bypass in bypasses:
        if not _post_bypass(args.issue_number, bypass, capability_root, config):
            print(
                f"error: the audit comment {bypass.flag} posts could not be written, so "
                "nothing of the edit was written.",
                file=sys.stderr,
            )
            return 3

    # The audit comment first, so the record of who moved it and why survives
    # a failed write (#1016); then the native milestone, then the first line
    # that follows it (the order set-field keeps for a parent): a failure in
    # between leaves a state a re-run completes, since an already-set milestone
    # is not written again and the posted comment is not posted twice.
    if writes_milestone:
        if not _post_milestone_audit(
            args.issue_number, milestone_edit, reason, config, pool=pool_move
        ):
            return 3
        if not _write_milestone(args.issue_number, milestone_edit, config):
            return 3

    if writes_issue:
        # Seam: write exactly one current footer (strip-then-append-one).
        stamped_body = provenance.stamp(new_body, provenance.read_versions(capability_root))
        if not _gh_apply_edit(
            args.issue_number,
            title=new_title,
            body=stamped_body,
            current_title=current_title,
            config=config,
        ):
            return 3

    print(f"\n[ok] edited #{args.issue_number}.")
    return 0


def _clash_guard(
    args: argparse.Namespace, *, capability_root: Path, config: dict, invoker
) -> int | None:
    """The clash guard (DEC-035 point 6): the exit code where it refuses, None
    where the edit goes on. A seat is confirmed on its state issue first (DEC-059
    point 6)."""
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
        return instance_claims.say_unconfirmed("edit-issue", args.issue_number, exc)
    if clone is not None:
        decision = instance_claims.guard(
            args.issue_number,
            clone,
            config,
            verb="edit-issue",
            flag="--bypass-owner",
            bypass=args.bypass_owner,
            dry_run=args.dry_run,
        )
        instance_claims.say_guard(decision)
        if decision.refused:
            return 1
    return None


# ---- waits (DEC-085, ADR-109) ---------------------------------------


@dataclass(frozen=True)
class WaitsRun:
    """One run's reader, writer and key of waits."""

    reader: waits.Reader
    writer: wait_writes.Writer
    key: waits_key.Key


def _waits_run(
    *,
    capability_root: Path,
    config: dict,
    issue_types: dict,
    classification: dict,
) -> WaitsRun:
    """The reader and writer of waits, with the key as the copy at hand holds it:
    an edit reads it without fetching (ADR-109 point 10)."""
    substrate_map = axis_labels.load_substrate_map(capability_root)
    selection = axis_labels.waits_selection(substrate_map)
    key = waits_key.read(capability_root)
    reader = waits.Reader(
        config,
        selection=selection,
        issue_types=issue_types,
        classification=classification,
        substrate_map=substrate_map,
    )
    writer = wait_writes.Writer(
        config,
        reader=reader,
        selection=selection,
        key_on=key.on,
        issue_types=issue_types,
        capability_root=capability_root,
    )
    return WaitsRun(reader, writer, key)


def _edit_waits(
    args: argparse.Namespace,
    *,
    capability_root: Path,
    config: dict,
    invoker,
    issue_types: dict,
    classification: dict,
    title: str,
) -> int:
    """Write and remove the issue's waits through the writer: the whole edit checked
    before anything is written, so one refusal writes nothing of it; adds before
    removals."""
    run = _waits_run(
        capability_root=capability_root,
        config=config,
        issue_types=issue_types,
        classification=classification,
    )
    number = args.issue_number
    adds = list(dict.fromkeys(args.add_wait or ()))
    removes = list(dict.fromkeys(args.remove_wait or ()))
    print(f"edit-issue: #{number} {title}")
    for awaited in adds:
        print(f"  add wait:    #{awaited}")
    for awaited in removes:
        print(f"  remove wait: #{awaited}")
    if args.waits_on_nothing:
        print("  declare:     waits for nothing")
    if run.key.unread:
        print(
            f"[warning] {run.key.said}; the edit goes on as with the checks off.", file=sys.stderr
        )
    refused = run.writer.refusals(
        number, adds=adds, removes=removes, declaration=args.waits_on_nothing
    )
    if refused:
        for why in refused:
            print(f"[refused] {why}", file=sys.stderr)
        print("[refused] nothing was written.", file=sys.stderr)
        return 1
    stop = _clash_guard(args, capability_root=capability_root, config=config, invoker=invoker)
    if stop is not None:
        return stop
    if args.dry_run:
        print("\n[dry-run] gh would be invoked; nothing written.")
        return 0
    if not args.yes and sys.stdin.isatty():
        reply = input("Write the waits? [y/N] ").strip().lower()
        if reply not in ("y", "yes"):
            print("aborted.", file=sys.stderr)
            return 0
    results = [run.writer.add(number, awaited) for awaited in adds]
    results += [
        run.writer.remove(number, awaited, declaration=args.waits_on_nothing) for awaited in removes
    ]
    if args.waits_on_nothing and not removes:
        results.append(run.writer.declare(number))
    code = 0
    for result in results:
        tag = {
            wait_writes.REFUSED: "[refused]",
            wait_writes.FAILED: "[failed]",
            wait_writes.CUT_SHORT: "[failed]",
        }.get(result.outcome, "[ok]")
        print(f"{tag} {result.detail}", file=sys.stderr if tag != "[ok]" else sys.stdout)
        if result.outcome == wait_writes.REFUSED:
            code = max(code, 1)
        elif not result.ok:
            code = 3
    return code


def _waits_findings(
    issue_number: int,
    *,
    before: str,
    body: str,
    title: str,
    capability_root: Path,
    config: dict,
    issue_types: dict,
    classification: dict,
    records: decision_ids.Reader,
) -> list[Finding]:
    """What a body edit's waits report (``_lib/wait_filing``), as edit-issue's
    findings."""
    run = _waits_run(
        capability_root=capability_root,
        config=config,
        issue_types=issue_types,
        classification=classification,
    )
    found = wait_filing.check(
        wait_filing.Body(
            body=body,
            before=before,
            issue=issue_number,
            task=_is_task(title, issue_types, classification),
        ),
        writer=run.writer,
        reader=run.reader,
        key=run.key,
        records=wait_filing.record_states(
            sync_switch.repo_root(capability_root), issue=issue_number, lookup=records
        ),
    )
    return [Finding(severity, label, detail) for severity, label, detail in found]


def _claims_findings(
    issue_number: int,
    issue: dict,
    *,
    body: str,
    title: str,
    capability_root: Path,
    config: dict,
    issue_types: dict,
    classification: dict,
) -> list[Finding]:
    """What a body edit's claims on deferred builds and its watch report
    (``_lib/claim_filing``), as edit-issue's findings. A body with no `Builds:` or
    `Watches:` line reads nothing."""
    lines = build_claims.read(body)
    if not lines.any:
        return []
    run = _waits_run(
        capability_root=capability_root,
        config=config,
        issue_types=issue_types,
        classification=classification,
    )
    parents = _watch_parents(issue_number, issue, body, run.reader) if lines.is_watch else ()
    root = sync_switch.repo_root(capability_root)
    found = claim_filing.check(
        wait_filing.Body(
            body=body,
            before=None,
            issue=issue_number,
            task=_is_task(title, issue_types, classification),
        ),
        reader=run.reader,
        parents=parents,
        owed=lambda: build_claims.owed_on_default_branch(root),
    )
    return [Finding(severity, label, detail) for severity, label, detail in found]


def _watch_parents(
    issue_number: int, issue: dict, body: str, reader: waits.Reader
) -> tuple[str, ...]:
    """Each parent a watch issue would have once its body is written: the issue or
    milestone its first line names, its native parent and its native milestone. A
    native parent that cannot be read is named as such, since it may be one."""
    named: list[str] = []
    line_parent = body_parent_ref.named_issue(body)
    if line_parent is not None:
        named.append(f"#{line_parent} (its first line)")
    line_milestone = body_parent_ref.first_line_milestone(body)
    if line_milestone is not None:
        named.append(f"milestone {line_milestone} (its first line)")
    record = reader.record(issue_number)
    if isinstance(record, containment.UnreadIssue):
        named.append(f"a native parent that could not be read ({record.detail})")
    elif record.parent is not None:
        named.append(f"{record.parent.ref} (its native parent)")
    milestone = _issue_milestone(issue)
    if milestone is not None:
        named.append(f"milestone {_milestone_label(milestone)} (its native milestone)")
    return tuple(named)


#: The label of an edit that takes an issue off an integration branch not merged.
LEAVES_BRANCH = "body.integration-branch.leave"


def _leave_findings(
    issue_number: int,
    *,
    before: str,
    after: str,
    capability_root: Path,
    config: dict,
    issue_types: dict,
    classification: dict,
) -> list[Finding]:
    """Whether a body edit takes the issue off an integration branch that has not
    merged (DEC-085 point 8): it removes the branch's marker, or its first line moves
    the issue under a parent outside the branch's owner, or under no issue, where a
    line that named one comes to name a milestone or goes. With the key on, a hard
    reject; where the key could not be read, a warning that the checks, once on,
    refuse it; with the key off, nothing is read (point 11)."""
    if infer.integration_slug(before) is None:
        return []
    run = _waits_run(
        capability_root=capability_root,
        config=config,
        issue_types=issue_types,
        classification=classification,
    )
    if run.key.state == waits_key.OFF:
        return []
    reasons = wait_gates.leave_refusals(
        run.reader,
        number=issue_number,
        before=before,
        after=after,
        new_parent=wait_gates.parent_move(before, body_parent_ref.named_issue(after)),
        ancestors=run.writer.ancestors,
    )
    if run.key.on:
        return [Finding(SEVERITY_HARD_REJECT, LEAVES_BRANCH, reason) for reason in reasons]
    if not reasons:
        return []
    return [
        Finding(SEVERITY_WARNING, wait_filing.KEY_UNREAD, run.key.said),
        *(
            Finding(SEVERITY_WARNING, LEAVES_BRANCH, f"{reason}; the checks, once on, refuse it")
            for reason in reasons
        ),
    ]


# ---- bypasses (DEC-046 point 1, DEC-103 point 5) --------------------

#: The writers of a bypass's audit comment, as its key names them.
CHECKS_BYPASS_WRITER = "edit-issue-checks-bypass"
MARKER_BYPASS_WRITER = "edit-issue-marker-bypass"


def _marker_findings(
    issue_number: int,
    *,
    before: str,
    after: str,
    capability_root: Path,
    config: dict,
    issue_types: dict,
    classification: dict,
    body_format: dict,
) -> list[Finding]:
    """The finding on an edit that removes the integration marker from a child of
    the branch's owner, at the severity `body-format.yaml` gives the removal; none
    where the edit keeps the marker, which reads nothing of the issue's ancestors."""
    token = (body_format.get("integration_marker") or {}).get("removal_authorisation_severity")

    def owner_of(number: int, slug: str) -> int | str:
        run = _waits_run(
            capability_root=capability_root,
            config=config,
            issue_types=issue_types,
            classification=classification,
        )
        return run.reader.owner_of(number, slug)

    found = integration_marker.removal(
        issue_number,
        before=before,
        after=after,
        owner_of=owner_of,
        severity=_severity_from_token(token) if token else SEVERITY_BYPASSABLE,
    )
    return [Finding(*found)] if found is not None else []


def _bypasses(findings: list[Finding], args: argparse.Namespace) -> list[bypass_audit.Bypass]:
    """The bypassable findings, grouped by the flag that clears them: the marker's
    removal by --bypass-marker, every other by --bypass."""
    bypassable = [f for f in findings if f.severity == SEVERITY_BYPASSABLE]
    groups = (
        (
            "--bypass-marker",
            args.bypass_marker,
            MARKER_BYPASS_WRITER,
            [f for f in bypassable if f.label == integration_marker.REMOVED],
        ),
        (
            "--bypass",
            args.bypass,
            CHECKS_BYPASS_WRITER,
            [f for f in bypassable if f.label != integration_marker.REMOVED],
        ),
    )
    return [
        bypass_audit.Bypass(
            flag,
            bypass_audit.reason(given),
            writer,
            tuple((f.severity, f.label, f.detail) for f in grouped),
        )
        for flag, given, writer, grouped in groups
        if grouped
    ]


def _refuse_unbypassed(unbypassed: list[bypass_audit.Bypass]) -> None:
    print("", file=sys.stderr)
    for line in bypass_audit.refusal_lines(unbypassed, target="the issue"):
        print(line, file=sys.stderr)


def _post_bypass(
    issue_number: int, bypass: bypass_audit.Bypass, capability_root: Path, config: dict
) -> bool:
    return bypass_audit.post_bypass(
        capability_root,
        config,
        "issue",
        issue_number,
        bypass,
        act=f"An edit of #{issue_number} is written past these findings ({bypass.flag}):",
    )


# ---- milestone move (#1049) -----------------------------------------


def _plan_milestone(
    args: argparse.Namespace,
    issue: dict,
    *,
    config: dict,
    substrate_map: axis_labels.SubstrateMap | None,
    structural_type: str | None,
    issue_types: dict,
) -> MilestoneEdit | int:
    """Resolve the requested milestone and check the move is an edit, not a
    lifecycle transition. Returns the edit, or the exit code to stop with.

    The target resolves exactly as `create-issue --milestone` resolves it: an
    OPEN milestone, by number or exact title (`_lib.milestone`). A closed or
    unknown milestone is a usage error. The issue's type must be one that may
    carry a milestone (#1016) — read from `issue-types.yaml`, not assumed.
    """
    current = _issue_milestone(issue)
    target: Milestone | None = None
    if args.milestone is not None:
        target = resolve_milestone(str(args.milestone), config)
        if target is None:
            print(
                f"error: --milestone {args.milestone!r} did not match any "
                "OPEN milestone (tried as number, then as title). "
                "List with `gh api repos/<owner>/<repo>/milestones?state=open`.",
                file=sys.stderr,
            )
            return 2
        if not _type_may_carry_milestone(structural_type, issue_types):
            kind = structural_type or "of an unrecognised type"
            print(
                f"\n[refused] #{args.issue_number} is {kind}, which "
                "issue-types.yaml does not let sit under a milestone.",
                file=sys.stderr,
            )
            return 1
    edit = MilestoneEdit(current=current, target=target)
    if not edit.changed:
        return edit

    # An issue carrying no state label has its position read from the
    # milestone (milestone → backlog, else todo — the detectors' precedence,
    # `lifecycle_inference`). Changing the milestone of such an issue would
    # move it without a transition, so it is refused.
    labels = _label_names(issue)
    state = str(issue.get("state", "")).lower()
    before = infer.infer_current_state(
        state=state,
        milestone=_milestone_payload(current),
        labels=labels,
        substrate_map=substrate_map,
    )
    after = infer.infer_current_state(
        state=state,
        milestone=_milestone_payload(target),
        labels=labels,
        substrate_map=substrate_map,
    )
    if before == after:
        return edit
    if (before, after) == ("todo", "backlog"):
        remedy = (
            "scheduling a Todo issue into a milestone is the Todo → Backlog "
            f"transition: `promote-issue {args.issue_number} --milestone "
            f'{args.milestone!r} --reason "<why>"`.'
        )
    else:
        remedy = (
            f"the workflow has no {before} → {after} transition; move it to "
            "another milestone with --milestone instead."
        )
    print(
        f"\n[refused] this milestone change would move #{args.issue_number} from "
        f"{before} to {after}: it carries no state label, so its state is read "
        "from its milestone, and edit-issue never changes an issue's state.\n"
        f"  → {remedy}",
        file=sys.stderr,
    )
    return 1


def _follow_milestone_in_first_line(
    body: str,
    edit: MilestoneEdit,
    *,
    issue_number: int,
    parent_ref_optional: bool,
) -> str | None:
    """The body with a milestone first line following the milestone edit.

    A first line naming a milestone other than the target is rewritten to the
    target; on a clear it is removed where the type's parent-ref is optional
    (an EPIC). Clearing the milestone an issue names as its required parent
    would leave that line naming a milestone the issue is no longer in, so it
    is refused (None) with the way out. A body whose first line names no
    milestone — an issue parent, or none — is returned unchanged.
    """
    named = body_parent_ref.first_line_milestone(body)
    target = _milestone_number(edit.target)
    if named is None or named == target:
        return body
    if target is not None or parent_ref_optional:
        return body_parent_ref.set_first_line_milestone(body, target)
    print(
        f"\n[refused] #{issue_number}'s first line names Milestone #{named} as "
        "its parent, which its type requires; clearing the milestone would "
        "leave that line naming a milestone the issue is no longer in.\n"
        f"  → re-parent it first (`set-field {issue_number} --parent <N>`), or "
        "move it with --milestone.",
        file=sys.stderr,
    )
    return None


def _is_task(title: str, issue_types: dict, classification: dict) -> bool:
    """Whether the issue is a Task, the only issue a pool holds (DEC-061 point 4)."""
    return infer_structural_type(title, issue_types, classification=classification) == "task"


def _parent_ref_optional(title: str, issue_types: dict, classification: dict) -> bool:
    """Whether the issue's type may go without a parent-ref (an EPIC). An
    unrecognised type is treated as requiring one — the cautious reading."""
    structural_type = infer_structural_type(title, issue_types, classification=classification)
    type_entry = (issue_types.get("types") or {}).get(structural_type)
    return isinstance(type_entry, dict) and bool(type_entry.get("parent_ref_optional"))


def _type_may_carry_milestone(structural_type: str | None, issue_types: dict) -> bool:
    """Whether issue-types.yaml lets this type sit under a milestone: its
    parents include `milestone`, or its parent-ref form has a milestone option
    (an EPIC's optional `Milestone:` line). An unrecognised type may not — the
    cautious reading, since nothing says it may."""
    entry = (issue_types.get("types") or {}).get(structural_type)
    if not isinstance(entry, dict):
        return False
    return "milestone" in (entry.get("parent_issue_types") or []) or (
        body_parent_ref.form_allows_milestone(str(entry.get("parent_ref_form") or ""))
    )


def _post_milestone_audit(
    issue_number: int,
    edit: MilestoneEdit,
    reason: str,
    config: dict,
    *,
    pool: pools.Move | None = None,
) -> bool:
    """Post the milestone-change audit comment unless it is already there.

    The record of who moved the issue and why (#1016): a milestone change is a
    scheduling decision, which the workflow gives to the user, so it carries its
    reason the way `promote-issue`'s milestone attach does. Where the change
    brought a Task into a pool or moved it between pools, the comment records
    the person's consent too (DEC-061 point 6). Posted through the shared
    `post_audit_once`: a retry of a failed attempt finds its own comment and
    does not post it again.
    """
    key = _milestone_audit_key(edit, reason)
    body = _milestone_audit_body(edit, reason, dt.date.today().isoformat(), key)
    if pool is not None and pool.asks:
        body = body.replace(f"\n\n{key}", f"\n\n{pool.logged()}\n\n{key}")
    return post_audit_once(
        "issue",
        issue_number,
        key,
        body,
        config,
        run=gh_run,
        present_note="milestone audit comment already present; idempotent skip",
    )


def _milestone_audit_key(edit: MilestoneEdit, reason: str) -> str:
    """The idempotency key for one milestone change: where from, where to, why.
    The date is in the prose, so the same change for the same reason on a later
    day posts its own comment; on the same day it reads as the retry it most
    likely is."""
    return audit_key(
        MILESTONE_AUDIT_WRITER,
        str(_milestone_number(edit.current) or ""),
        str(_milestone_number(edit.target) or ""),
        reason.strip(),
    )


def _milestone_audit_body(edit: MilestoneEdit, reason: str, today: str, key: str) -> str:
    """The milestone audit comment: kind marker, the change line, idempotency key."""
    return (
        f"{MILESTONE_AUDIT_MARKER}\n\n"
        f"Milestone: {edit.describe()} ({today}, reason: {reason.strip()})\n\n"
        f"{key}"
    )


def _write_milestone(issue_number: int, edit: MilestoneEdit, config: dict) -> bool:
    """Write the native milestone through the substrate-write seam (ADR-031)."""
    if edit.target is not None:
        result = write_milestone(config, issue_number=issue_number, title=edit.target.title)
    else:
        result = clear_milestone(config, issue_number=issue_number)
    if not result.ok:
        print(f"error: {result.detail}", file=sys.stderr)
        return False
    return True


def _issue_milestone(issue: dict) -> Milestone | None:
    """The milestone `gh issue view --json milestone` reports, or None."""
    raw = issue.get("milestone")
    if not isinstance(raw, dict) or not isinstance(raw.get("number"), int):
        return None
    return Milestone(number=raw["number"], title=str(raw.get("title", "")))


def _milestone_number(milestone: Milestone | None) -> int | None:
    return milestone.number if milestone is not None else None


def _milestone_label(milestone: Milestone | None) -> str:
    if milestone is None:
        return "(none)"
    return f"#{milestone.number} {milestone.title}".rstrip()


def _milestone_payload(milestone: Milestone | None) -> dict | None:
    """The milestone in the shape the position reader takes."""
    if milestone is None:
        return None
    return {"number": milestone.number, "title": milestone.title}


def _label_names(issue: dict) -> list[str]:
    return [
        lbl.get("name", "") if isinstance(lbl, dict) else str(lbl)
        for lbl in (issue.get("labels") or [])
    ]


# ---- body computation -----------------------------------------------


def _compute_new_body(current_body: str, args: argparse.Namespace) -> str | None:
    """Resolve the new-body content from the mutually-exclusive flags."""
    if args.body is not None:
        if args.body == "-":
            try:
                return sys.stdin.read()
            except OSError as exc:
                print(f"error: failed to read stdin: {exc}", file=sys.stderr)
                return None
        return args.body
    if args.body_file is not None:
        try:
            return args.body_file.read_text(encoding="utf-8")
        except OSError as exc:
            print(
                f"error: failed to read {args.body_file}: {exc}",
                file=sys.stderr,
            )
            return None
    if args.append is not None:
        sep = "\n\n" if current_body and not current_body.endswith("\n\n") else ""
        return current_body + sep + args.append
    return current_body


# ---- validation -----------------------------------------------------


def _validate(
    *,
    title: str,
    body: str,
    issue_types: dict,
    titles: dict,
    body_format: dict,
    classification: dict | None = None,
    check_title: bool = True,
    check_body: bool = True,
    use_cases: use_case_citations.Reader | None = None,
    records: decision_ids.Reader | None = None,
) -> list[Finding]:
    """Apply the body + title validators used by validate-issue.py.

    ``check_title`` / ``check_body`` scope the findings to the field(s) being
    changed (#583). Both default True (full validation, unchanged for callers
    that revalidate the whole issue); edit-issue passes only the axes it is
    actually editing so a title-only edit does not re-reject an untouched
    (possibly legacy-schema) body, and a body-only edit does not re-reject an
    untouched title. Findings are labelled ``title.*`` / ``body.*``; the scope
    is applied by dropping findings for the unchanged axis.
    """
    findings: list[Finding] = []

    structural_type = infer_structural_type(title, issue_types, classification=classification or {})
    if structural_type is None:
        findings.append(
            Finding(
                SEVERITY_HARD_REJECT,
                "title.format",
                f"title {title!r} does not match any known [Type] prefix.",
            )
        )
    else:
        # The type's titles.yaml checks — the pattern and every declared wording
        # rule (#803) — at their declared severity: an edit writes the title.
        for severity, label, detail in title_rules.check_title(
            titles, title_rules.issue_key(structural_type), title
        ):
            findings.append(Finding(severity, label, detail))

    # Per-type required body sections, read by the reader validate-issue and
    # create-issue share (DEC-010).
    if structural_type is not None:
        for sev, label, detail in body_rules.required_sections(body, structural_type, body_format):
            findings.append(Finding(sev, label, detail))

        # DEC-013 marker form (#763 AC3), parity with validate-issue. A first line
        # that attempts an integration marker but is malformed hard-rejects here
        # with a precise message, instead of the misleading `body.parent-ref` a
        # malformed marker would otherwise trigger by falling through.
        malformed_marker = infer.malformed_integration_marker(body)
        if malformed_marker is not None:
            marker_pattern = str((body_format.get("integration_marker") or {}).get("pattern") or "")
            findings.append(
                Finding(
                    SEVERITY_HARD_REJECT,
                    "body.integration-marker",
                    f"first body line looks like a DEC-013 integration marker but "
                    f"does not match the required form "
                    f"`Integration: integration/<slug>` (pattern {marker_pattern!r}); "
                    f"got {malformed_marker!r}.",
                )
            )

        # Parent-ref first line. Accepts three forms (parity with
        # validate-issue per #210):
        #   1. New canonical milestone link: `Milestone: [#<N>](../milestone/<N>)`
        #   2. Old plain milestone form: `Milestone: #<N>` (accepted with
        #      a deprecation warning during the grace period).
        #   3. Issue-parent form: `<Label>: #<N>` (EPIC, Feature, Umbrella,
        #      Task — anything that resolves through issue-types.yaml's
        #      `parent_ref_form`).
        type_entry = (issue_types.get("types") or {}).get(structural_type)
        if isinstance(type_entry, dict):
            # A watch issue sits under no parent (DEC-087 point 2), so none is
            # required of it: `_lib/claim_filing` refuses one given.
            parent_ref_optional = (
                bool(type_entry.get("parent_ref_optional", False))
                or build_claims.read(body).is_watch
            )
            parent_ref_form = str(type_entry.get("parent_ref_form", ""))
            if parent_ref_form and not parent_ref_optional and malformed_marker is None:
                # The first line as every reader of an issue's parent takes it
                # (`body_parent_ref.first_line`): past the DEC-013 (#763)
                # `Integration: integration/<slug>` marker a marked descendant
                # carries above the parent-ref. The form check below is this
                # script's own.
                first_line = body_parent_ref.first_line(body)
                _NEW_MILESTONE_RE = re.compile(r"^Milestone:\s+\[#(\d+)\]\(\.\./milestone/\1\)\s*$")
                _OLD_MILESTONE_RE = re.compile(r"^Milestone:\s+#\d+\s*$")
                _ISSUE_PARENT_RE = re.compile(r"^[A-Za-z]+:\s+#\d+\s*$")

                if _NEW_MILESTONE_RE.match(first_line):
                    # New form — clean pass.
                    pass
                elif _OLD_MILESTONE_RE.match(first_line):
                    findings.append(
                        Finding(
                            SEVERITY_WARNING,
                            "body.parent-ref.milestone-old-form",
                            "milestone parent-ref uses the old `Milestone: #<N>` "
                            "form; update to "
                            "`Milestone: [#<N>](../milestone/<N>)` so the link "
                            "points to the milestone rather than an issue.",
                        )
                    )
                elif not _ISSUE_PARENT_RE.match(first_line):
                    findings.append(
                        Finding(
                            SEVERITY_HARD_REJECT,
                            "body.parent-ref",
                            f"first body line does not match the parent-ref "
                            f"form {parent_ref_form!r}; got {first_line!r}.",
                        )
                    )

    # The universal body rules the shared reader checks (DEC-010), each at the
    # severity body-format.yaml gives it.
    for sev, label, detail in body_rules.universal(body, body_format):
        findings.append(Finding(sev, label, detail))
    # The use cases a Feature or Task body cites (DEC-054), as validate-issue
    # reads them, at the severity the body-format schema gives the rule.
    # `use_cases` reads the point, and only for a body that cites; None reads
    # nothing.
    for sev, label, detail in use_case_citations.findings(
        body, structural_type, body_format, use_cases
    ):
        findings.append(Finding(sev, label, detail))
    # The decision ids the body cites that no record holds (DEC-010), as
    # validate-issue reads them. `records` asks the backbone, and only for a
    # body that cites one; None asks nothing.
    for sev, label, detail in decision_ids.findings(body, body_format, records):
        findings.append(Finding(sev, label, detail))

    # Scope to the fields being changed (#583). Findings are labelled
    # `title.*` / `body.*`; drop the ones for an axis the caller is not editing
    # so an untouched (possibly legacy-schema) title/body is not re-rejected.
    if not check_title:
        findings = [f for f in findings if not f.label.startswith("title.")]
    if not check_body:
        findings = [f for f in findings if not f.label.startswith("body.")]
    return findings


def _severity_from_token(token) -> str:
    if not isinstance(token, str):
        return SEVERITY_WARNING
    m = re.match(r"\[validation-severity:([a-z-]+)\]", token)
    if not m:
        return SEVERITY_WARNING
    return m.group(1)


def _print_findings(findings: list[Finding]) -> None:
    if not findings:
        print("\nvalidation: clean (no findings).")
        return
    print("\nvalidation findings:")
    for f in findings:
        print(f"  [{f.severity}] {f.label}: {f.detail}")


# ---- gh wrappers ----------------------------------------------------


def _gh_get_issue(issue_number: int, config: dict) -> dict | None:
    return gh_get_issue(issue_number, config, fields="title,body,state,labels,milestone")


def _gh_apply_edit(
    issue_number: int,
    *,
    title: str,
    body: str,
    current_title: str,
    config: dict,
) -> bool:
    """Apply the edit via `gh issue edit --body-file`."""
    cmd = ["gh", "issue", "edit", str(issue_number)]
    if title != current_title:
        cmd.extend(["--title", title])
    # Always write body via a temp file — avoids shell length limits.
    with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8", delete=False) as f:
        f.write(body)
        body_path = f.name
    try:
        cmd.extend(["--body-file", body_path])
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        except FileNotFoundError:
            return False
        if proc.returncode != 0:
            print(
                f"error: gh issue edit failed (exit {proc.returncode}).\n"
                f"stderr: {proc.stderr.strip()}",
                file=sys.stderr,
            )
            return False
    finally:
        with contextlib.suppress(OSError):
            Path(body_path).unlink(missing_ok=True)
    return True


def _gh_comment(issue_number: int, body: str, config: dict) -> bool:
    try:
        proc = gh_run(
            ["gh", "issue", "comment", str(issue_number), "--body", body],
            config,
            check=False,
        )
    except FileNotFoundError:
        return False
    return proc.returncode == 0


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
