#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
#   "pathspec>=0.12",
# ]
# ///
"""Project-management capability — promote-issue (DEC-026 workflow wrapper).

Promotes an issue from Todo → Backlog, recording the authorisation source.
Per DEC-026, "The seven commands":

    promote-issue <N> [--milestone "<M>"] --reason "<R>" [--bypass-owner "<reason>"]

Two paths:
  - `--milestone` given → resolves <M> to an OPEN milestone (by number or
    exact title), calls `move-issue --to backlog`, then attaches the milestone
    via `gh issue edit --milestone`. The move comes first because the workflow
    reads a milestone as Backlog: attached first, it left move-issue nothing
    to move (#1210).
  - `--milestone` omitted → promotes on `--reason` alone: calls
    `move-issue --to backlog` and skips `_attach_milestone`. No milestone
    resolution is attempted.

Gates per DEC-026:
  - `--reason` non-empty (the authorisation source — typically the
    user's verbal in-session request; required in both paths).
  - When `--milestone` is given, `<M>` must match the exact title of an
    OPEN milestone in the repo (given-but-unresolvable is still an error;
    it is never silently downgraded to milestone-free).
  - Current Status = Todo (delegated to `move-issue`'s state machine).
  - The clash guard (DEC-035 point 6), with an instance id set or a seat of
    a topology held: an issue another instance owns is refused before the
    move and before any milestone is attached, at bypassable-with-audit
    (DEC-014), through `_lib/instance_claims`. `--bypass-owner "<reason>"`
    posts the reason on the issue as an audit comment first, and the composed
    move-issue is handed the same reason, so it posts no second one. The flag
    is qualified per DEC-046, since `--reason` already carries the bypass of
    the move's own gate. In a project with a topology, a claim whose clone no
    longer holds its seat is no claim, and one that cannot be judged refuses
    (DEC-059 point 9). Before the guard, a clone that took a seat confirms it
    on the seat's state issue, and the promotion refuses where it cannot
    (DEC-059 point 6).

A Task scheduled with `--milestone` into a Milestone of a pool of workers
enters that pool, or moves between pools, which is the person's act (DEC-061
point 6): asked at a terminal, or `--yes` on their word, and off a terminal
without it nothing is moved. The consent is recorded in the one audit comment
move-issue posts, with the reason.

Composes over `move-issue.py`: this wrapper invokes `move-issue --to backlog`,
**threading `--reason` to move-issue's `--bypass-reason`**, then attaches the
milestone (if any). Per DEC-049, **move-issue is the sole audit-comment writer**
— it posts the one canonical audit comment (from the schema template); this
wrapper no longer posts its own (ending the #672 double-post).

Self-contained via PEP 723; runs via
  uv run --script .pkit/capabilities/project-management/scripts/promote-issue.py 42 --reason "PM approved"
  uv run --script .pkit/capabilities/project-management/scripts/promote-issue.py 42 --milestone "v1" --reason "PM approved"

Or via the dispatcher (per COR-021):
  pkit project-management promote-issue 42 --reason "PM approved"
  pkit project-management promote-issue 42 --milestone "v1" --reason "PM approved"

Exit codes:
  0  promoted
  1  membership refusal / the clash guard refused an issue another instance
     owns / this clone's seat could not be confirmed / a Task scheduled into a
     pool off a terminal without --yes
  2  usage error / gate failure / gh failure
"""  # noqa: E501 — a usage line is a command, kept whole

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from ruamel.yaml import YAML

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import (
    axis_carriage,
    axis_labels,
    bootstrap_gate,
    instance_claims,
    pools,
    session_guard,
)
from _lib.comment import post_comment
from _lib.gh import gh_run, load_adopter_config
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)
from _lib.milestone import list_open_milestones, resolve_milestone
from _lib.structural_type import infer_structural_type
from _lib.substrate_writes import write_milestone


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Promote an issue Todo → Backlog by attaching a Milestone "
            "and posting an audit comment with the authorisation source. "
            "Composes over move-issue (per DEC-026 / DEC-020)."
        ),
    )
    parser.add_argument(
        "issue_number",
        type=int,
        help="GitHub issue number to promote.",
    )
    parser.add_argument(
        "--milestone",
        default=None,
        help=(
            "OPEN milestone to attach. Accepts the milestone number "
            "(e.g. `6`) or its exact title (e.g. `Milestone 1: ...`). "
            "Optional — omit to promote on --reason alone (the milestone "
            "is left as it is). When given, must match an OPEN milestone exactly; "
            "an unresolvable value is always an error."
        ),
    )
    parser.add_argument(
        "--reason",
        required=True,
        help="Authorisation source — typically the user's in-session request.",
    )
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help="Path to the installed capability's directory (default: "
        f"<repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the plan; do not invoke gh or move-issue.",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip the confirmation prompt.",
    )
    parser.add_argument(
        "--bypass-owner",
        default=None,
        metavar="REASON",
        help=(
            "Bypass the clash guard, which refuses an issue another instance owns "
            "(bypassable-with-audit per DEC-014, DEC-035 point 6): the reason is "
            "posted on the issue as an audit comment before the move. Qualified "
            "per DEC-046, since --reason already bypasses the move's own gate."
        ),
    )
    session_guard.add_override_argument(parser)
    args = parser.parse_args()

    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(f"error: {CAPABILITY_NAME} capability not found.", file=sys.stderr)
        return 2

    # Prerequisite gate (#747): refuse on an un-bootstrapped project rather
    # than operating on assumed defaults. See _lib/bootstrap_gate.py.
    if not bootstrap_gate.enforce("promote-issue", capability_root=capability_root):
        return 2

    yaml_loader = YAML(typ="safe")
    config = load_adopter_config(capability_root)
    substrate_map = axis_labels.load_substrate_map(capability_root)
    members = _read_members(capability_root, yaml_loader)
    invoker = resolve_invoker_identity(config=config)
    membership = check_membership(members, invoker)
    if not membership.allowed:
        print(membership.refusal_message, file=sys.stderr)
        return 1

    # Foreign-repo mutation guard (COR-039 / ADR-034) — gate before any gh
    # mutation / the composed move-issue. A confirmed override is threaded
    # into the move-issue subprocess so the cross-repo gate is confirmed once,
    # not twice.
    if not session_guard.enforce(override=args.allow_foreign_repo):
        return 1

    # Gate: --reason non-empty (argparse `required` covers empty
    # presence, but the value may still be whitespace-only).
    reason = args.reason.strip()
    if not reason:
        print(
            "error: --reason must be non-empty (per DEC-026 audit-trail discipline).",
            file=sys.stderr,
        )
        return 2

    # Resolve --milestone when given (accepts number OR title; per #217).
    # The title is what downstream `gh issue edit --milestone` wants, so
    # normalise to the title form regardless of input shape.
    # When --milestone is omitted, skip resolution entirely — promoting on
    # --reason alone is a valid path (DEC-026, "The seven commands").
    milestone_title: str | None = None
    milestone_number: int | None = None
    pool_move = pools.Move(False)
    if args.milestone is not None:
        resolved = resolve_milestone(str(args.milestone), config)
        if resolved is None:
            print(
                f"error: milestone {args.milestone!r} did not match any OPEN "
                "milestone (tried as number, then as title). "
                "List with `gh api repos/<owner>/<repo>/milestones?state=open`.",
                file=sys.stderr,
            )
            return 2
        milestone_title = resolved.title
        milestone_number = resolved.number
        # A Task scheduled into a Milestone of a pool enters that pool, or
        # moves between pools, which is the person's act (DEC-061 point 6).
        pool_move = _pool_move(args.issue_number, milestone_number, capability_root, config)

    # The clash guard (DEC-035 point 6), before the move and before any
    # milestone is attached: an issue another instance owns is refused, unless a
    # bypass posts its reason. The move this run composes is handed the same
    # reason, and finds its audit comment posted.
    # A seat is confirmed on its state issue first (DEC-059 point 6).
    owner_bypass: str | None = None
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
        return instance_claims.say_unconfirmed("promote-issue", args.issue_number, exc)
    if clone is not None:
        decision = instance_claims.guard(
            args.issue_number,
            clone,
            config,
            verb="promote-issue",
            flag="--bypass-owner",
            bypass=args.bypass_owner,
            dry_run=args.dry_run,
        )
        instance_claims.say_guard(decision)
        if decision.refused:
            return 1
        if decision.bypassed:
            owner_bypass = args.bypass_owner

    print(f"promote-issue: #{args.issue_number}")
    if milestone_title is not None:
        print(f"  milestone: {milestone_title}")
    else:
        print("  milestone: unchanged (no --milestone given)")
    if pool_move.asks:
        print(f"  pool:      {pool_move.said()}  (the person's consent, DEC-061 point 6)")
    print(f"  reason:    {reason}")

    if args.dry_run:
        if milestone_title is not None:
            print(
                "(dry-run: would call move-issue --to backlog, which posts the single "
                f"audit comment, then attach milestone {milestone_title!r}.)"
            )
        else:
            print(
                "(dry-run: would call move-issue --to backlog, which posts the "
                "single audit comment (milestone unchanged — no --milestone given).)"
            )
        return 0

    if pool_move.asks:
        stop = pools.authorise(
            pool_move, subject=f"#{args.issue_number}", yes=args.yes, verb="promote-issue"
        )
        if stop is not None:
            return stop
        # The consent is recorded in the one audit comment move-issue posts.
        reason = f"{reason}; {pool_move.logged()}"
    elif not args.yes and sys.stdin.isatty():
        reply = input("Proceed? [y/N] ").strip().lower()
        if reply not in ("y", "yes"):
            print("aborted.", file=sys.stderr)
            return 0

    # DEC-049: move-issue is the SOLE audit-comment writer. This wrapper no longer
    # posts its own audit comment (which caused the #672 double-post); it passes
    # the authorisation reason to move-issue via `--bypass-reason`, and move-issue
    # posts the one canonical audit comment (rendered from the schema template).

    # The move first, the milestone second (#1210). The workflow reads an issue
    # with a milestone and no state label as Backlog (`lifecycle_inference`), so
    # a milestone attached first moved the issue before move-issue read it:
    # move-issue found it already in Backlog and did nothing, leaving no state
    # label, no audit comment and no recorded move. In this order move-issue
    # reads Todo and makes the whole move. Where a label carries the state, a
    # failure before the milestone lands leaves an issue labelled Backlog: a
    # re-run finds it there below, skips the move (so the audit comment is not
    # posted twice) and attaches the milestone.

    # Detect the issue's current state before calling move-issue. If
    # the issue is already at Backlog or further (cascade may have
    # walked it past Todo), the transition is a no-op — skip the
    # move-issue invocation and exit 0 with an idempotent-skip note.
    # Per #219: previously this path errored with "no transition
    # backlog → backlog declared" and exited 2, forcing callers to
    # special-case the already-promoted state.
    current_state = _detect_current_state(args.issue_number, config, substrate_map)
    if current_state in ("backlog", "in-progress", "review", "done"):
        if milestone_title is not None and not _attach_milestone(
            args.issue_number, milestone_title, config
        ):
            return 2
        # No transition carries an audit comment here, so the consent gets its own.
        if pool_move.asks and not post_comment(
            "issue",
            args.issue_number,
            pools.consent_comment("promote-issue", pool_move, milestone_number),
            config,
            run=gh_run,
        ):
            print(
                f"[warn] the audit comment recording the person's consent to "
                f"{pool_move.said()} could not be posted on #{args.issue_number}.",
                file=sys.stderr,
            )
        idempotent_detail = (
            "milestone attached; no state transition needed"
            if milestone_title is not None
            else "milestone unchanged; no state transition needed"
        )
        print(
            f"\n[ok] #{args.issue_number} already at {axis_labels.label('state', current_state)} "
            f"({idempotent_detail})."
        )
        if milestone_title is not None:
            # Past Todo there is no transition to carry the audit comment; the
            # verb for a milestone change on its own records why (#1016).
            print(
                "  → to change an issue's milestone without a state transition, use "
                f'`edit-issue {args.issue_number} --milestone <M> --reason "<why>"`, '
                "which records the change in an audit comment."
            )
        return 0

    # Compose over move-issue for the actual state transition. move-issue posts
    # the single canonical audit comment from the reason threaded here (DEC-049).
    rc = _invoke_move_issue(
        args.issue_number,
        "backlog",
        reason,
        args.capability_root,
        args.allow_foreign_repo,
        **({"bypass_owner": owner_bypass} if owner_bypass else {}),
    )
    if rc != 0:
        if milestone_title is not None:
            print(
                f"[warn] move-issue exited {rc}: #{args.issue_number} was not moved and "
                f"milestone {milestone_title!r} was not attached (its audit comment may "
                "already be posted, and a retry does not post it again). Re-run this "
                "wrapper to complete.",
                file=sys.stderr,
            )
        else:
            print(
                f"[warn] (nothing) applied; move-issue exited {rc} (no transition; its "
                "audit comment may already be posted, and a retry does not post it "
                "again). Re-run this wrapper or run `move-issue --to backlog` to complete.",
                file=sys.stderr,
            )
        return rc

    # Attach the milestone via gh issue edit — only when one was given.
    if milestone_title is not None and not _attach_milestone(
        args.issue_number, milestone_title, config
    ):
        print(
            f"[warn] #{args.issue_number} was moved to Backlog but milestone "
            f"{milestone_title!r} was not attached. Re-run this wrapper to attach it.",
            file=sys.stderr,
        )
        return 2

    if milestone_title is not None:
        print(f"\n[ok] promoted #{args.issue_number} Todo → Backlog (milestone: {milestone_title})")
    else:
        print(f"\n[ok] promoted #{args.issue_number} Todo → Backlog (milestone unchanged)")
    return 0


