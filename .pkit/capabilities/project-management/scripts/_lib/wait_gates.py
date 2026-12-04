"""The checks that hold or refuse a Task by its waits, once a project turns them on
([project-management:DEC-085-issue-waits] points 3, 8 and 11, [pkit:ADR-109] points 6
and 10).

The waits seam's reader (``_lib/waits``) gives a Task's waits and says whether its
answer is whole, and sets no severity. This module turns its answer into what holds
a Task back, for each caller to refuse or hold by its own severity (ADR-043):

- :func:`held` gives why an answer holds its Task back: an open wait, an answer that
  is not whole, or a Task that declares neither its waits nor that it waits for
  nothing. The pool takes such a Task as not ready, the start refuses it with a
  bypass, and the merge, which counts only the Task's own waits and sets aside a wait
  on an issue the change itself closes, refuses it as a hard reject.
- :func:`prose_held` gives why a Task's ``## Dependencies`` section holds it back,
  as readiness reads it while the key is off (DEC-085 point 11): each open issue the
  section names.
- :func:`base_refusal` refuses a merge into another base than the integration
  branch a Task's body names, or into an integration branch where it names none
  (DEC-085 point 8).
- :func:`start_gate` is the gate on a Task's move into In Progress, whichever
  command makes it: refused while its waits hold it, its own or an ancestor's, and
  let through by a bypass whose reason is posted on the issue as an audit comment
  (DEC-085 point 8, DEC-014). A composing command hands its bypass on, and the
  comment is posted once.
- :func:`change_gate` is the gate on a Task's change, where it is put up for review
  and again before it merges: refused, as a hard reject, where the change rests on
  another issue's work that has not landed and its Task waits on none of it, or,
  into the default branch, cites a record of the project's own that branch does not
  hold (DEC-085 point 9, ``_lib/change_waits``). Before the merge it is refused too
  while a wait of the Task's own is open, save one on an issue the change closes,
  and where the change's base is not the one the Task's body names (point 8).
- :func:`leave_refusals` gives why an edit or a move takes an issue off an
  integration branch that has not merged: it removes the branch's marker from the
  issue's body, the owner's own among them, or puts an issue that names the branch
  under a parent outside the branch's owner, or under no issue at all, a milestone
  or no parent line (DEC-085 point 8). The edit refuses it as a hard reject with the
  key on (point 11); :func:`parent_move` says what a first line's change moves the
  issue to, and :func:`branch_hold` whether a branch still holds its issues.

The key
-------
:func:`gate_key` is how a gate reads the key: it fetches the default branch from the
project's remote first, where it has one, since a copy that lags could read a key
just turned on as off, and a fetch that fails leaves the key unread (ADR-109 point
10). A gate that cannot read the key refuses, naming why, and judges nothing else.
Everything else reads the copy it has (``waits_key.read``).

:func:`reader` builds the run's reader of waits from the capability's schemas and the
project's substrate map, as every caller here builds it.
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Callable, Collection, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

from _lib import (
    audit,
    axis_labels,
    backbone,
    body_parent_ref,
    change_waits,
    containment,
    default_branch,
    friction_answers,
    pr_head,
    sync_switch,
    waits,
    waits_key,
)
from _lib.comment import post_audit_once
from _lib.lifecycle_inference import integration_slug

#: The remote a default branch that resolves to no commit is fetched from.
ORIGIN = "origin"

#: How a gate fetches a branch: the repository, the remote and the branch, and what
#: failed, or None where it was fetched.
Fetch = Callable[[Path, str, str], str | None]


# ---- the reader ----------------------------------------------------------------


def reader(capability_root: Path, config: dict[str, Any]) -> waits.Reader:
    """The run's reader of waits, as the capability's schemas and the project's
    substrate map tell each issue's type and the form of its waits."""
    substrate_map = axis_labels.load_substrate_map(capability_root)
    return waits.Reader(
        config,
        selection=axis_labels.waits_selection(substrate_map)
        if substrate_map is not None
        else axis_labels.WaitsSelection(),
        issue_types=_schema(capability_root, "issue-types.yaml"),
        classification=_schema(capability_root, "classification.yaml"),
        substrate_map=substrate_map,
    )


