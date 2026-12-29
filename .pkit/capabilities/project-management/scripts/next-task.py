#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
#   "pathspec>=0.12",
# ]
# ///
"""Project-management capability — next-task (DEC-059 point 7, DEC-061 point 5, DEC-081
point 6, DEC-082 point 5).

A worker takes its next task from one pool that every seat shares, or, where
the topology declares pools of workers, from the pools its seat serves:

    next-task [--dry-run] [--yes] [--limit N] [--task N | --after N]
              [--bypass-idle "<reason>" [--bypass-idle-for <days>]]

It picks the next ready Task, the highest in priority first (DEC-012), within
the scope of the seat this clone holds, and starts it, claimed, through
`start-work`. A ready Task is an open Task in Backlog with no owner that is
ready in sequence, or, in a project with a topology, a Task In Progress whose
claim no longer counts, since it lapsed or its seat was released (DEC-059 point
9). A claim lapses once its work has not renewed it within the topology's limit,
judged by GitHub's time of reading (`_lib/claim_lapse`). A Task in Backlog that this clone's
instance owns, as a lead owns what it files, is its own work, outside the pool:
ready in sequence and within the scope, it comes before every pool Task.

Ready in sequence is reckoned by the key that turns on the checks of waits
(`waits_checks`, DEC-085 point 11), as the copy at hand holds the default branch:
with it off, a Task whose `## Dependencies` section names no open issue, as before
(DEC-005); with it on, a Task that declares its waits or that it waits for nothing,
none of whose own or ancestors' waits is open, and whose waits could be read in
full, through the waits seam's one reader (DEC-085 point 3). Where the key cannot
be read, a Task is ready only where both readings would take it. `_lib/task_pool`
reckons readiness, and its docstring says which references the section is read
for.

Steps:
  - The gates `start-work` runs: the bootstrap gate, membership (DEC-021) and
    the foreign-repo guard, whose confirmation is handed on to `start-work`.
  - Who takes: in a project with a topology, the clone's seat, confirmed on
    its state issue, whose scope the topology gives and which narrows the pool.
    A note names the commit of the default branch the topology was read at, and
    the `start-work` this command runs does not name it again (DEC-059 point 1).
    A clone that holds no seat, holds a planner's seat or whose seat cannot be
    confirmed takes nothing. Outside a topology a clone takes with no scope.
    Code that cannot read the topology in full takes nothing (DEC-061 point 9).
  - The gate on new work (DEC-094 point 1), once the clone's seat is
    confirmed and before the pool is read: while the account has an idle pull
    request of its own, where the project runs seats one that closes a Task
    this clone's seat owns, it takes no Task, a Task it would take over from a
    lapsed claim included, and lists each with how long it has been idle and
    the ways to deal with it (`_lib/idle_gate`). `--bypass-idle "<reason>"`,
    with `--bypass-idle-for <days>`, is handed to the `start-work` it runs,
    which posts its audit on the Task it starts.
  - The pools (DEC-061 point 5, ADR-072 point 2): where the topology declares
    pools, the open milestones are read once and mapped to their pools by
    their `Pool:` lines (`_lib/pools`), and the reckoning keeps only a Task
    whose native milestone is an open milestone of a pool the seat serves.
    A seat that names no pool takes nothing. Where no pool is declared, no
    milestone is read, and every seat takes from the one shared pool.
  - One listing of the open issues of work (`_lib/issue_list`), which leaves
    state issues out. With the key on, or unread, it is the listing made through
    GraphQL with each issue's blocked-by links in it (`_lib/waits.list_issues`),
    so the reader reads a Task's links alone only where the listing cannot carry
    them whole. The ready Tasks are ranked from it. Where pkit cannot
    tell which account is acting, every Task with an assignee is left out, as
    `start-work` would refuse it, and a note says so, and why (#3162).
  - Where the substrate map binds the state to the board, each Task's state is
    its card's Status (DEC-062 point 5), read for every card at once and joined
    to the listing by the issue's node id (`_lib/board_status`). A Task whose
    card's Status does not place it — no card, no Status, or a Status naming no
    open state — is skipped with a warning. A board that cannot be read takes
    nothing (DEC-051 point 6).
  - Where the clone takes part in instance ownership, the owner of each Task in
    Backlog assigned to its account is read first and folded
    (`_lib/instance_claims.read_owner`). The Tasks this clone owns come first,
    then the pool. The owner of each other Task is read in turn, and a Task
    another instance holds is skipped, as is one that cannot be read.
  - Where the topology records where owner summaries live (DEC-086 point 7),
    no log is read to choose: the listing gives each ready Task's summary and
    each seat's region, and the pool offers a Task whose summary names no
    owner or cannot hold, as `_lib/task_pool.summary_offers` reads them. A
    Task whose summary names this clone's seat comes first, and one another
    seat holds is skipped, save a Task In Progress that GitHub last changed
    longer than the topology's limit before its time of reading, since no
    renewal reached it, which is offered. Each Task offered is then folded, as
    above, before it is started, and its summary mended where it does not name
    the seat whose claim holds it. While this clone's take of its seat has a clear of
    the seat's summaries left, it takes nothing (DEC-086 point 6).
  - `start-work <N> --yes` starts the first free Task. Where it fails and the
    Task is now another instance's, the first claim held: this clone backs off
    and takes the next ready Task. Any other failure stops the run.
  - `--task N` takes the Task a directive names (DEC-081 point 6), and only
    where it is among the Tasks this run would offer the clone: ready, in its
    seat's scope, in its pools where the topology declares them, and neither
    assigned to another account nor held by another instance. It claims the
    Task through the same `start-work`, so the clash guard keeps a second agent
    off it. Otherwise it starts nothing and exits 6, saying why. Where another
    instance claims it first, the run exits 6 too, and the worker reports the
    loss and runs `next-task` again for its next ready Task.
  - `--after N` names the Task whose work freed the slot (DEC-082 point 5). The
    Tasks this run would offer the clone are the same, ranked by how near they
    stand to N (`_lib/nearness`): those of its Feature first, then its EPIC, then
    its Milestone, then the rest, by priority within each. This clone's own
    Tasks still come before the pool's, ranked alike among themselves. N's record
    and each ready Task's are read for it, with their parents'. Where N's cannot
    be read, a warning says so and the order is the one without it.

Exit codes:
  0  a Task was started, or a dry run said which it would start
  1  membership refusal / foreign-repo refusal
  2  usage error / a clone that holds no seat, or a planner's seat / this
     clone's seat could not be confirmed / the listing reached its limit, so
     an open dependency could be missed / this code cannot read the topology
     in full (DEC-061 point 9) / no person is named whose Tasks these are
     (DEC-076 point 3) / the number `--after` names is no Task's
  3  the open issues, or where pools are declared the open milestones, could
     not be read, or where the board carries the state the board's Status, or
     a ready Task's owner could not be read and no other Task was free
  5  no Task is ready for this clone, so nothing was started; where pools are
     declared, the line says why in terms of the seat's pools
  6  the Task `--task` names is not among those this clone may take, or another
     instance claimed it first, so nothing was started; the line says why
  7  the account has an idle pull request of its own no bypass passes over, so
     nothing was started; the lines name each (DEC-094)
  *  a failed `start-work` passes its exit code through
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import (
    accounts,
    axis_carriage,
    axis_labels,
    board_status,
    bootstrap_gate,
    idle_gate,
    instance_claims,
    instance_ownership,
    issue_list,
    nearness,
    pools,
    session_guard,
    state_issues,
    task_pool,
    topology,
    wait_gates,
    waits,
    waits_key,
)
from _lib.gh import gh_run, load_adopter_config
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)

#: No Task is ready for this clone: nothing was started.
EXIT_NONE_READY = 5

#: The Task ``--task`` names is not among those this clone may take, or another
#: instance claimed it first: nothing was started (DEC-081 point 6).
EXIT_NOT_OFFERED = 6

#: The account has an idle pull request of its own that no bypass passes over:
#: nothing was started (DEC-094 point 1).
EXIT_IDLE = 7

#: How many open issues one listing reads, unless `--limit` says otherwise.
DEFAULT_LIMIT = 1000


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Take the next ready Task from the shared pool, or from the pools this "
            "clone's seat serves where the topology declares them, the highest in "
            "priority first, within the seat's scope, and start it, claimed, through "
            "start-work (DEC-059 point 7, DEC-061 point 5)."
        ),
    )
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help=f"Default: <repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Say which Task would be started, and run start-work --dry-run on it.",
    )
    parser.add_argument("--yes", action="store_true", help="Start the Task without asking.")
    parser.add_argument(
        "--limit",
        type=int,
        default=DEFAULT_LIMIT,
        help=(
            f"How many open issues to read (default {DEFAULT_LIMIT}). A listing that "
            "reaches it refuses, since a dependency it did not return could be open."
        ),
    )
    chosen = parser.add_mutually_exclusive_group()
    chosen.add_argument(
        "--task",
        type=int,
        default=None,
        metavar="N",
        help=(
            "Take Task N, as a directive from this seat's directing seat names it, only "
            "where it is among the Tasks this clone may take of its own choosing; otherwise "
            "start nothing, and exit 6 with why (DEC-081 point 6)."
        ),
    )
    chosen.add_argument(
        "--after",
        type=int,
        default=None,
        metavar="N",
        help=(
            "The Task whose work freed the slot: rank the ready Tasks nearest it first, those "
            "of its Feature, then its EPIC, then its Milestone, then the rest, by priority "
            "within each (DEC-082 point 5). Without it, no nearness is weighed."
        ),
    )
    idle_gate.add_arguments(parser)
    session_guard.add_override_argument(parser)
    args = parser.parse_args()
    wrong = idle_gate.argument_error(args)
    if wrong is not None:
        parser.error(wrong)
    if args.limit < 1:
        print("error: --limit must be a positive number.", file=sys.stderr)
        return 2
    if args.task is not None and args.task < 1:
        print("error: --task must be an issue number.", file=sys.stderr)
        return 2
    if args.after is not None and args.after < 1:
        print("error: --after must be an issue number.", file=sys.stderr)
        return 2

    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(f"error: {CAPABILITY_NAME} capability not found.", file=sys.stderr)
        return 2
    if not bootstrap_gate.enforce("next-task", capability_root=capability_root):
        return 2

    yaml_loader = YAML(typ="safe")
    config = load_adopter_config(capability_root)
    invoker = resolve_invoker_identity(config=config)
    membership = check_membership(_read_members(capability_root, yaml_loader), invoker)
    if not membership.allowed:
        print(membership.refusal_message, file=sys.stderr)
        return 1
    passage = session_guard.enforce(override=args.allow_foreign_repo)
    if not passage:
        return 1

    # Whose Tasks these are: the user's account GitHub answered, or, under a
    # credential that names no user's account, the person the agent works for
    # (DEC-076 point 3). Without one, start-work refuses, so nothing is taken.
    person = invoker.person
    if person is None:
        print(f"[refused] next-task: {invoker.no_person()}.", file=sys.stderr)
        return 2

    # The seat is confirmed on its state issue before the pool is read.
    try:
        taker = task_pool.taker(
            capability_root,
            invoker.github_login,
            config,
            dry_run=args.dry_run,
            login_cause=invoker.unresolved_cause,
            credential=instance_claims.credential_of(invoker),
        )
    except instance_claims.Unconfirmed as exc:
        instance_claims.say_unconfirmed("next-task", None, exc)
        return 2
    if taker.refusal is not None:
        print(f"[refused] next-task: {taker.refusal}", file=sys.stderr)
        return 2

    # The gate on new work (DEC-094 point 1): while the account has an idle pull
    # request of its own, no Task is taken, unless a bypass is handed to start-work.
    idle = idle_gate.check(capability_root, config, clone=taker.clone, person=person)
    for note in idle.notes:
        print(f"[warn] next-task: idle: {note}; the gate passes", file=sys.stderr)
    for line in idle.passed_lines():
        print(line)
    if idle.refuses and args.bypass_idle is None:
        print(
            idle_gate.refusal("next-task", None, idle, again="pkit pm next-task"), file=sys.stderr
        )
        return EXIT_IDLE

    # Where the topology declares pools, the open milestones are read once, and
    # the seat takes only from its pools' (DEC-061 point 5, ADR-072 point 2).
    pool_map: pools.PoolMap | None = None
    milestones: frozenset[int] | None = None
    if taker.declared is not None:
        pool_map = pools.read_map(taker.declared, config=config)
        if pool_map is None:
            print(
                "[failed] next-task: the open milestones could not be read, so which Tasks "
                "this seat's pools hold cannot be told, and nothing was started "
                "(DEC-061 point 8).",
                file=sys.stderr,
            )
            return 3
        for warning in pool_map.warnings():
            print(f"[warn] next-task: {warning}", file=sys.stderr)
        milestones = pool_map.numbers(taker.pools)

    # Ready in sequence is reckoned by the key as the copy at hand holds it
    # (DEC-085 point 11, ADR-109 point 10): with it on, or unread, the listing
    # carries each issue's links for the one reader of waits.
    key = waits_key.read(capability_root)
    if key.unread:
        print(
            f"[warn] next-task: {key.said}; a Task is taken only where it is ready both "
            "with the checks of waits on and with them off.",
            file=sys.stderr,
        )
    reading = _list_open(config, args.limit, links=key.state != waits_key.OFF)
    if reading is None:
        return 3
    listing, linked = reading
    readiness = task_pool.Readiness(key)
    # One reader for the run, so a record the waits needed is not read again to
    # tell how near its Task stands.
    reader: waits.Reader | None = None
    if linked is not None or args.after is not None:
        reader = wait_gates.reader(capability_root, config)
    if linked is not None and reader is not None:
        reader.prime(linked)
        readiness = task_pool.Readiness(key, answer=reader.read)
    if listing.returned >= args.limit:
        print(
            f"[refused] next-task: the listing reached its limit of {args.limit} open issues, "
            "so a dependency it did not return could be open. Pass a higher --limit.",
            file=sys.stderr,
        )
        return 2
    if args.after is not None and reader is not None:
        no_task = nearness.no_task(reader, args.after)
        if no_task is not None:
            print(
                "[refused] next-task: --after names the Task whose work freed the slot, and "
                f"{no_task}, so nothing was started.",
                file=sys.stderr,
            )
            return 2
    substrate_map = axis_labels.load_substrate_map(capability_root)
    # Where the map binds the state to the board, each Task's state is its card's
    # Status: the cards of the open issues listed, and no others, are read at
    # once and joined to the listing by the issue's node id. A board that cannot
    # be read takes nothing, as Milestones that cannot be read do (DEC-051 point
    # 6, DEC-061 point 8).
    statuses = None
    if axis_carriage.is_board_carried("state", config, substrate_map):
        workflow = _read_schema(capability_root, "workflow.yaml", yaml_loader)
        statuses, failure = board_status.read_listed(
            config, workflow, task_pool.node_ids(listing.rows or ())
        )
        if statuses is None:
            print(
                f"[failed] next-task: the board's Status could not be read ({failure}), so "
                "where each Task stands cannot be told, and nothing was started "
                "(DEC-051 point 6).",
                file=sys.stderr,
            )
            return 3
    readers = task_pool.Readers(
        issue_types=_read_schema(capability_root, "issue-types.yaml", yaml_loader),
        classification=_read_schema(capability_root, "classification.yaml", yaml_loader),
        substrate_map=substrate_map,
        statuses=statuses,
    )
    ready = task_pool.candidates(
        listing.rows or (),
        open_numbers=_numbers(listing),
        login=person,
        scope=taker.scope,
        takes_over=taker.takes_over,
        readers=readers,
        milestones=milestones,
        readiness=readiness,
    )
    for number, why in task_pool.unplaced(
        listing.rows or (),
        login=person,
        scope=taker.scope,
        readers=readers,
        milestones=milestones,
    ):
        print(f"[warn] next-task: #{number} skipped: {why}.", file=sys.stderr)
    print(f"next-task: {_pool_line(len(ready), taker, after=args.after)}")
    if args.task is not None:
        why = task_pool.why_left(
            listing.rows or (),
            args.task,
            open_numbers=_numbers(listing),
            login=person,
            scope=taker.scope,
            takes_over=taker.takes_over,
            readers=readers,
            milestones=milestones,
            readiness=readiness,
        )
        if why is not None:
            return _not_offered(args.task, why)
        ready = [candidate for candidate in ready if candidate.number == args.task]
        print(f"next-task: #{args.task} is named, and is among them.")

    clone = taker.clone
    # This clone's own Tasks come before the pool: only a Task assigned to its
    # account may be its own, so only those owners are read before the first start.
    read: dict[int, instance_ownership.OwnershipResolution | None] = {}
    own: set[int] = set()
    summaries = clone is not None and clone.summary is not None
    if summaries:
        # Where owner summaries are kept, the listing's summaries and the seats'
        # regions choose, with no read of a log (DEC-086 point 7). The take's
        # check below folds each Task it offers.
        assert clone is not None and clone.summary is not None
        offers = task_pool.summary_offers(
            listing.rows or (),
            [candidate.number for candidate in ready],
            place=clone.summary,
            seats=tuple(clone.holders or ()),
            own_seat=clone.seat.name if clone.seat is not None else None,
            regions=state_issues.region_holders(
                listing.state_rows, topology.SEAT_KIND, taker.seat_issues or {}
            ),
            among=accounts.among_assignees,
        )
        offers.update(_unchanged_offers(listing.rows or (), ready, offers, clone))
        for candidate in ready:
            offer = offers[candidate.number]
            if offer.verdict == task_pool.HELD:
                if args.task is not None:
                    return _not_offered(args.task, offer.why)
                print(f"  skipped #{candidate.number}: {offer.why}")
        own = {n for n, offer in offers.items() if offer.verdict == task_pool.OWN}
        ready = [c for c in ready if offers[c.number].verdict != task_pool.HELD]
    elif clone is not None:
        for candidate in filter(task_pool.may_be_own, ready):
            resolution = instance_claims.read_owner(candidate.number, clone, config)
            read[candidate.number] = resolution
            if resolution is not None and task_pool.owned_by(
                resolution, clone.instance, candidate.state
            ):
                own.add(candidate.number)
    near: nearness.Nearness | None = None
    if args.after is not None and reader is not None:
        near = nearness.read(reader, args.after, [candidate.number for candidate in ready])
        for why in near.unread:
            print(f"[warn] next-task: nearness: {why}", file=sys.stderr)
        ready = near.ranked(ready)
    unread = 0
    for candidate in task_pool.ordered(ready, own):
        mine = False
        if clone is not None:
            if candidate.number in read:
                resolution = read.pop(candidate.number)
            else:
                resolution = instance_claims.read_owner(
                    candidate.number, clone, config, mend=summaries
                )
            if resolution is None:
                unread += 1
                print(
                    f"[warn] next-task: #{candidate.number} could not be read, so whose it is "
                    "cannot be told. Skipped.",
                    file=sys.stderr,
                )
                continue
            mine = task_pool.owned_by(resolution, clone.instance, candidate.state)
            if not mine and not task_pool.in_pool(resolution, candidate.state):
                if args.task is not None:
                    return _not_offered(args.task, _held(resolution))
                print(f"  skipped #{candidate.number}: {_held(resolution)}")
                continue
        shared = "" if near is None else near.said(candidate.number)
        print(f"next-task: {candidate.describe(own=mine)}{shared}")
        if not args.dry_run and not args.yes and sys.stdin.isatty():
            reply = input(f"Start #{candidate.number}? [y/N] ").strip().lower()
            if reply not in ("y", "yes"):
                print("aborted.", file=sys.stderr)
                return 0
        rc = _start_work(
            candidate.number,
            dry_run=args.dry_run,
            capability_root_arg=args.capability_root,
            allow_foreign_repo=session_guard.confirmed(passage),
            bypass_idle=idle_gate.handed_on(args),
        )
        if rc == 0:
            if not args.dry_run:
                print(f"\n[ok] next-task: started #{candidate.number}")
            return 0
        if clone is not None and task_pool.taken_by_another(
            instance_claims.read_owner(candidate.number, clone, config), clone.instance
        ):
            if args.task is not None:
                print(
                    f"[note] next-task: another instance claimed #{candidate.number} first, and "
                    "the first claim holds, so this clone did not take it. Report the loss, and "
                    "run next-task for this clone's next ready Task."
                )
                return EXIT_NOT_OFFERED
            print(
                f"[note] next-task: another instance claimed #{candidate.number} first, and the "
                "first claim holds, so this clone takes the next ready Task."
            )
            continue
        print(
            f"[failed] next-task: start-work #{candidate.number} failed (exit {rc}), and no "
            "other instance holds it, so this run stops there.",
            file=sys.stderr,
        )
        return rc
    if unread:
        print(
            f"[failed] next-task: {unread} ready Task(s) could not be read, and no other Task "
            "is free for this clone. Nothing was started.",
            file=sys.stderr,
        )
        return 3
    if pool_map is not None:
        print(
            "[ok] next-task: no Task is ready for this clone, so nothing was started: "
            f"{pools.why_none_ready(taker.pools, pool_map)}."
        )
        return EXIT_NONE_READY
    print("[ok] next-task: no Task is ready for this clone, so nothing was started.")
    return EXIT_NONE_READY


# ---- helpers -----------------------------------------------------------------


def _list_open(
    config: dict, limit: int, *, links: bool
) -> tuple[issue_list.IssueListing, waits.Listing | None] | None:
    """The open issues of work, through the one read of issues, and, with
    ``links``, the listing made with each issue's blocked-by links in it for the
    reader of waits (ADR-109 point 3); or None after saying why it failed."""
    try:
        if links:
            linked = waits.list_issues(
                config, state="open", limit=limit, fields=task_pool.LIST_FIELDS, gh_call=_gh
            )
            listing = linked.listing
        else:
            linked = None
            listing = issue_list.list_issues(
                config,
                ["--state", "open", "--limit", str(limit)],
                fields=task_pool.LIST_FIELDS,
                gh_call=_gh,
            )
    except FileNotFoundError:
        print("error: `gh` is not on PATH. Install GitHub CLI.", file=sys.stderr)
        return None
    if listing.rows is None:
        said = listing.stderr.strip() or listing.why or "`gh issue list` returned no JSON list"
        print(f"error: the open issues could not be read: {said}", file=sys.stderr)
        return None
    if linked is not None and linked.why is not None:
        print(f"[note] next-task: {linked.why}; each Task's links are read alone.")
    return listing, linked


def _gh(argv: list[str], config: dict, **kwargs: object) -> subprocess.CompletedProcess[str]:
    """Every `gh` call of the listing, through the gh helper (DEC-023)."""
    return gh_run(argv, config, check=False)


def _numbers(listing: issue_list.IssueListing) -> set[int]:
    """The number of every open issue the listing returned, state issues among
    them, so a dependency on any of them holds a Task back."""
    rows = [*(listing.rows or ()), *listing.state_rows]
    return {r["number"] for r in rows if isinstance(r, dict) and isinstance(r.get("number"), int)}


def _pool_line(count: int, taker: task_pool.Taker, *, after: int | None = None) -> str:
    """The line that says how many Tasks are ready, for whom and in what order."""
    who = "this clone" if taker.clone is None else taker.clone.named()
    scope = taker.scope
    if scope is None:
        within = "with no scope"
    else:
        parts = []
        if scope.workstreams:
            parts.append("workstreams " + ", ".join(scope.workstreams))
        if scope.types:
            parts.append("types " + ", ".join(scope.types))
        within = "within the scope of " + " and ".join(parts)
    if taker.declared is not None:
        served = ", ".join(taker.pools) or "none"
        within = f"from its pools ({served}), {within}"
    noun = "Task is" if count == 1 else "Tasks are"
    order = "the highest in priority" if after is None else f"the nearest #{after}"
    order = f"{order} first" if taker.clone is None else f"its own first, then {order}"
    return f"{count} {noun} ready for {who}, {within}, {order}."


def _not_offered(number: int, why: str) -> int:
    """Refuse the Task ``--task`` names, saying why, and start nothing (DEC-081
    point 6). Scheduling it or putting it into a pool stays the person's act."""
    print(
        f"[refused] next-task: #{number} is not among the Tasks this clone may take, so "
        f"nothing was started: {why}.",
        file=sys.stderr,
    )
    return EXIT_NOT_OFFERED


