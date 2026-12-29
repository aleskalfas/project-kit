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

The state-issue seam locks each state issue's conversation as it creates it,
so once the run creates any, it prints the filter that hides the seats' state
issues from GitHub's list of issues, `is:issue is:open is:unlocked` (DEC-095
point 1). The filter also hides an issue of work whose conversation is locked,
by a person, a moderator or a bot, and shows a state issue whose lock failed
until someone locks it.

The seats' setup is a run that creates a state issue or sets up owner
summaries. Before it creates anything, it asks the person once (DEC-095 point
2). Where the run sets up owner summaries, the question lets the person choose
where they live, on the seats' labels or in each Task's description, saying
what each gives (`_lib/summary_place`). Where the seats' labels (`seat:<name>`,
DEC-086 point 4) may be used, the same question names each: whether it exists
or is to be created, and the exact name and description of each one to create,
which whoever creates it by hand uses word for word (`_lib/setup_labels`).
Before asking, it reads whether the account is likely to create labels, and
says so where it likely may not; the read only advises, and never chooses. A
label that fails to be created stops the run, whatever GitHub said, before
anything else is created. A label of a seat's name that lacks the seat's marker
may be the adopter's own: the run stops and names it before it uses the
labels. A run that sets nothing up asks nothing and creates no label.

With `--owner-summaries`, it also sets up the owner summaries the listings read
(DEC-086 points 2 and 4). `--owner-summaries=seat-label` or `=description`
chooses the place ahead; bare, it is asked at a terminal, and under `--yes`
the place the topology records stands, a topology that records none being
refused. It records the place chosen in `settings.owner_summary`, a place
recorded before among them, so a later run moves the summaries from one place
to the other. Where the topology records `seat-label`, a seat added since gets
its label. It then writes or clears the summary of every open issue of work,
from one fold of the issue's whole log against the seats' holders, and names
each issue it left. On each, it also clears the place not chosen, so one place
holds the summaries: it removes each seat's label, or the description's block
and region. A clear that fails is named and fails nothing. Until the change
lands, clones that read the default branch keep writing and clearing in the
place it records, so running the setup again once it lands sweeps again.
The change that records the setting lands once every clone that may take a
seat runs code that knows it: a clone that does not takes no work from it
(DEC-061 point 9).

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
  pkit pm create-seats [--owner-summaries[=seat-label|description]] [--dry-run] [--yes]

Exit codes:
  0  every seat names its state issue, a dry run printed its plan, or the
     person declined at the question
  1  refused: membership, the file's problems, the default branch, no
     authorisation, no place chosen for owner summaries, or a label of a
     seat's name that lacks the seat's marker
  2  usage error: the capability is not found, or not bootstrapped
  3  GitHub failed, a seat's label could not be created, the file could not be
     written, or an open issue's summary could not be written; each number,
     label and the setting written stays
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
    summary_clear,
    summary_place,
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

#: The filter of GitHub's list of issues that hides the seats' state issues,
#: whose conversations are locked as they are created (DEC-095 point 1).
LOCK_FILTER = "is:issue is:open is:unlocked"


def arguments() -> argparse.ArgumentParser:
    """The command's arguments. ``--owner-summaries`` reads None where it is
    absent, True where it is bare, and the place it names otherwise."""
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
        nargs="?",
        const=True,
        default=None,
        choices=summary_place.PLACES,
        metavar="PLACE",
        help=(
            "Set up the owner summaries: record where they live, on the seats' labels "
            "(seat-label) or in each Task's description (description), creating the labels "
            "where they are chosen, and write the summary of every open issue (DEC-086, "
            "DEC-095). Bare, the place is asked at a terminal, or under --yes the place "
            "the topology records stands."
        ),
    )
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help=f"Default: <repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/.",
    )
    session_guard.add_override_argument(parser)
    return parser


