"""The shared pool of work, and which Task in it is taken next (DEC-059 point 7).

[project-management:DEC-059-topology-of-seats] point 7 has a worker take the next
ready Task from one pool that every seat shares, the highest in priority first
([project-management:DEC-012-classification-axes]). A ready Task is one of two
kinds:

- an open Task in Backlog, with no owner, that is ready in sequence: with the
  checks of waits off, its dependencies name no open issue
  ([project-management:DEC-005-linking-and-containment]); with them on, no wait
  of its own or its ancestors' is open ("Readiness in sequence", below)
- in a project with a topology, a Task In Progress whose claim no longer counts,
  since it lapsed, its work having not renewed it within the topology's limit, or
  its seat was released (point 9). The ownership seam's fold judges both
  (``_lib/instance_claims.read_owner``), and the take, ``start-work``, then claims
  the Task, its fold judging the lapsed claim alike.

A Task in Review is neither, even where its seat was released: it waits on its
reviewers and a person, who lands it or hands it over (point 9,
[project-management:DEC-035-instance-ownership] point 4).

Readiness is reckoned here once ([project-management:DEC-025-parallelization-primitive]),
and ``next-task`` takes the first ready Task through ``start-work``. Two halves:

- :func:`candidates` reads the open issues of work that the one read of issues
  returns (``_lib/issue_list``), and reads no more of GitHub. It keeps the open
  Tasks in Backlog, and those In Progress where the clone may take one over, that
  are not assigned to another account, fall in the seat's scope and are ready in
  sequence. It ranks them by priority, then by number.
- :func:`in_pool` and :func:`owned_by` judge one candidate by its owner, as the
  ownership seam folds it (``_lib/instance_claims.read_owner``). A Task in Backlog
  with an owner is not in the pool, as point 7 says.

This clone's own Tasks come first
---------------------------------
A lead owns what it files (point 7), and the clash guard refuses that Task to
every other clone. A Task in Backlog that this clone's instance owns is its own
work, outside the pool, and :func:`ordered` puts it before every pool Task. Its
own Tasks rank by priority, then by number, among themselves. A clone claims only
a Task its account is assigned to, so only such a Task in Backlog may be its own
(:func:`may_be_own`), and only these owners are read before the first start.

Readiness in sequence
---------------------
A Task in the pool is ready in sequence as [project-management:DEC-085-issue-waits]
point 11 has it, by the key that turns its checks on (``_lib/waits_key``), which
:class:`Readiness` carries:

- **With the key off,** readiness is reckoned from the ``## Dependencies``
  section, each open issue it names holding a Task back, as before the record.
  :func:`dependencies` asks the waits seam (``_lib/waits``) for the issues the
  section names, which it reads through the capability's one section reader
  (``_lib/body_sections``, [pkit:ADR-109] point 7): each ``#N`` save what an HTML
  comment, a fenced code block or an inline code span holds, a reference to
  another repository's issue (``owner/repo#N``), an issue named only by its URL,
  and the Task itself. The pool is the repository's own (DEC-059, Implications),
  and DEC-025's open question 8 leaves another repository's issues to a later
  record. A number that is no open issue, since it is closed, a pull request or
  not there, holds nothing back. No recorded wait holds a Task.
- **With the key on,** readiness is reckoned from the waits the reader gives, and
  the section's prose holds nothing back (DEC-085 points 3 and 5): a Task is ready
  where it declares its waits, or that it waits for nothing, none of its own or
  its ancestors' waits is open, and its waits could be read in full
  (``_lib/wait_gates.held``).
- **Where the key could not be read,** a Task is ready only where both readings
  would take it as ready (ADR-109 point 10).

The reader is asked only for a Task every other filter keeps, so the pool reads no
waits of a Task it would not offer.

The scope
---------
A seat's scope (``_lib/topology.Scope``) narrows the pool of its own seat, and
reserves nothing for it. A Task falls in it where it matches each part the scope
names: its workstream among the scope's workstreams, and its type among the
scope's types. :func:`in_scope` takes the scope as its input, and :func:`taker`
reads it from the one place it lives, the seat this clone holds
(``instance_claims.Seat.scope``), which the run's reading of the topology fills.

The axes are read through the read seam (``axis_labels.resolve_read``), and a
Task's type falls back to its title's prefix, as ``start-work`` reads it. An axis
that a board carries is not read here, so such a Task ranks after every Task whose
priority is read, and a scope that names a part on that axis does not take it.

Where the board carries the state
---------------------------------
Where the substrate map binds the state to the board, a Task's state is its
card's Status ([project-management:DEC-062-axes-chosen-in-the-map] point 5).
``next-task`` reads the cards of the open issues it listed, and no others, in one
listing read (``board_status.read_listed``) keyed by the node ids
:func:`node_ids` gives, and hands it over in :class:`Readers`. Each row is joined
to its card by the issue's node id, which :data:`LIST_FIELDS` asks for. A Task
whose card's Status does not place it is no candidate: :func:`unplaced` names
each, with why, for ``next-task`` to skip with a warning
([project-management:DEC-051-axis-carriage-activation] point 6).

The pools
---------
Where the topology declares pools of workers, a seat that builds chooses its
work only from ready Tasks in an open Milestone of a pool it serves
([project-management:DEC-061-pools-of-workers] point 5). This module reads no
GitHub for it: :func:`candidates` takes the seat's set of Milestone numbers, which
``next-task`` reads once in its run (``_lib/pools``, [pkit:ADR-072] point 2), and
keeps only a Task whose native Milestone is in the set, this clone's own Tasks
among them. None stands for no pools declared, and the set then filters
nothing: the one shared pool of DEC-059. The empty set keeps no Task. Neither
ever stands for the other. The seat's scope then narrows what the set kept.

Where owner summaries are kept
------------------------------
Where the topology records where owner summaries live
([project-management:DEC-086-owner-summary] point 7), the pool reads each ready
Task's summary, and the region of the seat it names, from the one listing, and
reads no log to choose (:func:`summary_offers`). It offers a Task whose
summary names no owner or cannot hold, puts one that names this clone's seat
first, and passes by one another seat holds. The take's check, a fold of the
offered Task's whole log (``instance_claims.read_owner``), then decides each
offer as :func:`in_pool` and :func:`owned_by` judge it, and mends a summary
that does not name the seat whose claim holds the Task. A Task whose summary
names another seat that holds it is passed by, save a Task In Progress that
GitHub last changed longer than the topology's limit before GitHub's time of
reading (:func:`unchanged_offers`). Every renewal is a comment, which changes
the Task, so no renewal reached such a Task within the limit, and its claim has
lapsed unless its build waits. The take's check decides. While this clone's
take of its seat has a clear of the seat's summaries left, :func:`taker`
refuses (DEC-086 point 6).

A Task a directive names
------------------------
A directive from a worker's directing seat may name the Task it takes next, and
the worker takes it only where it could take that Task of its own choosing
([project-management:DEC-081-delegation-between-seats] point 6). So
``next-task --task N`` takes N only where :func:`candidates` keeps it, and
:func:`why_left` says why it does not, by the same filters in the same order.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from _lib import (
    axis_labels,
    board_status,
    claim_renewal,
    classification_rules,
    instance_claims,
    issue_position,
    state_issues,
    topology,
    wait_gates,
    waits,
    waits_key,
)
from _lib import instance_ownership as ownership
from _lib import lifecycle_inference as infer
from _lib.structural_type import infer_structural_type

#: The fields of the one listing the pool reads: `id`, the issue's node id, joins
#: a row to its card where the board carries the state, and `updatedAt` is the
#: time GitHub last changed the issue (DEC-086 point 7).
LIST_FIELDS = "number,title,labels,assignees,milestone,state,body,id,updatedAt"

BACKLOG = "backlog"
IN_PROGRESS = "in-progress"


@dataclass(frozen=True)
class Candidate:
    """One open Task the pool may hand out, read from the listing."""

    number: int
    title: str
    state: str
    priority: str | None
    workstream: str | None
    kind: str | None
    rank: int
    #: Whether the Task is assigned to this clone's account.
    assigned: bool = False

    def describe(self, *, own: bool = False) -> str:
        """How a line names the Task: its number, title, priority and state, and
        whether it is this clone's own."""
        where = (
            "in Backlog" if self.state == BACKLOG else "In Progress, its claim no longer counting"
        )
        if own:
            where += ", this clone's own"
        return f"#{self.number} {self.title} (priority {self.priority or 'not read'}, {where})"


