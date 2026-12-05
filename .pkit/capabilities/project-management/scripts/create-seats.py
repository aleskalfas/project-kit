#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
# ]
# ///
"""Project-management capability — create-seats (DEC-059 point 3).

Run on the change that adds seats to the topology, `project/topology.yaml`. For
each seat that names no state issue and is not retired, it creates the seat's
state issue through the state-issue seam (`_lib/state_issues`, ADR-071) and
writes its number into the topology file in the working tree. The change then
lands with its state issues, and every clone finds a seat's state issue by its
number, with no search and no race to create it.

It is idempotent:

- a seat that names a state issue is left as it is
- a seat whose state issue an earlier run created, with no number written, is
  found by the issue's marker among the open issues, through the one read of
  issues, and its number is written
- a creation left half done, an issue whose description holds the marker and
  whose log holds no marker comment, is finished, and its number written

Each number is written as soon as its state issue exists, so a run that stops
keeps what it wrote, and the next run goes on from there.

Before it creates anything, it asks the person once about every label the
seats use (DEC-095): each seat's label (`seat:<name>`, DEC-086 point 4), where
the run sets up owner summaries or the topology keeps them on the seats'
labels, and `state-issue`, which lets a person hide the seats' state issues
from the host's list with `-label:state-issue`. It names each, with what it
gives the person and what the seats do without it, and creates the missing
ones first (`_lib/setup_labels`). A label GitHub refuses for want of rights
leaves the seats to work without it: the run prints each such label's exact
name and description, to give whoever manages the repository. Any other
failure of GitHub's stops the run before anything else is created. A label of
a seat's name that lacks the seat's marker may be the adopter's own: the run
stops and names it. One of the name `state-issue` that lacks pkit's marker is
never used. The question is asked only at the seats' setup, a run that creates
a state issue or sets up owner summaries, so a run that creates neither asks
nothing and creates no label.

With `--owner-summaries`, it also sets up the owner summaries the listings read
(DEC-086 points 2 and 4). It records `settings.owner_summary` in the topology
file: `seat-label` where every seat's label exists or was created, and
`description` where GitHub refused one for want of rights, saying which and
why. Where the topology already records `seat-label`, a seat added since gets
its label, and the run stops where GitHub refuses it. It then writes or clears
the summary of every open issue of work, from one fold of the issue's whole log
against the seats' holders, and names each issue it left. The change that
records the setting lands once every clone that may take a seat runs code that
knows it: a clone that does not takes no work from it (DEC-061 point 9).

Last, at every run, it has the state-issue seam put the label `state-issue` on
the state issue of each seat in use, where the repository holds the label with
pkit's marker, and only on an issue the one read of issues lists open with
that seat's marker (DEC-095 point 5). It reads no issue's labels: an add of the
label already there changes nothing. Being the last step, a label step that
fails stops no other.

Who may write on a state issue comes from the members the default branch holds,
at the commit the backbone resolves it to (ADR-071 point 3). A run that cannot
resolve the default branch creates nothing (COR-054 point 4).

It refuses, creating nothing, a topology whose file is wrong otherwise: a shape
the schema refuses, a seat name used twice, more than one organizer seat, or
two seats naming one state issue. `check-topology` reports each of them.

The membership gate (DEC-021), the bootstrap gate and the foreign-repo guard run
first. The seats' setup is the person's step: the command asks at a terminal,
`--yes` authorises it, and off a terminal without `--yes` it refuses.

Usage:
  pkit pm create-seats [--owner-summaries] [--dry-run] [--yes]

Exit codes:
  0  every seat names its state issue, or a dry run printed its plan; a label
     GitHub refused for want of rights is said, and fails nothing
  1  refused: membership, the file's problems, the default branch, no
     authorisation, or a label of a seat's name that lacks the seat's marker
  2  usage error: the capability is not found, or not bootstrapped
  3  GitHub failed, the file could not be written, a seat's label the topology
     needs was refused, a state issue could not be labelled, or an open
     issue's summary could not be written; each number, label and the setting
     written stays
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import (
    bootstrap_gate,
    consent,
    instance_claims,
    provenance,
    session_guard,
    setup_labels,
    state_issues,
    topology,
)
from _lib import instance_ownership as ownership
from _lib.gh import load_adopter_config
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)

VERB = "create-seats"


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Create the state issue of each seat the topology adds, and write its number "
            "into project/topology.yaml (DEC-059 point 3)."
        ),
    )
    parser.add_argument("--dry-run", action="store_true", help="Print the plan; create nothing.")
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Authorise the seats' setup: labels, state issues, summaries.",
    )
    parser.add_argument(
        "--owner-summaries",
        action="store_true",
        help=(
            "Set up the owner summaries: try each seat's label, record where summaries live, "
            "and write the summary of every open issue (DEC-086)."
        ),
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
    if not bootstrap_gate.enforce("create-seats", capability_root=capability_root):
        return 2

    config = load_adopter_config(capability_root)
    membership = check_membership(
        _members(capability_root), resolve_invoker_identity(config=config)
    )
    if not membership.allowed:
        print(membership.refusal_message, file=sys.stderr)
        return 1
    # The state issues and the file are this repository's: refuse a cd into another.
    if not session_guard.enforce(override=args.allow_foreign_repo):
        return 1
    return create_seats(
        capability_root,
        gh=state_issues.runner(config),
        dry_run=args.dry_run,
        yes=args.yes,
        owner_summaries=args.owner_summaries,
    )


def create_seats(
    capability_root: Path,
    *,
    gh: state_issues.Gh,
    dry_run: bool = False,
    yes: bool = False,
    run: Callable[..., Any] = subprocess.run,
    git: topology.Git | None = None,
    versions: provenance.Versions | None = None,
    owner_summaries: bool = False,
) -> int:
    """Set up the seats where a seat names no state issue, or ``owner_summaries``
    says, and last label the seats' state issues (DEC-095).

    The setup asks the person once, before it creates anything, then creates
    the labels the seats use, each seat's state issue, and the owner summaries.
    A run with nothing to set up asks nothing and creates no label. ``gh`` runs
    each `gh` call, ``run`` the backbone's reading of the default branch, and
    ``git`` the read of the members at its commit. Returns the exit code.
    """
    tree = topology.read_working_tree(capability_root)
    if tree is None:
        print(f"{VERB}: no topology at {topology.TOPOLOGY_RELATIVE}, so no seat to create.")
        return 0
    blocking = [p for p in tree.problems if p.code != topology.NO_STATE_ISSUE]
    if blocking:
        for problem in blocking:
            print(f"[refused] {topology.TOPOLOGY_RELATIVE}: {problem.message}", file=sys.stderr)
        print("  → nothing was created: mend the file, then run this again.", file=sys.stderr)
        return 1
    pending = [seat for seat in tree.active if seat.state_issue is None]
    if pending or owner_summaries:
        return _set_up(
            capability_root,
            tree,
            pending,
            gh=gh,
            dry_run=dry_run,
            yes=yes,
            run=run,
            git=git,
            versions=versions,
            owner_summaries=owner_summaries,
        )
    print(f"{VERB}: every seat of {topology.TOPOLOGY_RELATIVE} names its state issue.")
    if dry_run:
        print(f"[dry-run] then: put the label {setup_labels.NAME} on each seat's state issue.")
        return 0
    labels, cause = setup_labels.read_labels(gh)
    if labels is None:
        print(
            f"[error] the seats' state issues were not labelled: the repository's labels could "
            f"not be read: {cause}.",
            file=sys.stderr,
        )
        return 3
    if not setup_labels.holds_state_label(labels):
        existing = setup_labels.found(labels)
        setup_labels.say_missing(existing[0] if existing else None)
        return 0
    return setup_labels.label_state_issues(_state_issue_numbers(tree), gh)


def _set_up(
    capability_root: Path,
    tree: topology.Topology,
    pending: list[topology.Seat],
    *,
    gh: state_issues.Gh,
    dry_run: bool,
    yes: bool,
    run: Callable[..., Any],
    git: topology.Git | None,
    versions: provenance.Versions | None,
    owner_summaries: bool,
) -> int:
    """The seats' setup: one question, then the labels, the state issues, the
    owner summaries where asked, and last the label on the state issues.

    Each step runs once the one before it succeeded. A label GitHub refuses for
    want of rights stops nothing, save a seat's label where the topology keeps
    owner summaries on the seats' labels (DEC-086 point 4)."""
    writers = None
    if pending:
        try:
            at = topology.settled(capability_root, run=run)
            writers = topology.writers_at(capability_root, at, git=git)
        except topology.Unresolved as exc:
            print(
                f"[refused] who may write on a state issue is read from the default branch, and "
                f"it could not be read: {exc}. Nothing was created.",
                file=sys.stderr,
            )
            return 1
        print(f"{VERB}: {len(pending)} seat(s) of {topology.TOPOLOGY_RELATIVE} name no state issue")
        for seat in pending:
            print(
                f"  seat {seat.number} ({seat.name}, {seat.role}): find or create its state issue"
            )
        print(f"  who may write: {_writers_line(writers, at)}")

    labels, cause = setup_labels.read_labels(gh)
    if labels is None:
        print(
            f"[error] the repository's labels could not be read: {cause}. Nothing was created.",
            file=sys.stderr,
        )
        return 3
    recorded = tree.owner_summary
    plan = setup_labels.plan(
        labels,
        [seat.name for seat in tree.active],
        seat_labels=recorded == ownership.SUMMARY_SEAT_LABEL
        or (owner_summaries and recorded != ownership.SUMMARY_DESCRIPTION),
        recorded=recorded == ownership.SUMMARY_SEAT_LABEL,
    )
    if plan.foreign_seats:
        print(
            f"[refused] {VERB}: the label(s) {', '.join(plan.foreign_seats)} exist without a "
            "seat's marker, and may be the project's own, so none is adopted as a seat's label "
            "(DEC-086 point 4). Rename or remove each, then run this again. Nothing was written.",
            file=sys.stderr,
        )
        return 1
    for line in setup_labels.describe(plan):
        print(line)
    if owner_summaries:
        _describe_summaries(recorded)
    if dry_run:
        print(
            "\n[dry-run] no label or state issue created, no summary written, and the file is "
            "unchanged."
        )
        return 0
    stop = consent.authorise("Proceed? [y/N] ", yes=yes, step="Setting up the seats", verb=VERB)
    if stop is not None:
        return stop

    made = setup_labels.create(plan.missing, gh)
    if made.failed is not None:
        print(
            f"[error] {made.failed}. GitHub failed, so nothing else was created: run this again.",
            file=sys.stderr,
        )
        return 3
    setup_labels.tell_the_manager(made.refused)
    refused = {label.name for label in made.refused}
    seats_refused = sorted(label.name for label in made.refused if label.seat is not None)
    if seats_refused and recorded == ownership.SUMMARY_SEAT_LABEL:
        print(
            f"[error] the topology keeps owner summaries on the seats' labels, and GitHub refused "
            f"{', '.join(seats_refused)} (DEC-086 point 4). Nothing else was created.",
            file=sys.stderr,
        )
        return 3
    if writers is not None:
        code = _create_state_issues(capability_root, pending, writers, gh=gh, versions=versions)
        if code != 0:
            return code
    if owner_summaries:
        code = set_up_summaries(
            capability_root,
            labels_refused=bool(seats_refused),
            gh=gh,
            run=run,
            git=git,
            versions=versions,
        )
        if code != 0:
            return code
    if setup_labels.NAME in refused or plan.foreign is not None:
        return 0
    after = topology.read_working_tree(capability_root)
    return setup_labels.label_state_issues(_state_issue_numbers(after), gh)