def main() -> int:
    args = arguments().parse_args()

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
        owner_summaries=args.owner_summaries is not None,
        place=args.owner_summaries if isinstance(args.owner_summaries, str) else None,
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
    place: str | None = None,
) -> int:
    """Set up the seats where a seat names no state issue, or ``owner_summaries``
    says, with ``place`` where the summaries are to live, if it was chosen ahead.

    The setup asks the person once, before it creates anything, then creates
    the seats' labels it uses, each seat's state issue, and the owner summaries
    (DEC-095 point 2). A run with nothing to set up asks nothing and creates
    nothing. ``gh`` runs each `gh` call, ``run`` the backbone's reading of the
    default branch, and ``git`` the read of the members at its commit. Returns
    the exit code.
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
    if not pending and not owner_summaries:
        print(f"{VERB}: every seat of {topology.TOPOLOGY_RELATIVE} names its state issue.")
        return 0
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
        place=place,
    )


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
    place: str | None,
) -> int:
    """The seats' setup: one question, then the seats' labels, the state
    issues, and the owner summaries where asked, each step once the one before
    it succeeded (DEC-095 point 2)."""
    recorded = tree.owner_summary
    choosing = owner_summaries and place is None and not yes
    # Where summaries live, as far as is known before the question: the place
    # chosen ahead, else the one recorded, unless the person is to choose.
    settled = place if place is not None else (None if choosing else recorded)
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

    plan = setup_labels.Plan()
    if choosing or settled == ownership.SUMMARY_SEAT_LABEL:
        read = _seat_labels(tree, gh, choosing=choosing, required=not owner_summaries)
        if isinstance(read, int):
            return read
        plan, lines = read
        for line in lines:
            print(line)
    if owner_summaries:
        for line in summary_place.describe(recorded, place):
            print(line)
    if dry_run:
        print(
            "\n[dry-run] no label or state issue created, no summary written, and the file is "
            "unchanged."
        )
        return 0
    if owner_summaries:
        chosen = summary_place.choose(place, recorded, yes=yes, verb=VERB)
        if isinstance(chosen, int):
            return chosen
    else:
        stop = consent.authorise("Proceed? [y/N] ", yes=yes, step="Setting up the seats", verb=VERB)
        if stop is not None:
            return stop
        chosen = recorded

    if chosen == ownership.SUMMARY_SEAT_LABEL:
        if plan.foreign:
            return _refuse_foreign(plan.foreign)
        code = _create_labels(plan.missing, gh)
        if code != 0:
            return code
    if writers is not None:
        code = _create_state_issues(capability_root, pending, writers, gh=gh, versions=versions)
        if code != 0:
            return code
    if owner_summaries and chosen is not None:
        return set_up_summaries(capability_root, chosen, gh=gh, run=run, git=git, versions=versions)
    return 0


def _seat_labels(
    tree: topology.Topology, gh: state_issues.Gh, *, choosing: bool, required: bool
) -> tuple[setup_labels.Plan, list[str]] | int:
    """The seats' labels, sorted against the repository's, with the lines the
    question shows of them; or the exit code where the run stops before it
    asks. ``choosing`` says the person is yet to choose whether the labels are
    used, so a label held without the seat's marker is named in the question
    rather than refused, and ``required`` that the topology keeps owner
    summaries on them and the run chooses no place. Where one is to be
    created, the read of rights advises, and its failure only says that it
    cannot tell."""
    labels, cause = setup_labels.read_labels(gh)
    if labels is None:
        print(
            f"[error] the repository's labels could not be read: {cause}. Nothing was created.",
            file=sys.stderr,
        )
        return 3
    plan = setup_labels.plan(labels, [seat.name for seat in tree.active])
    if plan.foreign and not choosing:
        return _refuse_foreign(plan.foreign)
    rights, cause = setup_labels.read_rights(gh) if plan.missing else (None, None)
    return plan, setup_labels.describe(plan, rights, cause, required=required)


def _refuse_foreign(names: Iterable[str]) -> int:
    print(
        f"[refused] {VERB}: the label(s) {', '.join(names)} exist without a seat's marker, and "
        "may be the project's own, so none is adopted as a seat's label (DEC-086 point 4). "
        f"Rename or remove each, then run this again, or {setup_labels.TO_GO_WITHOUT}. Nothing "
        "was written.",
        file=sys.stderr,
    )
    return 1


def _create_labels(missing: tuple[setup_labels.Label, ...], gh: state_issues.Gh) -> int:
    """Create the seats' labels that are missing, before anything else; on a
    failure, whatever GitHub said, stop, naming the ways on. Returns the exit
    code."""
    failed = setup_labels.create(missing, gh)
    if failed is None:
        return 0
    print(
        f"[error] {failed}. Nothing else was created or recorded: run this again, have whoever "
        f"manages the repository create the labels, or {setup_labels.TO_GO_WITHOUT}.",
        file=sys.stderr,
    )
    for line in setup_labels.for_the_manager(missing):
        print(line, file=sys.stderr)
    return 3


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
    listed = state_issues.list_open(state_run)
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
    print(
        f"  To hide the seats' state issues from GitHub's list of issues, filter it with "
        f"{LOCK_FILTER}: each state issue's conversation is locked. The filter also hides an "
        "issue of work locked by hand, and shows a state issue whose lock failed until you lock "
        "it (DEC-095 point 1)."
    )
    return 0


# ---- the owner summaries (DEC-086 points 2 and 4) ---------------------------------


def set_up_summaries(
    capability_root: Path,
    place: str,
    *,
    gh: state_issues.Gh,
    run: Callable[..., Any] = subprocess.run,
    git: topology.Git | None = None,
    versions: provenance.Versions | None = None,
) -> int:
    """Record ``place``, the one the person chose, as where owner summaries
    live in the working tree's topology, and write or clear the summary of
    every open issue of work (DEC-086 points 2 and 4, ADR-108 point 4), once
    the setup's question was answered and the seats' labels created, clearing
    the place not chosen on each (DEC-095 point 2). Returns the exit code."""
    problem = write_setting(capability_root, place)
    if problem is not None:
        print(f"[error] the setting could not be written: {problem}.", file=sys.stderr)
        return 3
    print(f"  owner summaries live on: {place}, as chosen")
    return _sweep(capability_root, place, gh=gh, run=run, git=git, versions=versions)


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
    of its whole log against the seats' holders the default branch names, and
    clear the place not chosen on each. A clear that fails is named, and
    leaves the exit code as the writes make it."""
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
    in_force = versions or provenance.read_versions(capability_root)
    swept = instance_claims.sweep(rows, gh=gh, place=place, holders=holders, versions=in_force)
    cleared = summary_clear.clear_place_not_chosen(rows, gh=gh, place=place, versions=in_force)
    print(
        f"  summaries: {len(swept.written)} written, {swept.unchanged} already true, "
        f"{len(swept.left)} left; {len(cleared.cleared)} cleared from the place not chosen"
    )
    for number, why in swept.left:
        print(f"warn: #{number}'s summary was not written: {why}.", file=sys.stderr)
    for number, why in cleared.failed:
        print(
            f"warn: #{number}'s summary in the place not chosen was not cleared: {why}. pkit "
            "no longer reads it; run this again to clear it.",
            file=sys.stderr,
        )
    print(
        f"\n[ok] owner summaries live on {place}: commit {topology.TOPOLOGY_RELATIVE}, and land "
        "it once every clone that may take a seat runs code that knows the setting (DEC-061 "
        "point 9). Until it lands, clones keep writing summaries where the default branch "
        "records, so run this again once it lands to sweep again (DEC-095 point 2)."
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