@dataclass(frozen=True)
class Readers:
    """The capability's schemas, as the pool reads a Task's type and axes, and,
    where the board carries the state, the Status of each listed issue's card,
    read once."""

    issue_types: Mapping[str, Any]
    classification: Mapping[str, Any]
    substrate_map: axis_labels.SubstrateMap | None = None
    statuses: board_status.ListedStatuses | None = None

    def state(self, row: Mapping[str, Any], labels: list[str]) -> tuple[str, str]:
        """``row``'s state, and, where its card's Status leaves it undetermined,
        why: the one reading of a listed row's state, joined to its card by the
        issue's node id where the board carries the state."""
        status = None
        if self.statuses is not None and str(row.get("state") or "").lower() != "closed":
            node_id = row.get("id")
            status = self.statuses.read(node_id if isinstance(node_id, str) else None)
        state = issue_position.current_state(dict(row), labels, self.substrate_map, status)
        if state != infer.UNDETERMINED:
            return state, ""
        number = int(row.get("number") or 0)
        if status is None:
            return state, f"#{number}'s card's Status was not read"
        return state, status.finding(number)


@dataclass(frozen=True)
class Taker:
    """Who takes from the pool: this clone where it takes part in instance
    ownership, the scope of its seat, and why it may not take, where it may not.
    ``declared`` are the pools of workers the topology declares, None where it
    declares none, and ``pools`` those the seat serves (DEC-061 point 1)."""

    clone: instance_claims.Clone | None
    scope: topology.Scope | None = None
    refusal: str | None = None
    declared: tuple[str, ...] | None = None
    pools: tuple[str, ...] = ()
    #: Each seat's state issue, by the seat's name, where the pool reads each
    #: seat's region in its listing (ADR-108 point 7).
    seat_issues: Mapping[str, int] | None = None

    @property
    def takes_over(self) -> bool:
        """Whether this clone may take over a Task In Progress whose claim no
        longer counts: only in a project with a topology (DEC-059 point 9)."""
        return self.clone is not None and self.clone.holders is not None