def _state_issue_numbers(tree: topology.Topology | None) -> dict[str, int]:
    """Each seat in use that names its state issue, with its number."""
    if tree is None:
        return {}
    return {seat.name: seat.state_issue for seat in tree.active if seat.state_issue}


def _create_state_issues(
    capability_root: Path,
    pending: list[topology.Seat],
    writers: state_issues.Writers,
    *,
    gh: state_issues.Gh,
    versions: provenance.Versions | None,
) -> int:
    """Create the state issue of each seat in ``pending``, and write its
    number. Returns the exit code."""
    state_run = state_issues.StateRun(
        gh, writers, versions or provenance.read_versions(capability_root)
    )
    listed = state_issues.list_open(gh)
    if listed.rows is None:
        print(f"[error] {listed.cause}. No state issue was created.", file=sys.stderr)
        return 3
    if listed.cut:
        print(
            f"warn: the listing reached {state_issues.OPEN_LIMIT} open issues, so a state issue "
            "past it was not seen, and its seat may get a second one. The first one holds the "
            "seat (DEC-058 point 2).",
            file=sys.stderr,
        )
    for seat in pending:
        number, said = state_issue_for(seat, listed.rows, state_run)
        if number is None:
            print(f"[error] seat {seat.name}: {said}. Each number written stays.", file=sys.stderr)
            return 3
        problem = write_number(capability_root, seat.name, number)
        if problem is not None:
            print(
                f"[error] seat {seat.name}: its state issue is #{number}, and {problem}. "
                "Run this again: it finds the issue by its marker.",
                file=sys.stderr,
            )
            return 3
        print(f"  seat {seat.name}: {said}, and its number is written")
    print(
        f"\n[ok] every seat of {topology.TOPOLOGY_RELATIVE} names its state issue: commit the file."
    )
    return 0


