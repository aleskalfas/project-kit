#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
#   "pathspec>=0.12",
# ]
# ///
"""Project-management capability — move-issue (verb-subject per DEC-020).

Transitions a GitHub issue through the lifecycle state machine declared
in `workflow.yaml`, which since DEC-033 is a process definition bound to
the shared process substrate (COR-033) — a KEYED process (COR-032), one
journey per issue number.

State-machine mechanics (position resolution + the move journal) are
DELEGATED to the process engine via `pkit process …` (subprocess, never
imported, ADR-020): this script reads the issue's position from the
engine and, after applying its domain side-effect, journals the move
through the engine (the seam-ordering contract in .pkit/process/
README.md). The engine's detection — the lifecycle's classifier,
`detect-state` — reproduces this script's inference precedence, so
position is identical (behaviour parity is the acceptance bar). The
parity-critical wrapper-side concerns STAY here: membership, placeholder,
authorisation/bypass/TTY, and the forward cascade.

The substrate-specific mechanics differ per adopter config. WHICH substrate
carries `state` is asked of `_lib/axis_carriage` — the substrate map alone
decides it, and `has_projects_v2_board` says only that a board exists (per
[project-management:DEC-062-axes-chosen-in-the-map] point 1):

  * `board` — the map binds `state: {board: true}`, and the Projects v2
    single-select `Status` field is the source of an open issue's position
    (DEC-062 point 5). An open issue's position is read from its card's Status
    (DEC-051 point 6), and the move writes the card's Status: that write is the
    move, so one that fails ends the move unmade (exit 3), and nothing is
    journaled. A closed issue is Done whatever its card says. Moving one to done
    sets its card to Done, the close's move on the board, and records the close,
    as rewriting a stale label does: from where the card said the work stood,
    read before the write, unless the last move the journal records is to done
    already (#2307). A card that places the issue nowhere records no move, with
    a warning naming which outcome it is.
  * `kit-label` / `adopter-label` — the state lives as a label: the kit's
    `state:*` with no map or under `kit-label: true`, or the adopter's own label
    under a `label:` binding. State changes happen via `gh issue edit
    --add-label <new> --remove-label <old>`, both resolved through the seam.
  * `derived` / `degrade` — no label is written or removed (a derived state is
    carried by open/closed, and a degraded one by nothing); the wrapper's other
    domain side-effects still fire.

Where a board is configured and the map carries the state off it, its Status is
a projection of the state the agent maintains (DEC-006). The move writes the
card's Status to the issue's new state, through `_lib/board_status`, and so does
a move that finds the issue already there; the forward cascade writes each
ancestor's. A write that fails is one line, and the move stands. Where a present
map leaves the state out, it degrades, and no Status is written.

Where the board carries the state and the board's Status does not place an
open issue — the board cannot be read, the issue has no card, its card has no
Status, or a Status naming no open state — the move is refused and writes
nothing: the board that cannot be read with exit 3, each other with exit 1,
each with its own message (DEC-051 point 6). Its position is never guessed
from the labels or the milestone.

A move writes only from a read made just before its first write (#3261). After
the preview and any prompt, and before anything is written, the audit comment
included, the issue and its position are read again. Where that read places the
issue where the preview did, the move is made as previewed, with no second
prompt: its gates are checked, its label edit worked out and its journal entry
made from that read. Where it places the issue elsewhere, nothing is written or
journaled, and the refusal names where the issue now stands (exit 1). The move
run again is previewed from there. Where it cannot place the issue, the move is
refused as one whose first read could not place it. The forward cascade's own
reads of each ancestor are its own, below.

The forward cascade per DEC-006 fires upward on a forward move: the
script walks from the issue to the top of its hierarchy, one parent at a
time as the containment seam resolves each (`containment.resolve_parent`:
on only where the native parent and the first line agree, or a first line
in an allowed form is the only record), and brings each ancestor that is
behind up to the issue's state, capped
at in-progress, through declared transitions only — an ancestor in todo
goes to backlog, then to in-progress, each step its own label write,
journaled where a journal is kept with the issue's move as the reason.
A won't-do close from todo or backlog moves no ancestor, and a close as
completed brings them level from any state, a Task's completed close from
todo or backlog included (DEC-006). The
cascade is not an authorisation: it asks for no confirmation, posts no audit
comment and fires no hook. At the `full` audit projection each ancestor it
moves gets the provenance comment a governed move gets, naming the move that
caused it. It runs on the no-op path too, so running a
move again finishes a cascade a failure left incomplete — for a move to
done, once the issue has closed as completed — and it does not run where
the state is written neither as a label nor as the board's Status. Where the
board carries the state, each step writes the ancestor's Status, and an
ancestor whose Status does not place it stops the walk. See the "forward
cascade" section near the end of this file.

The move back per DEC-006 ("Moving back from In Progress") takes an issue
nobody is working on from in-progress back to backlog, or to todo. The person
authorises it at hard-reject (`--yes`, or a yes at a terminal) and gives the
reason the work stopped (`--reason`, required). It lands in backlog where the
issue is in a milestone, or, for a container, where a child of it is in
backlog, and in todo otherwise: the other target is refused, naming the right
one. A container is refused where a child of it is in-progress or in review,
each such child named, or where its children cannot all be told. So is an
issue with an owner this clone cannot release, the owner named: any owner,
where this clone takes no part in instance ownership, and a claim another
account made on the comment log (`_lib/instance_claims.cannot_release`). So is
every move back where the board carries the state (DEC-006). The reason
is posted as the move's audit comment before the label changes, at every
projection but `off`, and journaled with the move. The owner's claim is then
released through `_lib/instance_claims.release`, the one release path
close-issue takes. No ancestor moves with it, and a Task's branch and draft
pull request stay as they are.

Membership gate per DEC-021 runs at startup.

The start gate ([project-management:DEC-085-issue-waits] point 8): once the project
turns the checks of waits on with `waits_checks`, as the default branch holds it
once fetched, a Task's move from backlog into in-progress is refused while one of
its waits is open, its own or an ancestor's, while its waits cannot be read in
full, or while it declares neither its waits nor that it waits for nothing, and
where the key cannot be read (`_lib/wait_gates`). It is bypassable-with-audit
(DEC-014): `--bypass-waits "<reason>"` posts the reason on the issue as an audit
comment first, and a verb that composes this one hands on its own, whose comment
this one finds posted. With the key off it reads nothing more.

A watch issue stays in todo ([project-management:DEC-087-deferred-builds-claimed]
point 2): a move of an issue whose `## Deferred builds` section holds a `Watches:`
line into backlog or in-progress is a hard reject, refused before anything is
written, which no flag clears. It closes as completed through manual-completed.

An issue that sits under a parent its type may not sit under
([project-management:DEC-005-linking-and-containment], the containment graph in
`issue-types.yaml`) does not move until it is re-parented: the move is a hard
reject, refused on the first read before anything is written, `--dry-run`
included, and the refusal names the `set-field --parent` that mends it
(`_lib/containment_graph`). The parent judged is the one the containment seam
resolves for the issue, both types told as every check tells them. The one move
it lets through, with a warning, is the move to done that follows a merged pull
request (`--merged-pr`), since the merge has already been made. A parent that
cannot be read, that names no issue here or that is in another repository, and
an issue or a parent whose type cannot be told, hold no move back.

The clash guard (DEC-035 point 6) runs before anything is written, and after a
move back's own checks, where this
clone set an instance id or holds a seat of a topology: a move of an issue
another instance owns is refused at bypassable-with-audit (DEC-014), through
`_lib/instance_claims`. `--bypass-owner "<reason>"` posts the reason on the
issue as an audit comment first. A verb that composes this one hands on the
reason its own guard was bypassed with, and the comment is posted once. In a
project with a topology, a claim whose clone no longer holds its seat is no
claim, and one that cannot be judged refuses (DEC-059 point 9). Before the
guard, a clone that took a seat confirms it on the seat's state issue, and the
move refuses where it cannot (DEC-059 point 6). A move `done-work` makes to land a
PR, after its merge or, under `land-work`, before it, names the PR with
`--for-merge` and is outside the guard, since the person's authorisation decides
the merge ([project-management:DEC-093-landing-anywhere-without-ci] point 1).

Self-contained via PEP 723; runs via
  uv run --script .pkit/capabilities/project-management/scripts/move-issue.py 42 --to in-progress

Or via the dispatcher (per COR-021):
  pkit project-management move-issue 42 --to in-progress

Exit codes:
  0  transitioned, already there, or dry-run reported — a forward cascade
     left incomplete is a warning, not a failure: the issue's move stands,
     and so does a move back whose release of the owner failed
  1  membership refusal / authorisation refusal / the clash guard refused an
     issue another instance owns / the start gate refused a Task its waits hold
     back, or the key of waits could not be read / a watch issue moved into
     backlog or in-progress / an issue under a parent its type may not sit
     under / this clone's seat could not be confirmed /
     a move back with no reason, or of a container with a child in-progress or
     in review, or whose children cannot all be told, or of an issue with an
     owner this clone cannot release, or where the board carries the state /
     where the board carries the state, an open issue with no card, no Status,
     or a Status naming no open state / an issue that moved between its preview
     and the read made before the first write
  2  usage error (unknown state, illegal transition, issue not found, a move
     back to the state it does not land in, --reason on any other move)
  3  gh failure, the board's Status unreadable where it carries the state, or
     a Status write that failed where it is the state's source
"""

from __future__ import annotations

import argparse
import functools
import json
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import audit as _audit
from _lib import (
    axis_carriage,
    axis_labels,
    board_fields,
    board_status,
    body_parent_ref,
    bootstrap_gate,
    build_claims,
    composed_move,
    containment,
    containment_graph,
    engine_said,
    instance_claims,
    move_journal,
    session_guard,
    state_timeline,
    wait_gates,
)
from _lib import lifecycle_inference as infer

# The one fetch / scan / post-once wiring every audit writer shares (#902).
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
from _lib.move_journal import PROCESS_ADDRESS
from _lib.placeholder_detection import (
    PHASE_TRANSITION,
    detect_placeholder_residuals,
)
from _lib.structural_type import infer_structural_type

SEVERITY_HARD_REJECT = "hard-reject"
#: The states a watch issue is refused a move into (DEC-087 point 2).
WATCH_REFUSED_TARGETS = ("backlog", "in-progress")
SEVERITY_WARNING = "warning"

# The DEC-049 audit primitives — the canonical marker, the schema-sourced
# template, the renderer and the projection knob — live ONCE in `_lib.audit`,
# shared with every other audit-comment writer (COR-007). Re-exported under the
# module-private names this script's call sites and tests already use, so the
# extraction moved the implementation without moving the call surface.
SEVERITY_BYPASSABLE = _audit.SEVERITY_BYPASSABLE
_AUDIT_MARKER = _audit.AUDIT_MARKER
_AUDIT_TEMPLATE_FALLBACK = _audit.AUDIT_TEMPLATE_FALLBACK
_load_audit_template = _audit.load_audit_template
_render_audit_comment = _audit.render_audit_comment
_audit_projection = _audit.audit_projection

# The idempotency key that closes a TRANSITION audit comment (#901). It is a key,
# not a kind marker: the comment's kind is still the template's `<!-- pkit-audit -->`
# on its first line, and this trailing line only lets a retry recognise the
# comment it already posted. Built by `_transition_audit_key` through the shared
# `_lib.audit.audit_key`; a retry skips only when a comment with the exact body
# was posted, unedited, by the account `gh` posts as (`_lib.comment.
# post_audit_once`, #902).
TRANSITION_AUDIT_WRITER = "move-issue"
TRANSITION_AUDIT_KEY_PREFIX = f"{_audit.AUDIT_KEY_PREFIX}{TRANSITION_AUDIT_WRITER}:"