def taker(
    capability_root: Path,
    login: str | None,
    config: dict,
    *,
    dry_run: bool = False,
    login_cause: str | None = None,
    credential: instance_claims.Credential | None = None,
) -> Taker:
    """This clone as a taker from the pool, and the scope of its seat.

    The topology is read once, and the clone's seat confirmed on its state issue
    (``instance_claims.read_topology``), which raises ``Unconfirmed`` where the
    seat cannot be confirmed. ``dry_run`` releases no retired seat. Outside a
    topology, a clone with an instance id, or with none, takes with no scope. In
    a project with a topology, a clone takes only from the seat it holds: one
    that holds none may not take, nor may a planner's seat, which builds none of
    the work (DEC-059 point 2). Code that cannot read the topology in full takes
    nothing (DEC-061 point 9). ``login_cause`` is why ``login`` could not be
    resolved, where it could not (#3162).

    Under a credential that names no user's account (``credential``), the clone
    only reads (DEC-076 point 4): outside a topology it takes, claiming nothing,
    a Task no instance owns, and in a project with a topology it takes nothing,
    since it holds no seat that builds (point 6)."""
    if credential is not None and not credential.names_user:
        clone = instance_claims.no_user_clone(
            capability_root,
            login,
            config,
            credential,
            dry_run=dry_run,
            login_cause=login_cause,
        )
        if clone.refusal is not None:
            return Taker(None, refusal=clone.refusal)
        if clone.holders is not None:
            return Taker(
                clone,
                refusal=(
                    "a clone under a credential that names no user's account holds no seat "
                    "that builds, so it takes no work from the shared pool (DEC-076 point 6)."
                ),
            )
        return Taker(clone)
    reading = instance_claims.read_topology(
        capability_root, config, login=login, login_cause=login_cause, dry_run=dry_run
    )
    if reading is None:
        return Taker(instance_claims.numbered_clone(capability_root, login, login_cause))
    if reading.refusal is not None:
        return Taker(None, refusal=reading.refusal)
    clone = instance_claims.seat_clone(reading, capability_root, login)
    if clone is None:
        return Taker(
            None,
            refusal=(
                "this clone holds no seat of the project's topology, so it takes no work "
                "from the shared pool (DEC-059 points 4 and 6). Take a seat first."
            ),
        )
    seat = clone.seat
    if seat is not None and seat.role == instance_claims.PLANNER:
        return Taker(
            clone,
            refusal=(
                f"this clone holds the planner's seat {seat.name}, which slices and files the "
                "work and builds none of it (DEC-059 point 2)."
            ),
        )
    pending = instance_claims.clears_pending(capability_root) if clone.summary else None
    if pending is not None:
        return Taker(clone, refusal=pending)
    return Taker(
        clone,
        seat_scope(seat),
        declared=reading.pools,
        pools=tuple(seat.pools or ()) if seat is not None else (),
        seat_issues=reading.seat_issues,
    )