def _detect_current_state(
    issue_number: int,
    config: dict,
    substrate_map: axis_labels.SubstrateMap | None = None,
) -> str | None:
    """The issue's current state, read from whichever substrate CARRIES it.

    Returns one of "todo", "backlog", "in-progress", "review", "done", or None
    when the state cannot be read here. Used by `promote-issue` for the
    idempotent-skip path on already-promoted issues (per #219).

    **Carriage is asked first** ([project-management:DEC-051-axis-carriage-
    activation] decision point 4). The previous version read the kit's `state:`
    prefix unconditionally, which was wrong in both directions:

      * a `label`-bound `state` (the adopter's own `Ready` / `Inbox`) was never
        found, so the skip never fired and an already-promoted issue failed with
        "no transition backlog → backlog" — the #219 regression, through a
        substrate #219 predates;
      * under a configured board the kit's `state:*` labels are not the
        substrate, but a STALE one left over from before the board (or from
        another tool) was still trusted — a false skip, which is worse than no
        skip: the promotion silently does not happen.

    Only the two label carriages are readable here, and `resolve_read` covers
    both (greenfield identity, or the adopter's reverse remap). The rest return
    None, which the caller already treats as "unknown, proceed to move-issue" —
    the safe direction, since move-issue re-reads the position through
    `lifecycle_inference` with the full open/closed + milestone signal this
    label-only read does not fetch:

      * `board` — the value is the card's Status on the board. This label-only
        read does not fetch it: move-issue, which runs next, reads the Status as
        the classifier does, and refuses a move it does not place
        ([project-management:DEC-051-axis-carriage-activation] point 6).
      * `derived` — open/closed carries it, which needs a signal this label-only
        read does not fetch; `lifecycle_inference.infer_current_state` is the
        home of that read and move-issue performs it.
      * `title` / `degrade` — no label carries the axis.
    """
    carried = axis_carriage.carriage("state", config, substrate_map)
    if carried not in ("kit-label", "adopter-label"):
        return None
    try:
        proc = gh_run(
            ["gh", "issue", "view", str(issue_number), "--json", "labels"],
            config,
            check=False,
        )
    except FileNotFoundError:
        return None
    if proc.returncode != 0:
        return None
    try:
        data = json.loads(proc.stdout)
    except (ValueError, KeyError, TypeError):
        return None
    labels = data.get("labels") or []
    names = [label.get("name", "") if isinstance(label, dict) else "" for label in labels]
    # Through the seam: identity in greenfield, the reverse remap under a
    # `label` binding. Both return the kit's own state vocabulary, which is what
    # the caller's already-promoted tuple is written in.
    return axis_labels.resolve_read("state", names, substrate_map)


