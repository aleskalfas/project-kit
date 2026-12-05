"""Claim and release of instance ownership in the lifecycle, and the clash guard
(DEC-035 points 3, 4 and 6, DEC-059 points 5, 7 and 9).

A clone that set its instance id (``set-instance``) marks the issues it owns.
``create-issue`` claims each issue it files, so the clone owns the filed arc
from birth; ``start-work`` claims an issue no instance owns yet (the commons);
``close-issue`` releases the owner as the issue closes, in every mode, and
``done-work`` releases through the ``close-issue --mode pr-merge`` it runs for
each issue its merge closed (DEC-035 points 3 and 4). ``move-issue`` releases
through the same :func:`release` as a person moves an issue back from In
Progress, since nobody is working on it (DEC-006).

**Activation.** Outside a topology of seats, :func:`this_clone` answers ``None``
when no instance id is set, and every caller then writes and prints exactly
what it did before: the id is the sole activation gate (DEC-035 point 1). The
substrate is read only once an id is set, from the adopter's
``project/instance-ownership.yaml``, through the seam's selector (default
``comment``, DEC-043 point 2).

**A project with a topology of seats** (DEC-059). There a clone takes part by
holding a seat, and its number is the seat's, never a typed one (point 6). The
run's reading of the topology, this clone's seat and each seat's holder, comes
from :func:`read_topology`, through one run's snapshot (``_lib/topology``,
ADR-071 point 1). A note names the commit of the default branch the run read,
once, however many commands of the run read it (point 1). The clone's key and
the name of the seat it took are read from
its runtime file (``_lib/instance_identity``). A clone that holds no seat marks
no issue and is guarded by nothing. A claim names the seat, its number and the
clone's key, in the audit-log facility's stamp (point 9). It counts only while
that clone holds that seat, and only where the clone made it after its current
take of the seat, judged when it is read. So a seat's release frees its clone's
claims, with no write, even where the same clone takes the seat again (point
5), while the counted events of the seat's state issue stand (ADR-041 point 7).
A planner's seat files with no owner, so its work enters the shared
pool, and a lead's seat files with no owner the work it leaves to its workers
([project-management:DEC-081-delegation-between-seats] point 3). Every other
filing claims at filing; a worker claims at ``start-work`` (point 7). The
reading carries what decides a claim's lapse (``_lib/claim_lapse``): the
topology's limit and GitHub's time of reading, read once in the run, and each
fold of an issue passes them with whether the issue is a Task In Progress, so a
claim its work has not renewed within the limit no longer counts (point 9).
Parking is not built yet. The reading carries the pools the topology declares, and
the seat the pools it serves ([project-management:DEC-061-pools-of-workers]
point 1). Where this code cannot read the topology in full, the reading
carries the clause a command that takes refuses with (DEC-061 point 9): the
claim that starts a Task and the choice of the next one refuse on it, and every
other command goes on.

**The seat is confirmed before each write** (DEC-059 point 6). Every command
that acts as an instance asks :func:`this_clone` before it writes, where the
clash guard runs, and :func:`confirm_seat` is the one function that confirms the
clone's seat. It reads the state issue of the seat the clone took, by the
clone's key. A seat retired while the clone holds it is released there (point
5), and the clone then holds no seat. A seat whose state issue shows another
holder, or none, or cannot be read, and a topology that cannot be read, raise
:class:`Unconfirmed`. The command then refuses and writes nothing, since it
cannot act as an instance it is not (DEC-058 point 5). A clone that took no
seat, and set no instance id, reads nothing at all.

**Every write is the seam's.** The ownership-event comment, the ``instance:N``
label and its lazy creation, and the owner mirror in the issue description are
built by ``_lib/instance_ownership`` and nowhere else (ADR-041 point 3). Owners
are read only through the seam's fold, ``resolve_owner`` (ADR-041 point 1). This
module decides when each write fires and what a result means: the failure
posture ADR-041 point 5 leaves to the caller.

**Each fold reads the whole log** (ADR-041 point 1). A read of an issue takes
its assignees, labels and body in one call, and its comment log through the
seam's reader, paged to its end. A log that cannot be read whole is a read that
failed, never a fold of the comments read so far, which could miss a later
claim. So the guard refuses, the claim and the release fail, the move back from
In Progress refuses, and the shared pool skips the issue.

**The claim re-reads.** A claim writes its marker, reads the issue again and
folds it. Where another instance claimed in the same instant, both markers are
there, and the higher-numbered instance backs off with an ``abandon`` event, or
by removing its label: the lowest instance wins, a choice every clone computes
from the markers alone (DEC-035 point 6). It is not a lock. A clone whose re-read
came before the other's claim keeps its claim, and the fold shows both.

**The clash guard** (DEC-035 point 6). :func:`guard` refuses an ordinary command
(``start-work``, ``review-work``, ``done-work``, ``promote-issue``,
``edit-issue``, ``move-issue``) on an issue another instance owns, at
``bypassable-with-audit`` (DEC-014): a bypass carries a reason, posted on the
issue as an audit comment before the command writes. In a project with a
topology, a claim that does not count is no claim, and one the fold cannot
judge refuses as one that counts (ADR-041 point 5). Where it passes a command
on a Task In Progress this clone's claim holds, it renews the claim, where its
last renewal is older than a part of the limit (``_lib/claim_renewal``,
DEC-059 point 9). The landing command's whole
run, and ``done-work``'s merge and the moves after it, are outside the guard,
since the person's authorisation decides a merge
([project-management:DEC-093-landing-anywhere-without-ci] point 1). A merge of an
issue another instance owns posts the merge comment instead, which names the seat
the landing clone holds, or that it holds none (:func:`post_merge_comment`).

**The owner is the assignee paired with an instance** (DEC-035 point 2). A clone
claims only an issue assigned to its own account, so a marker the fold trusts
is authored by the assignee (DEC-043 point 3). An issue filed for another person
is not claimed (DEC-035 point 5).

**A release clears every owner** the issue carries that this clone can release,
whichever clone closes it: an event per owning instance in ``comment`` mode, and
each ``instance:N`` label removed. A comment marker another account's clone
wrote is left for that account's clone to release, since the fold trusts no
other author. In ``comment`` mode an ``instance:N`` label
beside a comment marker is residual, left from a label-mode past, and a claim
removes it (ADR-041 point 2). With no marker beside it, the seam reads the label
as the owner, so it is no residue. Where the lowest such label is this clone's,
a claim writes the comment marker first, and only then are the labels residual.
Where a lower instance's label is there, this clone withdraws by removing its
own label alone.

**A command that must leave an issue with no owner asks first.**
:func:`cannot_release` names each owner this clone's release would leave: every
owner, where the clone takes no part in instance ownership, and a comment marker
another account's clone wrote. The move back from In Progress refuses on it,
before it writes, so an issue never waits in Backlog or Todo still claimed
(DEC-006, DEC-035 point 4).

**An account pkit cannot tell** (#3162). Where the account acting could not be
resolved, the clone carries why, the identity's ``unresolved_cause``. Each line
that claims nothing, or keeps or refuses on a claim that may be this clone's
own, says pkit cannot tell, and why, through ``membership.format_unresolved``.
What each function writes, and decides, is as before.

**A credential that names no user's account** (DEC-076 point 4). Under an
App installation's token, a workflow's own token, or a credential GitHub gives
no answer for, a clone takes no part in instance ownership on issues of work,
whatever id it holds: none of its claims would count, since a claim counts
only from the assignee's account (DEC-043 point 3), and a label it wrote would
read as a claim of the person's own clone of its number. So :func:`this_clone`
gives such a clone as one that only reads (``Clone.reads_only``): it claims
nothing and releases nothing, and the clash guard reads the owner for it,
refusing a Task any instance owns. Under an unresolved identity, a clone that
holds an instance id, or took a seat, refuses instead, since a second run, once
GitHub answers, tells whether its claim would count (:class:`Unconfirmed`).
In a project with a topology, such a clone holds no seat that builds (DEC-076
point 6); a planner's seat it took stands, and files with no owner.

**The mirror.** In ``comment`` mode each claim and release regenerates the owner
mirror from the fold, before the provenance footer, through
``provenance.stamp`` (ADR-037). The mirror is derived, so a failed write of it is
a warning and loses nothing (ADR-041 point 4).

**The owner summary** ([project-management:DEC-086-owner-summary], ADR-108).
Where the topology records where owner summaries live, no mirror is rendered.
Each change of owner, a claim that wins, a back-off, a release, writes the
summary the fold of the issue's whole log gives, its own event counted: the
winning claim's seat, or no owner, on a seat's label or in a block of the
description, through the seam's constructors. A fold that leaves a claim
unjudged writes none. The clash guard and a claim that find another seat's
claim holding the issue mend a summary that does not name it. The summary
decides nothing here: every verdict is the fold's. A write that fails is
reported and listed in the clone's runtime folder (``_lib/summary_retries``),
and :func:`retry_summaries` retries each entry at the clone's next command that
acts as a seat, from the issue's comments then. A seat's release and its take
clear the seat's summaries from every open issue (:func:`clear_seat`), and
while a take's clear waits on the list, the commands that take work refuse
(:func:`clears_pending`). An end event, a release or an abandon, names the
seat, its number and the key of the claim it ends (ADR-108 point 3).

Realm-blind: nothing here is read by a gate, a transition or the cascade fold
(DEC-035 point 8).
"""

from __future__ import annotations

import contextlib
import json
import sys
import tempfile
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from _lib import (
    audit,
    claim_lapse,
    claim_renewal,
    issue_list,
    provenance,
    state_issues,
    summary_retries,
    topology,
)
from _lib import instance_ownership as ownership
from _lib.comment import post_audit_once
from _lib.instance_identity import (
    clear_seat_hint,
    read_clone_key,
    read_instance_id,
    read_seat_hint,
)
from _lib.membership import format_unresolved

#: The adopter's substrate selector, in the marker's own schema home (DEC-043
#: point 2), relative to the capability root.
SETTINGS_RELATIVE = "project/instance-ownership.yaml"

#: The fields a read of an issue takes beside its comment log: who it is
#: assigned to, its labels and its body (the mirror's home), and what tells
#: whether it is a Task In Progress, whose claim lapses (``_lib/claim_lapse``):
#: its title, state and milestone, and the node id and address by which its
#: card is read where the board carries the state. The log, the event log a fold
#: reads, is read whole through the shared reader (ADR-041 point 1).
VIEW_FIELDS = "assignees,labels,body,title,state,milestone,id,url"