def seat_scope(seat: instance_claims.Seat | None) -> topology.Scope | None:
    """The scope of the seat this clone holds, or None: the one place the pool
    reads a seat's scope (DEC-059 point 7)."""
    return None if seat is None else seat.scope


# ---- dependencies (DEC-005, DEC-085 point 11) --------------------------------


def dependencies(body: str, *, own: int | None = None) -> tuple[int, ...]:
    """The issues the ``## Dependencies`` section of ``body`` names by ``#N``, in
    the order they first appear, with ``own``, the Task's own number, left out.

    The module docstring lists what is read and what is ignored."""
    return waits.section_names(body, own=own)


@dataclass(frozen=True)
class Readiness:
    """How the pool reckons whether a Task is ready in sequence: by the key, as
    ``key`` reads it, and with it on by the answer ``answer`` gives for a Task's
    number, through the waits seam's reader (DEC-085 points 3 and 11). With no
    key given, it is off."""

    key: waits_key.Key | None = None
    answer: Callable[[int], waits.Answer] | None = None

    def held(self, number: int, body: str, still_open: Collection[int]) -> str | None:
        """Why Task ``number``, whose body is ``body``, is not ready in sequence, in
        words a line can carry, or None where it is. ``still_open`` are the numbers
        of every open issue."""
        state = waits_key.OFF if self.key is None else self.key.state
        prose = wait_gates.prose_held(body, number, still_open)
        if state == waits_key.OFF:
            return prose[0] if prose else None
        if self.answer is None:
            return "its waits were not read"
        by_waits = wait_gates.held(self.answer(number))
        if state == waits_key.ON:
            return "; ".join(by_waits) if by_waits else None
        both = [*prose, *by_waits]
        if not both:
            return None
        return "; ".join(both) + f" (and {self.key.said if self.key else 'the key'})"


# ---- the scope (DEC-059 point 7) ---------------------------------------------


def in_scope(kind: str | None, workstream: str | None, scope: topology.Scope | None) -> bool:
    """Whether a Task of type ``kind`` in ``workstream`` falls in ``scope``: it
    matches each part the scope names. No scope takes every Task."""
    if scope is None:
        return True
    if scope.workstreams and workstream not in scope.workstreams:
        return False
    return not scope.types or kind in scope.types


# ---- the listing -------------------------------------------------------------


