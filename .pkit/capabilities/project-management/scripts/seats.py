#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
#   "pathspec>=0.12",
# ]
# ///
"""Project-management capability — seats (DEC-059 point 3).

Lists the seats of the project's topology, as the default branch holds it at
the commit the backbone resolves it to, and says which commit it read (point
1). For each seat it shows its number, its name, its role, the agent definition
it names, its scope, whether it is the organizer seat or retired, for a
worker the seat that directs it (DEC-081 point 3), its state issue and its
holder. The holder is read from the seat's state issue through
the state-issue seam (`_lib/state_issues`, ADR-071): an account and a clone's
key, with where the clone lies, or free. For a held seat it shows the session
the holder recorded as the one that runs the seat's loop, by its name, machine,
messaging address and process, or that none is recorded (DEC-081 point 4,
DEC-084 point 1). For each seat that is not retired it shows the pace it runs
at, the lowest of the ceiling and the settings that count, and where that comes
from (DEC-082 point 6, `_lib/clone_pace`). The seat this clone holds is marked.
After the seats it says the ceiling, and, in a clone that holds no seat or a
project with no topology, that the clone runs at it (point 8). It warns of a
ceiling, or a setting, that does not read.

It then counts this clone's slots (`_lib/slots_listing`): how many the agent's runs hold
and how many are free, what holds them, and each hold apart, with its reason and its way
out. It says too whether it found the session of the project's harness it runs in, by
which the commands tell the agent's call from a person's (points 7 and 10).

It then names each open state issue of a seat that no seat of the topology
names, such as one a change closed unmerged left, for a person to close on
GitHub (point 3). The open state issues come from the one read of issues, never
GitHub's search.

Last, it names each Task in Review that a released seat left, with its pull
request, for a person to land or to hand over (points 5 and 9). Such a Task's
claim stopped counting because its seat was released, by its clone or by force.
The claim names the seat and the clone's key (point 9), and that clone opened
the pull request: the clone that holds a Task's claim builds the Task, and
`review-work`, which makes the pull request ready and moves the Task to Review,
refuses another seat's clone short of a bypass whose reason it posts on the
Task. No worker's loop takes such a Task up, since the pool holds only Tasks in
Backlog and In Progress (point 7).

The Tasks come from the same listing of open issues. Each Task's owner comes
from the ownership seam's fold of its whole log (`_lib/instance_ownership`,
ADR-041 point 7), judged against the seats' holders this run read. A Task's
log is read only once a seat's state issue logs a release. It is folded so even
where the topology records where owner summaries live, since a seat's release
clears the summaries that named the Tasks it left (DEC-086 point 3). The pull request is
the open one from the Task's branch, `<type>/<N>-<slug>` (DEC-013), read in one
listing.

Where the topology declares pools of workers (DEC-061 point 10), it shows each
pool's open milestones, by number and title, read once (`_lib/pools`), and
warns of what would leave work stranded: a pool no seat serves, a pool with no
open milestone, a seat that builds and names no pool, and a milestone whose
`Pool:` line names an undeclared pool. It counts the Tasks in Backlog in no
pool, such as those a forced close left, and, for each seat, the Tasks in
Backlog it owns outside the pools it serves. Such a Task's log is folded only
where some seat could own it outside its pools. Where the topology records
where owner summaries live (DEC-086), the owner is the seat the Task's summary
names, read in the same listing, and no log is read.

Where this code cannot read the topology in full, the listing shows what it
read and warns of what it did not understand (DEC-061 point 9).

A read of a state issue restores a marker a hand removed from its description,
the one write a read makes (ADR-071 point 5), so the foreign-repo guard runs
first, after the membership gate (DEC-021) and the bootstrap gate.

Usage:
  pkit pm seats

Exit codes:
  0  listed, or the default branch declares no topology
  1  refused: membership, or the default branch cannot be resolved
  2  usage error: the capability is not found, or not bootstrapped
  3  a seat's state issue, the listing of open issues, a Task's log, the
     listing of open pull requests, where pools are declared the open
     milestones, or the register of this clone's runs, could not be read
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import (
    axis_labels,
    backbone,
    board_status,
    bootstrap_gate,
    clone_pace,
    instance_claims,
    instance_identity,
    issue_branch,
    issue_list,
    lifecycle_inference,
    pools,
    session_guard,
    slots_listing,
    state_issues,
    task_pool,
    topology,
)
from _lib import instance_ownership as ownership
from _lib.gh import load_adopter_config
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    members_path,
    resolve_capability_root,
    resolve_invoker_identity,
)

VERB = "seats"

#: The fields of the one listing of open issues: the state issues no seat names,
#: the Tasks in Review a released seat left, and the Tasks the pools hold back.
#: `id`, the issue's node id, joins a row to its card where the board carries
#: the state. `body` holds an owner summary kept in the description (DEC-086).
LIST_FIELDS = "number,title,labels,assignees,milestone,state,id,body"

#: How many open issues, and open pull requests, one listing reads.
LIST_LIMIT = state_issues.OPEN_LIMIT

#: The state a Task waits in for its reviewers and a person (DEC-059 point 9).
REVIEW = "review"

#: Why a claim stopped counting, where its seat was released after it was made:
#: its clone no longer holds the seat, or made it before its current take of the
#: seat (ADR-041 point 7).
RELEASED_SEAT = frozenset({ownership.SEAT_RELEASED, ownership.MADE_BEFORE_TAKE})


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "List the topology's seats, each with its role and its holder, then the Tasks "
            "in Review a released seat left, with their pull requests (DEC-059)."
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
    if not bootstrap_gate.enforce("seats", capability_root=capability_root):
        return 2
    config = load_adopter_config(capability_root)
    invoker = resolve_invoker_identity(config=config)
    membership = check_membership(read_members(capability_root), invoker)
    if not membership.allowed:
        print(membership.refusal_message, file=sys.stderr)
        return 1
    # A read restores a missing marker on a state issue of this repository.
    if not session_guard.enforce(override=args.allow_foreign_repo):
        return 1
    return list_seats(capability_root, login=invoker.github_login, gh=state_issues.runner(config))


def list_seats(
    capability_root: Path,
    *,
    login: str | None,
    gh: state_issues.Gh,
    run: Callable[..., Any] = backbone.run,
    git: topology.Git | None = None,
    versions: Any = None,
) -> int:
    """Print each seat with its role and its holder, then the state issues no
    seat names, then the Tasks in Review a released seat left. Returns the exit
    code."""
    try:
        snap = topology.snapshot(
            capability_root,
            gh=gh,
            account=login,
            key=instance_identity.read_clone_key(capability_root),
            run=run,
            git=git,
            versions=versions,
        )
    except topology.Unresolved as exc:
        print(
            f"[refused] {VERB}: the topology could not be read from the default branch ({exc}).",
            file=sys.stderr,
        )
        return 1
    ceiling = clone_pace.read_ceiling(capability_root, run=run, git=git)
    if snap is None:
        print(f"{VERB}: the default branch declares no topology ({topology.TOPOLOGY_RELATIVE}).")
        show_ceiling(ceiling, seated=False)
        return 0 if slots_listing.show(capability_root, ceiling.pace, run=run) else 3
    tree = snap.topology
    retired = len(tree.seats) - len(tree.active)
    print(
        f"{VERB}: the topology of {tree.where()}, {len(tree.seats)} seat(s)"
        + (f", {retired} retired" if retired else "")
    )
    for problem in tree.problems:
        print(f"warn: {topology.TOPOLOGY_RELATIVE}: {problem.message}", file=sys.stderr)
    if tree.not_understood:
        print(
            "warn: this code cannot read the topology in full, so it takes no work, no seat "
            "and no release by force until this checkout is updated (DEC-061 point 9).",
            file=sys.stderr,
        )
    code = 0
    took = instance_identity.read_seat_hint(capability_root)
    # The pace this clone runs at: its seat's, or the ceiling where it holds none, and none
    # where it took a seat it is not read as the holder of.
    own_pace = ceiling.pace if took is None else None
    for state in snap.states():
        paced = None if state.seat.retired else clone_pace.of_seat(tree, state, ceiling)
        mine = state.held_by(snap.clone)
        if mine and paced is not None:
            own_pace = paced.pace
        print(seat_line(state, paced, mine=mine))
        if state.state == topology.UNREAD and state.seat.state_issue is not None:
            code = 3
        for warning in paced.warnings() if paced is not None else ():
            print(f"warn: {warning}", file=sys.stderr)
    show_ceiling(
        ceiling,
        seated=any(state.held_by(snap.clone) for state in snap.states()),
        took=took,
    )
    if not slots_listing.show(capability_root, own_pace, run=run):
        code = 3
    pool_map: pools.PoolMap | None = None
    if tree.pools is not None:
        pool_map = pools.read_map(tree.pools, gh=snap.run.gh)
        if pool_map is None:
            print(
                "[error] the open milestones could not be read, so no pool's milestones are "
                "shown, and no Task is counted by its pool.",
                file=sys.stderr,
            )
            code = 3
        else:
            pools.show_pools(pool_map)
        for warning in pools.listing_warnings(tree, pool_map):
            print(f"warn: {warning}", file=sys.stderr)
    listing, cause = list_open(snap.run.gh)
    if listing is None:
        print(
            f"[error] the open issues could not be listed: {cause}, so no stray state issue, "
            "and no Task in Review a released seat left, is named.",
            file=sys.stderr,
        )
        return 3
    if listing.returned >= LIST_LIMIT:
        print(
            f"warn: the listing reached {LIST_LIMIT} open issues, so a state issue or a Task "
            "past it is not named below.",
            file=sys.stderr,
        )
    strays = stray_state_issues(tree, listing.state_rows)
    if strays:
        print("\nState issues no seat names, for a person to close (DEC-059 point 3):")
        for number, key in strays:
            print(f"  #{number}  seat {key}")
    substrate_map = axis_labels.load_substrate_map(capability_root)
    # Where the map binds the state to the board, each Task's state is its card's
    # Status: the cards of the open issues listed, and no others, are read at
    # once and joined to the listing by the issue's node id. A board that cannot
    # be read is never read in part: no Task is then counted or named by its
    # state (DEC-051 point 6).
    statuses = None
    if lifecycle_inference.state_is_board_carried(substrate_map):
        statuses, failure = board_status.read_listed(
            load_adopter_config(capability_root),
            read_schema(capability_root, "workflow.yaml"),
            task_pool.node_ids(listing.rows or ()),
        )
        if statuses is None:
            print(
                f"[error] the board's Status could not be read ({failure}), so no Task is "
                "counted by its pool, and no Task in Review a released seat left is named.",
                file=sys.stderr,
            )
            return 3
    readers = task_pool.Readers(
        issue_types=read_schema(capability_root, "issue-types.yaml"),
        classification=read_schema(capability_root, "classification.yaml"),
        substrate_map=substrate_map,
        statuses=statuses,
    )
    if statuses is not None:
        show_unplaced(listing.rows or (), readers)
    if pool_map is not None:
        back = held_back(snap, listing.rows or (), pool_map, readers)
        show_held_back(back)
        if back.unread:
            code = 3
    left = left_in_review(snap, listing.rows or (), substrate_map=substrate_map, readers=readers)
    show_left(left)
    return 3 if left.unread else code


def show_ceiling(ceiling: clone_pace.Ceiling, *, seated: bool, took: str | None = None) -> None:
    """Print the ceiling, and that this clone runs at it where it holds no seat. A clone
    that took the seat ``took`` and is not read as its holder runs at no pace until it is
    confirmed (DEC-082 points 7 and 8)."""
    if ceiling.unread:
        print(f"warn: {ceiling.said} (DEC-082 point 1).", file=sys.stderr)
    where = "it did not read" if ceiling.unread else ceiling.said
    line = f"ceiling: {ceiling.pace.written} ({where})"
    if not seated and took is None:
        line += ". This clone holds no seat, so it runs at the ceiling"
    print(line)
    if not seated and took is not None:
        print(
            f"warn: this clone took the seat {topology.shown(took)}, and is not read as its "
            "holder, so nothing new starts here until the seat is confirmed (DEC-059 point 6).",
            file=sys.stderr,
        )


def show_unplaced(rows: Iterable[Any], readers: task_pool.Readers) -> None:
    """Warn of each open issue of work whose card's Status does not place it,
    where the board carries the state: it is counted in no state below."""
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("number"), int):
            continue
        state, why = readers.state(row, task_pool.label_names(row))
        if state == lifecycle_inference.UNDETERMINED:
            print(
                f"warn: #{row['number']} is in no state this listing reads: {why}.", file=sys.stderr
            )


# ---- the Tasks the pools hold back (DEC-061 points 5 and 10) ---------------------------


@dataclass(frozen=True)
class HeldBack:
    """The Tasks in Backlog the pools hold back: how many are in no pool, and,
    for each seat, how many it owns outside the pools it serves. ``unread``
    names each Task whose owner could not be read."""

    no_pool: int = 0
    outside: tuple[tuple[str, int], ...] = ()
    unread: tuple[str, ...] = ()


def held_back(
    snap: topology.Snapshot,
    rows: Iterable[Any],
    pool_map: pools.PoolMap,
    readers: task_pool.Readers,
) -> HeldBack:
    """Count the Tasks in Backlog among ``rows`` that are in no pool, and those
    each seat owns outside its pools, which those pools hold back from it
    (DEC-061 points 5 and 10).

    A Task's owner is folded from its whole log by the ownership seam, against
    the seats' holders this run read, and only where some seat could own it
    outside its pools: a Task assigned to an account, in no pool or in a pool
    that not every seat that builds serves. Where the topology records where
    owner summaries live, the owner is the seat the Task's summary names, read
    from the listing, and no log is read (DEC-086 point 3)."""
    tree = snap.topology
    builders = [seat for seat in tree.active if seat.builds]
    by_number = {seat.number: seat for seat in tree.seats}
    no_pool = 0
    outside: dict[str, int] = {}
    unread: list[str] = []
    holders = instance_claims.SeatHolders(snap)
    for row in rows:
        if task_pool.task_state(row, readers) != task_pool.BACKLOG:
            continue
        pool = pool_map.pool_of(task_pool.native_milestone(row))
        if pool is None:
            no_pool += 1
        accounts = _assignees(row)
        if not accounts or (
            pool is not None and all(pool in (seat.pools or ()) for seat in builders)
        ):
            continue
        number = row["number"]
        place = tree.owner_summary
        if place is not None:
            summary = ownership.read_summary(
                labels=row.get("labels") or (),
                body=str(row.get("body") or ""),
                place=place,
                seats=(seat.name for seat in tree.seats),
            )
            owners = {
                seat.number
                for seat in tree.seats
                if summary.reading == ownership.NAMED and summary.names(seat.name)
            }
        else:
            log = ownership.read_log(number, snap.run.gh)
            if not log.complete:
                unread.append(
                    f"the log of #{number}, in Backlog, could not be read ({log.cause}), so "
                    "whether a seat owns it outside its pools cannot be told."
                )
                continue
            owners = set()
            for account in accounts:
                owners |= ownership.resolve_owner(
                    comments=log.comments, labels=(), assignee_login=account, holders=holders
                ).owners
        for instance in sorted(owners):
            seat = by_number.get(instance)
            if seat is not None and (pool is None or pool not in (seat.pools or ())):
                outside[seat.name] = outside.get(seat.name, 0) + 1
    ordered = tuple(sorted(outside.items(), key=lambda item: _place(snap, item[0])))
    return HeldBack(no_pool, ordered, tuple(unread))


def show_held_back(back: HeldBack) -> None:
    """Warn of the Tasks the pools hold back, as counts (DEC-061 point 10)."""
    if back.no_pool:
        print(
            f"warn: {back.no_pool} Task(s) in Backlog are in no pool, such as those a forced "
            "close left, so no seat takes them of its own choosing.",
            file=sys.stderr,
        )
    for seat, count in back.outside:
        print(
            f"warn: the seat {seat} owns {count} Task(s) in Backlog outside the pools it "
            "serves, which those pools hold back from it: its clone releases each, so that a "
            "seat that serves its pool may take it (DEC-061 point 10).",
            file=sys.stderr,
        )
    for problem in back.unread:
        print(f"[error] {problem}", file=sys.stderr)


def read_schema(capability_root: Path, name: str) -> dict:
    """A capability schema (`schemas/<name>`), or {} where it cannot be read."""
    file = capability_root / "schemas" / name
    try:
        data = YAML(typ="safe").load(file.read_text(encoding="utf-8")) if file.is_file() else None
    except (OSError, YAMLError):
        data = None
    return data if isinstance(data, dict) else {}


# ---- the Tasks in Review a released seat left (DEC-059 points 5 and 9) ---------------


@dataclass(frozen=True)
class LeftTask:
    """A Task in Review whose claim a released seat's clone made: the claim's
    seat, the clone's key and its account, and the open pull requests from the
    Task's branch, or None where they could not be read."""

    number: int
    title: str
    seat: str
    clone: str
    account: str
    pull_requests: tuple[int, ...] | None = None