def _schema(capability_root: Path, name: str) -> dict[str, Any]:
    path = capability_root / "schemas" / name
    try:
        data = YAML(typ="safe").load(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


# ---- the key, as a gate reads it ------------------------------------------------


def gate_key(
    capability_root: Path,
    *,
    run: Callable[..., Any] = backbone.run,
    fetch: Fetch | None = None,
) -> waits_key.Key:
    """The key as the default branch holds it, read by a gate once the default
    branch is fetched from the project's remote, where it has one (ADR-109 point
    10). A fetch that fails leaves the key unread, with why."""
    root = sync_switch.repo_root(capability_root)
    try:
        branch = default_branch.read(cwd=root, run=run).default_branch
    except default_branch.Unanswered as exc:
        return waits_key.Key(waits_key.UNREAD, f"`{waits_key.KEY}` could not be read: {exc}")
    remote = _remote_of(branch)
    if remote is not None:
        failed = (fetch or _fetch)(root, remote, branch.name)
        if failed is not None:
            return waits_key.Key(
                waits_key.UNREAD,
                f"`{waits_key.KEY}` could not be read: the default branch `{branch.name}` could "
                f"not be fetched from `{remote}` ({failed}); fetch it, then run again",
            )
    return waits_key.read(capability_root, run=run)


def _remote_of(branch: default_branch.Branch) -> str | None:
    """The remote the default branch is fetched from: the one its remote-tracking
    reference names, or ``origin`` where it resolves to no commit yet, as in a clone
    that fetched another branch alone. None where it is a local branch, or has no
    commit yet."""
    if branch.resolved == "remote" and branch.ref and "/" in branch.ref:
        return branch.ref.split("/", 1)[0]
    if branch.commit is None and not branch.unborn:
        return ORIGIN
    return None


def _fetch(root: Path, remote: str, name: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "fetch", "--quiet", "--no-tags", remote, name],
            capture_output=True,
            text=True,
            check=False,
            env=_no_prompt(),
        )
    except OSError as exc:
        return str(exc)
    if proc.returncode == 0:
        return None
    said = [line for line in (proc.stderr or "").strip().splitlines() if line]
    return said[-1] if said else f"git exited {proc.returncode}"


def _no_prompt() -> dict[str, str]:
    return {**os.environ, "GIT_TERMINAL_PROMPT": "0"}


# ---- what holds a Task back -------------------------------------------------------


def held(
    answer: waits.Answer, *, own_only: bool = False, closes: Collection[int] = ()
) -> list[str]:
    """Why the waits ``answer`` gives hold its issue back, each a clause; empty where
    nothing does (DEC-085 points 3, 6 and 8).

    With ``own_only``, only the issue's own waits and its verdict on them count, as
    at the merge, where an ancestor's wait holds nothing. A wait on an issue in
    ``closes``, which the change itself closes, holds nothing: its merge lands that
    issue's work too."""
    number = answer.issue
    reasons: list[str] = []
    if answer.of_kind(waits.UNDECLARED):
        reasons.append(
            f"#{number} declares neither its waits nor that it waits for nothing: record "
            f"them, or pass `--waits-on-nothing` to `edit-issue {number}`"
        )
    set_aside = {
        wait.why for wait in answer.own_waits if wait.awaited in closes and wait.why is not None
    }
    for reason in answer.own.reasons:
        if reason not in set_aside:
            reasons.append(f"#{number}'s waits could not be read in full: {reason}")
    if not own_only and answer.ancestors is not None:
        for reason in answer.ancestors.reasons:
            reasons.append(f"#{number}'s ancestors' waits could not be read in full: {reason}")
    for wait in answer.waits:
        if (own_only and wait.inherited) or wait.awaited in closes or wait.end != waits.OPEN:
            continue
        whose = f"#{number} waits" if not wait.inherited else f"its ancestor #{wait.holder} waits"
        tail = f" ({wait.why})" if wait.why else ""
        reasons.append(f"{whose} on {wait.reference}, whose work has not landed{tail}")
    return reasons


def prose_held(body: str, number: int, still_open: Collection[int]) -> list[str]:
    """Why the ``## Dependencies`` section of issue ``number``'s ``body`` holds it
    back, as readiness reads it while the key is off: each open issue it names
    (DEC-085 point 11)."""
    waiting = [n for n in waits.section_names(body, own=number) if n in still_open]
    if not waiting:
        return []
    return ["its dependencies name the open issue(s) " + ", ".join(f"#{n}" for n in waiting)]