def candidates(
    rows: Iterable[Any],
    *,
    open_numbers: Iterable[int],
    login: str | None,
    scope: topology.Scope | None,
    takes_over: bool,
    readers: Readers,
    milestones: Collection[int] | None = None,
    readiness: Readiness | None = None,
) -> list[Candidate]:
    """The open Tasks the pool may hand out, the highest in priority first.

    ``rows`` are the open issues of work, as the listing returns them in
    :data:`LIST_FIELDS`. ``open_numbers`` are the numbers of every open issue,
    state issues among them. ``login`` is this clone's account: a Task assigned
    to another account is left out, since ``start-work`` refuses it. A Task In
    Progress is kept only where ``takes_over``. ``milestones`` is the seat's set
    of Milestone numbers where the topology declares pools, and a Task whose
    native Milestone is not in it is left out; None filters by no Milestone
    (DEC-061 point 5). ``readiness`` says how a Task is ready in sequence, by its
    section's prose where none is given. Owners are not judged here."""
    still_open = frozenset(open_numbers)
    order = _priorities(readers.classification)
    reckon = readiness or Readiness()
    out: list[Candidate] = []
    for row in rows:
        if milestones is not None and native_milestone(row) not in milestones:
            continue
        candidate = _candidate(row, login, scope, takes_over, readers, order)
        if not isinstance(candidate, Candidate):
            continue
        body = str(row.get("body") or "")
        if reckon.held(candidate.number, body, still_open) is not None:
            continue
        out.append(candidate)
    return sorted(out, key=lambda c: (c.rank, c.number))


def unplaced(
    rows: Iterable[Any],
    *,
    login: str | None,
    scope: topology.Scope | None,
    readers: Readers,
    milestones: Collection[int] | None = None,
) -> list[tuple[int, str]]:
    """The open Tasks among ``rows`` the pool would weigh but cannot place, since
    the board carries the state and their cards' Status does not give it, each
    with why, by number (DEC-051 point 6). Empty where the board does not carry
    the state. The same filters as :func:`candidates` apply, short of the state."""
    order = _priorities(readers.classification)
    out: list[tuple[int, str]] = []
    for row in rows:
        if milestones is not None and native_milestone(row) not in milestones:
            continue
        judged = _candidate(row, login, scope, True, readers, order)
        if isinstance(judged, _Unplaced):
            out.append((judged.number, judged.why))
    return sorted(out)


@dataclass(frozen=True)
class _Unplaced:
    """An open Task in the pool's reach whose card's Status does not place it."""

    number: int
    why: str


@dataclass(frozen=True)
class _Left:
    """An open issue of work the pool does not hand out, and why."""

    number: int
    why: str


def why_left(
    rows: Iterable[Any],
    number: int,
    *,
    open_numbers: Iterable[int],
    login: str | None,
    scope: topology.Scope | None,
    takes_over: bool,
    readers: Readers,
    milestones: Collection[int] | None = None,
    readiness: Readiness | None = None,
) -> str | None:
    """Why the Task numbered ``number`` is not among :func:`candidates`, in words
    a line can carry, or None where it is among them.

    The reasons follow the filters :func:`candidates` applies, in its order, so
    a Task a directive names is taken only where this clone could take it of its
    own choosing ([project-management:DEC-081-delegation-between-seats] point 6).
    Its owner is not judged here."""
    row = next(
        (r for r in rows if isinstance(r, dict) and r.get("number") == number),
        None,
    )
    if row is None:
        return (
            "it is not among the open issues of work, so it is closed, a pull request, a "
            "state issue or not there"
        )
    if milestones is not None and native_milestone(row) not in milestones:
        return "it is in no open Milestone of the pools this seat serves"
    judged = _candidate(row, login, scope, takes_over, readers, _priorities(readers.classification))
    if isinstance(judged, (_Left, _Unplaced)):
        return judged.why
    if judged is None:
        return "it cannot be read as an issue"
    body = str(row.get("body") or "")
    return (readiness or Readiness()).held(number, body, frozenset(open_numbers))