@dataclass(frozen=True)
class Left:
    """What the listing found of the Tasks in Review a released seat left, and
    what it could not read, one cause to each."""

    tasks: tuple[LeftTask, ...] = ()
    unread: tuple[str, ...] = ()


def list_open(gh: state_issues.Gh) -> tuple[issue_list.IssueListing | None, str | None]:
    """The open issues, through the one read of issues, which keeps the state
    issues apart; or None, and why."""

    def gh_call(argv: list[str], _config: Any, **_kwargs: Any) -> Any:
        return gh(argv)

    try:
        listing = issue_list.list_issues(
            {}, ["--state", "open", "--limit", str(LIST_LIMIT)], fields=LIST_FIELDS, gh_call=gh_call
        )
    except FileNotFoundError:
        return None, "`gh` is not on PATH"
    if listing.rows is None:
        said = listing.stderr.strip().splitlines()
        return None, said[-1] if said else "no list"
    return listing, None


def ever_released(states: Iterable[topology.SeatState]) -> bool:
    """Whether a seat's state issue logs a release that freed the seat, by its
    clone or by force. Until one does, no claim has stopped counting for its
    seat's release, so no Task's log is read."""
    released = (state_issues.RELEASE, state_issues.FORCE_RELEASE)
    return any(
        event.type in released and not event.void
        for state in states
        if state.read is not None and state.read.fold is not None
        for event in state.read.fold.events
    )