# ---- the owner summaries (DEC-086 points 2 and 4) ---------------------------------


def _describe_summaries(recorded: str | None) -> None:
    print(f"\n  owner summaries (DEC-086), recorded now: {recorded or 'nowhere'}")
    if recorded == ownership.SUMMARY_DESCRIPTION:
        print("    the topology records the description, so no seat's label is used")
    print("    then: record where they live, and write or clear the summary of every open issue")
    print("    of work, from its comments")


def set_up_summaries(
    capability_root: Path,
    *,
    labels_refused: bool,
    gh: state_issues.Gh,
    run: Callable[..., Any] = subprocess.run,
    git: topology.Git | None = None,
    versions: provenance.Versions | None = None,
) -> int:
    """Record where owner summaries live in the working tree's topology, and
    write or clear the summary of every open issue of work (DEC-086 points 2
    and 4, ADR-108 point 4), once the setup's question was answered and the
    seats' labels created. ``labels_refused`` says that GitHub refused a seat's
    label for want of rights. Returns the exit code."""
    tree = topology.read_working_tree(capability_root)
    if tree is None:
        print(
            f"{VERB}: no topology at {topology.TOPOLOGY_RELATIVE}, so no owner summary to set up."
        )
        return 0
    place, why = _choose_place(tree.owner_summary, labels_refused)
    problem = write_setting(capability_root, place)
    if problem is not None:
        print(f"[error] the setting could not be written: {problem}.", file=sys.stderr)
        return 3
    print(f"  owner summaries live on: {place}, since {why}")
    return _sweep(capability_root, place, gh=gh, run=run, git=git, versions=versions)