def _candidate(
    row: Any,
    login: str | None,
    scope: topology.Scope | None,
    takes_over: bool,
    readers: Readers,
    order: Mapping[str, int],
) -> Candidate | _Unplaced | _Left | None:
    """``row`` as a Candidate, an :class:`_Unplaced` Task where its card's Status
    does not place it, or a :class:`_Left` that says why the pool does not hand
    it out. None where it is no issue at all."""
    if not isinstance(row, dict) or not isinstance(row.get("number"), int):
        return None
    number = row["number"]
    if str(row.get("state") or "").lower() != "open":
        return _Left(number, "it is closed")
    title = str(row.get("title") or "")
    labels = label_names(row)
    structural = infer_structural_type(
        title,
        dict(readers.issue_types),
        classification=dict(readers.classification),
        labels=labels,
    )
    if structural != "task":
        return _Left(number, "it is no Task")
    assignees = _assignees(row)
    if assignees and login not in assignees:
        others = ", ".join(f"@{a}" for a in assignees)
        return _Left(number, f"it is assigned to another account ({others})")
    kind = axis_labels.resolve_read("type", labels, readers.substrate_map)
    if kind is None:
        kind = classification_rules.kind_from_title(title, dict(readers.classification))
    workstream = axis_labels.resolve_read("workstream", labels, readers.substrate_map)
    if not in_scope(kind, workstream, scope):
        return _Left(number, "it falls outside this seat's scope")
    state, why = readers.state(row, labels)
    if state == infer.UNDETERMINED:
        return _Unplaced(number, why)
    if state not in (BACKLOG, IN_PROGRESS) or (state == IN_PROGRESS and not takes_over):
        return _Left(
            number,
            f"it is in {state}, and a ready Task is in Backlog, or In Progress where its "
            "seat was released",
        )
    priority = axis_labels.resolve_read("priority", labels, readers.substrate_map)
    return Candidate(
        number=row["number"],
        title=title,
        state=state,
        priority=priority,
        workstream=workstream,
        kind=kind,
        rank=order.get(priority or "", len(order)),
        assigned=bool(assignees),
    )


def native_milestone(row: Any) -> int | None:
    """The number of a Task's native Milestone field, as the listing returns it,
    never its body's `Milestone:` line, which links a parent (DEC-061 point 4)."""
    native = row.get("milestone") if isinstance(row, dict) else None
    number = native.get("number") if isinstance(native, dict) else None
    return number if isinstance(number, int) and not isinstance(number, bool) else None


def task_state(row: Any, readers: Readers) -> str | None:
    """The lifecycle state of ``row``, an open issue of work, where it is a
    Task, else None: how a listing counts the Tasks in Backlog."""
    if not isinstance(row, dict) or not isinstance(row.get("number"), int):
        return None
    labels = label_names(row)
    structural = infer_structural_type(
        str(row.get("title") or ""),
        dict(readers.issue_types),
        classification=dict(readers.classification),
        labels=labels,
    )
    if structural != "task":
        return None
    return readers.state(row, labels)[0]


def _priorities(classification: Mapping[str, Any]) -> dict[str, int]:
    """Each value of the priority axis and its place, the highest first, as
    ``classification.yaml`` lists them (DEC-012)."""
    axes = classification.get("axes") if isinstance(classification, Mapping) else None
    axis = axes.get("priority") if isinstance(axes, Mapping) else None
    values = axis.get("values") if isinstance(axis, Mapping) else None
    if not isinstance(values, list):
        return {}
    return {str(v): i for i, v in enumerate(values)}


def node_ids(rows: Iterable[Any]) -> list[str]:
    """The node ids of the open issues among ``rows``, as the listing returns
    them: the cards a listing read reads where the board carries the state. A
    closed issue is Done with no read of its card."""
    return [
        str(row["id"])
        for row in rows
        if isinstance(row, dict)
        and row.get("id")
        and str(row.get("state") or "").lower() != "closed"
    ]


def label_names(row: Mapping[str, Any]) -> list[str]:
    """The names of the labels on ``row``, as a listing of issues gives it."""
    return [
        str(lbl.get("name", "")) if isinstance(lbl, dict) else str(lbl)
        for lbl in (row.get("labels") or [])
    ]


def _assignees(row: Mapping[str, Any]) -> list[str]:
    return [
        str(a.get("login"))
        for a in (row.get("assignees") or [])
        if isinstance(a, dict) and a.get("login")
    ]