def left_in_review(
    snap: topology.Snapshot,
    rows: Iterable[Any],
    *,
    substrate_map: axis_labels.SubstrateMap | None,
    readers: task_pool.Readers | None = None,
) -> Left:
    """The Tasks in Review among ``rows``, the open issues of work, that a
    released seat left, each with the open pull requests from its branch.

    A Task is left where a claim on it stopped counting because its seat was
    released, and no claim counts or stands unjudged (DEC-059 points 5 and 9).
    Each Task's whole log is folded by the ownership seam for each of its
    assignees, since a claim counts only from the account it is assigned to
    (DEC-043 point 3). ``readers`` reads each row's state, its card's Status
    where the board carries the state; with none, the state is read from the
    row alone under ``substrate_map``."""
    if not ever_released(snap.states()):
        return Left()
    if readers is None:
        readers = task_pool.Readers(issue_types={}, classification={}, substrate_map=substrate_map)
    holders = instance_claims.SeatHolders(snap)
    tasks: list[LeftTask] = []
    unread: list[str] = []
    for row in rows:
        if not _in_review(row, readers):
            continue
        number = row["number"]
        log = ownership.read_log(number, snap.run.gh)
        if not log.complete:
            unread.append(
                f"the log of #{number}, in Review, could not be read ({log.cause}), so whether "
                "a released seat left it cannot be told."
            )
            continue
        folds = {
            account: ownership.resolve_owner(
                comments=log.comments, labels=(), assignee_login=account, holders=holders
            )
            for account in _assignees(row)
        }
        if any(resolution.claimants for resolution in folds.values()):
            continue
        title = str(row.get("title") or "")
        for account, resolution in folds.items():
            tasks.extend(
                LeftTask(number, title, judged.seat, judged.clone or "", account)
                for judged in resolution.judgements
                if judged.reason in RELEASED_SEAT and judged.seat
            )
    if not tasks:
        return Left(unread=tuple(unread))
    tasks.sort(key=lambda task: (_place(snap, task.seat), task.clone, task.account, task.number))
    heads, cause = open_pull_requests(snap.run.gh)
    if heads is None:
        unread.append(
            f"the open pull requests could not be listed ({cause}), so no Task above names "
            "its pull request."
        )
        return Left(tuple(tasks), tuple(unread))
    found = tuple(
        replace(task, pull_requests=pull_requests_of(task.number, heads)) for task in tasks
    )
    return Left(found, tuple(unread))