# Outcomes. A claim ends CLAIMED, HELD, ELSEWHERE, NOT_CLAIMED, LOST or FAILED; a
# release ends RELEASED, NOTHING, NOT_RELEASED or FAILED.
CLAIMED = "claimed"
HELD = "held"
ELSEWHERE = "owned-elsewhere"
NOT_CLAIMED = "not-claimed"
LOST = "lost"
RELEASED = "released"
NOTHING = "nothing"
NOT_RELEASED = "not-released"
FAILED = "failed"

# The clash guard ends PASSED, BYPASSED, REFUSED or FAILED (its audit comment
# could not be posted, so the command does nothing).
PASSED = "passed"
BYPASSED = "bypassed"
REFUSED = "refused"

#: The outcomes said as a warning, on standard error.
WARNINGS = frozenset({LOST, FAILED})

#: The seats' roles (DEC-059 point 2).
PLANNER = "planner"
WORKER = "worker"
LEAD = "lead"

#: The writer named in the key of the clash guard's audit comment. The comment
#: names no command, so a command and the move it composes post it once.
GUARD_AUDIT_WRITER = "ownership-guard"

Run = Callable[[list[str]], Any]


@dataclass(frozen=True)
class Seat:
    """A seat of the topology, as this clone holds it: its name, its number,
    which is its place in the topology, its role, the scope that narrows its
    own pool of work, where it has one (DEC-059 points 2, 6 and 7), and the
    pools it serves, by name, where it names them (DEC-061 point 1)."""

    name: str
    number: int
    role: str
    scope: topology.Scope | None = None
    pools: tuple[str, ...] | None = None


@dataclass(frozen=True)
class Topology:
    """One run's reading of the project's topology, as instance ownership takes
    it from its caller (ADR-041 point 7, ADR-071 point 1): the seat this clone
    holds, or None, and each seat's holder. ``pools`` are the pools of workers
    the topology declares, None where it declares none (DEC-061 point 1), and
    ``refusal`` the clause a command that takes refuses with where this code
    cannot read the topology in full, or None (DEC-061 point 9)."""

    seat: Seat | None
    holders: Mapping[str, ownership.Holder]
    pools: tuple[str, ...] | None = None
    refusal: str | None = None
    #: Where owner summaries live, or None where the topology records none
    #: (DEC-086 point 2).
    summary: str | None = None
    #: Each seat's state issue, by the seat's name, as the topology names it:
    #: where the pool finds each seat's region in a listing (ADR-108 point 7).
    seat_issues: Mapping[str, int] = field(default_factory=dict[str, int])
    #: The topology's seats, in its order, each with its number: where a
    #: handoff finds the seat it hands to by its number (DEC-059 point 6).
    seats: tuple[topology.Seat, ...] = ()
    #: What decides a claim's lapse, read once in the run, or None where no
    #: lapse is judged (DEC-059 point 9).
    lapse: claim_lapse.Reading | None = None


@dataclass(frozen=True)
class Credential:
    """What instance ownership reads of the credential (DEC-076 point 4):
    whether GitHub answered that it acts as a user's account, and, where it did
    not, whether GitHub gave no answer at all, an unresolved identity."""

    names_user: bool = True
    unresolved: bool = False


def credential_of(invoker: Any) -> Credential:
    """The credential an identity (``membership.Identity``) was resolved under."""
    return Credential(
        names_user=bool(getattr(invoker, "names_user", True)),
        unresolved=bool(getattr(invoker, "unresolved", False)),
    )


#: The number a clone that only reads carries: no instance has it.
NO_INSTANCE = 0


@dataclass(frozen=True)
class Clone:
    """This clone, as instance ownership sees it: its instance number, the
    substrate the adopter selected, its GitHub account and its capability root
    (where the provenance footer reads its versions). In a project with a
    topology it also holds a seat, has a key, and carries each seat's holder,
    read once for the run."""

    instance: int
    substrate: str
    login: str | None
    capability_root: Path
    seat: Seat | None = None
    key: str | None = None
    holders: Mapping[str, ownership.Holder] | None = None
    #: The pools of workers the topology declares, None where it declares none.
    pools: tuple[str, ...] | None = None
    #: Why a command that takes refuses, where this code cannot read the
    #: topology in full (DEC-061 point 9), or None.
    refusal: str | None = None
    #: Why ``login`` could not be resolved, where it could not (#3162).
    login_cause: str | None = None
    #: A clone under a credential that names no user's account, which takes no
    #: part in instance ownership on issues of work: it claims and releases
    #: nothing, and the clash guard reads the owner for it (DEC-076 point 4).
    reads_only: bool = False
    #: A clone that only reads, holds no instance id or seat, and lies in a
    #: project with no topology: it says nothing of instance ownership, which
    #: the project may not use, and only its clash guard acts.
    quiet: bool = False
    #: Where owner summaries live, as the topology records it, or None where it
    #: records none and pkit writes no summary (DEC-086 point 2).
    summary: str | None = None
    #: The topology's seats, in its order, where the clone holds one of them.
    seats: tuple[topology.Seat, ...] = ()
    #: What decides a claim's lapse, read once in the run, or None where the
    #: fold judges no lapse (DEC-059 point 9).
    lapse: claim_lapse.Reading | None = None

    @property
    def files_unowned(self) -> bool:
        """A planner files with no owner, so its work enters the shared pool
        (DEC-059 point 7). Every other seat owns what it files, save what a lead
        leaves to its workers (:attr:`files_for_workers`)."""
        return self.seat is not None and self.seat.role == PLANNER

    @property
    def files_for_workers(self) -> bool:
        """A lead files with no owner the work it leaves to its workers, so the
        work becomes ready for them, and owns what it files for itself to build
        (DEC-081 point 3). Which is which is the lead's to say at each filing."""
        return self.seat is not None and self.seat.role == LEAD

    def named(self) -> str:
        """How a line names this clone: its instance, and its seat where it holds one."""
        if self.reads_only and self.seat is None:
            return "a clone under a credential that names no user's account"
        if self.seat is None:
            return f"instance {self.instance}"
        return f"seat {self.seat.name}, instance {self.instance}"


@dataclass(frozen=True)
class Result:
    """What a claim or a release did, and the line its caller prints.

    ``winner`` is the instance that holds the issue once the step is over, where
    one does. ``notes`` are further lines, such as a mirror that could not be
    written."""

    outcome: str
    line: str
    winner: int | None = None
    notes: tuple[str, ...] = ()

    @property
    def warning(self) -> bool:
        return self.outcome in WARNINGS


@dataclass(frozen=True)
class Guard:
    """What the clash guard decided, and the line its caller prints, if any.
    ``notes`` are further lines, such as an owner summary it mended."""

    outcome: str
    line: str = ""
    notes: tuple[str, ...] = ()

    @property
    def refused(self) -> bool:
        return self.outcome in (REFUSED, FAILED)

    @property
    def bypassed(self) -> bool:
        return self.outcome == BYPASSED


@dataclass(frozen=True)
class Unreleasable:
    """An owner this clone cannot release (:func:`cannot_release`): ``why``
    names it, as a clause a refusal carries, and ``remedy`` says what lets the
    command go on."""

    why: str
    remedy: str


def say(result: Result) -> None:
    """Print a result: its line on standard output, or on standard error where
    it is a warning, and each note on standard error. A quiet clone's result
    has no line, and prints none."""
    if result.line:
        print(result.line, file=sys.stderr if result.warning else sys.stdout)
    for note in result.notes:
        print(note, file=sys.stderr)


def say_guard(decision: Guard) -> None:
    """Print the guard's line: a refusal on standard error, a bypass as a warning
    on standard error, a dry run's on standard output, and nothing on a pass.
    Each note goes to standard error."""
    for note in decision.notes:
        print(note, file=sys.stderr)
    if not decision.line:
        return
    stream = sys.stdout if decision.line.startswith("[dry-run]") else sys.stderr
    print(decision.line, file=stream)


class Unconfirmed(Exception):
    """This clone's seat could not be confirmed on its state issue, so a command
    that acts as an instance refuses before it writes (DEC-059 point 6). The
    message says why, and what to run, as a clause a refusal carries."""


def say_unconfirmed(verb: str, issue_number: int | None, exc: Unconfirmed) -> int:
    """Print the refusal of ``verb`` on ``issue_number`` for an unconfirmed seat,
    on standard error, and return the exit code 1."""
    target = f" #{issue_number}" if issue_number is not None else ""
    print(f"[refused] {verb}{target}: {exc} Nothing was written.", file=sys.stderr)
    return 1


def this_clone(
    capability_root: Path,
    login: str | None,
    config: dict | None = None,
    *,
    dry_run: bool = False,
    login_cause: str | None = None,
    credential: Credential | None = None,
) -> Clone | None:
    """This clone, or ``None`` when it takes no part in instance ownership.

    ``None`` is the no-op: the caller does nothing more than it did before
    instance ownership existed. A clone that took no seat and set no instance id
    reads nothing more. In a project with a topology, the clone takes part only
    while it holds a seat, confirmed on the seat's state issue, and its number is
    the seat's (DEC-059 point 6). Otherwise an instance id must be set, and the
    substrate selector is read only then. Raises :class:`Unconfirmed` where the
    clone took a seat and the seat cannot be confirmed; ``dry_run`` releases no
    retired seat (:func:`confirm_seat`). ``login_cause`` is why ``login`` could
    not be resolved, where it could not (#3162).

    ``credential`` is what the identity was resolved under. Where it names no
    user's account, the clone only reads, whatever id it holds, and under an
    unresolved identity a clone that holds an id or took a seat raises
    :class:`Unconfirmed` (DEC-076 point 4, :func:`no_user_clone`)."""
    if credential is not None and not credential.names_user:
        return no_user_clone(
            capability_root,
            login,
            config or {},
            credential,
            dry_run=dry_run,
            login_cause=login_cause,
        )
    if read_instance_id(capability_root) is None and read_seat_hint(capability_root) is None:
        return None
    reading = read_topology(
        capability_root, config or {}, login=login, login_cause=login_cause, dry_run=dry_run
    )
    if reading is not None:
        clone = seat_clone(reading, capability_root, login)
        if clone is not None and clone.summary is not None and not dry_run:
            retry_summaries(clone, config or {})
        return clone
    return numbered_clone(capability_root, login, login_cause)