# ---- the owner (DEC-035 point 6, DEC-059 points 7 and 9) --------------------------


def in_pool(resolution: ownership.OwnershipResolution, state: str) -> bool:
    """Whether a Task in ``state`` is in the shared pool, by its owner as the
    ownership seam folded it (DEC-059 point 7).

    In Backlog, no claim counts or stands unjudged: the Task has no owner. In
    Progress, a claim was made and none counts or stands unjudged, so the Task
    has returned to the pool (point 9). A Task In Progress that no claim was ever
    made on is nobody's to take over. A Task in any other state is never in the
    pool: one in Review that a released seat left waits on its reviewers and a
    person, who hands it over (point 9, DEC-035 point 4)."""
    claimants = resolution.claimants
    if state == BACKLOG:
        return not claimants
    if state != IN_PROGRESS:
        return False
    return bool(resolution.judgements) and not claimants


def owned_by(resolution: ownership.OwnershipResolution, instance: int, state: str) -> bool:
    """Whether a Task in ``state`` is the own work of the clone numbered
    ``instance``: a Task in Backlog whose one claim is this clone's, and counts.

    A lead owns what it files (DEC-059 point 7), and the clash guard refuses that
    Task to every other clone, so it is this clone's own, outside the pool."""
    return state == BACKLOG and resolution.claimants == {instance} and instance in resolution.owners


def may_be_own(candidate: Candidate) -> bool:
    """Whether ``candidate`` may be this clone's own Task: a Task in Backlog
    assigned to this clone's account. A clone claims only a Task its account is
    assigned to (``instance_claims.claim``), so no other Task is its own."""
    return candidate.state == BACKLOG and candidate.assigned


def ordered(ready: Sequence[Candidate], own: Collection[int]) -> list[Candidate]:
    """``ready`` in the order a clone takes it: the Tasks numbered in ``own``,
    this clone's own, first, then the rest. Each part keeps the order of
    :func:`candidates`, by priority, then by number."""
    return [c for c in ready if c.number in own] + [c for c in ready if c.number not in own]


def taken_by_another(resolution: ownership.OwnershipResolution | None, instance: int) -> bool:
    """Whether another instance holds the Task now: its claim is the lowest that
    counts or stands unjudged, as every clone computes the winner (DEC-035
    point 6). An owner that could not be read is no evidence of one."""
    if resolution is None or not resolution.claimants:
        return False
    return min(resolution.claimants) != instance


# ---- the owner summary (DEC-086 point 7, ADR-108 point 9) --------------------------

#: What the pool makes of a Task's summary: this clone's own, offered to the
#: take's check, or held by another seat and passed by.
OWN = "own"
OFFERED = "offered"
HELD = "held"


@dataclass(frozen=True)
class Offer:
    """What the pool makes of one issue from its summary, and why. ``holds``
    is False where the summary cannot hold, and ``seat`` is the seat a summary
    that holds names, or None where it names none."""

    verdict: str
    why: str = ""
    holds: bool = True
    seat: str | None = None


#: The question the pool asks of accounts, in one call: for each pair of a
#: seat's holder, by the account its region names, and a Task's assignees,
#: whether the holder is among them (ADR-094 point 3).
Among = Callable[[Sequence[tuple[str, tuple[str, ...]]]], Sequence[bool]]


def _not_among(seat: str) -> str:
    """Why a summary that names ``seat`` cannot hold, where the seat's region
    shows it held under an account not among the issue's assignees."""
    return f"its summary names the seat {seat}, held under an account not among its assignees"