def _place(snap: topology.Snapshot, name: str) -> int:
    """The seat's number, its place in the topology, for the listing's order."""
    seat = snap.topology.seat(name)
    return seat.number if seat is not None else 0


def pull_requests_of(number: int, heads: Mapping[int, str]) -> tuple[int, ...]:
    """The open pull requests, by number, whose head branch is the Task
    ``number``'s by its name, `<type>/<N>-<slug>` (DEC-013)."""
    return tuple(
        sorted(pr for pr, head in heads.items() if issue_branch.is_issue_branch(head, number))
    )


def open_pull_requests(gh: state_issues.Gh) -> tuple[dict[int, str] | None, str | None]:
    """The head branch of each open pull request, by its number, in one
    listing; or None, and why."""
    argv = ["gh", "pr", "list", "--state", "open", "--limit", str(LIST_LIMIT)]
    argv += ["--json", "number,headRefName"]
    try:
        proc = gh(argv)
    except FileNotFoundError:
        return None, "`gh` is not on PATH"
    if getattr(proc, "returncode", 1) != 0:
        said = str(getattr(proc, "stderr", "") or "").strip().splitlines()
        return None, said[-1] if said else f"gh exited {getattr(proc, 'returncode', '?')}"
    try:
        rows = json.loads(getattr(proc, "stdout", "") or "")
    except (TypeError, ValueError):
        return None, "gh's answer is not JSON"
    if not isinstance(rows, list):
        return None, "gh's answer is no list"
    if len(rows) >= LIST_LIMIT:
        print(
            f"warn: the listing reached {LIST_LIMIT} open pull requests, so a pull request "
            "past it is not named below.",
            file=sys.stderr,
        )
    return {
        row["number"]: str(row.get("headRefName") or "")
        for row in rows
        if isinstance(row, dict) and isinstance(row.get("number"), int)
    }, None