def _choose_place(recorded: str | None, labels_refused: bool) -> tuple[str, str]:
    """Where summaries live, and why (DEC-086 point 4)."""
    if recorded == ownership.SUMMARY_DESCRIPTION:
        return recorded, "the topology records it already"
    if labels_refused:
        return ownership.SUMMARY_DESCRIPTION, (
            "GitHub refused a seat's label for want of rights, so summaries live in each "
            "issue's description"
        )
    return ownership.SUMMARY_SEAT_LABEL, "every seat's label exists, with its marker"


def _sweep(
    capability_root: Path,
    place: str,
    *,
    gh: state_issues.Gh,
    run: Callable[..., Any],
    git: topology.Git | None,
    versions: provenance.Versions | None,
) -> int:
    """Write or clear the summary of every open issue of work, from one fold
    of its whole log against the seats' holders the default branch names."""
    try:
        snap = topology.snapshot(
            capability_root,
            gh=gh,
            account=None,
            key=None,
            run=run,
            git=git,
            versions=versions,
        )
    except topology.Unresolved as exc:
        print(
            f"[error] the seats' holders are read from the default branch, and it could not be "
            f"read: {exc}. The setting is written; run this again to write the summaries.",
            file=sys.stderr,
        )
        return 3
    holders: Any = instance_claims.SeatHolders(snap) if snap is not None else {}
    rows, cause = instance_claims.open_rows(gh, fields="number,assignees,labels,body")
    if rows is None:
        print(f"[error] {cause}. The setting is written; run this again.", file=sys.stderr)
        return 3
    swept = instance_claims.sweep(
        rows,
        gh=gh,
        place=place,
        holders=holders,
        versions=versions or provenance.read_versions(capability_root),
    )
    print(
        f"  summaries: {len(swept.written)} written, {swept.unchanged} already true, "
        f"{len(swept.left)} left"
    )
    for number, why in swept.left:
        print(f"warn: #{number}'s summary was not written: {why}.", file=sys.stderr)
    print(
        f"\n[ok] owner summaries live on {place}: commit {topology.TOPOLOGY_RELATIVE}, and land "
        "it once every clone that may take a seat runs code that knows the setting (DEC-061 "
        "point 9)."
    )
    return 3 if swept.left else 0


def write_setting(capability_root: Path, place: str) -> str | None:
    """Record ``place`` as where owner summaries live, in the working tree's
    topology, keeping the file's comments. None once written, or where the
    file says so already; else what went wrong."""
    file = topology.path(capability_root)
    yaml = YAML(typ="rt")
    yaml.preserve_quotes = True
    yaml.indent(mapping=2, sequence=4, offset=2)
    try:
        data = yaml.load(file.read_text(encoding="utf-8"))
    except (OSError, YAMLError) as exc:
        return f"the file could not be read: {exc}"
    if not isinstance(data, dict):
        return "the file holds no mapping"
    settings = data.get("settings")
    if settings is None:
        data["settings"] = settings = {}
    if not isinstance(settings, dict):
        return "its `settings` is no mapping"
    if settings.get("owner_summary") == place:
        return None
    settings["owner_summary"] = place
    try:
        with file.open("w", encoding="utf-8") as f:
            yaml.dump(data, f)
    except OSError as exc:
        return f"the file could not be written: {exc}"
    return None