def no_user_clone(
    capability_root: Path,
    login: str | None,
    config: dict,
    credential: Credential,
    *,
    dry_run: bool = False,
    login_cause: str | None = None,
) -> Clone:
    """This clone under a credential that names no user's account (DEC-076
    points 4 and 6): one that only reads, whatever id it holds.

    Under an unresolved identity, a clone that holds an instance id, or took a
    seat, raises :class:`Unconfirmed`: it means to claim what it acts on, and
    whether its claim would count cannot be told until GitHub answers. In a
    project with a topology, a seat the clone took is confirmed as any is, and
    only a planner's seat stands; the clone that only reads carries each seat's
    holder, so the clash guard judges claims as a seat's clone does."""
    holds = read_instance_id(capability_root) is not None
    hint = read_seat_hint(capability_root)
    if credential.unresolved and (holds or hint is not None):
        what = "took a seat" if hint is not None else "holds an instance id"
        raise Unconfirmed(
            f"{format_unresolved(login_cause)}, and this clone {what}. Under an unresolved "
            "identity a clone that means to claim acts as no instance, since whether its "
            "claim would count cannot be told; run this again once GitHub answers "
            "(DEC-076 point 4)."
        )
    reading = read_topology(
        capability_root, config, login=login, login_cause=login_cause, dry_run=dry_run
    )
    if reading is not None and reading.seat is not None:
        if reading.seat.role != PLANNER:
            raise Unconfirmed(
                f"this clone holds the seat {reading.seat.name}, a {reading.seat.role}'s, and "
                "a clone under a credential that names no user's account holds no seat that "
                "builds, since none of its claims on a Task would count (DEC-076 point 6). "
                "Release the seat (`pkit pm release-seat`)."
            )
        clone = seat_clone(reading, capability_root, login)
        if clone is not None:
            return clone
    substrate = ownership.resolve_substrate(_read_settings(capability_root))
    return Clone(
        NO_INSTANCE,
        substrate,
        None,
        capability_root,
        holders=reading.holders if reading is not None else None,
        pools=reading.pools if reading is not None else None,
        refusal=reading.refusal if reading is not None else None,
        login_cause=login_cause,
        reads_only=True,
        lapse=reading.lapse if reading is not None else None,
        quiet=reading is None and not holds and hint is None,
    )


def seat_clone(reading: Topology, capability_root: Path, login: str | None) -> Clone | None:
    """This clone in a project with a topology, from the run's ``reading`` of it:
    the seat it holds, numbered by its place, or ``None`` where it holds none
    (DEC-059 point 6)."""
    key = read_clone_key(capability_root) if reading.seat is not None else None
    if reading.seat is None or key is None:
        return None
    return Clone(
        reading.seat.number,
        "comment",
        login,
        capability_root,
        seat=reading.seat,
        key=key,
        holders=reading.holders,
        pools=reading.pools,
        refusal=reading.refusal,
        summary=reading.summary,
        seats=reading.seats,
        lapse=reading.lapse,
    )


def numbered_clone(
    capability_root: Path, login: str | None, login_cause: str | None = None
) -> Clone | None:
    """This clone in a project with no topology: the instance number typed into
    it, or ``None`` where none is (DEC-035). The substrate selector is read only
    where a number is typed. ``login_cause`` is why ``login`` could not be
    resolved, where it could not (#3162)."""
    instance = read_instance_id(capability_root)
    if instance is None:
        return None
    substrate = ownership.resolve_substrate(_read_settings(capability_root))
    return Clone(instance, substrate, login, capability_root, login_cause=login_cause)


def read_topology(
    capability_root: Path,
    config: dict,
    *,
    login: str | None = None,
    login_cause: str | None = None,
    dry_run: bool = False,
) -> Topology | None:
    """This run's reading of the project's topology, or ``None`` where the
    default branch declares none.

    The reading comes from one run's snapshot (``_lib/topology``, ADR-071 point
    1): this clone's seat, confirmed on its state issue by :func:`confirm_seat`,
    and each seat's holder, read from its state issue the first time a claim
    names the seat. The seat carries its scope in :attr:`Seat.scope`, which
    ``next-task`` narrows its pool by. Where the default branch cannot be read,
    a clone that took a seat cannot confirm it, and :class:`Unconfirmed` is
    raised (DEC-059 point 1). A clone that took none keeps the number typed into
    it, or acts as no instance where none is, with a note, since no topology was
    read to refuse it. ``login_cause`` is why ``login`` could not be resolved,
    where it could not (#3162).

    A note names the commit of the default branch the topology was read at,
    before the seat is confirmed, and once in a run: a command that another
    command runs repeats no commit the first named (DEC-059 point 1,
    ``topology.name_once``)."""
    try:
        snap = _snapshot(capability_root, config, login)
    except topology.Unresolved as exc:
        if read_seat_hint(capability_root) is not None:
            raise Unconfirmed(
                "this clone took a seat, and the topology could not be read from the default "
                f"branch to confirm it ({exc}). No clone acts as a seat without the default "
                "branch (DEC-059 point 1)."
            ) from exc
        acts = (
            "no instance"
            if read_instance_id(capability_root) is None
            else "the instance number typed into it"
        )
        print(
            f"[note] ownership: the topology could not be read from the default branch "
            f"({exc}), so this clone acts as {acts}.",
            file=sys.stderr,
        )
        return None
    if snap is None:
        return None
    where = topology.name_once(snap.topology)
    if where is not None:
        print(f"[note] ownership: this clone read the topology of {where}.", file=sys.stderr)
    seat = confirm_seat(snap, capability_root, dry_run=dry_run, login_cause=login_cause)
    return Topology(
        seat,
        SeatHolders(snap),
        pools=snap.topology.pools,
        refusal=topology.not_understood_refusal(snap.topology),
        summary=snap.topology.owner_summary,
        seat_issues={
            s.name: s.state_issue for s in snap.topology.seats if s.state_issue is not None
        },
        seats=snap.topology.seats,
        lapse=claim_lapse.Reading(
            capability_root, config, snap.topology.claim_lapse, _runner(config)
        ),
    )


def _snapshot(capability_root: Path, config: dict, login: str | None) -> topology.Snapshot | None:
    """This run's snapshot, each state-issue call through the gh helper (DEC-023)."""
    return topology.snapshot(
        capability_root,
        gh=state_issues.runner(config),
        account=login,
        key=read_clone_key(capability_root),
    )


def confirm_seat(
    snapshot: topology.Snapshot,
    capability_root: Path,
    *,
    dry_run: bool = False,
    login_cause: str | None = None,
) -> Seat | None:
    """This clone's seat, confirmed on the seat's state issue by the clone's key,
    with the scope the topology gives it (point 7), or ``None`` where the clone
    holds no seat (DEC-059 point 6).

    The one check every command that acts as an instance runs before it writes.
    The name of the seat the clone took is only a hint of where to look. With no
    hint, the clone holds no seat, and an instance number typed into it is not
    used, with a note. A seat retired while the clone holds it is released here,
    as its clone would release it, and the clone then holds no seat (point 5). A
    dry run says so and releases nothing. Raises :class:`Unconfirmed` where the
    seat is gone from the topology, its state issue cannot be read, or another
    clone, or none, holds it, and where the clone keeps no key, or pkit cannot
    tell its account, which ``login_cause`` says why (#3162)."""
    hint = read_seat_hint(capability_root)
    if hint is None:
        instance = read_instance_id(capability_root)
        if instance is not None:
            print(
                f"[note] ownership: the number {instance} typed into this clone is not used, "
                "since the default branch holds a topology: a clone takes part by taking a "
                "seat (`pkit pm take-seat`, DEC-059 point 6).",
                file=sys.stderr,
            )
        return None
    if not (snapshot.clone.account and snapshot.clone.key):
        lacks = format_unresolved(login_cause) if snapshot.clone.key else "it keeps no key"
        raise Unconfirmed(
            f"this clone took the seat {hint}, and {lacks}, so its seat cannot be "
            "confirmed on the seat's state issue."
        )
    state = snapshot.state(hint)
    if state is None:
        raise Unconfirmed(
            f"this clone took the seat {hint}, which the topology at "
            f"{snapshot.topology.where()} does not hold. Take a seat it holds (`pkit pm "
            "take-seat`), or stop acting as a seat (`pkit pm release-seat`)."
        )
    if state.state == topology.UNREAD:
        raise Unconfirmed(
            f"this clone's seat, {hint}, could not be confirmed, since {state.cause}. Run "
            "this again once its state issue can be read."
        )
    if not state.held_by(snapshot.clone):
        issue = f"#{state.seat.state_issue}"
        raise Unconfirmed(
            f"this clone no longer holds the seat {hint}: its state issue {issue} shows it "
            f"{state.said()}. Take a seat again (`pkit pm take-seat`), or stop acting as "
            "a seat (`pkit pm release-seat`)."
        )
    if state.seat.retired:
        _release_retired(snapshot, state, capability_root, dry_run=dry_run)
        return None
    seat = state.seat
    return Seat(seat.name, seat.number, seat.role, seat.scope, seat.pools)


def _release_retired(
    snapshot: topology.Snapshot,
    state: topology.SeatState,
    capability_root: Path,
    *,
    dry_run: bool,
) -> None:
    """Release the retired seat this clone holds, as its clone would (DEC-059
    point 5), and forget it once it is free of this clone."""
    seat = state.seat
    if dry_run:
        print(
            f"[dry-run] ownership: the seat {seat.name} is retired, so this clone's next "
            "command releases it. This run acts as no instance.",
            file=sys.stderr,
        )
        return
    assert seat.state_issue is not None  # a seat that is held names its state issue
    released = state_issues.release(
        seat.state_issue, topology.SEAT_KIND, seat.name, snapshot.clone, snapshot.run
    )
    after = snapshot.learn(seat, released.read)
    # Forgotten only where a read shows the seat free of this clone: a read that
    # failed leaves the seat unread, which is no sign that the release landed.
    freed = after.state == topology.FREE or (
        after.state == topology.HELD and not after.held_by(snapshot.clone)
    )
    if released.outcome == state_issues.RELEASED or freed:
        clear_seat_hint(capability_root)
        clear_at(snapshot, seat.name, capability_root, take=False)
        print(
            f"[note] ownership: the seat {seat.name} is retired, so this clone released it "
            f"on #{seat.state_issue}, and acts as no instance. Each claim it made as that "
            "seat stops counting.",
            file=sys.stderr,
        )
        return
    print(
        f"[warn] ownership: the seat {seat.name} is retired, and its release on "
        f"#{seat.state_issue} failed ({released.cause or released.outcome}). This run acts "
        "as no instance, and the next command tries again.",
        file=sys.stderr,
    )


class SeatHolders(Mapping[str, ownership.Holder]):
    """Each seat's holder, as the ownership fold takes it from its caller
    (ADR-041 point 7). A seat's state issue is read the first time a claim names
    the seat, and the run keeps what it read (ADR-071 point 8). A seat the
    topology does not hold is missing, so a claim naming it cannot be judged."""

    def __init__(self, snapshot: topology.Snapshot) -> None:
        self._snapshot = snapshot

    def __getitem__(self, name: str) -> ownership.Holder:
        state = self._snapshot.state(name)
        if state is None:
            raise KeyError(name)
        return holder_of(state)

    def __iter__(self) -> Iterator[str]:
        return iter(seat.name for seat in self._snapshot.topology.seats)

    def __len__(self) -> int:
        return len(self._snapshot.topology.seats)