def show_left(left: Left) -> None:
    """Print the Tasks in Review a released seat left, under the seat and the
    clone whose claims stopped counting, then what could not be read."""
    if left.tasks:
        print(
            "\nTasks in Review that a released seat left, each for a person to land or to hand "
            "over to a worker (DEC-059 points 5 and 9):"
        )
        groups: dict[tuple[str, str, str], list[LeftTask]] = {}
        for task in left.tasks:
            groups.setdefault((task.seat, task.clone, task.account), []).append(task)
        for (seat, clone, account), tasks in groups.items():
            print(f"  seat {seat}, clone {topology.shown(clone)} of @{topology.shown(account)}:")
            for task in tasks:
                print(f"    #{task.number} {topology.shown(task.title)}: {_said_prs(task)}")
    for problem in left.unread:
        print(f"[error] {problem}", file=sys.stderr)


def _said_prs(task: LeftTask) -> str:
    """The Task's open pull requests, in words a line can carry."""
    if task.pull_requests is None:
        return "its pull request could not be read"
    if not task.pull_requests:
        return "no open pull request from its branch"
    noun = "pull request" if len(task.pull_requests) == 1 else "pull requests"
    return f"{noun} " + ", ".join(f"#{n}" for n in task.pull_requests)


def _in_review(row: Any, readers: task_pool.Readers) -> bool:
    """Whether ``row``, an open issue of work, is in Review. Review is a Task's
    state alone (DEC-006), so no type is read."""
    if not isinstance(row, dict) or not isinstance(row.get("number"), int):
        return False
    return readers.state(row, task_pool.label_names(row))[0] == REVIEW