def summary_offers(
    rows: Iterable[Any],
    numbers: Iterable[int],
    *,
    place: str,
    seats: Iterable[str],
    own_seat: str | None,
    regions: Mapping[str, state_issues.RegionHolder],
    among: Among,
) -> dict[int, Offer]:
    """What the pool makes of each Task ``numbers`` names among ``rows``, from
    its summary and the region of the seat it names, as the listing gave both,
    with no read of its log (DEC-086 point 7, ADR-108 point 9). The signed
    listing reads each issue's summary through it too, so the two never judge
    a summary apart.

    The pool offers a Task whose summary names no owner, and one whose summary
    cannot hold: it reads doubled or unreadable, or names a seat whose region
    shows it free, does not say who holds it, or shows it held under an account
    that ``among`` does not find among the Task's assignees, its *cannot tell*
    read as not among them. A Task whose summary names this clone's seat is its
    own. Any other is held, and passed by, save where :func:`unchanged_offers`
    offers it. The take's check then decides each offer from the Task's
    comments."""
    by_number = {
        row["number"]: row
        for row in rows
        if isinstance(row, dict) and isinstance(row.get("number"), int)
    }
    names = tuple(seats)
    out: dict[int, Offer] = {}
    asked: list[tuple[int, str, str, tuple[str, ...]]] = []
    for number in numbers:
        row = by_number.get(number, {})
        summary = ownership.read_summary(
            labels=row.get("labels") or (),
            body=str(row.get("body") or ""),
            place=place,
            seats=names,
        )
        if summary.reading == ownership.NO_OWNER:
            out[number] = Offer(OFFERED, "its summary names no owner")
            continue
        if not summary.holds():
            out[number] = Offer(OFFERED, f"its summary reads {summary.reading}", holds=False)
            continue
        seat = summary.seat
        assert seat is not None
        if seat == own_seat:
            out[number] = Offer(OWN, "its summary names this clone's seat", seat=seat)
            continue
        region = regions.get(seat)
        if region is None or region.state == state_issues.REGION_UNKNOWN:
            out[number] = Offer(
                OFFERED,
                f"its summary names the seat {seat}, whose state issue does not say who holds it",
                holds=False,
            )
        elif region.state == state_issues.REGION_FREE:
            out[number] = Offer(
                OFFERED,
                f"its summary names the seat {seat}, whose state issue shows it free",
                holds=False,
            )
        else:
            assignees = tuple(_assignees(row))
            if not assignees or region.account is None:
                out[number] = Offer(OFFERED, _not_among(seat), holds=False)
            else:
                asked.append((number, seat, region.account, assignees))
    answers = list(among([(account, assignees) for _n, _s, account, assignees in asked]))
    answers += [False] * (len(asked) - len(answers))
    for (number, seat, _account, _among), found in zip(asked, answers[: len(asked)], strict=True):
        if found:
            out[number] = Offer(
                HELD, f"its summary names the seat {seat}, which holds it", seat=seat
            )
        else:
            out[number] = Offer(OFFERED, _not_among(seat), holds=False)
    return out


def unchanged_offers(
    rows: Iterable[Any],
    numbers: Iterable[int],
    *,
    now: datetime,
    limit: timedelta,
) -> dict[int, Offer]:
    """An offer of each Task ``numbers`` names among ``rows``, the listing's,
    that GitHub last changed longer than ``limit`` before ``now``, GitHub's time
    of reading (DEC-086 point 7, ADR-108 point 9). ``numbers`` are the Tasks In
    Progress whose summary names another seat that holds them. Every renewal is
    a comment, which changes the Task, so no renewal reached such a Task within
    the limit. A Task whose time of change cannot be read is not offered."""
    by_number = {
        row["number"]: row
        for row in rows
        if isinstance(row, dict) and isinstance(row.get("number"), int)
    }
    out: dict[int, Offer] = {}
    for number in numbers:
        changed = _changed_at(by_number.get(number, {}))
        if changed is not None and now - changed > limit:
            out[number] = Offer(
                OFFERED,
                f"it has not changed for longer than the limit of {claim_renewal.hours(limit)}, "
                "so no renewal reached it",
            )
    return out


def _changed_at(row: Mapping[str, Any]) -> datetime | None:
    """The time GitHub last changed ``row``'s issue, as the listing gives it,
    or None where it cannot be read."""
    raw = row.get("updatedAt")
    if not isinstance(raw, str) or not raw:
        return None
    try:
        moment = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=timezone.utc)