@functools.cache
def _pkit_version() -> str:
    """Best-effort pkit version for a `full`-projection provenance stamp, read
    once per run however many comments carry it."""
    try:
        proc = subprocess.run(
            ["pkit", "--version"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return ""
    if proc.returncode != 0:
        return ""
    parts = proc.stdout.strip().replace(",", " ").split()
    return parts[-1] if parts else ""


def _render_provenance_comment(from_state, *to_states: str, cause: str | None = None) -> str:
    """DEC-049 `full` projection: a provenance-stamped record of a governed move,
    carrying the pkit version — the governed-vs-ungoverned boundary made visible on
    the issue. Absence of such a comment beside a timeline label change flags an
    out-of-band mutation.

    A move through several states names each (`todo → backlog → in-progress`), and
    a move another move caused — a forward-cascaded one — names that ``cause`` on a
    line of its own, as its journal entry's reason does. It names no actor: the
    account that posts it is the move's actor, which GitHub shows beside it
    (DEC-078 point 2)."""
    version = _pkit_version()
    stamp = f" — pkit {version}" if version else ""
    move = " → ".join(state for state in (from_state, *to_states) if state)
    comment = f"{_AUDIT_MARKER}\nMoved {move} (governed by pkit){stamp}"
    return f"{comment}\n{cause}" if cause else comment


@dataclass(frozen=True)
class Transition:
    """One transition entry from workflow.yaml's `transitions:` list."""

    from_state: str
    to_state: str
    authorisation: str  # "user" | "agent-autonomous"
    severity: str  # "hard-reject" | "bypassable-with-audit" | "warning"
    applies_to: tuple[str, ...]


@escaping
def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Move a GitHub issue to a target lifecycle state. Reads "
            "workflow.yaml; refuses unknown transitions; cascades parents "
            "per DEC-006."
        ),
    )
    parser.add_argument(
        "issue_number",
        type=int,
        help="GitHub issue number to transition.",
    )
    parser.add_argument(
        "--to",
        required=True,
        help=("Target state: one of todo, backlog, in-progress, review, done."),
    )
    parser.add_argument(
        "--bypass",
        action="store_true",
        help=(
            "Bypass a bypassable-with-audit gate by posting an audit comment "
            "(per DEC-014). Required for transitions with that severity when "
            "authorisation = user."
        ),
    )
    parser.add_argument(
        "--bypass-reason",
        default=None,
        help=(
            "Reason recorded in the audit comment and, where a journal is kept, "
            "on the move's journal entry; required (non-empty) whenever --bypass "
            "is set — a bare --bypass is refused."
        ),
    )
    parser.add_argument(
        "--bypass-owner",
        default=None,
        metavar="REASON",
        help=(
            "Bypass the clash guard, which refuses a move of an issue another "
            "instance owns (bypassable-with-audit per DEC-014, DEC-035 point 6): "
            "the reason is posted on the issue as an audit comment before the "
            "move. Distinct from --bypass, which clears the transition's gate."
        ),
    )
    parser.add_argument(
        wait_gates.START_BYPASS,
        dest="bypass_waits",
        default=None,
        metavar="REASON",
        help=(
            "Bypass the start gate, which refuses a Task's move into in-progress while "
            "its waits hold it back, once the project turns the checks of waits on "
            "(bypassable-with-audit per DEC-014, DEC-085 point 8): the reason is posted "
            "on the issue as an audit comment before the move."
        ),
    )
    parser.add_argument(
        "--reason",
        default=None,
        metavar="REASON",
        help=(
            "Required by a move back from in-progress to backlog or todo, and taken "
            "by no other move: why the work stopped. Posted on the issue as the "
            "move's audit comment before the label changes, and given as the "
            "move's journal entry's reason (DEC-006)."
        ),
    )
    parser.add_argument(
        "--merged-pr",
        type=int,
        default=None,
        metavar="PR",
        help=(
            "With --to done only: the merged PR that completed the issue. Where "
            "a journal is kept, the move's entry gives it as the reason, worded "
            "as close-issue words it for the other issues a PR closes "
            "(`pr-merge close: closed by merged PR #<PR>`). done-work passes it."
        ),
    )
    parser.add_argument(
        "--for-merge",
        type=int,
        default=None,
        metavar="PR",
        help=(
            "With --to review or --to done only: the move done-work makes to land PR, "
            "after its merge, or before it under land-work. Such a move is outside the "
            "clash guard, since the person's authorisation decides the merge "
            "(project-management DEC-093 point 1). done-work passes it."
        ),
    )
    parser.add_argument(
        "--no-cascade",
        action="store_true",
        help="Skip the forward cascade on the issue's ancestors.",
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
        help="Print the plan; do not invoke gh.",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip the confirmation prompt.",
    )
    session_guard.add_override_argument(parser)
    args = parser.parse_args()

    if args.merged_pr is not None and args.to != "done":
        print(
            f"error: --merged-pr applies to --to done only (got --to {args.to}).",
            file=sys.stderr,
        )
        return 2
    if args.for_merge is not None and args.to not in ("review", "done"):
        print(
            f"error: --for-merge applies to --to review and --to done only (got --to {args.to}).",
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
    if not bootstrap_gate.enforce("move-issue", capability_root=capability_root):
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

    workflow = _read_yaml(capability_root / "schemas" / "workflow.yaml", yaml_loader)
    issue_types = _read_yaml(capability_root / "schemas" / "issue-types.yaml", yaml_loader)
    classification = _read_yaml(capability_root / "schemas" / "classification.yaml", yaml_loader)
    body_format = _read_yaml(capability_root / "schemas" / "body-format.yaml", yaml_loader)
    config = _read_yaml(capability_root / "project" / "config.yaml", yaml_loader)

    # Validate the target state.
    state_ids = _known_states(workflow)
    if args.to not in state_ids:
        print(
            f"error: unknown target state {args.to!r}. "
            f"Known states: {', '.join(sorted(state_ids))}.",
            file=sys.stderr,
        )
        return 2

    # The first read of the issue: the preview, the prompt and the checks made
    # before it rest on it. The writes rest on a later one (#3261, below).
    first = _read_issue(args.issue_number, config, issue_types, classification)
    if isinstance(first, int):
        return first
    issue, title, body, labels = first.record, first.title, first.body, first.labels
    state, milestone, structural_type = first.state, first.milestone, first.structural_type
    closed_as = _close_reason(issue)
    # The reason the move to done is journaled with when a merged PR made it
    # (`--merged-pr`): an issue already closed is one the merge closed.
    merge_reason = (
        move_journal.pr_merge_close_reason(args.merged_pr, closed_by_merge=state == "closed")
        if args.merged_pr is not None
        else None
    )

    # The adopter's optional substrate-map (ADR-026): None ⇒ greenfield (state
    # is a `state:*` label); a present map may bind state to a `derive`
    # predicate ⇒ no kit state label is written (the open/closed substrate
    # carries it). Loaded once and threaded through both position inference and
    # every plan computation. Loaded BEFORE the position read so the local
    # fallback below is map-aware (agrees with the engine's map-aware detection).
    substrate_map = axis_labels.load_substrate_map(capability_root)

    # WHICH substrate carries `state` — one question, one answer, asked of the
    # accessor ([project-management:DEC-051-axis-carriage-activation] decision
    # point 4): the map binds it, and the board flag carries no axis (DEC-062
    # point 1). Under a map binding `state` to the board, its Status is the
    # source of an open issue's position; under a `derive` binding the label
    # planner writes nothing.
    state_on_board = axis_carriage.is_board_carried("state", config, substrate_map)

    # The board's Status: the state's source where the map binds state to the
    # board, its projection where a board is configured and the map carries the
    # state off it (DEC-006), and nothing this script reads or writes otherwise
    # — with no board, or where a present map leaves the state out (DEC-062
    # point 5). None then, and no board call is made.
    # The issue's card is found by its node id, from the read of the issue above,
    # and the board under the owner its url names where `gh.default_owner` is
    # unset; so the board read asks only the board.
    status_role = board_status.role(config, substrate_map)
    node_id = str(issue.get("id") or "")
    board = (
        board_status.StatusBoard(
            config,
            workflow,
            repository_owner=board_fields.url_owner(str(issue.get("url") or "")),
        )
        if status_role is not None
        else None
    )
    status = board if status_role == "projection" else None

    position = _read_position(
        first,
        args.issue_number,
        args.to,
        substrate_map=substrate_map,
        board=board,
        state_on_board=state_on_board,
    )
    if isinstance(position, int):
        return position
    engine_status, current_state = position.engine_status, position.state

    # Audit-comment projection (DEC-049): where the project keeps a journal it
    # records every move regardless; `audit.projection` controls the GitHub
    # comment projection — `off` posts nothing, `audit` (default) posts only
    # override justifications, `full` posts a provenance-stamped comment for
    # every governed move, a forward-cascaded one included.
    projection = _audit_projection(config)

    # What the forward cascade (DEC-006) reads and writes with, for either path.
    cascade_context = _CascadeContext(
        workflow=workflow,
        issue_types=issue_types,
        classification=classification,
        config=config,
        substrate_map=substrate_map,
        invoker=invoker,
        projection=projection,
        levels=_cascade_levels(workflow),
        status=status,
        source=board if status_role == "source" else None,
        records=_Records(config),
    )

    def moved_issue(origin: str | None, *, origin_unread: str = "") -> _MovedIssue:
        """This issue as the forward cascade reads it, moved from ``origin``, or
        from where its card's read could not place it, as ``origin_unread``
        says."""
        return _MovedIssue(
            number=args.issue_number,
            body=body,
            structural_type=structural_type,
            origin=origin,
            target=args.to,
            closed=state == "closed",
            closed_as=closed_as,
            origin_unread=origin_unread,
        )

    # The clash guard (DEC-035 point 6), before anything is written: a move of an
    # issue another instance owns is refused, unless a bypass posts its reason.
    # A seat is confirmed on its state issue first (DEC-059 point 6).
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
        return instance_claims.say_unconfirmed("move-issue", args.issue_number, exc)

    def refused_move_back(read: _IssueRead) -> int | None:
        """The move back's checks (DEC-006) against ``read``: the exit code of a
        refusal, or None where the move back may be made."""
        return _check_move_back(
            args.issue_number,
            args.to,
            args.reason,
            milestone=read.milestone,
            structural_type=read.structural_type,
            context=cascade_context,
            state_on_board=state_on_board,
            clone=clone,
            capability_root=capability_root,
        )

    # The move back (DEC-006) is settled before the guard, whose bypass posts its
    # reason: whether the board carries the state, the move's reason, where it
    # lands, whether a container may take it, and whether this clone can release
    # the owner, which no bypass of the guard changes. A move the workflow does
    # not declare is no move back, and is refused below.
    transition = _find_transition(workflow, current_state, args.to, structural_type)
    move_back = transition is not None and _is_move_back(current_state, args.to)
    if move_back:
        refused = refused_move_back(first)
        if refused is not None:
            return refused

    # A move done-work makes to land a PR is outside the guard: the person's
    # authorisation decides the merge (DEC-093 point 1).
    if clone is not None and args.for_merge is None:
        decision = instance_claims.guard(
            args.issue_number,
            clone,
            config,
            verb="move-issue",
            flag="--bypass-owner",
            bypass=args.bypass_owner,
            dry_run=args.dry_run,
        )
        instance_claims.say_guard(decision)
        if decision.refused:
            return 1

    # Idempotency check: issue is already at the requested state.
    #
    # Must run BEFORE the transition-table lookup so that callers (e.g.
    # done-work after a squash-merge whose `Closes #N` auto-closes the
    # issue) don't get a spurious "done → done" error. On the label
    # substrate the state:* label may be stale (e.g. state:review
    # lingering after a GitHub-native close), so we reconcile it here
    # rather than returning immediately without touching the label.
    if args.to == current_state:
        print(f"move-issue: #{args.issue_number}")
        print(f"  title:        {title}")
        print(f"  type:         {structural_type}")
        print(f"  current:      {current_state}")
        print(f"  target:       {args.to}")
        print("\n[noop] already at target state; reconciling labels if needed.")
        if not args.no_cascade:
            print(
                "  Any ancestor behind it is still brought level, with no prompt: "
                "the forward cascade asks for none."
            )
        if not args.dry_run and not state_on_board:
            plan = _compute_plan(
                issue_number=args.issue_number,
                current_state=current_state,
                target_state=args.to,
                state_on_board=False,
                labels=labels,
                substrate_map=substrate_map,
            )
            # Only act when there is a stale label to remove (the add is
            # idempotent but skip the gh round-trip if nothing to fix).
            if plan.remove_label:
                print(f"  reconcile: removing stale label {plan.remove_label!r}")
                if not _gh_apply_state_label(args.issue_number, plan, config):
                    return 3
                if state == "closed" and not _journal_logging_off(engine_status):
                    _journal_closed_issue_move(
                        args.issue_number,
                        args.to,
                        workflow=workflow,
                        structural_type=structural_type,
                        milestone=milestone,
                        labels=labels,
                        substrate_map=substrate_map,
                        actor=invoker.github_login,
                        reason=merge_reason,
                    )
        # The card may still show where the issue was: a merge's close moves the
        # issue to done without a move of ours. The write converges, so it is made
        # whether or not the card already says it.
        if status is not None:
            if args.dry_run:
                _print_status_plan(status, workflow, args.to)
            else:
                board_status.report(status.write(args.issue_number, args.to, issue_node_id=node_id))
        # Where the board carries the state, a closed issue is Done whatever its
        # card says (DEC-062 point 5). Its card may still say where the work was,
        # which tells a finished issue from a won't-do one below, so it is read
        # before the card is set to Done. Setting it there is the close's move on
        # the board, as rewriting a stale label is on the labels, so the close is
        # recorded from where the card said the work stood (#2307), unless the
        # journal says it is recorded already, which the card cannot say.
        card_before = None
        if status_role == "source" and board is not None and state == "closed":
            card_before = board.read(args.issue_number, issue_node_id=node_id)
            if args.dry_run:
                _print_status_plan(board, workflow, args.to)
            else:
                _write_closed_card(board, args.issue_number, args.to, node_id)
                if move_journal.owes_board_close(move_journal.Journal.of(engine_status), args.to):
                    _journal_closed_issue_move(
                        args.issue_number,
                        args.to,
                        workflow=workflow,
                        structural_type=structural_type,
                        milestone=milestone,
                        labels=labels,
                        substrate_map=substrate_map,
                        actor=invoker.github_login,
                        reason=merge_reason,
                        status=card_before,
                    )
        # The forward cascade is idempotent, so the issue already being in place
        # does not end the walk: re-running a move whose cascade left an ancestor
        # behind brings that ancestor level. An issue already at done came there
        # from where its old label places it — a merge's close leaves review. A
        # close as completed tells a finished issue from a won't-do one wherever
        # it came from, and otherwise that origin does (`_finished_work`). The
        # origin is the one reading the journal entries for the close take, so
        # the two agree. Where the board carries the state, the card read above
        # records the origin, and a read that places nothing is named as such.
        if not args.no_cascade:
            origin = (
                infer.state_before_close(
                    milestone=milestone,
                    labels=labels,
                    closed=state == "closed",
                    substrate_map=substrate_map,
                    status=card_before,
                )
                if args.to == "done"
                else None
            )
            unread = card_before.finding(args.issue_number) if card_before is not None else ""
            cascade = _preview_forward_cascade(
                moved_issue(origin, origin_unread=unread if origin is None else ""),
                cascade_context,
            )
            if cascade is not None and args.dry_run:
                print("\n[dry-run] nothing written.")
            elif cascade is not None:
                _run_forward_cascade(cascade, cascade_context)
        return 0

    checked = _check_move(
        args,
        transition,
        current_state,
        first,
        move_back=move_back,
        workflow=workflow,
        body_format=body_format,
        capability_root=capability_root,
    )
    if isinstance(checked, int):
        return checked
    transition = checked

    # An issue under a parent its type may not sit under moves only once it is
    # re-parented (DEC-005), save to done after its pull request merged. Checked
    # before anything is written, a bypass's audit comment included.
    refused = _containment_refusal(
        args,
        current_state,
        first,
        config=config,
        issue_types=issue_types,
        classification=classification,
        substrate_map=substrate_map,
        read_record=cascade_context.read_record,
    )
    if refused is not None:
        return refused

    # The start gate (DEC-085 point 8): a Task's move into in-progress is refused
    # while its waits hold it back, once the project turns the checks of waits on.
    # Checked before anything is written; a bypass posts its reason first.
    if _starts_task(current_state, args.to, structural_type):
        start = wait_gates.start_gate(
            capability_root,
            config,
            args.issue_number,
            verb="move-issue",
            bypass=args.bypass_waits,
            dry_run=args.dry_run,
        )
        if start.refusal is not None:
            print(start.refusal, file=sys.stderr)
            return 1
        if start.note is not None:
            print(start.note, file=sys.stderr if start.bypassed else sys.stdout)

    # Why the work stopped, on a move back, which its checks above required.
    move_back_reason = (args.reason or "").strip() if move_back else ""

    print(f"move-issue: #{args.issue_number}")
    print(f"  title:        {title}")
    print(f"  type:         {structural_type}")
    print(f"  current:      {current_state}")
    print(f"  target:       {args.to}")
    print(f"  authorisation: {transition.authorisation}")
    print(f"  severity:      {transition.severity}")
    if move_back:
        print(f"  reason:        {move_back_reason}")
        if clone is not None and not clone.quiet:
            plan_line = instance_claims.release_plan(clone, when="on the move back")
            print(f"  ownership:     {plan_line}")

    plan = _compute_plan(
        issue_number=args.issue_number,
        current_state=current_state,
        target_state=args.to,
        state_on_board=state_on_board,
        labels=labels,
        substrate_map=substrate_map,
    )
    _print_plan(plan, state_on_board=state_on_board)
    if board is not None:
        _print_status_plan(board, workflow, args.to, source=status_role == "source")

    # Cascade preview: each ancestor's steps, read before anything is written.
    cascade = None
    if not args.no_cascade and _is_forward(workflow, current_state, args.to):
        cascade = _preview_forward_cascade(moved_issue(current_state), cascade_context)

    if args.dry_run:
        print("\n[dry-run] gh would be invoked; nothing written.")
        return 0

    if not args.yes and sys.stdin.isatty():
        reply = input("Proceed? [y/N] ").strip().lower()
        if reply not in ("y", "yes"):
            print("aborted.", file=sys.stderr)
            return 0

    # The read the writes rest on (#3261): made after any prompt, which may stand
    # for minutes, and before anything is written, the audit comment included.
    # Where it places the issue where the preview did, the move is made as
    # previewed, with no second prompt, its gates checked, its labels worked out
    # and its journal entry made from this read. Where it places the issue
    # elsewhere, or nowhere, nothing is written: a move from the preview's
    # position would rest on one the issue no longer holds, and could leave it
    # two state labels (RS-PM-003), or make a move the lifecycle does not declare
    # from where it stands (DEC-006).
    later = _read_issue(args.issue_number, config, issue_types, classification)
    if isinstance(later, int):
        print(
            f"  → #{args.issue_number} was not read again before the write, so nothing "
            "was written.",
            file=sys.stderr,
        )
        return later
    later_position = _read_position(
        later,
        args.issue_number,
        args.to,
        substrate_map=substrate_map,
        board=board,
        state_on_board=state_on_board,
    )
    if isinstance(later_position, int):
        return later_position
    # A value that is no state of the lifecycle, such as a stray state label,
    # places the issue nowhere: no transition leaves it, so the gates below
    # refuse the move as they would on a first read that found it.
    now = later_position.state
    if now != current_state and now in state_ids:
        return _refuse_moved(args.issue_number, args.to, current_state, now)
    transition = _find_transition(workflow, now, args.to, later.structural_type)
    if move_back and transition is not None:
        refused = refused_move_back(later)
        if refused is not None:
            return refused
    checked = _check_move(
        args,
        transition,
        now,
        later,
        move_back=move_back,
        workflow=workflow,
        body_format=body_format,
        capability_root=capability_root,
    )
    if isinstance(checked, int):
        return checked
    transition = checked
    issue, engine_status = later.record, later_position.engine_status
    plan = _compute_plan(
        issue_number=args.issue_number,
        current_state=current_state,
        target_state=args.to,
        state_on_board=state_on_board,
        labels=later.labels,
        substrate_map=substrate_map,
    )

    is_bypass_audit = (
        transition.authorisation == "user"
        and transition.severity == SEVERITY_BYPASSABLE
        and args.bypass
    )
    # The justification a bypassed gate was overridden with. Non-empty on a
    # bypass: the bypassable authorisation gate above refuses a --bypass without
    # a non-empty --bypass-reason. Empty when no gate was bypassed.
    bypass_reason = (args.bypass_reason or "").strip() if is_bypass_audit else ""
    # The reason the move's audit comment carries: a bypass's justification, or
    # why the work stopped on a move back (DEC-006). No move back is bypassable,
    # so at most one of the two is given.
    audit_reason = bypass_reason or move_back_reason
    if projection != "off" and audit_reason:
        # move-issue is the sole writer of the TRANSITION audit comment (DEC-049): it renders the
        # one canonical comment from the schema template; wrappers pass the reason
        # through rather than posting their own (killing the #672 double-post).
        #
        # Posted BEFORE the mutation so the justification survives a failed
        # label write (DEC-049's `audit` floor), and posted exactly once per
        # mutation: a retry of that failed attempt finds its own comment by the
        # idempotency key and skips (#901), while the same transition made again
        # later has a grown landed-move count and posts its own (#954).
        key = _transition_audit_key(
            current_state,
            args.to,
            audit_reason,
            _landed_moves(args.issue_number, engine_status, config, substrate_map),
        )
        rendered = (
            _render_move_back_comment(capability_root, current_state, args.to, move_back_reason)
            if move_back
            else _render_audit_comment(capability_root, bypass_reason)
        )
        audit_comment = rendered + "\n\n" + key
        if not _post_transition_audit_once(args.issue_number, audit_comment, key, config):
            return 3

    # Execute. Where the board carries the state, the card's Status is the
    # state's source (DEC-062 point 5): its write is the move, so a write that
    # fails leaves the move unmade, and nothing is journaled.
    if state_on_board:
        assert board is not None  # a board-carried state has its Status role
        written = board.write(args.issue_number, args.to, issue_node_id=node_id)
        if not written.ok:
            print(
                f"error: {written.line().removeprefix('[warn] ')}. The board carries the "
                f"state, so #{args.issue_number} did not move: nothing was journaled.",
                file=sys.stderr,
            )
            return 3
        print(written.line())
    else:
        ok = _gh_apply_state_label(args.issue_number, plan, config)
        if not ok:
            return 3

    # Seam-ordering (DEC-033 / process README): the domain side-effect (the
    # label/board edit) is applied above; now journal the move via the engine,
    # from the position read before it. Best-effort — a refusal or missing
    # `pkit` never fails the move, since live detection stays authoritative.
    #
    # `--actor` is the resolved GitHub login of the invoker (not the
    # authorisation token), so the engine's cross-authority gate compares
    # like-with-like against an artifact's `produced_by` login (COR-033 P4).
    # A bypassed move carries its justification as the entry's reason, at every
    # projection: the journal is the canonical trail where it is kept (DEC-049).
    # A move to done a merged PR made (`--merged-pr`) carries that PR's reason,
    # and a move back the reason the work stopped. No move into done is
    # bypassable in the shipped workflow, and no move back either, so at most one
    # is given; were two, the bypass's justification is the entry's why.
    _journal_move(
        args.issue_number,
        current_state,
        args.to,
        invoker.github_login,
        reason=(
            _bypass_journal_reason(bypass_reason)
            or _move_back_journal_reason(move_back_reason)
            or merge_reason
        ),
    )

    # The move back releases the owner's claim (DEC-006), through the one release
    # path close-issue takes. A release that fails is a warning: the move stands.
    # An owner this clone cannot release refused the move before any write, so a
    # clone that takes no part in instance ownership has no owner to release here.
    if move_back and clone is not None:
        instance_claims.say(
            instance_claims.release(
                args.issue_number, clone, config, happened=f"moved back to {args.to}"
            )
        )

    # DEC-049 `full` projection: post a provenance-stamped comment for a governed
    # move not already covered by the audit comment above, so the governed-vs-
    # ungoverned boundary is visible on the issue. Best-effort — never fails the
    # move (the canonical record is the journal where one is kept, the tracker
    # otherwise).
    if projection == "full" and not audit_reason:
        _gh_comment(
            args.issue_number,
            _render_provenance_comment(current_state, args.to),
            config,
        )

    # The board's Status follows the label written above (DEC-006). A write that
    # fails is one line, and the move stands: the label is the source.
    if status is not None:
        board_status.report(status.write(args.issue_number, args.to, issue_node_id=node_id))

    # Forward cascade. Each ancestor step it writes is journaled, where a journal is
    # kept, the way this move was, by the same actor, with this move named as the
    # reason. No hook follows a cascaded step and no audit comment; at `full` each
    # ancestor moved gets a provenance comment naming this move.
    if cascade is not None:
        _run_forward_cascade(cascade, cascade_context)

    print(f"\n[ok] transitioned #{args.issue_number}: {current_state} → {args.to}")

    # Fire after_move_issue hooks per DEC-024. The occurrence is the issue's
    # count of landed moves, the one the transition audit key counts by: where
    # labels carry the state, the timeline's state-label events, journaled or
    # not, read after this move and only if a `post-comment` hook is about to
    # post (DEC-078 point 4); where a board or a derivation carries it, the
    # journal's length as read before this move. Either has grown by the time
    # the issue can make the same transition again, so its hook comment posts
    # again (#1243), the first only whether or not the journal recorded a move.
    fire_hooks(
        "after_move_issue",
        context={
            "issue": {
                "number": args.issue_number,
                "title": str(issue.get("title", "")) if issue else "",
            },
            "transition": {"from": current_state, "to": args.to},
        },
        config=config,
        capability_root=capability_root,
        occurrence=lambda: _landed_moves(args.issue_number, engine_status, config, substrate_map),
    )

    return 0


# ---- the move's gates ------------------------------------------------


def _starts_task(current_state: str, target: str, structural_type: str | None) -> bool:
    """Whether the move starts a Task: its move from backlog into in-progress, the
    move the start gate of DEC-085 point 8 holds."""
    return current_state == "backlog" and target == "in-progress" and structural_type == "task"


def _containment_refusal(
    args: argparse.Namespace,
    current_state: str,
    read: _IssueRead,
    *,
    config: dict,
    issue_types: dict,
    classification: dict,
    substrate_map: axis_labels.SubstrateMap | None,
    read_record: Callable[[int], containment.IssueRecord | containment.UnreadIssue],
) -> int | None:
    """Refuse the move of an issue that sits under a parent its type may not sit
    under ([project-management:DEC-005-linking-and-containment]): the exit code
    of the refusal, said on standard error with the re-parent that mends it, or
    None where the move may be made.

    The parent is judged as `validate-issue` judges it
    (`containment_graph.existing_parent`). The move to done that follows a merged
    pull request (`--merged-pr`) is only warned of, since the merge has already
    been made. Every other verdict, a parent that could not be checked among
    them, lets the move through and says nothing. The issue's record and its
    parent's are read through ``read_record``, which keeps them for the forward
    cascade's plan."""
    existing = containment_graph.existing_parent(
        config,
        args.issue_number,
        title=read.title,
        labels=read.labels,
        body=read.body,
        issue_types=issue_types,
        classification=classification,
        substrate_map=substrate_map,
        read_record=read_record,
    )
    if existing is None or not existing.refused:
        return None
    why = (
        f"{existing.said}, and {existing.check.message}. "
        f"{containment_graph.mend_hint(existing, issue_types)}."
    )
    if args.to == "done" and args.merged_pr is not None:
        print(
            f"[warn] #{args.issue_number}: {why} The move to done goes on, since PR "
            f"#{args.merged_pr} has merged already.",
            file=sys.stderr,
        )
        return None
    print(
        f"[hard-reject] transition {current_state!r} → {args.to!r} refused: {why}",
        file=sys.stderr,
    )
    return 1


def _check_move(
    args: argparse.Namespace,
    transition: Transition | None,
    current_state: str,
    read: _IssueRead,
    *,
    move_back: bool,
    workflow: dict,
    body_format: dict,
    capability_root: Path,
) -> Transition | int:
    """Check the move of ``read``'s issue from ``current_state`` to ``args.to``
    against its gates: the transition the workflow declares for its type, the
    move back's alone taking `--reason`, the authorisation the transition asks
    for, and an authored body (DEC-031). The transition where every gate passes,
    else the exit code of the refusal, which is said on standard error.

    The checks are made on the first read, before the preview, and again on the
    read made before the first write (#3261). Neither asks anything: the prompt
    is the caller's, so a passing check made after it asks no second time."""
    number, target = args.issue_number, args.to
    if transition is None:
        legal_targets = _legal_targets(workflow, current_state, read.structural_type)
        print(
            f"error: no transition {current_state!r} → {target!r} "
            f"declared in workflow.yaml for {read.structural_type!r}.\n"
            f"  legal targets from {current_state!r}: "
            f"{', '.join(legal_targets) if legal_targets else '<none>'}",
            file=sys.stderr,
        )
        return 2

    # A watch issue stays in todo (DEC-087 point 2): watching is no work a pool
    # hands out, so a move into backlog or in-progress is a hard reject no flag
    # clears.
    if target in WATCH_REFUSED_TARGETS and build_claims.read(read.body).is_watch:
        print(
            f"[hard-reject] transition {current_state!r} → {target!r} refused: issue "
            f"#{number} is a watch issue, whose `## {build_claims.SECTION}` section states "
            "a deferred build's start. It stays in todo, and closes as completed through "
            "manual-completed once a person finds that the start holds "
            "([project-management:DEC-087-deferred-builds-claimed] point 2).",
            file=sys.stderr,
        )
        return 1

    # `--reason` is the move back's alone (DEC-006); any other move gives its
    # reason another way, such as `--bypass-reason`.
    if args.reason is not None and not move_back:
        print(
            "error: --reason applies to a move back from in-progress only "
            f"(got {current_state} → {target}).",
            file=sys.stderr,
        )
        return 2

    # Authorisation gate.
    if transition.authorisation == "user":
        if transition.severity == SEVERITY_HARD_REJECT:
            # User-gated hard-reject: requires --yes from the caller as the
            # explicit authorisation signal (no bypass possible).
            if not args.yes and sys.stdin.isatty():
                pass  # the caller's prompt asks for it
            elif not args.yes:
                print(
                    f"[refused] transition {current_state!r} → {target!r} is "
                    f"user-authorised (hard-reject on violation).\n"
                    "          → Pass --yes to confirm the authorisation, "
                    "or re-run from an interactive shell.",
                    file=sys.stderr,
                )
                return 1
        elif transition.severity == SEVERITY_BYPASSABLE:
            # Bypassable: caller must pass --bypass + --bypass-reason or
            # provide TTY confirmation.
            if not args.bypass and not (args.yes or sys.stdin.isatty()):
                print(
                    f"[refused] transition {current_state!r} → {target!r} is "
                    "bypassable-with-audit; pass --bypass --bypass-reason '...' "
                    "to record the audit comment, or run from a TTY.",
                    file=sys.stderr,
                )
                return 1
            # A --bypass override must carry a non-empty reason. The
            # bypassable-with-audit gate (DEC-014) records the reason in the
            # audit comment, and the override-flag convention (DEC-046)
            # requires it — a bare --bypass must refuse, not substitute a
            # placeholder. Refuse before any mutation or audit comment.
            if _bypass_reason_missing(args.bypass, args.bypass_reason):
                print(
                    f"[refused] transition {current_state!r} → {target!r}: "
                    "--bypass requires a non-empty --bypass-reason "
                    "(the audit comment records the reason per DEC-014 / "
                    "DEC-046).",
                    file=sys.stderr,
                )
                return 1

    # Residual-placeholder check per DEC-031 — hard-reject at transition.
    # Run before any mutation so an unauthored body blocks the transition.
    placeholder_findings = detect_placeholder_residuals(
        body=read.body,
        structural_type=read.structural_type,
        body_format=body_format,
        capability_root=capability_root,
        phase=PHASE_TRANSITION,
    )
    hard_reject_findings = [f for f in placeholder_findings if f[0] == "hard-reject"]
    if hard_reject_findings:
        print(
            f"[hard-reject] transition {current_state!r} → {target!r} blocked: "
            f"issue #{number} body has not been authored.",
            file=sys.stderr,
        )
        for sev, label, detail in hard_reject_findings:
            print(f"  [{sev}] {label}: {detail}", file=sys.stderr)
        print(
            "  → Fill in the required sections of the issue body before advancing.",
            file=sys.stderr,
        )
        return 1
    return transition


# ---- planning helpers ------------------------------------------------


@dataclass(frozen=True)
class Plan:
    issue_number: int
    add_label: str | None
    remove_label: str | None


def _compute_plan(
    *,
    issue_number: int,
    current_state: str,
    target_state: str,
    state_on_board: bool,
    labels: list[str],
    substrate_map: axis_labels.SubstrateMap | None = None,
) -> Plan:
    """The label add/remove pair for a state move, or an empty plan.

    ``state_on_board`` is the carriage answer from `_lib/axis_carriage`, not a
    read of ``has_projects_v2_board``: under a map binding `state` to the
    adopter's own labels, a configured board must NOT suppress the label write
    ([project-management:DEC-051-axis-carriage-activation]).
    """
    if state_on_board:
        return Plan(issue_number=issue_number, add_label=None, remove_label=None)
    # Label substrate. The state write is RESOLVED through the seam's write-path
    # resolver (ADR-026 sole-constructor + fail-closed): greenfield (no
    # substrate-map) resolves to the kit's own `state:<value>`; a present map
    # that binds state via a `derive` predicate (or marks it unsupported / omits
    # it) returns DEGRADE — and on a derive-bound state the open/closed substrate
    # CARRIES the state, so the kit writes (and removes) NO `state:*` label
    # (ADR-026 §5). The wrapper's domain side-effects still fire — only this
    # label write degrades.
    new_label_resolved = axis_labels.resolve_write("state", target_state, substrate_map)
    if not isinstance(new_label_resolved, str):
        # DEGRADE: state lives on the open/closed substrate, not a kit label.
        # Touch no `state:*` label (neither add the new nor strip a prior one).
        return Plan(issue_number=issue_number, add_label=None, remove_label=None)
    new_label = new_label_resolved
    old_label = None
    # Map-aware stale search. A prefix-only match (`is_axis_label`) finds the kit's
    # `state:*` and nothing else — but under a `label` binding the substrate IS the
    # adopter's own label name, which carries no prefix. `resolve_write` would then
    # add their new state label while the old one stayed on the issue: two states on
    # a single-valued axis, and no gate reads the adopter's vocabulary to notice.
    # The seam's `carried_labels` matches both the kit prefix and the binding's
    # declared values, so greenfield is unchanged and the bound case is repaired.
    for lbl in axis_labels.carried_labels("state", labels, substrate_map):
        if lbl != new_label:
            old_label = lbl
            break
    return Plan(issue_number=issue_number, add_label=new_label, remove_label=old_label)


def _print_plan(plan: Plan, *, state_on_board: bool = False) -> None:
    print("\nplan:")
    if plan.add_label:
        print(f"  + add label {plan.add_label!r}")
    if plan.remove_label:
        print(f"  - remove label {plan.remove_label!r}")
    if not plan.add_label and not plan.remove_label:
        where = "board" if state_on_board else "no label"
        print(f"  · (substrate: {where}) — no label mutations.")


def _print_status_plan(
    status: board_status.StatusBoard, workflow: dict, target: str, *, source: bool = False
) -> None:
    """The plan's line for the board's Status, which reads nothing to say it."""
    name = board_status.option_name(workflow, target)
    what = ", the state's source" if source else ""
    print(f"  ~ set the card's Status on {status.board} to {name!r}{what}")


def _refuse_unplaced(number: int, target: str, reading: infer.StatusRead | None) -> int:
    """Refuse a move of an open issue whose board-carried state its card's Status
    does not place, saying which of the outcomes it is (DEC-051 point 6), and
    return the exit code: 3 for a board that could not be read, else 1. Nothing
    was written."""
    if reading is None:
        reading = infer.StatusRead("unreadable", said="no board to read it from")
    print(
        f"[refused] #{number} does not move to {target}: {reading.finding(number)}. "
        "The board carries the state, and its position is never guessed from the "
        "labels or the milestone (DEC-051 point 6). Nothing was written.\n"
        f"  → {reading.remedy(number)}.",
        file=sys.stderr,
    )
    return 3 if reading.outcome == "unreadable" else 1


def _refuse_moved(number: int, target: str, previewed: str, now: str) -> int:
    """Refuse a move whose issue the read made before its first write places
    elsewhere than its preview did (#3261), saying where it stands now, and
    return 1, the code of a move refused on the issue's position. Nothing was
    written or journaled, and the move run again is previewed from there."""
    print(
        f"[refused] #{number} moved since the preview: it stood in {previewed}, and now "
        f"stands in {now}. The move to {target} was previewed from {previewed}, so it "
        "is not made from where the issue stands now. Nothing was written or journaled.\n"
        f"  → run the move again: it previews the move to {target} from {now}.",
        file=sys.stderr,
    )
    return 1


def _write_closed_card(
    board: board_status.StatusBoard, number: int, target: str, node_id: str
) -> None:
    """Set a closed issue's card to Done, where the board carries the state, the
    card found by the issue's node id ``node_id``. The issue is done whatever its
    card says (DEC-062 point 5), so a write that fails is one line, and nothing
    else follows from it."""
    written = board.write(number, target, issue_node_id=node_id)
    if written.ok:
        print(written.line())
    else:
        print(
            f"{written.line()}; #{number} is closed, so it is done whatever its card says",
            file=sys.stderr,
        )


# ---- workflow-schema helpers ----------------------------------------


def _known_states(workflow: dict) -> set[str]:
    states = infer.workflow_process(workflow).get("states") or []
    out = set()
    for s in states:
        if isinstance(s, dict) and isinstance(s.get("id"), str):
            out.add(s["id"])
    return out


def _find_transition(
    workflow: dict,
    current_state: str,
    target_state: str,
    structural_type: str,
) -> Transition | None:
    """Look up the (from→to) transition in workflow.yaml.

    Falls back to None if the transition isn't listed *or* if the
    transition does not `applies_to` the given structural type.
    """
    transitions = infer.workflow_process(workflow).get("transitions") or []
    type_token = f"[issue-types:{structural_type}]"
    for t in transitions:
        if not isinstance(t, dict):
            continue
        if t.get("from") != current_state or t.get("to") != target_state:
            continue
        applies_to = t.get("applies_to") or []
        if type_token not in applies_to:
            continue
        severity_raw = str(t.get("severity", ""))
        return Transition(
            from_state=str(t.get("from")),
            to_state=str(t.get("to")),
            authorisation=str(t.get("authorisation", "")),
            severity=_severity_from_token(severity_raw),
            applies_to=tuple(applies_to),
        )
    return None


def _legal_targets(workflow: dict, current_state: str, structural_type: str) -> list[str]:
    """Enumerate legal target states for diagnostic output.

    Delegates to `lifecycle_inference.legal_targets`, shared with start-work's
    pre-mutation check (#942)."""
    return infer.legal_targets(workflow, current_state, structural_type)


def _is_forward(workflow: dict, current: str, target: str) -> bool:
    """Forward = increasing position in the canonical state ordering."""
    order = infer.STATE_ORDER
    try:
        return order.index(target) > order.index(current)
    except ValueError:
        return False


def _severity_from_token(token: str) -> str:
    """Parse `[validation-severity:<sev>]` tokens to a string severity."""
    m = re.match(r"\[validation-severity:([a-z-]+)\]", token or "")
    if not m:
        return SEVERITY_WARNING
    return m.group(1)


def _transition_audit_key(from_state: str, to_state: str, reason: str, landed_moves: str) -> str:
    """The idempotency key for one audited transition (#901).

    A retry must reproduce it exactly, and a genuinely new audited mutation must
    not. The components are what a retry repeats — the transition, the stripped
    reason — plus `landed_moves` (`_landed_moves`), which stays put across a
    failed attempt and has grown by the time the issue could make the same
    transition again. Without it, an issue moved back and re-promoted for the
    same reason would lose its second audit comment, breaking DEC-049's one
    comment per audited mutation from the other side. An empty `landed_moves`
    differs from every known one, so a retry across that boundary posts again —
    the safe direction for an audit trail.

    Hashed rather than interpolated (by `_lib.audit.audit_key`) so the reason
    cannot close the HTML comment early; the readable reason is in the comment's
    canonical line above it.
    """
    return _audit.audit_key(
        TRANSITION_AUDIT_WRITER,
        from_state or "",
        to_state,
        reason.strip(),
        landed_moves,
    )


def _bypass_journal_reason(bypass_reason: str) -> str | None:
    """The reason a bypassed move is journaled with: the justification its gate was
    overridden with, which its audit comment carries too — None for a move no gate
    was bypassed for, whose argv to the engine is then unchanged."""
    return f"bypass: {bypass_reason}" if bypass_reason else None


def _bypass_reason_missing(bypass: bool, bypass_reason: str | None) -> bool:
    """True when a `--bypass` override lacks the required non-empty reason.

    A `bypassable-with-audit` gate records the reason in the audit comment
    ([project-management:DEC-014-validation-severity-model]) and the
    override-flag convention ([project-management:DEC-046-override-flag-convention])
    requires it, so a bare `--bypass` with no reason must refuse rather than
    substitute a placeholder. Whitespace-only counts as missing. When
    `bypass` is False the flag is inert, so there is nothing to enforce.
    """
    return bool(bypass) and not (bypass_reason or "").strip()


# ---- the move back (DEC-006, "Moving back from In Progress") ----------------
#
# A person moves an issue nobody is working on back from in-progress, so
# in-progress means work is moving. Every check here runs before anything is
# written, the clash guard's bypass comment included, and writes nothing. The
# writes are main()'s: the reason as the audit comment, the label, the journal
# entry, and the release of the owner's claim.

# The states a child of a container holds where the container may not move back
# over it: the container would stand behind it.
_STARTED = ("in-progress", "review")


def _is_move_back(current: str, target: str) -> bool:
    """Whether a move from ``current`` to ``target`` goes back in the lifecycle
    order: a move back (DEC-006). False for a state outside the order."""
    order = infer.STATE_ORDER
    try:
        return order.index(target) < order.index(current)
    except ValueError:
        return False


def _move_back_journal_reason(reason: str) -> str | None:
    """The reason a move back is journaled with — why the work stopped — or None
    for any other move, whose argv to the engine is then unchanged."""
    return f"move back: {reason}" if reason else None


def _render_move_back_comment(
    capability_root: Path, from_state: str, to_state: str, reason: str
) -> str:
    """The move back's audit comment (DEC-006, DEC-049 point 2): the canonical
    audit line carrying the reason the work stopped, and the move below it, as a
    writer that says more than the template appends its prose (`_lib/audit`)."""
    return (
        f"{_render_audit_comment(capability_root, reason)}\n\n"
        f"Moved back from {from_state} to {to_state}, since the work stopped "
        "(project-management DEC-006)."
    )


@dataclass(frozen=True)
class _Children:
    """A container's children as the move back reads them.

    ``read`` holds each child in this repository with the state it is in, a
    closed one at done. ``untold`` holds each child that could not be read, with
    why: one the issue list did not return, one whose state is no state of the
    lifecycle, and one in another repository whose read failed. ``open_elsewhere``
    holds each child in another repository that is open: only open or closed is
    read there, so it holds the container until it closes, and reading it again
    tells no more. ``incomplete`` says why the child set itself could not be
    listed in full, when it could not, and then nothing else is read."""

    read: tuple[tuple[containment.ResolvedChild, str], ...] = ()
    untold: tuple[tuple[containment.ResolvedChild, str], ...] = ()
    open_elsewhere: tuple[containment.ResolvedChild, ...] = ()
    incomplete: str | None = None

    @property
    def told(self) -> bool:
        """Whether the state of every child is known."""
        return self.incomplete is None and not self.untold and not self.open_elsewhere


def _read_children(
    number: int, config: dict, substrate_map: axis_labels.SubstrateMap | None
) -> _Children:
    """Read a container's children and the state of each, for its move back.

    The children are the containment seam's (`containment.resolve_children`),
    native sub-issues and first lines alike, from one listing of the issues. A
    child in this repository is placed by the inference every reading of a
    position takes. A child in another repository is read there by open and
    closed alone, as the closure fold reads it, so an open one cannot be told
    from one in-progress."""
    corpus = containment.fetch_issue_corpus(config)
    if corpus is None:
        return _Children(incomplete="the issue list could not be read (gh failure)")
    resolution = containment.resolve_children(
        config, parent_number=number, corpus=corpus.bodies, corpus_complete=corpus.complete
    )
    if not resolution.complete:
        return _Children(incomplete=resolution.incomplete_reason)
    rows = {row.get("number"): row for row in corpus.rows}
    read: list[tuple[containment.ResolvedChild, str]] = []
    untold: list[tuple[containment.ResolvedChild, str]] = []
    open_elsewhere: list[containment.ResolvedChild] = []
    for child in resolution.children:
        if child.repository is not None:
            record = containment.read_issue_record(
                config, issue_number=child.number, repository=child.repository
            )
            if isinstance(record, containment.UnreadIssue):
                untold.append((child, f"it could not be read: {record.detail}"))
            elif str(record.issue.get("state", "")).upper() != "CLOSED":
                open_elsewhere.append(child)
            continue
        row = rows.get(child.number)
        if row is None:
            untold.append((child, "it is not among the issues the issue list returned"))
            continue
        state = infer.infer_current_state(
            state=str(row.get("state", "")).lower(),
            milestone=row.get("milestone") or {},
            labels=_label_names(row),
            substrate_map=substrate_map,
        )
        if state not in infer.STATE_ORDER:
            untold.append((child, f"its state reads {state!r}, which is no state of the lifecycle"))
            continue
        read.append((child, state))
    return _Children(read=tuple(read), untold=tuple(untold), open_elsewhere=tuple(open_elsewhere))


def _move_back_landing(milestone: dict | None, children: _Children | None) -> tuple[str, str]:
    """Where a move back lands, and why (DEC-006): backlog where the issue is in
    a milestone, which keeps the scheduling, or, for a container, where a child
    of it is in backlog, since a container is never behind the work under it;
    todo otherwise, which withdraws the scheduling. ``children`` is None for an
    issue that is no container."""
    if milestone:
        title = milestone.get("title") if isinstance(milestone, dict) else None
        return "backlog", f"it is in the Milestone {title!r}" if title else "it is in a Milestone"
    for child, state in children.read if children is not None else ():
        if state == "backlog":
            return "backlog", f"its child {child.ref} is in backlog"
    if children is None:
        return "todo", "it is in no Milestone"
    return "todo", "it is in no Milestone, and no child of it is in backlog"


def _check_move_back(
    number: int,
    target: str,
    reason: str | None,
    *,
    milestone: dict | None,
    structural_type: str,
    context: _CascadeContext,
    state_on_board: bool,
    clone: instance_claims.Clone | None,
    capability_root: Path,
) -> int | None:
    """Refuse a move back that may not be made, saying why; the exit code, or
    None where it may (DEC-006).

    Where the board carries the state, it is refused, as DEC-006 says. It needs a reason. A
    container needs every child told, and none in-progress or in review. It
    lands where `_move_back_landing` says: the other target is a usage error,
    which names the right one. And this clone must be able to release every
    owner of the issue, so the issue never waits moved back and still claimed
    (`instance_claims.cannot_release`)."""
    if state_on_board:
        print(
            f"[refused] #{number} does not move back here: the board carries its state, and "
            "where it does, a move back is refused (DEC-006). Nothing was written: no claim "
            "was released and no move journaled.",
            file=sys.stderr,
        )
        return 1
    if not (reason or "").strip():
        print(
            f"[refused] #{number}: a move back from in-progress needs "
            '--reason "<why the work stopped>", posted on the issue before the move '
            "(DEC-006). Nothing was written.",
            file=sys.stderr,
        )
        return 1
    children = None
    if structural_type in context.levels:
        children = _read_children(number, context.config, context.substrate_map)
        if not children.told:
            _say_children_untold(number, children)
            return 1
        started = [(child, state) for child, state in children.read if state in _STARTED]
        if started:
            print(
                f"[refused] #{number} does not move back while a child of it is in-progress "
                "or in review, since a container never stands behind the work under it "
                "(DEC-006). Nothing was written.",
                file=sys.stderr,
            )
            for child, state in started:
                print(f"  - {child.ref} is {state}", file=sys.stderr)
            print(
                f"  → #{number} moves back once no child of it is in-progress or in review.",
                file=sys.stderr,
            )
            return 1
    landing, why = _move_back_landing(milestone, children)
    if landing != target:
        print(
            f"error: #{number} moves back to {landing}, not {target}: {why} (DEC-006).\n"
            f'  → run `move-issue {number} --to {landing} --reason "<why the work stopped>"`.',
            file=sys.stderr,
        )
        return 2
    kept = instance_claims.cannot_release(
        number,
        clone,
        context.config,
        capability_root=capability_root,
        login=getattr(context.invoker, "github_login", None),
    )
    if kept is not None:
        print(
            f"[refused] #{number} does not move back: {kept.why}. A move back releases the "
            f"owner, so the issue never waits in {target} still claimed (DEC-006). Nothing "
            f"was written.\n  → {kept.remedy}.",
            file=sys.stderr,
        )
        return 1
    return None


def _say_children_untold(number: int, children: _Children) -> None:
    """The refusal of a container's move back where the state of a child of it
    is not known, naming each such child and what lets the move go on."""
    print(
        f"[refused] #{number}: whether a child of it is in-progress or in review "
        "cannot be told, so it does not move back (DEC-006). Nothing was written.",
        file=sys.stderr,
    )
    if children.incomplete is not None:
        print(
            f"  → its children could not be listed in full: {children.incomplete}",
            file=sys.stderr,
        )
    for child, why in children.untold:
        print(f"  → {child.ref}: {why}", file=sys.stderr)
    for child in children.open_elsewhere:
        print(
            f"  → {child.ref} is open in {child.repository}, where only open or closed is "
            f"read, so it holds #{number} until it closes.",
            file=sys.stderr,
        )
    if children.incomplete is not None or children.untold:
        print("  → run this again once every child can be read.", file=sys.stderr)


def _infer_current_state(
    *,
    state: str,
    milestone: dict | None,
    labels: list[str],
    substrate_map: axis_labels.SubstrateMap | None = None,
    status: infer.StatusRead | None = None,
) -> str:
    """Best-effort live state inference.

    Delegates to `lifecycle_inference.infer_current_state`, the single home of
    this precedence (closed→done; first state:* label; milestone→backlog; else
    todo). The same resolver backs the process detectors, so move-issue's local
    inference and the engine's detection agree by construction — behaviour
    parity (DEC-033). Kept as a thin local alias so the rest of this script (and
    the forward cascade's walk) reads naturally.

    Map-aware (ADR-026 §5): pass the adopter's `substrate_map` so this local
    fallback agrees with the engine's (now map-aware) detection under a present
    derive map — position resolves from open/closed, not a kit `state:*` label.
    `None` (the default) keeps the kit `state:*` precedence byte-unchanged, so
    callers that do not thread a map see today's behaviour exactly. Where the map
    binds state to the board, ``status`` is the open issue's card's Status, as
    `_lib/board_status` read it.
    """
    return infer.infer_current_state(
        state=state,
        milestone=milestone,
        labels=labels,
        substrate_map=substrate_map,
        status=status,
    )


# ---- process-engine delegation (DEC-033 D4/D5) ----------------------
#
# move-issue delegates POSITION + JOURNAL to the shared process engine
# (`pkit process …`, COR-033), invoked by subprocess (never imported,
# ADR-020). It keeps the parity-critical wrapper-side concerns local:
# bypass/audit, TTY-confirm, placeholder/membership gates, cascade, and
# the domain side-effect (the label/board edit). The engine's detection
# (pm's classifier, `detect-state`) reproduces `_infer_current_state`
# exactly, so the engine position and the local inference agree; the
# engine is the single source of position truth (the seam-ordering
# contract in .pkit/process/README.md). The journal write is
# `_lib.move_journal`, the one path close-issue records its closes
# through too (#1231).


def _engine_status(issue_number: int) -> dict | None:
    """The issue's engine status payload (`pkit process status --json`), or None
    when the engine cannot be reached or answers with something unparseable.

    One read serves two consumers: `_position_from_status` (where the issue is)
    and `_landed_moves` (whether the project keeps a journal and, where it does,
    how many governed moves it holds — which keys the transition audit's retry
    detection).
    """
    try:
        proc = subprocess.run(
            [
                "pkit",
                "process",
                "status",
                PROCESS_ADDRESS,
                "--subject",
                str(issue_number),
                "--json",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, FileNotFoundError):
        return None
    if proc.returncode != 0:
        return None
    try:
        payload = json.loads(proc.stdout)
    except (json.JSONDecodeError, ValueError):
        return None
    return payload if isinstance(payload, dict) else None


def _position_from_status(status: dict | None) -> str | None:
    """The resolved state id from an engine status payload.

    None when there is no payload or the position is missing/indeterminate —
    callers then fall back to the local inference (which uses the same
    precedence), so a missing `pkit` on PATH never blocks a move.
    """
    position = status.get("position") if isinstance(status, dict) else None
    # A position that does not say it was determined is one pm cannot tell from
    # (ADR-097 point 3), never a determined one.
    if not isinstance(position, dict) or position.get("indeterminate") is not False:
        return None
    state = position.get("state")
    return state if isinstance(state, str) else None


@dataclass(frozen=True)
class _Position:
    """Where one read places the issue: ``state``, and the engine's status
    payload the read came from, None where the engine gave none."""

    state: str
    engine_status: dict | None


def _read_position(
    read: _IssueRead,
    number: int,
    target: str,
    *,
    substrate_map: axis_labels.SubstrateMap | None,
    board: board_status.StatusBoard | None,
    state_on_board: bool,
) -> _Position | int:
    """Where ``read``'s issue stands, or the exit code of a move to ``target``
    refused because the read places it nowhere (`_refuse_unplaced`).

    The position is read from the engine (DEC-033 D5 — read, don't re-infer).
    The engine's detection — the lifecycle's classifier — reproduces this
    script's inference precedence (and is map-aware, ADR-026 §5), so the result
    is identical; it falls back to the local inference when the engine is
    unreachable (e.g. `pkit` not on PATH) or cannot tell where the issue is (an
    indeterminate position). The fallback is threaded the same map so it agrees
    with the engine under a present derive binding. Where the board carries the
    state, the fallback reads the open issue's card's Status, as the classifier
    does, and a Status that does not place it refuses the move: nothing is
    guessed (DEC-051 point 6)."""
    engine_status = _engine_status(number)
    state = _position_from_status(engine_status)
    if state is None:
        reading = (
            board.read(number, issue_node_id=str(read.record.get("id") or ""))
            if state_on_board and board is not None and read.state != "closed"
            else None
        )
        state = _infer_current_state(
            state=read.state,
            milestone=read.milestone,
            labels=read.labels,
            substrate_map=substrate_map,
            status=reading,
        )
        if state == infer.UNDETERMINED:
            return _refuse_unplaced(number, target, reading)
    return _Position(state=state, engine_status=engine_status)


def _journal_length_from_status(status: dict | None) -> int | None:
    """How many entries the issue's engine journal holds, or None when unknown.

    The journal gains an entry only after a move's label write succeeds, so the
    count is unchanged across a failed attempt and its retry, and has grown by
    the time the issue could make the same transition again.
    """
    journal = move_journal.Journal.of(status)
    return None if journal is None else len(journal.entries)


def _journal_logging_off(status: dict | None) -> bool:
    """Whether the engine says this project keeps no journal (COR-033 point 7).

    Only an explicit `journal_logging.enabled: false` says so. A payload without
    the field comes from an engine that predates the setting and always kept a
    journal, and no payload at all says nothing either way.
    """
    journal = move_journal.Journal.of(status)
    return journal is not None and not journal.kept


def _landed_moves(
    issue_number: int,
    status: dict | None,
    config: dict,
    substrate_map: axis_labels.SubstrateMap | None,
) -> str:
    """The transition audit key's "has a move landed since?" component.

    It must stay put across a failed attempt and its retry, and have grown by the
    time the issue could make the same transition again, whether or not the
    journal recorded the first (DEC-078 point 4). What counts the moves follows
    where the state is carried:

    * Where labels carry it: the issue's count of state-label events on the
      GitHub timeline, labels put on and taken off (#954), whether or not the
      project keeps a journal. A landed move changes the state label, and a
      failed label write changes nothing. So a move made again after one the
      engine did not journal, as where a gate of its transition refused the
      entry or the engine could not be reached, posts its own comment. The count
      is tagged, so it can never equal a journal length read on another attempt.
    * Where a board or a derivation carries it, `move-issue` writes no label, and
      the tracker gives no count of the moves made: the journal's length, as a
      bare number, where the project keeps one (a move is journaled only after
      its write succeeds, #901), and empty where it keeps none. There the same
      move made again posts its own comment only where the journal recorded a
      move between the two, a limit DEC-078 point 4 states.
    * Empty, too, when it cannot be known: the timeline cannot be read, or the
      engine is unreachable. Two attempts that both land here look alike.

    The timeline is read only where labels carry the state, and only on the
    bypass path that keys an audit comment and for a `post-comment` hook about to
    post on `after_move_issue`, which names its occurrence by the same count.
    """
    if state_timeline.label_carries_state(config, substrate_map):
        events = state_timeline.state_label_events(
            issue_number,
            config,
            substrate_map,
            run=gh_run,
        )
        return "" if events is None else f"state-label-events:{len(events)}"
    if _journal_logging_off(status):
        return ""
    length = _journal_length_from_status(status)
    return "" if length is None else str(length)


# Hand a completed move to the engine (`pkit process move --from`, best-effort):
# the one journaling path, shared with close-issue in `_lib.move_journal`.
# Bound under this module-private name, which the call sites below and the tests
# that stand in for it use.
_journal_move = move_journal.journal_move


def _journal_closed_issue_move(
    issue_number: int,
    target_state: str,
    *,
    workflow: dict,
    structural_type: str,
    milestone: dict | None,
    labels: list[str],
    substrate_map: axis_labels.SubstrateMap | None,
    actor: str | None,
    reason: str | None,
    status: infer.StatusRead | None = None,
) -> None:
    """Record the move to done that relabelling a closed issue makes (#1231), or
    setting its card to Done where the board carries the state (#2307).

    A closed issue reads as done, so moving one to done finds it already there
    and only reconciles its label — the Review label a merge's `Closes #N` left
    on the issue `done-work` runs for, say. That label write is the close's
    move on the tracker, and the only one pkit makes: close-issue, which runs
    next, finds the label at done and records nothing. So it is recorded here,
    from where the old label placed the issue (`state_before_close`, the reading
    the forward cascade and close-issue take), as close-issue records a close:
    with ``reason`` — the merged PR's, which done-work passes, is the one
    close-issue gives the other issues the PR closed — and not at all when the
    workflow declares no such move for the issue's type (the engine does not
    read `applies_to`), which is warned about as a refused move is, nor where
    nothing records where the issue was.

    Where the board carries the state, ``status`` is the card's Status read
    before the card was set to Done, and it is where the issue was: a card that
    places it nowhere records no move, with a warning naming which outcome it is
    (DEC-051 point 6), never a guess. The caller asks the journal first whether
    the move is recorded already (`move_journal.owes_board_close`), since the
    card cannot say.
    """
    origin = infer.state_before_close(
        milestone=milestone,
        labels=labels,
        closed=True,
        substrate_map=substrate_map,
        status=status,
    )
    if origin is None and status is not None:
        move_journal.report_unrecorded(
            issue_number, f"this move was not recorded: {status.finding(issue_number)}"
        )
        return
    if origin is None or origin == target_state:
        return
    if _find_transition(workflow, origin, target_state, structural_type) is None:
        move_journal.report_unrecorded(
            issue_number,
            f"this move was not recorded: no transition {origin!r} → {target_state!r} "
            f"declared in workflow.yaml for {structural_type!r}",
        )
        return
    _journal_move(issue_number, origin, target_state, actor, reason=reason)


# ---- gh wrappers ----------------------------------------------------


def _gh_get_issue(issue_number: int, config: dict) -> dict | None:
    """The issue, its node id and url among its fields: the node id finds its
    card on the board, and the url's owner is the board's where no
    `gh.default_owner` names one."""
    return gh_get_issue(
        issue_number,
        config,
        fields="title,body,labels,assignees,state,stateReason,milestone,url,id",
    )


@dataclass(frozen=True)
class _IssueRead:
    """The issue as one read of it gives it: its ``record``, the fields a move
    reads from it, its ``state`` lowercased (`open`, `closed`), and its
    structural type."""

    record: dict
    title: str
    body: str
    labels: list[str]
    state: str
    milestone: dict
    structural_type: str


def _read_issue(
    issue_number: int, config: dict, issue_types: dict, classification: dict
) -> _IssueRead | int:
    """Read the issue, or return 2 where it cannot be read, or where neither its
    title nor its labels tell its structural type, each said on standard error."""
    issue = _gh_get_issue(issue_number, config)
    if issue is None:
        return 2
    title = str(issue.get("title", ""))
    labels = [
        lbl.get("name", "") if isinstance(lbl, dict) else str(lbl)
        for lbl in (issue.get("labels") or [])
    ]
    structural_type = infer_structural_type(
        title, issue_types, classification=classification, labels=labels
    )
    if structural_type is None:
        # Unrecoverable: no [Type] title prefix AND no `type:*` kind label to
        # fall back on. A Task always carries a `type:*` label (so it recovers
        # even with the prefix edited away); a container (EPIC/Feature/Umbrella)
        # has no distinguishing `type:*` label, so an edited-away container
        # prefix lands here — surfaced as malformed, never silently guessed.
        print(
            f"error: cannot determine structural type for issue "
            f"#{issue_number}: title {title!r} matches no known [Type] "
            "prefix and no `type:*` kind label is present to recover a Task "
            "from.\n"
            "  → Restore the issue's title prefix (e.g. [EPIC]/[Feature]/"
            "[Umbrella]/[Task]) so the structural type can be determined.",
            file=sys.stderr,
        )
        return 2
    return _IssueRead(
        record=issue,
        title=title,
        body=str(issue.get("body") or ""),
        labels=labels,
        state=str(issue.get("state", "")).lower(),
        milestone=issue.get("milestone") or {},
        structural_type=structural_type,
    )


# The close reason that says an issue finished its work. GitHub reports it for an
# issue closed as completed, which is how a merged pull request's `Closes #N`
# closes one; close-issue's won't-do closes as "not planned".
CLOSED_COMPLETED = "completed"


def _close_reason(issue: dict) -> str | None:
    """The reason a closed issue was closed with, as the tracker reports it —
    ``completed``, ``not planned``, ``duplicate`` — or None for an open issue,
    or one closed where the tracker reports no reason.

    ``gh issue view --json stateReason`` spells it as GitHub's GraphQL enum
    (``COMPLETED``, ``NOT_PLANNED``), and as an empty string where there is none.
    """
    if str(issue.get("state", "")).lower() != "closed":
        return None
    reason = str(issue.get("stateReason") or "").strip().lower().replace("_", " ")
    return reason or None


def _gh_apply_state_label(issue_number: int, plan: Plan, config: dict) -> bool:
    cmd = ["gh", "issue", "edit", str(issue_number)]
    if plan.add_label:
        cmd.extend(["--add-label", plan.add_label])
    if plan.remove_label:
        cmd.extend(["--remove-label", plan.remove_label])
    if len(cmd) == 4:  # nothing to change
        return True
    try:
        proc = gh_run(cmd, config, check=False)
    except FileNotFoundError:
        return False
    if proc.returncode != 0:
        print(
            f"error: gh issue edit failed (exit {proc.returncode}).\nstderr: {proc.stderr.strip()}",
            file=sys.stderr,
        )
        return False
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
    if proc.returncode != 0:
        print(
            f"error: gh issue comment failed (exit {proc.returncode}).\n"
            f"stderr: {proc.stderr.strip()}",
            file=sys.stderr,
        )
        return False
    return True


def _comment_failure(issue_number: int, body: str, config: dict) -> str | None:
    """Post ``body`` as a comment on the issue through the guarded `gh` path the
    label write takes: None when it was posted, else what went wrong, on one line."""
    try:
        proc = gh_run(
            ["gh", "issue", "comment", str(issue_number), "--body", body],
            config,
            check=False,
        )
    except FileNotFoundError:
        return "`gh` is not on PATH"
    if proc.returncode == 0:
        return None
    said = " ".join((proc.stderr or "").split())
    return f"gh issue comment exited {proc.returncode}" + (f": {said}" if said else "")


def _post_transition_audit_once(issue_number: int, body: str, key: str, config: dict) -> bool:
    """Post the transition audit comment unless that exact comment is already there.

    The shared `_lib.comment.post_audit_once` (#902): only a comment with exactly
    this body, posted unedited by the account `gh` posts as, counts — so neither a
    comment anyone else writes nor a same-account comment that merely contains
    `key` can suppress the record.

    True when the comment is posted or already present; False only when a post
    was needed and failed (the caller then aborts before mutating).
    """
    return post_audit_once(
        "issue",
        issue_number,
        key,
        body,
        config,
        run=gh_run,
        present_note="transition audit comment already present; idempotent skip",
    )


# ---- forward cascade (DEC-006) ----------------------------------------
#
# A container's state follows the work under it: when an issue moves forward,
# each ancestor — its parent, that parent's parent, and so on to the top — that
# is behind is brought up to the issue's state, capped at in-progress. The walk
# is planned before anything is written, from one read of each ancestor, and
# printed as the preview. The engine is asked where an ancestor is only when the
# plan moves it, to revalidate that plan against a sibling's move made since. An
# ancestor the engine answers it cannot place is not written, and the walk stops
# there; where the engine cannot be reached at all (`pkit` missing, or exiting
# non-zero), the plan read from the labels is written. That narrows the race
# with a concurrent sibling; it does not close it.


class _Records:
    """Each issue's record (`containment.read_issue_record`) as this run first
    read it, so that it is read once in a run.

    The containment check reads the moved issue's record and its parent's before
    anything is written (`_containment_refusal`), and the forward cascade's plan
    reads the same two (`_first_parent`, `_plan_forward_cascade`), also before
    anything is written. The read of an ancestor the engine places elsewhere
    since the plan (`_cascade_ancestor`) is made afresh, never through this."""

    def __init__(self, config: dict) -> None:
        self._config = config
        self._read: dict[int, containment.IssueRecord | containment.UnreadIssue] = {}

    def read(self, number: int) -> containment.IssueRecord | containment.UnreadIssue:
        if number not in self._read:
            self._read[number] = containment.read_issue_record(self._config, issue_number=number)
        return self._read[number]


@dataclass(frozen=True)
class _CascadeContext:
    """What the forward cascade reads and writes with, fixed for one run.

    ``invoker`` is who runs the move, and the cascade's moves are theirs;
    ``projection`` is the audit projection (DEC-049), at `full` of which each
    ancestor moved gets a provenance comment. ``levels`` are the issue types it
    moves (`_cascade_levels`), empty when workflow.yaml declares none.
    ``status`` writes each ancestor's board Status where the project keeps it as
    a projection (DEC-006), None where it does not. ``source`` reads and writes
    each ancestor's Status where the map binds state to the board, the Status
    then being the state's source (DEC-062 point 5), None where it does not.
    ``records`` holds the records this run has read (`_Records`), None where
    each is read as it is asked for."""

    workflow: dict
    issue_types: dict
    classification: dict
    config: dict
    substrate_map: axis_labels.SubstrateMap | None
    invoker: object
    projection: str
    levels: tuple[str, ...]
    status: board_status.StatusBoard | None = None
    source: board_status.StatusBoard | None = None
    records: _Records | None = None

    def read_record(self, number: int) -> containment.IssueRecord | containment.UnreadIssue:
        """Issue ``number``'s record, as this run first read it where it keeps
        its reads."""
        if self.records is not None:
            return self.records.read(number)
        return containment.read_issue_record(self.config, issue_number=number)

    @property
    def actor(self) -> str | None:
        """The invoker's GitHub login, which each cascaded move is journaled by."""
        return getattr(self.invoker, "github_login", None)


@dataclass(frozen=True)
class _MovedIssue:
    """The issue whose move the forward cascade follows, as the cascade reads it.

    ``origin`` is where its move started: the state it held before, or, for an
    issue already at the target, where its old label places it — None when
    nothing records that. ``closed_as`` is the close reason the tracker reports
    for it (`_close_reason`). ``origin_unread`` says why its card's read placed
    it nowhere, where the board carries the state and the card was to record
    the origin; empty otherwise."""

    number: int
    body: str
    structural_type: str | None
    origin: str | None
    target: str
    closed: bool
    closed_as: str | None
    origin_unread: str = ""


@dataclass(frozen=True)
class _Ancestor:
    """One ancestor as the plan read it: where its labels and milestone place it,
    and the states it moves through to reach the target, in order — empty when
    it is at or past the target, None when the workflow declares no way there.
    ``node_id`` is its node id, from the read of its record, by which its card
    is found where the board's Status is written."""

    number: int
    structural_type: str | None
    labels: tuple[str, ...]
    state: str
    steps: tuple[str, ...] | None
    node_id: str = ""


@dataclass(frozen=True)
class _CascadePlan:
    """The forward cascade one move makes: the ancestors it reached, lowest
    first, why the walk ended below the top when it did, and — where it ended at
    two parents that disagree — how to settle them. ``notes`` say of each
    ancestor walked through whose first line is not a form its type allows."""

    mover: _MovedIssue
    target: str
    ancestors: tuple[_Ancestor, ...]
    stop: str | None
    settle: str | None = None
    notes: tuple[str, ...] = ()

    @property
    def reason(self) -> str:
        """The reason each cascaded step is journaled with (`_cascade_reason`)."""
        return _cascade_reason(self.mover)


@dataclass(frozen=True)
class _AncestorOutcome:
    """What the cascade did to one ancestor, as the closing block says it.

    ``complete`` is False when the ancestor was not fully moved and journaled;
    ``behind`` when it was left behind the target in a way running the move again
    can repair; ``stops_walk`` when nothing above it is moved. ``why`` holds the
    lines printed under it saying why the engine could not place it — the
    engine's causes, and what its predicates said (`_lib/engine_said`)."""

    number: int
    said: str
    complete: bool = True
    behind: bool = False
    stops_walk: bool = False
    why: tuple[str, ...] = ()


def _cascade_forward_target(child_target: str) -> str:
    """Return the container-safe forward-cascade target for a given child state.

    The forward cascade is scoped to todo → backlog → in-progress (DEC-006,
    "Cascade rule"). Containers do not enter Review — Review models an open PR
    for a leaf Task; a container has no PR of its own. When a child reaches
    review or done, ancestors are brought to at most in-progress.
    """
    _FORWARD_CASCADE_CAP = "in-progress"
    order = infer.STATE_ORDER
    try:
        cap_idx = order.index(_FORWARD_CASCADE_CAP)
        child_idx = order.index(child_target)
    except ValueError:
        return child_target
    return order[min(child_idx, cap_idx)]


# Where an issue's move to done comes from when it finished work, not abandoned
# it, whatever close reason the tracker reports for it.
_COMPLETING_ORIGINS = ("in-progress", "review")


def _forward_cascade_target(mover: _MovedIssue) -> str | None:
    """The state the forward cascade brings ancestors up to after ``mover``'s
    move, or None when it brings up none.

    A move to done brings ancestors up only when it finished work
    (`_finished_work`)."""
    if mover.target == "done" and not _finished_work(mover):
        return None
    target = _cascade_forward_target(mover.target)
    return target if target in ("backlog", "in-progress") else None


def _finished_work(mover: _MovedIssue) -> bool:
    """Whether a move to done finished the issue's work rather than dropped it.

    A close as completed did, wherever the issue came from: completed work is
    progress, so a Task's completed close from todo or backlog brings its
    ancestors level too (DEC-006). A move from in-progress or review did, too.
    Any other move did not say it did: one from todo or backlog is a won't-do
    close, and one whose origin is not recorded, closed for another reason or
    with none reported, cannot be told from one."""
    if mover.closed_as == CLOSED_COMPLETED:
        return True
    return mover.origin in _COMPLETING_ORIGINS


def _no_cascade_to_done(mover: _MovedIssue) -> str:
    """Why a move to done brings no ancestor up (`_finished_work`). Where the
    card that records the origin placed it nowhere, that read is named, with
    what the board said."""
    if mover.origin in ("todo", "backlog"):
        return f"a move to done from {mover.origin} is a won't-do close"
    if mover.origin is None and mover.origin_unread:
        return (
            f"where #{mover.number} stood before it closed is not known, as {mover.origin_unread}"
        )
    if mover.closed_as is not None:
        return f"#{mover.number} closed as {mover.closed_as}, not as completed"
    return (
        f"#{mover.number} already reads done and no close reason is reported for it, so "
        "whether it was completed or dropped as won't-do cannot be told; the next forward "
        "move under its ancestors brings them level"
    )


def _cascade_reason(mover: _MovedIssue) -> str:
    """The reason each forward-cascaded step is journaled with: the move of the
    issue that caused it (#1214), or, where the issue was already in place, the
    state it holds."""
    if mover.origin is None or mover.origin == mover.target:
        return f"forward cascade from #{mover.number}: at {mover.target}"
    return f"forward cascade from #{mover.number}: {mover.origin} → {mover.target}"


def _rerun_condition(mover: _MovedIssue) -> str | None:
    """What must hold, beyond its cause being fixed, for running ``mover``'s
    move again to finish a cascade cut short: "" for nothing more, None when
    running it again cannot finish it.

    Running a move again finishes the cascade from the no-op path, where a move
    to done brings ancestors up only for an issue closed as completed
    (`_finished_work`). An issue still open must close first; one closed for
    another reason, or with none reported, never brings them up that way."""
    if mover.target != "done" or mover.closed_as == CLOSED_COMPLETED:
        return ""
    if not mover.closed:
        return f"#{mover.number} has closed as completed"
    return None


def _finish_advice(mover: _MovedIssue, cause: str) -> str:
    """The line saying how to finish a cascade cut short, once ``cause`` holds."""
    condition = _rerun_condition(mover)
    if condition is None:
        return (
            "→ the next forward move under these ancestors brings them level; running "
            f"this move again would not, as #{mover.number} reads done without a close "
            "reported as completed."
        )
    when = " and ".join(part for part in (cause, condition) if part)
    return (
        f"→ run `move-issue {mover.number} --to {mover.target}` again once {when}: the "
        "cascade is idempotent, and brings level what is still behind."
    )


def _state_is_behind(current: str, target: str) -> bool:
    """Whether ``current`` comes before ``target`` in the lifecycle order.

    False for a state outside it — the collapsed ``open`` / ``blocked`` a
    `derive` binding reads — so such an ancestor is left alone, never moved."""
    order = infer.STATE_ORDER
    try:
        return order.index(current) < order.index(target)
    except ValueError:
        return False


def _cascade_levels(workflow: dict) -> tuple[str, ...]:
    """The issue types the forward cascade moves: `cascade.forward`'s
    `applies_to_levels` in workflow.yaml, as type names — empty when the list is
    missing or names none, which the cascade reports as the schema error it is
    rather than reading every parent as no container."""
    cascade = workflow.get("cascade") if isinstance(workflow, dict) else None
    forward = cascade.get("forward") if isinstance(cascade, dict) else None
    tokens = forward.get("applies_to_levels") if isinstance(forward, dict) else None
    levels = []
    for token in tokens or []:
        m = re.fullmatch(r"\[issue-types:([a-z0-9-]+)\]", str(token))
        if m:
            levels.append(m.group(1))
    return tuple(levels)


def _cascade_steps(
    workflow: dict, current: str, target: str, structural_type: str | None, levels: tuple[str, ...]
) -> tuple[str, ...] | None:
    """The states an ancestor at ``current`` moves through to reach ``target``,
    in order, each a transition workflow.yaml declares for its type: empty when
    it is at or past the target, None when no declared path leads there.

    The shortest declared path (`composed_move.moves_before`) and then the
    target, so an ancestor in todo goes to backlog first: no todo → in-progress
    is declared, and the engine records only declared moves. An ancestor whose
    type cannot be told takes the path every type the cascade moves declares.
    """
    if not _state_is_behind(current, target):
        return ()
    paths = {
        _declared_path(workflow, current, target, kind)
        for kind in ((structural_type,) if structural_type else levels)
    }
    if len(paths) != 1:
        return None
    return paths.pop()


def _declared_path(
    workflow: dict, current: str, target: str, structural_type: str
) -> tuple[str, ...] | None:
    """The states on the shortest declared path from ``current`` to ``target``
    for ``structural_type``, the target last; None when none leads there."""
    before = composed_move.moves_before(workflow, current, target, structural_type)
    if before or target in infer.legal_targets(workflow, current, structural_type):
        return (*before, target)
    return None


def _cascade_not_run(context: _CascadeContext, target: str) -> str | None:
    """Why the forward cascade does not run, or None when it does.

    It writes an ancestor's state where the kit writes the state: as a label —
    the kit's own `state:*` labels, or an adopter's `label:` binding that has a
    value for every state the walk may write — or as the board's Status, where
    the map binds the state to the board and the Status is its source (DEC-006,
    DEC-062 point 5). Where a derivation, the title, or nothing carries the
    state, nothing is written and nothing would be recorded for an ancestor.
    """
    config, substrate_map = context.config, context.substrate_map
    if context.source is not None:
        return None
    if not state_timeline.label_carries_state(config, substrate_map):
        where = axis_carriage.describe("state", config, substrate_map)
        return (
            f"state is carried {where}, and the forward cascade writes state only as a "
            "label or as the board's Status"
        )
    order = infer.STATE_ORDER
    for state in order[order.index("backlog") : order.index(target) + 1]:
        if not isinstance(axis_labels.resolve_write("state", state, substrate_map), str):
            return f"the state label binding has no value for {state!r}"
    return None


def _label_names(issue: dict) -> list[str]:
    return [
        lbl.get("name", "") if isinstance(lbl, dict) else str(lbl)
        for lbl in (issue.get("labels") or [])
    ]


# What the forward cascade does not do with a native parent in another
# repository, as the containment seam's remedy line says it (`remedy(abroad=…)`).
_NO_WALK_ABROAD = "the forward cascade does not walk into"


def _nothing_written(resolution: containment.ParentResolution) -> str:
    """The forward cascade's consequence of two records that do not agree: it
    writes to neither parent — or, where the first line names none, to the
    native one."""
    if resolution.named is None and resolution.native is not None:
        return f"nothing is written to {resolution.native.ref}"
    return "nothing is written to either parent"


def _plan_forward_cascade(
    mover: _MovedIssue, parent: int, target: str, context: _CascadeContext
) -> _CascadePlan:
    """Walk from the moved issue's ``parent`` to the top of its hierarchy,
    reading each ancestor once.

    Each step up follows the ancestor's parent as the containment seam resolves
    it from that one read (`containment.resolve_parent`): the walk goes on only
    where the ancestor's native parent and its first line name the same issue,
    or a first line in a form its type allows is the only record. Anywhere else
    it stops at the ancestor — which is moved, and nothing above it: where the
    two records disagree, or only the native one names a parent, the native
    parent wins and the first line is to be rewritten to name it (DEC-005); where
    a first line its type does not allow is the only record, it is to be
    corrected. A first line its type does not allow, under a native parent that
    agrees with it, is followed, with a note. The walk also stops at an ancestor
    it cannot read, at one that is recognisably not a container (one whose type
    cannot be told is moved, as an untyped tree always was), and at one it has
    already passed. An ancestor at or past the target is left alone and the walk
    goes on above it, so a chain an earlier move left behind is brought level.
    """
    ancestors: list[_Ancestor] = []
    notes: list[str] = []
    visited = {mover.number}
    child, number = mover.number, parent
    stop = settle = None
    while number is not None:
        if number in visited:
            stop = f"#{child} names #{number} as its parent, which the walk has passed already"
            break
        visited.add(number)
        record = context.read_record(number)
        if isinstance(record, containment.UnreadIssue):
            stop = f"#{number}, named as #{child}'s parent, could not be read: {record.detail}"
            break
        issue = record.issue
        labels = _label_names(issue)
        kind = infer_structural_type(
            str(issue.get("title", "")),
            context.issue_types,
            classification=context.classification,
            labels=labels,
        )
        if kind is not None and kind not in context.levels:
            stop = f"#{number}, named as #{child}'s parent, is a {kind}, not a container"
            break
        # Where the board carries the state, an open ancestor stands where its
        # card's Status places it, the card found by the node id its record
        # carries; one it does not place stops the walk, with nothing guessed
        # (DEC-051 point 6).
        node_id = str(issue.get("id") or "")
        reading = None
        if context.source is not None and str(issue.get("state", "")).lower() != "closed":
            reading = context.source.read(number, issue_node_id=node_id)
        state = _infer_current_state(
            state=str(issue.get("state", "")).lower(),
            milestone=issue.get("milestone") or {},
            labels=labels,
            substrate_map=context.substrate_map,
            status=reading,
        )
        if state == infer.UNDETERMINED and reading is not None:
            stop = f"#{number}, named as #{child}'s parent: {reading.finding(number)}"
            break
        steps = _cascade_steps(context.workflow, state, target, kind, context.levels)
        ancestors.append(_Ancestor(number, kind, tuple(labels), state, steps, node_id))
        resolution = containment.resolve_parent(
            context.config,
            issue_number=number,
            structural_type=kind,
            issue_types=context.issue_types,
            record=record,
        )
        if resolution.kind is containment.ParentKind.NONE:
            stop = resolution.self_note
            break
        if not resolution.walks:
            if resolution.fact is not None:
                stop = f"{resolution.fact}; {_nothing_written(resolution)}"
                settle = resolution.remedy(abroad=_NO_WALK_ABROAD)
            else:
                stop = resolution.form_note
            break
        if resolution.form_note is not None:
            notes.append(
                f"{resolution.form_note}; its native parent agrees, so the walk follows it"
            )
        above = resolution.parent
        child, number = number, above.number if above is not None else None
    return _CascadePlan(
        mover=mover,
        target=target,
        ancestors=tuple(ancestors),
        stop=stop,
        settle=settle,
        notes=tuple(notes),
    )


def _describe_ancestor(ancestor: _Ancestor) -> str:
    kind = f" ({ancestor.structural_type})" if ancestor.structural_type else ""
    return f"#{ancestor.number}{kind}"


def _preview_forward_cascade(mover: _MovedIssue, context: _CascadeContext) -> _CascadePlan | None:
    """Plan the forward cascade a move makes and print it: each ancestor with
    the steps it will take, or why it is left alone, and where the walk stops.

    None when there is nothing to run: the move brings no ancestor up, the kit
    does not write the state as a label, the workflow names no level the
    cascade moves, or the walk has nowhere to start (`_first_parent`) — each
    said in a line, except an issue with no parent at all.
    """
    named = body_parent_ref.named_issue(mover.body)
    target = _forward_cascade_target(mover)
    if target is None:
        if mover.target == "done" and named is not None:
            why = _no_cascade_to_done(mover)
            print(f"\n[cascade] the forward cascade moves no ancestor: {why}.")
        return None
    not_run = _cascade_not_run(context, target)
    if not_run is not None:
        if named is not None:
            print(f"\n[cascade] the forward cascade does not run: {not_run}.")
        return None
    if not context.levels:
        print(
            "\n[warn] the forward cascade does not run: workflow.yaml declares no "
            "`cascade.forward.applies_to_levels`, so which issue types it moves is not known.",
            file=sys.stderr,
        )
        return None
    parent = _first_parent(mover, context)
    if parent is None:
        return None
    plan = _plan_forward_cascade(mover, parent, target, context)
    print(f"\n[cascade] forward cascade — each ancestor brought up to {target}:")
    for ancestor in plan.ancestors:
        if ancestor.steps is None:
            what = f"{ancestor.state}; workflow.yaml declares no way to {target}"
        elif ancestor.steps:
            what = " → ".join((ancestor.state, *ancestor.steps))
        else:
            what = f"{ancestor.state}; left alone"
        print(f"  {_describe_ancestor(ancestor)}: {what}")
    for note in plan.notes:
        print(f"  [note] {note}.")
    if plan.stop is not None:
        print(f"  [warn] {plan.stop}; the walk stops there.", file=sys.stderr)
    if plan.settle is not None:
        print(f"  {plan.settle}", file=sys.stderr)
    return plan


def _first_parent(mover: _MovedIssue, context: _CascadeContext) -> int | None:
    """The parent the walk starts from — the moved issue's parent, as the
    containment seam resolves it (`containment.resolve_parent`) — or None when
    it starts nowhere.

    The moved issue's record is the one the containment check read
    (`_CascadeContext.read_record`), so a move reads it once. The walk starts
    only where its native parent and its first line name the same issue — a
    first line its type does not allow is then followed, with a note — or where
    a first line in a form its type allows is the only record. Where the two
    disagree, or only the native one names a parent, it starts nowhere, and
    nothing is written to either parent's chain; it starts nowhere, too, from a
    first line its type does not allow with nothing to hold it to, from one
    whose native parent cannot be read to compare — where both hold, both are
    said — and from a first line naming the issue itself, which names no
    parent. Each is said in a warning, with how to finish where running the move
    again can; an issue whose first line names no parent and which has no
    native one has nothing to say.
    """
    number = mover.number
    resolution = containment.resolve_parent(
        context.config,
        issue_number=number,
        structural_type=mover.structural_type,
        issue_types=context.issue_types,
        record=context.read_record(number),
        body=mover.body,
    )
    if resolution.walks:
        if resolution.form_note is not None:
            print(
                f"\n[note] {resolution.form_note}; its native parent agrees, so the forward "
                "cascade walks to it."
            )
        return resolution.parent.number if resolution.parent is not None else None
    if resolution.self_note is not None and resolution.native is None:
        print(
            f"\n[warn] {resolution.self_note}; the forward cascade walks nothing from it.",
            file=sys.stderr,
        )
        return None
    if resolution.kind is containment.ParentKind.NONE:
        return None
    if resolution.kind is containment.ParentKind.UNREAD:
        if resolution.form_note is not None:
            print(
                f"\n[warn] the forward cascade walks nothing: {resolution.fact}; and "
                f"{resolution.form_note}.",
                file=sys.stderr,
            )
        elif resolution.named is not None:
            print(
                f"\n[warn] the forward cascade walks nothing: {resolution.fact}.", file=sys.stderr
            )
            print(f"  {_finish_advice(mover, '`gh` answers')}", file=sys.stderr)
        return None
    if resolution.kind is containment.ParentKind.TEXTUAL_ONLY and resolution.form_note is not None:
        print(
            f"\n[warn] {resolution.form_note}; the forward cascade walks nothing from it.",
            file=sys.stderr,
        )
        return None
    print(
        f"\n[warn] the forward cascade walks nothing: {resolution.fact}; "
        f"{_nothing_written(resolution)}.",
        file=sys.stderr,
    )
    print(f"  {resolution.remedy(abroad=_NO_WALK_ABROAD)}", file=sys.stderr)
    print(f"  {_finish_advice(mover, 'the two agree')}", file=sys.stderr)
    return None


def _engine_position(issue_number: int) -> tuple[bool, str | None, tuple[str, ...]]:
    """(reached, state, why): whether the engine answered, the position it gave —
    None from an engine that answered is a position it cannot tell — and, for
    such a position, the lines saying why, as the engine's status gives it."""
    status = _engine_status(issue_number)
    if status is None:
        return False, None, ()
    state = _position_from_status(status)
    if state is not None:
        return True, state, ()
    return True, None, tuple(engine_said.unplaced_lines(status, "    "))


def _run_forward_cascade(plan: _CascadePlan, context: _CascadeContext) -> None:
    """Make the planned cascade, ancestor by ancestor, lowest first, and end with
    one block saying what became of each.

    An ancestor the cascade fails to move does not stop it: one above it may be
    ahead of it. The block is a warning when anything is left undone; the issue's
    own move stands either way, and running it again repairs what a re-run can.
    """
    outcomes: list[_AncestorOutcome] = []
    unreached: list[int] = []
    for ancestor in plan.ancestors:
        if outcomes and outcomes[-1].stops_walk:
            unreached.append(ancestor.number)
            continue
        outcomes.append(_cascade_ancestor(ancestor, plan, context))
    _print_cascade_report(plan, outcomes, unreached)


def _cascade_ancestor(
    ancestor: _Ancestor, plan: _CascadePlan, context: _CascadeContext
) -> _AncestorOutcome:
    """Bring one ancestor up to the target, as planned unless the engine says
    the plan is stale."""
    number = ancestor.number
    if ancestor.steps is None:
        return _AncestorOutcome(
            number,
            f"not moved: workflow.yaml declares no way from {ancestor.state} to {plan.target}",
            complete=False,
        )
    if not ancestor.steps:
        return _AncestorOutcome(number, f"left alone at {ancestor.state}")
    origin, steps, labels = ancestor.state, ancestor.steps, list(ancestor.labels)
    reached, engine_state, why = _engine_position(number)
    if reached and engine_state is None:
        return _AncestorOutcome(
            number,
            "not moved: the engine cannot tell where it is, so the walk stops here",
            complete=False,
            behind=True,
            stops_walk=True,
            why=why,
        )
    if engine_state is not None and engine_state != origin:
        steps = _cascade_steps(
            context.workflow, engine_state, plan.target, ancestor.structural_type, context.levels
        )
        if steps is None:
            return _AncestorOutcome(
                number,
                f"not moved: workflow.yaml declares no way from {engine_state} to {plan.target}",
                complete=False,
            )
        if not steps:
            return _AncestorOutcome(number, f"left alone at {engine_state} (the engine's reading)")
        # Moved since the plan read it: write from its labels as they are now.
        record = containment.read_issue_record(context.config, issue_number=number)
        if isinstance(record, containment.UnreadIssue):
            return _AncestorOutcome(
                number,
                f"not moved: the engine places it at {engine_state} and it could not be read "
                f"again ({record.detail})",
                complete=False,
                behind=True,
            )
        origin, labels = engine_state, _label_names(record.issue)
    return _step_ancestor(
        number, origin, steps, labels, plan.reason, context, node_id=ancestor.node_id
    )


def _step_ancestor(
    number: int,
    origin: str,
    steps: tuple[str, ...],
    labels: list[str],
    reason: str,
    context: _CascadeContext,
    *,
    node_id: str = "",
) -> _AncestorOutcome:
    """Write each step as its own label edit, computed from the labels as the
    step before left them, and journal it; then project the steps that landed
    (`_project_cascaded_move`, `_project_cascaded_status`). Where the board
    carries the state, each step is its own write of the ancestor's Status
    instead, the state's source (DEC-006).

    A step whose write landed is followed by the next whether or not the engine
    took it, so the ancestor never rests between the two writes of one step; a
    write that fails ends the ancestor there, at the state the step before left
    it in. ``node_id`` is the ancestor's node id, by which its card is found."""
    reached = [origin]
    said: list[str] = []
    all_journaled = True
    current = origin
    for step in steps:
        edit = _compute_plan(
            issue_number=number,
            current_state=current,
            target_state=step,
            state_on_board=context.source is not None,
            labels=labels,
            substrate_map=context.substrate_map,
        )
        print(f"[cascade] #{number}: {current} → {step}")
        failure = _cascade_write(number, step, edit, context, node_id=node_id)
        if failure is not None:
            said.append(f"{current} → {step} not written ({failure})")
            _project_cascaded_move(number, reached, reason, context)
            _project_cascaded_status(number, reached, context, node_id=node_id)
            return _AncestorOutcome(
                number,
                "; ".join(said) if len(said) > 1 else f"not moved: {said[0]}",
                complete=False,
                behind=True,
            )
        labels = [lbl for lbl in labels if lbl != edit.remove_label]
        if edit.add_label and edit.add_label not in labels:
            labels.append(edit.add_label)
        journaled = _journal_move(number, current, step, context.actor, reason=reason)
        said.append(f"{current} → {step}" if journaled else f"{current} → {step} (not journaled)")
        all_journaled = all_journaled and bool(journaled)
        reached.append(step)
        current = step
    _project_cascaded_move(number, reached, reason, context)
    _project_cascaded_status(number, reached, context, node_id=node_id)
    if not all_journaled:
        return _AncestorOutcome(number, "; ".join(said), complete=False)
    return _AncestorOutcome(number, " → ".join(reached))


def _cascade_write(
    number: int, step: str, edit: Plan, context: _CascadeContext, *, node_id: str = ""
) -> str | None:
    """Write one cascaded step of ancestor ``number``: its card's Status, found by
    its node id ``node_id``, where the board carries the state, its label
    otherwise. None where it landed, else why not, in a few words."""
    if context.source is not None:
        written = context.source.write(number, step, issue_node_id=node_id)
        if written.ok:
            print(f"  {written.line()}")
            return None
        return f"the Status write failed: {written.failure}"
    if not _gh_apply_state_label(number, edit, context.config):
        return "the label write failed"
    return None


def _project_cascaded_move(
    number: int, reached: list[str], reason: str, context: _CascadeContext
) -> None:
    """At the `full` audit projection, post on ancestor ``number`` the provenance
    comment a governed move gets (DEC-049), naming the move that caused it.

    One comment for the steps that landed in this run, so an ancestor taken
    through Backlog to In Progress gets one comment naming both; none when no
    step landed, and none at any other projection. A step is written once — a
    re-run finds the ancestor level and moves it no further — so a step is never
    in two comments. Posted whether or not the engine journaled the steps, as the
    moved issue's own comment is. A comment that fails to post is one warning
    line, and the move stands."""
    if context.projection != _audit.PROJECTION_FULL or len(reached) < 2:
        return
    body = _render_provenance_comment(*reached, cause=reason)
    failure = _comment_failure(number, body, context.config)
    if failure is not None:
        print(
            f"  [warn] #{number}: its provenance comment was not posted ({failure}); "
            "the move stands.",
            file=sys.stderr,
        )


def _project_cascaded_status(
    number: int, reached: list[str], context: _CascadeContext, *, node_id: str = ""
) -> None:
    """Where the project keeps the board's Status as a projection (DEC-006), set
    ancestor ``number``'s to the state its steps reached, its card found by its
    node id ``node_id``: one write, however many steps landed, and none when none
    did. A write that fails is one line, and the ancestor's move stands."""
    if context.status is None or len(reached) < 2:
        return
    board_status.report(context.status.write(number, reached[-1], issue_node_id=node_id))


def _print_cascade_report(
    plan: _CascadePlan, outcomes: list[_AncestorOutcome], unreached: list[int]
) -> None:
    """The cascade's closing block: every ancestor's outcome, a warning when
    anything was left undone, and how to repair what can be repaired — two
    parents that disagree settled, and the rest by running the move again where
    that finishes it (`_finish_advice`)."""
    complete = plan.stop is None and not unreached and all(o.complete for o in outcomes)
    stream = sys.stdout if complete else sys.stderr
    head = "[cascade]" if complete else "[warn]"
    status = "" if complete else ", not completed"
    print(f"\n{head} forward cascade from #{plan.mover.number}{status}:", file=stream)
    for outcome in outcomes:
        print(f"  #{outcome.number}: {outcome.said}", file=stream)
        for line in outcome.why:
            print(line, file=stream)
    for number in unreached:
        print(f"  #{number}: not reached", file=stream)
    if plan.stop is not None:
        print(f"  the walk stopped: {plan.stop}", file=stream)
    if plan.settle is not None:
        print(f"  {plan.settle}", file=stream)
    if unreached or plan.settle is not None or any(o.behind for o in outcomes):
        print(f"  {_finish_advice(plan.mover, 'the cause is fixed')}", file=stream)


# ---- I/O helpers ----------------------------------------------------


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