def base_refusal(number: int, body: str, base: str) -> str | None:
    """Why issue ``number``'s change may not merge into the branch ``base``: its body
    names an integration branch that is not ``base``, or names none and ``base`` is
    an integration branch (DEC-085 point 8). None where it may."""
    slug = integration_slug(body)
    if slug is not None and base != f"integration/{slug}":
        return (
            f"#{number} names the integration branch `integration/{slug}`, so its change "
            f"merges only into it, not into `{base}`; a Task leaves its integration branch "
            "only by being closed as not planned and filed anew (DEC-085 point 8)"
        )
    if slug is None and base.startswith("integration/"):
        return (
            f"#{number} names no integration branch, so its change merges into none, not "
            f"into `{base}`: name the branch on the Task, or merge into its own base "
            "(DEC-085 point 8)"
        )
    return None


def refusal_lines(head: str, reasons: Iterable[str]) -> str:
    """A refusal's lines: ``head``, then each reason as a bullet."""
    return "\n".join([head, *(f"  - {reason}" for reason in reasons)])


# ---- leaving an integration branch ------------------------------------------------

#: How a closed issue's record says it closed as not planned.
_NOT_PLANNED = "NOT_PLANNED"
#: The way off an integration branch DEC-085 point 8 leaves a Task.
_WAY_OFF = (
    "a Task leaves its integration branch only by being closed as not planned and filed "
    "anew outside it (DEC-085 point 8)"
)


@dataclass(frozen=True)
class NoIssue:
    """A move that puts an issue under no issue: a first line that names a milestone,
    or no first line at all, where the line before named an issue."""


#: The one :class:`NoIssue`, which :func:`parent_move` gives and
#: :func:`leave_refusals` takes.
NO_ISSUE = NoIssue()


def parent_move(before: str, to: int | None) -> int | NoIssue | None:
    """What a move puts an issue whose body is ``before`` under, where its first line
    comes to name issue ``to`` as its parent, None where it names no issue: None where
    the line names the issue ``before`` names, or names none as ``before`` does, so the
    parent stays; :data:`NO_ISSUE` where ``before`` names an issue and the line names
    none, a milestone or nothing; else ``to``."""
    if to == body_parent_ref.named_issue(before):
        return None
    return NO_ISSUE if to is None else to


def branch_hold(given: waits.Reader, number: int, slug: str) -> int | None | str:
    """Whether ``integration/<slug>``, which issue ``number``'s body names, still holds
    its issues on it: the number of its owner, the topmost issue at or above
    ``number`` whose body names it, while no merged pull request has brought it into
    the default branch and the owner has not closed as not planned; None where it
    holds nothing; or why that cannot be told (DEC-085 point 8)."""
    owner = given.owner_of(number, slug)
    if isinstance(owner, str):
        return owner
    merged = given.branch_merged(slug)
    if isinstance(merged, str):
        return merged
    if merged:
        return None
    known = given.issue(owner)
    if isinstance(known, containment.UnreadIssue):
        return f"#{owner}'s record could not be read ({known.detail})"
    closed = str(known.get("state") or "").upper() == "CLOSED"
    if closed and str(known.get("stateReason") or "").upper() == _NOT_PLANNED:
        return None
    return owner


def leave_refusals(
    given: waits.Reader,
    *,
    number: int,
    before: str,
    after: str,
    new_parent: int | NoIssue | None = None,
    ancestors: Callable[[int], tuple[int, ...] | str],
) -> list[str]:
    """Why an edit or a move of issue ``number`` takes it off an integration branch
    that has not merged, each a clause; empty where it takes it off none (DEC-085
    point 8).

    ``before`` is the issue's body as it stands and ``after`` the body the edit
    writes. ``new_parent`` is the parent a move puts the issue under, as
    :func:`parent_move` gives it: None where the parent stays, and :data:`NO_ISSUE`
    where the move puts it under no issue. ``ancestors`` gives an issue's ancestors in
    this repository, or why they cannot be told. The edit takes the issue off the
    branch its ``before`` names where ``after`` no longer names it, or where
    ``new_parent`` is neither the branch's owner nor under it, no issue among them,
    the owner itself moving freely. Where it removes the marker or moves the issue,
    and whether the branch still holds it cannot be told, why is the clause."""
    slug = integration_slug(before)
    if slug is None:
        return []
    # An edit that keeps the marker and the parent leaves nothing, so nothing of the
    # branch is read, and a read that fails refuses no such edit.
    removes = integration_slug(after) != slug
    if not removes and new_parent is None:
        return []
    branch = f"`integration/{slug}`"
    hold = branch_hold(given, number, slug)
    if hold is None:
        return []
    if isinstance(hold, str):
        return [f"whether #{number} may leave {branch} could not be told, so it does not: {hold}"]
    held = (
        f"{branch} has not merged into the default branch, and its owner #{hold} has not "
        "closed as not planned"
    )
    reasons: list[str] = []
    if removes:
        whose = f"#{number}, the branch's owner," if hold == number else f"#{number}"
        reasons.append(
            f"the edit removes the marker `Integration: integration/{slug}` from {whose} "
            f"while {held}; {_WAY_OFF}"
        )
    if isinstance(new_parent, NoIssue) and hold != number:
        reasons.append(
            f"the move puts #{number} under no issue, a milestone or no parent line, which "
            f"takes it out from under #{hold}, the owner of {branch}, while {held}; {_WAY_OFF}"
        )
    elif isinstance(new_parent, int) and hold != number and new_parent != hold:
        above = ancestors(new_parent)
        if isinstance(above, str):
            reasons.append(
                f"whether #{new_parent} is under #{hold}, the owner of {branch}, could not "
                f"be told, so #{number} is not moved under it: {above}"
            )
        elif hold not in above:
            reasons.append(
                f"moving #{number} under #{new_parent} takes it out from under #{hold}, the "
                f"owner of {branch}, while {held}; {_WAY_OFF}"
            )
    return reasons