# ---- gates --------------------------------------------------------------
#
# `_milestone_exists_open` + `_parse_concatenated_json_arrays` were
# removed in #217 — both moved to `_lib/milestone.py` along with the
# `resolve_milestone(arg, config)` helper that handles either number
# or title input. Call sites switched to the lib resolver.


def _pool_move(issue_number: int, target: int, capability_root: Path, config: dict) -> pools.Move:
    """What scheduling the issue into the milestone ``target`` does to its pool
    (DEC-061 point 6): only a Task enters a pool. The issue's title and native
    milestone are read here; where they cannot be, the issue is judged as a
    Task in no milestone, so the write asks rather than skip the person. The
    issue is read only where the milestone carries a `Pool:` line."""
    rows = list_open_milestones(config, gh=lambda argv: gh_run(argv, config, check=False))
    if not pools.may_ask(target, rows):
        return pools.Move(False)
    issue: dict = {}
    try:
        proc = gh_run(
            ["gh", "issue", "view", str(issue_number), "--json", "title,milestone"],
            config,
            check=False,
        )
        if proc.returncode == 0:
            loaded = json.loads(proc.stdout)
            issue = loaded if isinstance(loaded, dict) else {}
    except (FileNotFoundError, ValueError, TypeError):
        issue = {}
    yaml = YAML(typ="safe")
    issue_types = _read_schema(capability_root, "issue-types.yaml", yaml)
    classification = _read_schema(capability_root, "classification.yaml", yaml)
    title = str(issue.get("title") or "")
    if title and (
        infer_structural_type(title, issue_types, classification=classification) != "task"
    ):
        return pools.Move(False)
    return pools.move(
        pools.native_number(issue), target, rows=rows, capability_root=capability_root
    )