def holder_of(state: topology.SeatState) -> ownership.Holder:
    """A seat's state as the ownership fold reads it: held by a clone, by its
    account, its key and its take of the seat, free, or unread."""
    if state.state == topology.HELD and state.holder is not None:
        fold = state.read.fold if state.read is not None else None
        return ownership.Holder(
            ownership.SEAT_HELD,
            state.holder.account,
            state.holder.clone,
            fold.take if fold is not None else None,
        )
    if state.state == topology.FREE:
        return ownership.Holder(ownership.SEAT_FREE)
    return ownership.Holder(ownership.SEAT_UNREAD)


def _read_settings(capability_root: Path) -> dict[str, Any] | None:
    """The adopter's ``instance-ownership.yaml``, or ``None`` when it is absent
    or cannot be read, which the selector reads as the default."""
    path = capability_root / SETTINGS_RELATIVE
    if not path.is_file():
        return None
    try:
        data = YAML(typ="safe").load(path.read_text(encoding="utf-8"))
    except (OSError, YAMLError):
        return None
    return data if isinstance(data, dict) else None


# ---- the plan lines a dry run and a summary print ----------------------


def claim_plan(
    clone: Clone, assignee: str | None = None, *, filing: bool = False, for_workers: bool = False
) -> str:
    """What a claim will do, for a pre-flight summary. ``assignee`` is the
    account an issue being filed is assigned to, where it is known, and
    ``filing`` says the claim is the one at filing. ``for_workers`` says a
    lead's seat files the issue for its workers (DEC-081 point 3). Where pkit
    cannot tell this clone's account, :func:`claim` claims nothing, and the plan
    says why (#3162)."""
    if filing and clone.files_unowned:
        return (
            f"not claimed: {clone.named()} is a planner's seat, which files with no owner, "
            "so the issue enters the shared pool"
        )
    if filing and for_workers and clone.files_for_workers:
        return (
            f"not claimed: {clone.named()} is a lead's seat, which files with no owner the work "
            "it leaves to its workers, so the issue becomes ready for them"
        )
    if clone.reads_only:
        return f"not claimed: {_reads_only_clause()}"
    if not clone.login:
        return f"not claimed: {format_unresolved(clone.login_cause)}"
    if assignee is not None and assignee != clone.login:
        return (
            f"not claimed: assigned to @{assignee}, not to this clone's account ({clone.named()})"
        )
    return f"claimed for {clone.named()} ({clone.substrate} substrate)"


def claims_at_filing(clone: Clone, assignee: str | None, *, for_workers: bool = False) -> bool:
    """Whether ``create-issue`` claims what it files: for this clone's own
    account, not from a planner's seat, and not what a lead's seat files for its
    workers (DEC-035 points 3 and 5, DEC-059 point 7, DEC-081 point 3)."""
    if for_workers and clone.files_for_workers:
        return False
    return assignee == clone.login and not clone.files_unowned and not clone.reads_only


def for_workers_refusal(clone: Clone | None) -> str | None:
    """Why this clone may not file for its workers, or None where it may: only a
    lead's seat leaves work to its workers so, and a planner's seat files all its
    work with no owner already (DEC-059 point 7, DEC-081 point 3)."""
    if clone is not None and (clone.files_for_workers or clone.files_unowned):
        return None
    if clone is None or clone.seat is None:
        held = "this clone holds no seat of a topology"
    else:
        held = f"{clone.named()} is a {clone.seat.role}'s seat"
    return (
        f"--for-workers files with no owner the work a lead's seat leaves to its workers, "
        f"and {held}"
    )


def release_plan(clone: Clone, *, when: str = "on close") -> str:
    """What a release will do, for a pre-flight summary. ``when`` says what
    releases: the close, or the move back from In Progress (DEC-006)."""
    if clone.reads_only:
        return f"not released: {_reads_only_clause()}"
    return f"released {when} (this clone is {clone.named()}, {clone.substrate} substrate)"


# ---- claim ------------------------------------------------------------------


def claim(issue_number: int, clone: Clone, config: dict, *, run: Run | None = None) -> Result:
    """Claim ``issue_number`` for this clone, unless an instance owns it.

    Reads the issue, writes the claim where no instance owns it, reads it again
    and backs off where a lower-numbered instance claimed in the same instant.
    In ``comment`` mode it also writes the claim where this clone owns the issue
    by its label alone, before the label is removed. It then regenerates the
    owner mirror. Never raises on a ``gh`` failure: the result says what
    happened."""
    gh = run or _runner(config)
    n = issue_number
    if clone.reads_only:
        why = _reads_only_clause()
        line = "" if clone.quiet else f"[note] ownership: #{n} is not claimed: {why}."
        return Result(NOT_CLAIMED, line)
    if not clone.login:
        cannot_tell = format_unresolved(clone.login_cause)
        return Result(NOT_CLAIMED, f"[note] ownership: #{n} is not claimed: {cannot_tell}.")
    issue, unread = _read(gh, n)
    if issue is None:
        return Result(FAILED, f"[warn] ownership: {unread}, so it is not claimed.")
    assignees = _assignees(issue)
    if clone.login not in assignees:
        who = ", ".join(f"@{a}" for a in assignees) or "nobody"
        return Result(
            NOT_CLAIMED,
            f"[note] ownership: #{n} is not claimed: it is assigned to {who}, not to "
            f"@{clone.login}, this clone's account.",
        )
    before = _resolve(issue, clone.login, clone)
    if before.claimants and clone.instance not in before.owners:
        first = min(before.claimants)
        return Result(
            ELSEWHERE,
            f"[note] ownership: #{n} is owned by {_owner(before, first)}, so this clone, "
            f"{clone.named()}, did not claim it.",
            winner=first,
            notes=tuple(_mend(gh, n, issue, clone, before)),
        )
    held = before.owners == frozenset({clone.instance})
    # In comment mode, an issue whose lowest owner is this clone's label alone
    # has no other marker, and the strip below removes that label: the claim is
    # written on the comment log first, and the issue is read again (ADR-041
    # point 2).
    by_label = (
        clone.substrate == "comment"
        and before.substrate == "label"
        and before.winner == clone.instance
    )
    if not before.claimants or by_label:
        failure = _write_claim(gh, n, clone)
        if failure is not None:
            return Result(FAILED, f"[warn] ownership: the claim on #{n} failed: {failure}")
        issue, _unread = _read(gh, n)
        if issue is None:
            return Result(
                FAILED,
                f"[warn] ownership: #{n} was claimed for {clone.named()}, but the "
                "re-read that checks for a same-instant claim failed. Run this again.",
            )
    notes = _strip_residual_labels(gh, n, issue, clone)
    after = _resolve(issue, clone.login, clone)
    if clone.instance not in after.owners:
        return Result(
            FAILED,
            f"[warn] ownership: the claim on #{n} for {clone.named()} did not show "
            "when the issue was read again.",
            winner=after.winner,
        )
    # An unjudged claim of a lower number may be the winner: the claim path
    # treats it as one that counts (ADR-041 point 5).
    winner = min(after.claimants)
    if winner != clone.instance:
        return _back_off(gh, n, clone, after, winner, notes)
    notes.extend(_record_owner(gh, n, clone, issue, clone.login))
    if held:
        line = f"[ok] ownership: #{n} is already owned by this clone, {clone.named()}."
        return Result(HELD, line, winner=clone.instance, notes=tuple(notes))
    contested = len(after.claimants) > 1
    line = f"[ok] ownership: #{n} claimed for {clone.named()} ({clone.substrate} substrate)" + (
        ", ahead of a higher instance that claimed in the same instant." if contested else "."
    )
    return Result(CLAIMED, line, winner=clone.instance, notes=tuple(notes))


def _write_claim(gh: Run, n: int, clone: Clone) -> str | None:
    """Write this clone's claim on the selected substrate; the failure, or None.
    In a project with a topology the claim names the seat, its number and the
    clone's key (DEC-059 point 9)."""
    if clone.substrate == "label":
        proc = gh(ownership.instance_label_args(issue_number=n, instance=clone.instance))
        if _ok(proc):
            return None
        # DEC-035 point 2: the label is created on first use. One retry, after.
        create = gh(ownership.instance_label_create_args(instance=clone.instance))
        if not _ok(create):
            return f"{_said(proc)}, and creating the label failed: {_said(create)}"
        proc = gh(ownership.instance_label_args(issue_number=n, instance=clone.instance))
        return None if _ok(proc) else _said(proc)
    seat = clone.seat
    proc = gh(
        ownership.ownership_event_comment_args(
            issue_number=n,
            versions=_versions(clone),
            event="claim",
            instance=clone.instance,
            seat=seat.name if seat is not None else None,
            seat_number=seat.number if seat is not None else None,
            clone=clone.key if seat is not None else None,
        )
    )
    return None if _ok(proc) else _said(proc)


def _back_off(
    gh: Run,
    n: int,
    clone: Clone,
    after: ownership.OwnershipResolution,
    winner: int,
    notes: list[str],
) -> Result:
    """Abandon this clone's claim: a lower instance claimed in the same instant
    and wins (DEC-035 point 6). A claim the seam read from a label, in either
    mode, is withdrawn by removing that label."""
    if clone.substrate == "label" or after.substrate == "label":
        proc = gh(
            ownership.instance_label_args(issue_number=n, instance=clone.instance, remove=True)
        )
    else:
        proc = gh(
            ownership.ownership_event_comment_args(
                issue_number=n,
                versions=_versions(clone),
                event="abandon",
                instance=clone.instance,
                **ownership.end_fields(after, clone.instance),
            )
        )
    rival = _owner(after, winner)
    if not _ok(proc):
        return Result(
            FAILED,
            f"[warn] ownership: {rival} claimed #{n} in the same instant and wins, "
            f"but this clone, {clone.named()}, could not withdraw its own claim: "
            f"{_said(proc)}",
            winner=winner,
            notes=tuple(notes),
        )
    issue, _unread = _read(gh, n)
    if issue is not None:
        notes.extend(_record_owner(gh, n, clone, issue, clone.login))
    elif clone.summary is not None:
        notes.extend(_listed(clone, n, "it could not be read again after the abandon"))
    return Result(
        LOST,
        f"[warn] ownership: {rival} claimed #{n} in the same instant, and the "
        f"lowest instance wins: this clone, {clone.named()}, withdrew its claim.",
        winner=winner,
        notes=tuple(notes),
    )