# ---- the start ------------------------------------------------------------------

#: The writer of the start bypass's audit comment, as its key names it.
START_AUDIT_WRITER = "start-waits-bypass"
#: The flag that bypasses the start gate, on every command that starts a Task.
START_BYPASS = "--bypass-waits"


@dataclass(frozen=True)
class Start:
    """What the start gate says of one Task: ``refusal``, the lines of a refusal,
    where it refuses; ``note``, a line to print where it passes or a bypass let it
    through; and ``bypassed``, whether a bypass let it through."""

    refusal: str | None = None
    note: str | None = None
    bypassed: bool = False


def start_gate(
    capability_root: Path,
    config: dict[str, Any],
    number: int,
    *,
    verb: str,
    bypass: str | None,
    dry_run: bool = False,
    key: waits_key.Key | None = None,
    answer: Callable[[int], waits.Answer] | None = None,
) -> Start:
    """The gate on Task ``number``'s start (DEC-085 point 8): off with the key off,
    and with it on, refused while :func:`held` gives a reason, or where the key
    could not be read, unless ``bypass`` gives a reason, which is posted on the
    issue as an audit comment before anything is written. An issue the reader
    reads as no Task meets no gate. ``key`` and ``answer`` stand for the gate's
    reads where the caller made them."""
    read_key = key if key is not None else gate_key(capability_root)
    if read_key.state == waits_key.OFF:
        return Start()
    if read_key.unread:
        reasons = [f"{read_key.said}, and a gate that cannot read the key refuses"]
    elif answer is not None:
        reasons = held(answer(number))
    else:
        given = reader(capability_root, config)
        record = given.record(number)
        if not isinstance(record, containment.UnreadIssue) and given.kind(record.issue) != "task":
            return Start()
        reasons = held(given.read(number))
    if not reasons:
        return Start(note=f"  waits:     none open, its ancestors' among them ({read_key.said})")
    why = (bypass or "").strip()
    if not why:
        return Start(
            refusal=refusal_lines(
                f"[refused] {verb} #{number}: its waits hold it back, so it does not start "
                "(DEC-085 point 8):",
                [
                    *reasons,
                    f'record or mend its waits, or pass {START_BYPASS} "<reason>" to start it '
                    "anyway: the reason is posted on the issue as an audit comment",
                ],
            )
        )
    if dry_run:
        return Start(
            note=f"[dry-run] waits: {'; '.join(reasons)}; {START_BYPASS} would post an audit "
            "comment first.",
            bypassed=True,
        )
    if audit.audit_projection(config) != "off" and not _post_start_bypass(
        capability_root, config, number, why
    ):
        return Start(
            refusal=f"[refused] {verb} #{number}: its waits hold it back, and the audit comment "
            f"{START_BYPASS} posts could not be written, so nothing was done."
        )
    return Start(
        note=f"[warn] waits: {'; '.join(reasons)}; {START_BYPASS} let #{number} start. The "
        "reason is on the issue.",
        bypassed=True,
    )


def _post_start_bypass(
    capability_root: Path, config: dict[str, Any], number: int, why: str
) -> bool:
    """Post the start bypass's audit comment once: a composing command and the move
    it composes post the same body, so the second finds it posted."""
    key = audit.audit_key(START_AUDIT_WRITER, str(number), why)
    body = (
        f"{audit.render_audit_comment(capability_root, why)}\n\n"
        f"The start of #{number} was let through while its waits hold it back "
        f"(DEC-085 point 8).\n\n{key}"
    )
    return post_audit_once("issue", number, key, body, config)