def _unchanged_offers(
    rows: Sequence[Any],
    ready: Sequence[task_pool.Candidate],
    offers: dict[int, task_pool.Offer],
    clone: instance_claims.Clone,
) -> dict[int, task_pool.Offer]:
    """The offers of the Tasks In Progress another seat's summary holds that
    GitHub last changed longer than the limit before its time of reading
    (DEC-086 point 7). GitHub's time is read only where such a Task is ready;
    where it cannot be read, none is offered, and a warning says so."""
    held = [
        c.number
        for c in ready
        if c.state == task_pool.IN_PROGRESS and offers[c.number].verdict == task_pool.HELD
    ]
    if not held or clone.lapse is None:
        return {}
    now = clone.lapse.now()
    if now is None:
        print(
            "[warn] next-task: GitHub's time could not be read, so no Task In Progress that "
            "another seat's summary names is offered for having gone unchanged.",
            file=sys.stderr,
        )
        return {}
    return task_pool.unchanged_offers(rows, held, now=now, limit=clone.lapse.limit)


def _held(resolution: instance_ownership.OwnershipResolution) -> str:
    """Why a Task is neither this clone's own nor in the pool: who holds it."""
    if not resolution.claimants:
        return "In Progress with no claim ever made on it, so it is nobody's to take over"
    return f"held by {instance_claims.owner_named(resolution, min(resolution.claimants))}"


def _start_work(
    number: int,
    *,
    dry_run: bool,
    capability_root_arg: Path | None,
    allow_foreign_repo: bool,
    bypass_idle: Sequence[str] = (),
) -> int:
    """Run `start-work <N> --yes` and return its exit code. A confirmed
    foreign-repo override is handed on, so that gate is confirmed once, and so is
    a bypass of the gate on new work, ``bypass_idle``, as its arguments."""
    cmd = [sys.executable, str(_HERE / "start-work.py"), str(number), "--yes", *bypass_idle]
    if dry_run:
        cmd.append("--dry-run")
    if allow_foreign_repo:
        cmd.append("--allow-foreign-repo")
    if capability_root_arg is not None:
        cmd += ["--capability-root", str(capability_root_arg)]
    # The lines above come before start-work's own, even where output is piped.
    sys.stdout.flush()
    sys.stderr.flush()
    return subprocess.run(cmd, check=False).returncode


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


def _read_schema(capability_root: Path, name: str, yaml_loader: YAML) -> dict:
    """A parsed capability schema (`schemas/<name>`), or {} when absent or
    unparseable: no Task's type can then be told, and none is ready."""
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