def _read_schema(capability_root: Path, name: str, yaml_loader: YAML) -> dict:
    """A parsed capability schema (`schemas/<name>`), or {} where it cannot be read."""
    path = capability_root / "schemas" / name
    if not path.is_file():
        return {}
    try:
        data = yaml_loader.load(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


# ---- side-effects ------------------------------------------------------


def _attach_milestone(issue_number: int, title: str, config: dict) -> bool:
    # Route the milestone write through the sole constructor (ADR-031); apply
    # this script's own report-and-return-bool posture to the neutral result.
    result = write_milestone(config, issue_number=issue_number, title=title)
    if not result.ok:
        print(f"error: {result.detail}", file=sys.stderr)
        return False
    return True


def _invoke_move_issue(
    issue_number: int,
    target: str,
    reason: str,
    capability_root_arg: Path | None,
    allow_foreign_repo: bool,
    bypass_owner: str | None = None,
) -> int:
    """Shell out to `move-issue.py --to <target>` as the substrate transition.

    ``reason`` is the authorisation reason, threaded to move-issue's
    ``--bypass-reason`` so move-issue posts the **single** canonical audit comment
    (DEC-049 — this wrapper no longer posts its own, ending the #672 double-post).

    ``allow_foreign_repo`` threads promote-issue's confirmed cross-repo
    override into the composed move-issue so the foreign-repo gate (COR-039 /
    ADR-034) is confirmed once at the wrapper, not re-prompted by the inner
    transition.

    ``bypass_owner`` is the reason this run's clash guard was bypassed with
    (DEC-035 point 6): move-issue's own guard finds its audit comment posted,
    and posts none of its own.
    """
    cmd = [
        sys.executable,
        str(_HERE / "move-issue.py"),
        str(issue_number),
        "--to",
        target,
        "--bypass",  # Todo → Backlog is bypassable-with-audit per workflow.yaml
        "--bypass-reason",
        reason,
        "--yes",
    ]
    if allow_foreign_repo:
        cmd.append("--allow-foreign-repo")
    if bypass_owner:
        cmd += ["--bypass-owner", bypass_owner]
    if capability_root_arg is not None:
        cmd += ["--capability-root", str(capability_root_arg)]
    proc = subprocess.run(cmd, check=False)
    return proc.returncode


# ---- helpers -----------------------------------------------------------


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