def _assignees(row: Mapping[str, Any]) -> list[str]:
    return [
        str(a.get("login"))
        for a in row.get("assignees") or []
        if isinstance(a, dict) and a.get("login")
    ]


def seat_line(state: topology.SeatState, paced: clone_pace.Binding | None, *, mine: bool) -> str:
    """One seat as the listing shows it, with the pace it runs at where one was read."""
    seat = state.seat
    marks = [seat.role, f"agent {seat.agent}"]
    if seat.organizer:
        marks.append("organizer")
    if seat.retired:
        marks.append("retired")
    if seat.scope is not None:
        parts = [
            f"{label} {' and '.join(names)}"
            for label, names in (
                ("workstreams", seat.scope.workstreams),
                ("types", seat.scope.types),
            )
            if names
        ]
        marks.append("scope: " + " with ".join(parts))
    if seat.pools is not None:
        marks.append("pools: " + (", ".join(seat.pools) or "none"))
    if seat.role == topology.WORKER and not seat.retired:
        marks.append(f"directed by {seat.directed_by or 'no seat'}")
    issue = f"#{seat.state_issue}" if seat.state_issue is not None else "no state issue"
    holder = "no state issue named" if seat.state_issue is None else state.said()
    line = f"  {seat.number}. {seat.name} ({', '.join(marks)}), {issue}: {holder}"
    if state.state == topology.HELD:
        line += f"; {session_said(state.session)}"
    if paced is not None:
        line += f"; {paced.said()}"
    return line + ("  ← this clone" if mine else "")