# ---- the clash guard (DEC-035 point 6) ------------------------------------------


def guard(
    issue_number: int,
    clone: Clone,
    config: dict,
    *,
    verb: str,
    flag: str,
    bypass: str | None,
    dry_run: bool = False,
    run: Run | None = None,
) -> Guard:
    """Refuse ``verb`` on an issue another instance owns, unless ``bypass``
    gives a reason (DEC-035 point 6, DEC-014's ``bypassable-with-audit``).

    The owner is read through the seam's fold. An issue no claim holds, or one
    this clone holds, passes. In a project with a topology a claim that does not
    count is no claim, and a claim the fold cannot judge refuses as one that
    counts (ADR-041 point 5). An issue that cannot be read, or whose comment log
    cannot be read whole, refuses as such a claim does, since whose it is cannot
    be told. A bypass posts its audit comment before the command writes, once
    however many commands of one act post it, and a dry run posts none. ``flag``
    is the command's spelling of the bypass (DEC-046).
    Where pkit cannot tell this clone's account, an instance of this clone's
    number may be its own, and the refusal says pkit cannot tell, and why
    (#3162); the audit comment a bypass posts is worded as before."""
    gh = run or _runner(config)
    n = issue_number
    issue, unread = _read(gh, n)
    cannot_tell = ""
    mended: tuple[str, ...] = ()
    if issue is None:
        why = f"{unread}, so whose it is cannot be told"
    else:
        found = _other_owner(issue, clone)
        if found is None:
            return Guard(PASSED, notes=() if dry_run else _renew_when_due(gh, n, issue, clone))
        resolution, first, account = found
        # Another seat's claim holds the issue: a summary that does not name it
        # is mended, from this fold (DEC-086 point 5). A dry run writes nothing.
        mended = () if dry_run else tuple(_mend(gh, n, issue, clone, resolution))
        whose = f" of @{account}" if account and account != clone.login else ""
        why = f"#{n} is owned by {_owner(resolution, first)}{whose}"
        if whose and not clone.login and first == clone.instance:
            cannot_tell = f", and {format_unresolved(clone.login_cause)}"
    me = clone.named()
    reason = (bypass or "").strip()
    notes = mended
    if not reason:
        return Guard(
            REFUSED,
            f"[refused] {verb} #{n}: {why}{cannot_tell}, and this clone is {me}. The clash "
            "guard refuses an ordinary command on another instance's issue (DEC-035 point 6). "
            f'Leave it to its owner, or pass {flag} "<reason>" to act anyway: the reason is '
            "posted on the issue as an audit comment.",
            notes,
        )
    if dry_run:
        return Guard(
            BYPASSED, f"[dry-run] ownership: {why}; {flag} would post an audit comment first."
        )
    key = audit.audit_key(GUARD_AUDIT_WRITER, str(n), why, me, reason)
    body = (
        f"{audit.render_audit_comment(clone.capability_root, reason)}\n\n"
        f"The clash guard was bypassed: {why}, and this clone, {me}, acted on it "
        f"(DEC-035 point 6).\n\n{key}"
    )
    if not post_audit_once("issue", n, key, body, config, run=lambda args, _c, **_k: gh(args)):
        return Guard(
            FAILED,
            f"[refused] {verb} #{n}: {why}, and the audit comment {flag} posts could not "
            "be written, so nothing was done.",
            notes,
        )
    return Guard(
        BYPASSED,
        f"[warn] ownership: {why}, and {flag} let this clone, {me}, act on it. "
        "The reason is on the issue.",
        notes,
    )


def _renew_when_due(gh: Run, n: int, issue: dict, clone: Clone) -> tuple[str, ...]:
    """Renew this clone's claim on ``issue``, a Task In Progress its claim
    holds, where the claim's last renewal is older than a part of the limit, as
    a command that acts as the Task's owner does (DEC-059 point 9). The line of
    a renewal posted or failed, or none."""
    seat, lapse = clone.seat, clone.lapse
    if seat is None or lapse is None or clone.key is None or clone.login is None:
        return ()
    decided = claim_renewal.decide(
        _resolve(issue, clone.login, clone), clone.instance, n, only_when_due=True
    )
    if decided.outcome != claim_renewal.RENEW:
        return ()
    posted = claim_renewal.post(
        gh,
        n,
        instance=clone.instance,
        seat=seat.name,
        seat_number=seat.number,
        key=clone.key,
        limit=lapse.limit,
        versions=_versions(clone),
    )
    return (posted.line,)


def _other_owner(
    issue: dict, clone: Clone
) -> tuple[ownership.OwnershipResolution, int, str | None] | None:
    """The claim that holds ``issue`` where it is not this clone's, as the clash
    guard folds it: the fold, the instance whose claim wins and the account whose
    markers were folded. None where no claim holds the issue, or this clone's does."""
    assignees = _assignees(issue)
    account = clone.login if clone.login in assignees else (assignees[0] if assignees else None)
    resolution = _resolve(issue, account, clone)
    if not resolution.claimants:
        return None
    first = min(resolution.claimants)
    if account == clone.login and first == clone.instance and first in resolution.owners:
        return None
    return resolution, first, account


# ---- the merge of an issue another instance owns (DEC-093 point 1) --------------

#: The writer named in the key of the merge comment.
MERGE_COMMENT_WRITER = "landed-from-another-clone"


@dataclass(frozen=True)
class Elsewhere:
    """Whose an issue a merge lands is, where it is not this clone's: ``owner`` names
    the other instance, as a line names it, or is empty where no other instance owns
    the issue; ``unread`` says why whose it is could not be told, or is empty."""

    owner: str = ""
    unread: str = ""


def owned_elsewhere(
    issue_number: int, clone: Clone, config: dict, *, run: Run | None = None
) -> Elsewhere:
    """Whether another instance owns ``issue_number``, folded as the clash guard
    folds it, read before a merge that lands it. The clash guard does not refuse the
    merge (DEC-093 point 1), so the merge comment says who landed it instead
    (:func:`merge_comment`). Writes nothing."""
    gh = run or _runner(config)
    issue, unread = _read(gh, issue_number)
    if issue is None:
        return Elsewhere(unread=unread)
    found = _other_owner(issue, clone)
    if found is None:
        return Elsewhere()
    resolution, first, account = found
    whose = f" of @{account}" if account and account != clone.login else ""
    return Elsewhere(owner=f"{_owner(resolution, first)}{whose}")


def landed_from(clone: Clone) -> str:
    """How the merge comment names the clone that landed the merge: the seat it
    holds, or that it holds none, and never a path on its machine (DEC-093 point 1)."""
    if clone.seat is not None:
        return f"a clone that holds seat {clone.seat.name}"
    return "a clone that holds no seat"


def merge_comment(issue_number: int, pr_number: int, owner: str, clone: Clone) -> tuple[str, str]:
    """The comment a merge of ``pr_number`` posts on ``issue_number``, which
    ``owner`` owns, and its key: it names the clone that landed it, since the clash
    guard did not refuse the merge (DEC-093 point 1). The key makes a run that
    completes the merge post it once."""
    key = audit.audit_key(MERGE_COMMENT_WRITER, str(issue_number), str(pr_number))
    body = (
        f"[merge] PR #{pr_number} merged for #{issue_number}, which {owner} owns, from "
        f"{landed_from(clone)}. The person's authorisation decides a merge, so the "
        "clash guard does not refuse it on another instance's issue "
        "([project-management:DEC-093-landing-anywhere-without-ci] point 1).\n\n"
        f"{key}"
    )
    return key, body


def post_merge_comment(
    issue_number: int,
    pr_number: int,
    owner: str,
    clone: Clone,
    config: dict,
    *,
    run: Run | None = None,
) -> bool:
    """Post :func:`merge_comment` on the issue, once however many runs complete the
    merge. False where it could not be posted."""
    gh = run or _runner(config)
    key, body = merge_comment(issue_number, pr_number, owner, clone)
    return post_audit_once(
        "issue",
        issue_number,
        key,
        body,
        config,
        run=lambda args, _c, **_k: gh(args),
        present_note=f"[ok] ownership: the merge comment is on #{issue_number} already.",
        posted_note=f"[ok] ownership: the merge comment on #{issue_number} names who landed it.",
    )


# ---- the owner, as the shared pool reads it (DEC-059 point 7) ------------------


def read_owner(
    issue_number: int,
    clone: Clone,
    config: dict,
    *,
    run: Run | None = None,
    mend: bool = False,
) -> ownership.OwnershipResolution | None:
    """The issue's owners, folded by the seam as the clash guard folds them:
    the markers of this clone's account where it is an assignee, else of the
    first assignee. None where the issue, or its whole comment log, could not be
    read. Writes nothing, save, where ``mend`` says and summaries are kept, the
    summary of an issue whose winning claim is another seat's and that the
    summary does not name, as a take's check mends it (DEC-086 point 5)."""
    gh = run or _runner(config)
    issue, _unread = _read(gh, issue_number)
    if issue is None:
        return None
    assignees = _assignees(issue)
    account = clone.login if clone.login in assignees else (assignees[0] if assignees else None)
    resolution = _resolve(issue, account, clone)
    if mend and resolution.winner not in (None, clone.instance):
        for note in _mend(gh, issue_number, issue, clone, resolution):
            print(note, file=sys.stderr)
    return resolution


def owner_named(resolution: ownership.OwnershipResolution, instance: int) -> str:
    """How a line names the owner ``instance`` of a folded issue: its seat, where
    its claim names one, and why its claim could not be judged, where it could not."""
    return _owner(resolution, instance)


# ---- release ----------------------------------------------------------------