# ---- the change -----------------------------------------------------------------

REVIEW = "review"
MERGE = "merge"


@dataclass(frozen=True)
class Gate:
    """What the change gate says: each refusal, each warning, and a line on what it
    read where it refused nothing."""

    refusals: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    note: str | None = None


def change_gate(
    capability_root: Path,
    config: dict[str, Any],
    *,
    phase: str,
    pr: int | None,
    base: str,
    head: str,
    head_branch: str,
    cross_repository: bool,
    closes: Collection[int],
    key: waits_key.Key | None = None,
    run_check: Callable[..., change_waits.Found] | None = None,
    read_waits: waits.Reader | None = None,
) -> Gate:
    """The gate on a change at ``phase``, :data:`REVIEW` or :data:`MERGE`: off with
    the key off (DEC-085 point 11). ``pr`` is its pull request, ``base`` the branch it
    merges into, ``head`` its head commit from ``head_branch``, and ``closes`` the
    issues it closes. ``key``, ``run_check`` and ``read_waits`` stand for the gate's
    reads where a test makes them."""
    read_key = key if key is not None else gate_key(capability_root)
    if read_key.state == waits_key.OFF:
        return Gate()
    if read_key.unread:
        return Gate(refusals=(f"{read_key.said}, and a gate that cannot read the key refuses",))
    given = read_waits or reader(capability_root, config)
    closing = tuple(dict.fromkeys(closes))
    tasks = _open_tasks(given, closing)
    refusals: list[str] = []
    if phase == MERGE:
        for task in tasks:
            answer = given.read(task, own_only=True)
            refusals += held(answer, own_only=True, closes=closing)
            record = given.record(task)
            if not isinstance(record, containment.UnreadIssue):
                wrong = base_refusal(task, str(record.issue.get("body") or ""), base)
                if wrong is not None:
                    refusals.append(wrong)
    change = read_change(
        capability_root, pr, base, head, head_branch, cross_repository, closing, tasks
    )
    if isinstance(change, str):
        refusals.append(f"what the change rests on could not be read: {change}")
        return Gate(tuple(refusals))
    found = (run_check or change_waits.check)(
        change,
        reader=given,
        git=change_waits.git_in(sync_switch.repo_root(capability_root)),
        open_prs=change_waits.open_prs_of(config),
        received=change_waits.received_of(),
        examples=change_waits.examples_of(capability_root),
    )
    refusals += found.refusals
    note = (
        None
        if refusals
        else f"  waits:     the change rests on no unfinished work ({read_key.said})"
    )
    return Gate(tuple(refusals), found.warnings, note)


def _open_tasks(given: waits.Reader, closes: Sequence[int]) -> tuple[int, ...]:
    """The open Tasks among the issues a change closes."""
    out: list[int] = []
    for number in closes:
        record = given.record(number)
        if isinstance(record, containment.UnreadIssue):
            continue
        if str(record.issue.get("state") or "").upper() != "OPEN":
            continue
        if given.kind(record.issue) == "task":
            out.append(number)
    return tuple(out)


def read_change(
    capability_root: Path,
    pr: int | None,
    base: str,
    head: str,
    head_branch: str,
    cross_repository: bool,
    closes: tuple[int, ...],
    tasks: tuple[int, ...],
) -> change_waits.Change | str:
    """The change as the check reads it, its base and its head fetched where this
    clone lacks them, and the default branch read; or why it could not be."""
    root = sync_switch.repo_root(capability_root)
    try:
        branch = default_branch.read(cwd=root).default_branch
    except default_branch.Unanswered as exc:
        return str(exc)
    if branch.commit is None:
        return f"the default branch `{branch.name}` resolves to no commit"
    problem = friction_answers.refresh_base(base)
    if problem is not None:
        return problem
    try:
        found = default_branch.check_base(base)
    except default_branch.Unanswered as exc:
        return str(exc)
    if found.tip is None:
        return f"the base `{base}` resolves to no commit" + (
            f": {found.problem}" if found.problem else ""
        )
    if pr is not None and head_branch:
        source = pr_head.pull_request_source(
            head_branch, pr, cross_repository=cross_repository, base=base
        )
        missing = pr_head.fetch_head(head, source)
        if missing is not None:
            return missing
    return change_waits.Change(
        pr=pr,
        base=base,
        base_commit=found.tip,
        head=head,
        default=branch.name,
        default_commit=branch.commit,
        closes=closes,
        tasks=tasks,
    )