def session_said(session: state_issues.Session | None) -> str:
    """The session a held seat recorded as the one that runs its loop, in words a
    line can carry (DEC-081 point 4), each value escaped as a holder's is."""
    if session is None:
        return "no session recorded"
    shown = topology.shown
    process = f"process {shown(session.process)}" if session.process else "no process"
    address = shown(session.address) if session.address else "no messaging address"
    return f"session {shown(session.name)} on {shown(session.machine)}, {address}, {process}"


def stray_state_issues(
    tree: topology.Topology, rows: Iterable[dict[str, Any]]
) -> list[tuple[int, str]]:
    """The open state issues of a seat that no seat of ``tree`` names, by their
    description's marker, in number order.

    Anyone who may open an issue may write such a marker, so a key that is no
    seat's name is shown quoted, with each character a terminal acts on
    escaped."""
    named = {seat.state_issue for seat in tree.seats if seat.state_issue is not None}
    out: list[tuple[int, str]] = []
    for row in rows:
        number = row.get("number")
        if not isinstance(number, int) or number in named:
            continue
        marker = state_issues.read_marker(str(row.get("body") or ""))
        if marker is not None and marker.kind == topology.SEAT_KIND and marker.key:
            key = marker.key
            out.append((number, key if topology.NAME_PATTERN.fullmatch(key) else repr(key)))
    return sorted(out)


def read_members(capability_root: Path) -> list[dict]:
    """The members the working tree holds, as DEC-021's check of who runs a
    command reads them."""
    file = members_path(capability_root)
    try:
        data = YAML(typ="safe").load(file.read_text(encoding="utf-8")) if file.is_file() else None
    except (OSError, YAMLError):
        data = None
    members = data.get("members") if isinstance(data, dict) else None
    return members if isinstance(members, list) else []


if __name__ == "__main__":
    sys.exit(main())