def release(
    issue_number: int,
    clone: Clone,
    config: dict,
    *,
    run: Run | None = None,
    happened: str = "closed",
) -> Result:
    """Release every owner of ``issue_number`` as it closes (DEC-035 point 4), or
    as a person moves it back from In Progress (DEC-006). ``happened`` says which,
    in the warning a failed release prints: ``closed``, or ``moved back to
    backlog``.

    Posts a ``release`` event for each instance the comment log holds, where the
    log is this clone's account's, and removes each ``instance:N`` label. In a
    project with a topology the log's claims are judged against the seats'
    holders, as the claim and the guard judge them: a claim that counts, or one
    that cannot be judged, is released, and a void claim is no owner to release.
    In ``comment`` mode it then regenerates the owner mirror. A clone that only
    reads releases nothing (DEC-076 point 4)."""
    gh = run or _runner(config)
    n = issue_number
    if clone.reads_only:
        why = _reads_only_clause()
        line = "" if clone.quiet else f"[note] ownership: #{n} is not released: {why}."
        return Result(NOT_RELEASED, line)
    issue, unread = _read(gh, n)
    if issue is None:
        return Result(FAILED, f"[warn] ownership: {unread}, so it is not released.")
    assignees = _assignees(issue)
    account = clone.login if clone.login in assignees else (assignees[0] if assignees else None)
    folded = ownership.resolve_owner(
        comments=_comments(issue),
        labels=[],
        assignee_login=account,
        selector="comment",
        holders=clone.holders,
    )
    logged = folded.claimants
    labelled = ownership.resolve_owner(
        comments=[], labels=_labels(issue), assignee_login=account, selector="label"
    ).owners
    if not logged and not labelled:
        line = f"[ok] ownership: no instance owned #{n}, so there was nothing to release."
        notes = _mend(gh, n, issue, clone, folded) if clone.summary is not None else []
        return Result(NOTHING, line, notes=tuple(notes))
    # A comment marker counts only from its account (DEC-043 point 3), so a
    # release from another account would be ignored: it is not posted.
    kept = sorted(logged) if logged and account != clone.login else []
    versions = _versions(clone)
    # Each release names the seat, its number and the key of the claim it ends
    # (ADR-108 point 3); the fold still ends the claims of its number.
    writes = [
        ownership.ownership_event_comment_args(
            issue_number=n,
            versions=versions,
            event="release",
            instance=i,
            **ownership.end_fields(folded, i),
        )
        for i in ([] if kept else sorted(logged))
    ] + [
        ownership.instance_label_args(issue_number=n, instance=i, remove=True)
        for i in sorted(labelled)
    ]
    failures = [_said(proc) for proc in map(gh, writes) if not _ok(proc)]
    released = sorted((set() if kept else set(logged)) | set(labelled))
    notes: list[str] = []
    if clone.substrate == "comment" or clone.summary is not None:
        reread, _unread = _read(gh, n)
        if reread is not None:
            notes.extend(_record_owner(gh, n, clone, reread, account))
        elif clone.summary is not None:
            notes.extend(_listed(clone, n, "it could not be read again after the release"))
    if failures:
        return Result(
            FAILED,
            f"[warn] ownership: #{n} {happened}, but its owner could not all be released: "
            + "; ".join(failures),
            notes=tuple(notes),
        )
    if kept:
        owned = f"#{n} is owned by @{account}'s " + ", ".join(f"instance {i}" for i in kept)
        if clone.login:
            line = f"[note] ownership: {owned}, and only that account's clone can release it."
        else:
            # That account may be this clone's, which pkit cannot tell (#3162).
            line = (
                f"[note] ownership: {owned}, which only that account's clone can release, "
                f"and {format_unresolved(clone.login_cause)}."
            )
        return Result(NOT_RELEASED, line, notes=tuple(notes))
    instances = ", ".join(f"instance {i}" for i in sorted(set(released)))
    return Result(RELEASED, f"[ok] ownership: #{n} released ({instances}).", notes=tuple(notes))


def cannot_release(
    issue_number: int,
    clone: Clone | None,
    config: dict,
    *,
    capability_root: Path,
    login: str | None,
    run: Run | None = None,
) -> Unreleasable | None:
    """The owner of ``issue_number`` this clone cannot release, named, or None
    where it can release every owner, or the issue has none.

    A command that must leave the issue with no owner asks this before it
    writes, and refuses on an answer, so the issue never keeps a claim it was to
    lose: the move back from In Progress (DEC-006, DEC-035 point 4). Two owners
    are beyond this clone's :func:`release`. Every owner is, where this clone
    takes no part in instance ownership (``clone`` is None), since such a clone
    touches no marker (DEC-035 point 1). So is a claim on the comment log made
    under another account, since the fold trusts no other author (DEC-043 point
    3). An issue that cannot be read, or whose comment log cannot be read whole,
    refuses too, since whose it is cannot be told. ``login`` is the invoker's
    account, read where ``clone`` is None. Writes nothing."""
    gh = run or _runner(config)
    n = issue_number
    issue, unread = _read(gh, n)
    if issue is None:
        return Unreleasable(
            f"{unread}, so whose it is cannot be told",
            "run this again once the issue can be read",
        )
    assignees = _assignees(issue)
    me = clone.login if clone is not None else login
    account = me if me in assignees else (assignees[0] if assignees else None)
    whose = f" of @{account}" if account else ""
    if clone is not None and not clone.reads_only:
        logged = _logged(issue, account, clone.holders)
        if not logged.claimants or account == clone.login:
            return None
        # That account may be this clone's, which pkit cannot tell (#3162).
        cannot_tell = "" if clone.login else f", and {format_unresolved(clone.login_cause)}"
        return Unreleasable(
            f"#{n} is owned by {_named(logged)}{whose}, a claim on the comment log that only "
            f"a clone of @{account} can release (DEC-043 point 3){cannot_tell}",
            f"run this from a clone of @{account}, or once that account's clone released it",
        )
    owned = _owned_with_no_clone(issue, account, capability_root, config, login)
    if not owned:
        return None
    why = (
        "a clone under a credential that names no user's account takes no part in instance "
        "ownership, so it releases no claim (DEC-076 point 4)"
        if clone is not None
        else "this clone takes no part in instance ownership, so it releases no claim "
        "(DEC-035 point 1)"
    )
    return Unreleasable(
        f"#{n} is owned by {owned}{whose}, and {why}",
        "run this from the owner's clone, or once the owner released it",
    )


def _logged(
    issue: dict, account: str | None, holders: Mapping[str, ownership.Holder] | None
) -> ownership.OwnershipResolution:
    """The owners the issue's comment log holds for ``account``, judged against
    the seats' ``holders`` in a project with a topology, as :func:`release`
    reads them."""
    return ownership.resolve_owner(
        comments=_comments(issue),
        labels=[],
        assignee_login=account,
        selector="comment",
        holders=holders,
    )


def _named(resolution: ownership.OwnershipResolution) -> str:
    """Each claimant of a folded issue, as a line names it."""
    return ", ".join(_owner(resolution, i) for i in sorted(resolution.claimants))


def _owned_with_no_clone(
    issue: dict, account: str | None, capability_root: Path, config: dict, login: str | None
) -> str:
    """The owners of ``issue``, named, as a clone that takes no part in instance
    ownership finds them, or an empty string where it has none.

    A claim on the comment log, and an ``instance:N`` label, each make an
    owner. Where either is there, and the default branch declares a topology,
    the claims are judged against the seats' holders, as a clone with a seat
    judges them: a void claim is no owner, and neither is a label, which names
    no seat (ADR-041 point 7). A topology that cannot be read leaves every claim
    an owner."""
    logged = _logged(issue, account, None)
    labelled = ownership.resolve_owner(
        comments=[], labels=_labels(issue), assignee_login=account, selector="label"
    ).owners
    if not logged.claimants and not labelled:
        return ""
    try:
        snap = _snapshot(capability_root, config, login)
    except topology.Unresolved:
        snap = None
    if snap is not None:
        judged = _logged(issue, account, SeatHolders(snap))
        return _named(judged) if judged.claimants else ""
    owners = sorted(logged.claimants | labelled)
    return ", ".join(
        _owner(logged, i) if i in logged.claimants else f"instance {i}" for i in owners
    )


# ---- shared steps -------------------------------------------------------------


def _reads_only_clause() -> str:
    """Why a clone that only reads claims and releases nothing (DEC-076 point 4)."""
    return (
        "a clone under a credential that names no user's account takes no part in "
        "instance ownership, since none of its claims would count (DEC-076 point 4)"
    )


def _owner(resolution: ownership.OwnershipResolution, instance: int) -> str:
    """How a line names the owner ``instance``: its seat, where its claim names
    one, and why its claim could not be judged, where it could not."""
    judgement = resolution.judgement(instance)
    if judgement is None or not judgement.seat:
        name = f"instance {instance}"
    else:
        name = f"seat {judgement.seat}, instance {instance}"
    if judgement is not None and judgement.verdict == ownership.UNJUDGED:
        return f"{name}, whose claim could not be judged since {judgement.reason}"
    return name


def _strip_residual_labels(gh: Run, n: int, issue: dict, clone: Clone) -> list[str]:
    """In ``comment`` mode, remove any ``instance:N`` label the issue still
    carries from a label-mode past: it is residual, and the next ownership
    mutation removes it (ADR-041 point 2). A label is residual only beside a
    comment marker: with none, the label is the owner and stays. The warnings,
    if a removal failed."""
    if clone.substrate != "comment":
        return []
    if _resolve(issue, clone.login, clone).substrate != "comment":
        return []
    residual = ownership.resolve_owner(
        comments=[], labels=_labels(issue), assignee_login=None, selector="label"
    ).owners
    out = []
    for instance in sorted(residual):
        proc = gh(ownership.instance_label_args(issue_number=n, instance=instance, remove=True))
        if not _ok(proc):
            out.append(
                f"[warn] ownership: the residual label instance:{instance} on #{n} could not "
                f"be removed: {_said(proc)}"
            )
    return out


def _mirror(gh: Run, n: int, clone: Clone, issue: dict, account: str | None) -> list[str]:
    """In ``comment`` mode, regenerate the owner mirror in the issue body from
    the fold of ``account``'s markers, before the provenance footer, by full
    overwrite. Writes only when the body changes. The warnings, if the write
    failed: the mirror is derived, so a failed write loses nothing (ADR-041
    points 4 and 5)."""
    if clone.substrate != "comment":
        return []
    resolution = _resolve(issue, account, clone)
    seats = {j.instance: j.seat for j in resolution.judgements if j.seat}
    region = ownership.render_mirror_region(resolution, names=seats)
    current = str(issue.get("body") or "")
    # Above the footer, the region is overwritten where it stands and placed
    # once at the end where it is absent. The footer is stamped again after it.
    head = ownership.render_mirror_body(provenance.strip_footer(current), region)
    body = provenance.stamp(head, _versions(clone))
    if body == current:
        return []
    failure = _write_body(gh, n, body)
    if failure is None:
        return []
    return [
        f"[warn] ownership: the owner shown in #{n}'s description could not be updated: "
        f"{failure}. The comment log holds the owner."
    ]


# ---- the owner summary (DEC-086, ADR-108 points 4 to 6) ----------------------------

#: How many open issues the first listing of a clear reads, and the most any
#: listing asks for. A listing that comes back at its limit lists again with a
#: higher one (ADR-108 point 6).
CLEAR_LIMIT = state_issues.OPEN_LIMIT
CLEAR_LIMIT_MOST = 1_000_000