def state_issue_for(
    seat: topology.Seat, rows: Iterable[dict[str, Any]], run: state_issues.StateRun
) -> tuple[int | None, str]:
    """The number of the seat's state issue, found, finished or created, and
    what was done; or None, and why not.

    An issue finished or created is read back, so a number is written only for
    an issue every clone reads as the seat's state issue. A marker comment from
    an author who may not write counts for nothing (ADR-071 point 3)."""
    found = state_issues.find(topology.SEAT_KIND, seat.name, rows, run)
    if found.outcome == state_issues.READ and found.read is not None:
        return found.read.number, f"found #{found.read.number}, which an earlier run created"
    if found.outcome != state_issues.NO_STATE_ISSUE:
        return None, f"its state issue could not be looked for: {found.cause}"
    for number in found.half_done:
        done = state_issues.finish(number, topology.SEAT_KIND, seat.name, run)
        if done.outcome == state_issues.FINISHED:
            said = _with_note(f"finished #{number}, a creation left half done", done.cause)
            return _read_back(number, seat, run, said)
        if done.outcome != state_issues.NO_STATE_ISSUE:
            return (
                None,
                f"#{number}, a creation left half done, could not be finished: {done.cause}",
            )
        print(f"  warn: seat {seat.name}: {done.cause}, and it is left alone", file=sys.stderr)
    created = state_issues.create(topology.SEAT_KIND, seat.name, title(seat), run)
    if created.outcome == state_issues.CREATED and created.number is not None:
        said = _with_note(f"created #{created.number}", created.cause)
        return _read_back(created.number, seat, run, said)
    if created.number is not None:
        return None, (
            f"#{created.number} was created and not finished ({created.cause}): run this "
            "again, and it finishes it"
        )
    return None, f"its state issue could not be created: {created.cause}"


def _read_back(
    number: int, seat: topology.Seat, run: state_issues.StateRun, said: str
) -> tuple[int | None, str]:
    back = state_issues.read(number, topology.SEAT_KIND, seat.name, run)
    if back.outcome == state_issues.READ:
        return number, said
    return None, (
        f"{said}, and it does not read as the seat's state issue ({back.cause}). Its marker "
        "comment counts only from an author who may write, as the default branch holds the "
        "members"
    )


def title(seat: topology.Seat) -> str:
    """The title of a seat's state issue, for people."""
    return f"Seat {seat.name}"


def write_number(capability_root: Path, name: str, number: int) -> str | None:
    """Write ``number`` as the state issue of the seat ``name`` in the working
    tree's topology, keeping the file's comments. None once written, or where
    the file already says so; else what went wrong."""
    file = topology.path(capability_root)
    yaml = YAML(typ="rt")
    yaml.preserve_quotes = True
    yaml.indent(mapping=2, sequence=4, offset=2)
    try:
        data = yaml.load(file.read_text(encoding="utf-8"))
    except (OSError, YAMLError) as exc:
        return f"the file could not be read: {exc}"
    seats = data.get("seats") if isinstance(data, dict) else None
    entry = next(
        (
            s
            for s in (seats if isinstance(seats, list) else [])
            if isinstance(s, dict) and s.get("name") == name
        ),
        None,
    )
    if entry is None:
        return "the file no longer holds the seat"
    if entry.get("state_issue") == number:
        return None
    entry["state_issue"] = number
    try:
        with file.open("w", encoding="utf-8") as f:
            yaml.dump(data, f)
    except OSError as exc:
        return f"the file could not be written: {exc}"
    return None


def _with_note(said: str, note: str | None) -> str:
    return f"{said} ({note})" if note else said


def _writers_line(writers: state_issues.Writers, at: topology.Settled) -> str:
    where = f"{at.ref} at {at.commit}" if at.commit else f"{at.ref}, which has no commit yet"
    if writers.gate_open:
        return f"anyone with write access, since {where} names no member"
    return f"the {len(writers.logins)} member(s) {where} names"


def _members(capability_root: Path) -> list[dict]:
    """The members the working tree holds, as DEC-021's check of who runs a
    command reads them."""
    file = capability_root / topology.MEMBERS_RELATIVE
    try:
        data = YAML(typ="safe").load(file.read_text(encoding="utf-8")) if file.is_file() else None
    except (OSError, YAMLError):
        data = None
    members = data.get("members") if isinstance(data, dict) else None
    return members if isinstance(members, list) else []


if __name__ == "__main__":
    sys.exit(main())