def _record_owner(gh: Run, n: int, clone: Clone, issue: dict, account: str | None) -> list[str]:
    """After a change of owner, write what the issue's comments now give: its
    owner summary where the topology records where summaries live, the owner
    mirror otherwise (ADR-108 point 4). ``issue`` is the read after the
    change."""
    if clone.summary is None:
        return _mirror(gh, n, clone, issue, account)
    return _write_summary(gh, n, issue, clone, _resolve(issue, account, clone), change=True)


def _mend(
    gh: Run, n: int, issue: dict, clone: Clone, resolution: ownership.OwnershipResolution
) -> list[str]:
    """Where another seat's claim holds the issue, the fold leaves no claim it
    cannot judge, and the summary does not name that seat, write the summary
    that names it (DEC-086 point 5). Nothing where summaries are not kept."""
    if clone.summary is None or resolution.unjudged or not resolution.owners:
        return []
    return _write_summary(gh, n, issue, clone, resolution, change=False)


def _write_summary(
    gh: Run,
    n: int,
    issue: dict,
    clone: Clone,
    resolution: ownership.OwnershipResolution,
    *,
    change: bool,
) -> list[str]:
    """Write the summary ``resolution`` gives: the winner's seat, or no owner.
    A fold that leaves a claim unjudged writes none, and, at a change of owner,
    lists the issue for this clone's next command (ADR-108 point 4). A write
    that fails is reported and listed, and fails nothing (point 5)."""
    assert clone.summary is not None
    if resolution.unjudged:
        if not change:
            return []
        return _listed(clone, n, "its log holds a claim pkit cannot judge")
    failure = put_summary(
        gh,
        n,
        issue,
        place=clone.summary,
        seats=tuple(clone.holders or ()),
        seat=winner_seat(resolution),
        versions=_versions(clone),
    )
    return [] if failure is None else _failed_summary(clone, n, failure)


def winner_seat(resolution: ownership.OwnershipResolution) -> str | None:
    """The seat of the claim that wins, the lowest among those that count, or
    None where none counts: what a summary names (ADR-108 point 4)."""
    winner = resolution.winner
    judged = resolution.judgement(winner) if winner is not None else None
    return judged.seat if judged is not None else None


def put_summary(
    gh: Run,
    n: int,
    issue: Mapping[str, Any],
    *,
    place: str,
    seats: tuple[str, ...],
    seat: str | None,
    versions: provenance.Versions,
) -> str | None:
    """Leave ``seat``, or no owner, as the summary of ``issue``, read as a
    listing's row or a read of one issue gives it, under ``place``; the
    failure, or None. Writes nothing where the summary already says so.

    Under a seat's label, each other seat's label is removed before its own is
    added (ADR-108 point 4). In the description, the block alone changes, and
    the description is read again once: a block a concurrent edit lost is
    written once more, and no third time."""
    labels = _labels(dict(issue))
    if place == ownership.SUMMARY_SEAT_LABEL:
        for argv in ownership.summary_label_writes(issue_number=n, labels=labels, seat=seat):
            proc = gh(argv)
            if not _ok(proc):
                return _said(proc)
        return None
    if place != ownership.SUMMARY_DESCRIPTION:
        return None
    body = str(issue.get("body") or "")
    new = _with_block(body, seat, versions)
    if new is None:
        return None
    failure = _write_body(gh, n, new)
    if failure is not None:
        return failure
    again = _read_body(gh, n)
    if again is None:
        return None
    newer = _with_block(again, seat, versions)
    return None if newer is None else _write_body(gh, n, newer)


def _with_block(body: str, seat: str | None, versions: provenance.Versions) -> str | None:
    """``body`` with its block naming ``seat``, or None where it already does."""
    head = provenance.strip_footer(body)
    placed = ownership.summary_body(head, seat)
    if placed == head:
        return None
    return provenance.stamp(placed, versions)


def _read_body(gh: Run, n: int) -> str | None:
    """The issue's description, read in one call, or None where it could not be."""
    proc = gh(["gh", "issue", "view", str(n), "--json", "body"])
    if not _ok(proc):
        return None
    try:
        data = json.loads(getattr(proc, "stdout", "") or "")
    except (TypeError, ValueError):
        return None
    return str(data.get("body") or "") if isinstance(data, dict) else None


def _refused_for_rights(failure: str) -> bool:
    """Whether GitHub refused a write for want of rights, which no retry mends."""
    return "HTTP 403" in failure or "Resource not accessible" in failure


def _failed_summary(clone: Clone, n: int, failure: str) -> list[str]:
    """Report a summary write that failed, and list it for this clone's next
    command, save one GitHub refuses for want of rights (ADR-108 point 5)."""
    if _refused_for_rights(failure):
        return [
            f"[warn] ownership: the owner summary of #{n} could not be written ({failure}): "
            f"GitHub refuses it for want of rights under `owner_summary: {clone.summary}`, "
            "so no retry mends it. The comments hold the owner."
        ]
    return _listed(clone, n, f"its write failed ({failure})")


def _listed(clone: Clone, n: int, why: str) -> list[str]:
    """List ``n`` for this clone's next command to write its summary, and say so."""
    head = f"[warn] ownership: the owner summary of #{n} is not written, since {why}"
    try:
        summary_retries.add(clone.capability_root, [summary_retries.Entry(n)])
    except (OSError, summary_retries.Unreadable) as exc:
        return [f"{head}, and it could not be listed for a retry ({exc}). The comments hold it."]
    return [f"{head}: this clone's next command writes it from the issue's comments."]


def retry_summaries(clone: Clone, config: dict, *, run: Run | None = None) -> None:
    """Retry each summary this clone's commands listed, before this command's
    own writes (ADR-108 point 5), and say what each retry did.

    A retry reads the issue as a command on one issue does, and writes what its
    comments say now. Where its fold leaves a claim unjudged, it writes nothing
    and keeps the entry, save for a take's clear, which clears the seat's
    summary all the same. An entry leaves once its write lands, once its issue
    is closed or gone, or, save a take's clear, once GitHub refuses it for want
    of rights."""
    assert clone.summary is not None
    root = clone.capability_root
    try:
        entries = summary_retries.read(root)
    except summary_retries.Unreadable as exc:
        print(
            f"[warn] ownership: {exc}, so no owner summary listed there is retried. Remove it "
            "once no command of this clone runs.",
            file=sys.stderr,
        )
        return
    if not entries:
        return
    gh = run or _runner(config)
    done: list[summary_retries.Entry] = []
    for entry in entries:
        finished, line = _retry(gh, entry, clone)
        if finished:
            done.append(entry)
        if line:
            print(line, file=sys.stderr)
    try:
        summary_retries.remove(root, done)
    except (OSError, summary_retries.Unreadable) as exc:
        print(
            f"[warn] ownership: the retried summaries could not be struck off ({exc}).",
            file=sys.stderr,
        )


#: The fields a retry reads of an issue, beside its log.
_RETRY_FIELDS = "state,assignees,labels,body"


def _retry(gh: Run, entry: summary_retries.Entry, clone: Clone) -> tuple[bool, str]:
    """Retry one entry: whether it leaves the list, and the line that says so."""
    assert clone.summary is not None
    n = entry.issue
    proc = gh(["gh", "issue", "view", str(n), "--json", _RETRY_FIELDS])
    if not _ok(proc):
        said = _said(proc)
        if "Could not resolve to an issue" in said or "HTTP 404" in said:
            return True, f"[note] ownership: #{n} is gone, so its owner summary is not retried."
        return (
            False,
            f"[warn] ownership: #{n} could not be read ({said}), so its owner summary waits.",
        )
    try:
        data = json.loads(getattr(proc, "stdout", "") or "")
    except (TypeError, ValueError):
        data = None
    if not isinstance(data, dict):
        return False, f"[warn] ownership: #{n} read as no JSON, so its owner summary waits."
    if str(data.get("state") or "").upper() == "CLOSED":
        return True, ""
    seats = tuple(clone.holders or ())
    versions = _versions(clone)
    if entry.clear is not None:
        summary = ownership.read_summary(
            labels=_labels(data), body=str(data.get("body") or ""), place=clone.summary, seats=seats
        )
        if not summary.names(entry.clear):
            return True, ""
        failure = clear_one(gh, n, data, place=clone.summary, seat=entry.clear, versions=versions)
        if failure is None:
            return True, f"[ok] ownership: the seat {entry.clear}'s summary is cleared from #{n}."
        return (
            False,
            f"[warn] ownership: the seat {entry.clear}'s summary on #{n} could not be cleared "
            f"({failure}).",
        )
    log = ownership.read_log(n, gh)
    if not log.complete:
        return (
            False,
            f"[warn] ownership: #{n}'s log could not be read whole ({log.cause}), so its "
            "owner summary waits.",
        )
    issue = {**data, "comments": list(log.comments)}
    assignees = _assignees(issue)
    account = clone.login if clone.login in assignees else (assignees[0] if assignees else None)
    resolution = _resolve(issue, account, clone)
    if resolution.unjudged:
        return False, (
            f"[warn] ownership: #{n}'s log holds a claim pkit cannot judge, so its owner "
            "summary waits."
        )
    failure = put_summary(
        gh,
        n,
        issue,
        place=clone.summary,
        seats=seats,
        seat=winner_seat(resolution),
        versions=versions,
    )
    if failure is None:
        return (
            True,
            f"[ok] ownership: the owner summary of #{n}, which an earlier command could not "
            "write, is written.",
        )
    if _refused_for_rights(failure):
        return True, _failed_summary(clone, n, failure)[0]
    return (
        False,
        f"[warn] ownership: the owner summary of #{n} could not be written ({failure}); the "
        "next command tries again.",
    )


def clears_pending(capability_root: Path) -> str | None:
    """Why a command that takes work refuses while a take's clear waits on the
    list, or a list that may hold one cannot be read; else None (DEC-086 point
    6, ADR-108 point 5)."""
    try:
        entries = summary_retries.read(capability_root)
    except summary_retries.Unreadable as exc:
        return (
            f"{exc}, and it may hold a seat's take's clear of its summaries, so this clone "
            "takes no work until it can be read (ADR-108 point 5)."
        )
    clears = [e for e in entries if e.take_clear]
    if not clears:
        return None
    issues = ", ".join(f"#{e.issue}" for e in clears)
    return (
        f"this clone's take of its seat has not cleared the seat's summary from {issues}, so it "
        "takes no work until each clear lands (DEC-086 point 6). This clone's next command "
        "tries them again."
    )


def clear_one(
    gh: Run,
    n: int,
    issue: Mapping[str, Any],
    *,
    place: str,
    seat: str,
    versions: provenance.Versions,
) -> str | None:
    """Clear ``seat``'s summary from ``issue``: its label, or the block, which
    then names no owner. The failure, or None."""
    if place == ownership.SUMMARY_SEAT_LABEL:
        proc = gh(ownership.seat_label_args(issue_number=n, seat=seat, remove=True))
        return None if _ok(proc) else _said(proc)
    return put_summary(gh, n, issue, place=place, seats=(), seat=None, versions=versions)


@dataclass(frozen=True)
class Cleared:
    """What a seat's clear did: the issues it cleared, those it could not, each
    with why, and why the open issues could not be listed, where they could not."""

    cleared: tuple[int, ...] = ()
    failed: tuple[tuple[int, str], ...] = ()
    unlisted: str | None = None


def clear_seat(
    seat: str,
    *,
    place: str,
    seats: tuple[str, ...],
    gh: Run,
    capability_root: Path,
    versions: provenance.Versions,
    take: bool,
) -> Cleared:
    """Clear ``seat``'s summary from every open issue that carries it, alone or
    doubled, found in the whole listing of open issues through the one read of
    issues, filtered here, never by GitHub's search (ADR-108 point 6). A listing
    that comes back at its limit lists again with a higher one. Each clear that
    fails is listed for this clone's next command: as a take's clear where
    ``take``, which holds back the clone's work until it lands."""
    rows, cause = open_rows(gh)
    if rows is None:
        return Cleared(unlisted=cause)
    cleared: list[int] = []
    failed: list[tuple[int, str]] = []
    for row in rows:
        number = row.get("number") if isinstance(row, dict) else None
        if not isinstance(number, int):
            continue
        summary = ownership.read_summary(
            labels=_labels(row), body=str(row.get("body") or ""), place=place, seats=seats
        )
        if not summary.names(seat):
            continue
        failure = clear_one(gh, number, row, place=place, seat=seat, versions=versions)
        if failure is None:
            cleared.append(number)
        else:
            failed.append((number, failure))
    if failed:
        entries = [summary_retries.Entry(n, seat if take else None) for n, _ in failed]
        try:
            summary_retries.add(capability_root, entries)
        except (OSError, summary_retries.Unreadable) as exc:
            failed = [
                (n, f"{why}, and it could not be listed for a retry ({exc})") for n, why in failed
            ]
    return Cleared(tuple(cleared), tuple(failed))


def open_rows(
    gh: Run, *, fields: str = "number,labels,body"
) -> tuple[list[dict] | None, str | None]:
    """Every open issue of work, with its labels and description, through the
    one read of issues; or None, and why. A listing that comes back at its
    limit lists again with a higher one, until one comes back short of it."""
    limit = CLEAR_LIMIT
    while True:
        try:
            listing = issue_list.list_issues(
                {},
                ["--state", "open", "--limit", str(limit)],
                fields=fields,
                gh_call=lambda argv, _config, **_kw: gh(argv),
            )
        except FileNotFoundError:
            return None, "`gh` is not on PATH"
        if listing.rows is None:
            said = listing.stderr.strip().splitlines()
            return None, f"the open issues could not be listed: {said[-1] if said else 'no list'}"
        if listing.returned < limit or limit >= CLEAR_LIMIT_MOST:
            return [row for row in listing.rows if isinstance(row, dict)], None
        limit *= 10


def clear_at(
    snapshot: topology.Snapshot, seat: str, capability_root: Path, *, take: bool
) -> Cleared | None:
    """Clear ``seat``'s summaries at its release, or at its take where
    ``take``, where the run's topology records where summaries live, and say
    what was cleared; None where it records none (DEC-086 point 6)."""
    place = snapshot.topology.owner_summary
    if place is None:
        return None
    cleared = clear_seat(
        seat,
        place=place,
        seats=tuple(s.name for s in snapshot.topology.seats),
        gh=snapshot.run.gh,
        capability_root=capability_root,
        versions=snapshot.run.versions,
        take=take,
    )
    say_cleared(seat, cleared, by="take" if take else "release")
    return cleared


@dataclass(frozen=True)
class Swept:
    """What the setup's sweep of the open issues did: the issues whose summary
    it wrote, how many already said what their comments give, and those it
    left, each with why."""

    written: tuple[int, ...] = ()
    unchanged: int = 0
    left: tuple[tuple[int, str], ...] = ()


def sweep(
    rows: Iterable[Mapping[str, Any]],
    *,
    gh: Run,
    place: str,
    holders: Mapping[str, ownership.Holder],
    versions: provenance.Versions,
) -> Swept:
    """Write or clear the summary of every open issue of work among ``rows``,
    each with its number, assignees, labels and description, from one fold of
    its whole log against ``holders``, the seats' holders (DEC-086
    Implications, ADR-108 point 4). An issue whose log cannot be read whole, or
    holds a claim the fold cannot judge, is left, and so is one whose write
    fails, each named."""
    seats = tuple(holders)
    written: list[int] = []
    left: list[tuple[int, str]] = []
    unchanged = 0
    for row in rows:
        number = row.get("number")
        if not isinstance(number, int):
            continue
        log = ownership.read_log(number, gh)
        if not log.complete:
            left.append((number, f"its log could not be read whole ({log.cause})"))
            continue
        resolution = _fold_assigned(log.comments, _assignees(dict(row)), holders)
        if resolution.unjudged:
            left.append((number, "its log holds a claim pkit cannot judge"))
            continue
        seat = winner_seat(resolution)
        before = ownership.read_summary(
            labels=_labels(dict(row)), body=str(row.get("body") or ""), place=place, seats=seats
        )
        failure = put_summary(
            gh, number, row, place=place, seats=seats, seat=seat, versions=versions
        )
        if failure is not None:
            left.append((number, f"its write failed ({failure})"))
        elif (seat is None and before.reading == ownership.NO_OWNER) or (
            seat is not None and before.reading == ownership.NAMED and before.seat == seat
        ):
            unchanged += 1
        else:
            written.append(number)
    return Swept(tuple(written), unchanged, tuple(left))


def _fold_assigned(
    comments: Iterable[Any], assignees: list[str], holders: Mapping[str, ownership.Holder]
) -> ownership.OwnershipResolution:
    """The fold of the first of ``assignees`` whose markers hold a claim, or of
    the first, as the clash guard reads an issue no clone of whose account
    asks: a marker counts only from the account it is assigned to (DEC-043
    point 3)."""
    comments = list(comments)
    folds = [
        ownership.resolve_owner(
            comments=comments, labels=(), assignee_login=account, holders=holders
        )
        for account in assignees or [None]
    ]
    return next((fold for fold in folds if fold.claimants), folds[0])


def say_cleared(seat: str, cleared: Cleared, *, by: str) -> None:
    """Print what a seat's clear did, naming each issue (DEC-086 point 6)."""
    if cleared.unlisted is not None:
        print(
            f"warn: the seat {seat}'s owner summaries were not cleared at its {by}: "
            f"{cleared.unlisted}.",
            file=sys.stderr,
        )
        return
    if cleared.cleared:
        named = ", ".join(f"#{n}" for n in cleared.cleared)
        print(f"  cleared the seat {seat}'s owner summary from {named}")
    for n, why in cleared.failed:
        print(
            f"warn: the seat {seat}'s owner summary on #{n} could not be cleared ({why}); this "
            "clone's next command tries again.",
            file=sys.stderr,
        )


def _versions(clone: Clone) -> provenance.Versions:
    """The versions in force, which an event comment's footer and the
    description's footer name (DEC-052, ADR-037)."""
    return provenance.read_versions(clone.capability_root)


def _write_body(gh: Run, n: int, body: str) -> str | None:
    """Write ``body`` back through a temporary file, as every body write does
    (``--body-file``); the failure, or None."""
    with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8", delete=False) as f:
        f.write(body)
        path = f.name
    try:
        proc = gh(["gh", "issue", "edit", str(n), "--body-file", path])
    finally:
        with contextlib.suppress(OSError):
            Path(path).unlink()
    return None if _ok(proc) else _said(proc)


def _resolve(issue: dict, account: str | None, clone: Clone) -> ownership.OwnershipResolution:
    """The issue's owners, folded by the seam: the markers ``account`` wrote,
    or the labels, as the clone's substrate selects. In a project with a
    topology, each claim is judged against the seats' holders, and, where the
    run reads what decides a lapse, whether it lapsed (DEC-059 point 9)."""
    lapse = clone.lapse.of(issue) if clone.lapse is not None and clone.holders is not None else None
    return ownership.resolve_owner(
        comments=_comments(issue),
        labels=_labels(issue),
        assignee_login=account,
        selector=clone.substrate,
        holders=clone.holders,
        lapse=lapse,
    )


def _read(gh: Run, n: int) -> tuple[dict | None, str]:
    """One read of the issue for a fold, or None and why it failed.

    The assignees, labels and body come in one call, and the comment log
    through the seam's reader, paged to its end (ADR-041 point 1). The issue's
    comments are the log's. A log that cannot be read whole fails the read,
    since a fold of the comments read so far could miss a later claim."""
    unread = f"#{n} could not be read"
    proc = gh(["gh", "issue", "view", str(n), "--json", VIEW_FIELDS])
    if not _ok(proc):
        return None, unread
    try:
        data = json.loads(getattr(proc, "stdout", "") or "")
    except (TypeError, ValueError):
        return None, unread
    if not isinstance(data, dict):
        return None, unread
    log = ownership.read_log(n, gh)
    if not log.complete:
        return None, f"#{n}'s comment log could not be read whole ({log.cause})"
    return {**data, "number": n, "comments": list(log.comments)}, ""


def _assignees(issue: dict) -> list[str]:
    return [
        str(a.get("login"))
        for a in issue.get("assignees") or []
        if isinstance(a, dict) and a.get("login")
    ]


def _labels(issue: dict) -> list[Any]:
    return list(issue.get("labels") or [])


def _comments(issue: dict) -> list[Any]:
    """The issue's comment log, as the shared reader read it whole."""
    return list(issue.get("comments") or [])


def _ok(proc: Any) -> bool:
    return getattr(proc, "returncode", 1) == 0


def _said(proc: Any) -> str:
    """What a failed ``gh`` call said, in one line."""
    said = str(getattr(proc, "stderr", "") or "").strip().splitlines()
    return said[-1] if said else f"gh exited {getattr(proc, 'returncode', '?')}"


def _runner(config: dict) -> Run:
    """Every ``gh`` call of a claim, a release or the guard, through the gh
    helper (DEC-023)."""
    return lambda args: _gh(args, config)


def _gh(args: list[str], config: dict) -> Any:
    try:
        return ownership.gh_call(args, config)
    except FileNotFoundError:
        return _NoGh()


class _NoGh:
    """The result of a ``gh`` that is not on the PATH."""

    returncode = 127
    stdout = ""
    stderr = "`gh` is not on PATH"
