"""The labels the seats use, asked for once, before the setup creates anything (DEC-095).

[project-management:DEC-095-state-issue-label] has `create-seats` ask the person
once, at the seats' setup and before it creates anything, about every label the
seats use, each with what it gives the person and what the seats do without it:

- each seat's label (``seat:<name>``, [project-management:DEC-086-owner-summary]
  point 4), where the run sets up owner summaries or the topology keeps them on
  the seats' labels: with them, the listings name each Task's owner without
  replaying its history; without them, the owner is kept in a block of the
  Task's description.
- :data:`NAME`, the label a person filters state issues by: with it, the filter
  ``-label:state-issue`` hides the seats' state issues from the host's page of
  issues; without it, they show there among the work.

:func:`plan` sorts them, against the labels the repository holds, into those
there, those to create, and those of the same name that lack pkit's marker,
which may be the project's own and are never adopted (DEC-036 point 5).
:func:`describe` gives the lines the question shows. :func:`create` creates the
missing ones, and tells a label GitHub refuses for want of rights, whose name
and description :func:`tell_the_manager` gives for whoever manages the
repository, from GitHub failing, which stops the run.

:func:`label_state_issues` is the last step of every run. It has the
state-issue seam put :data:`NAME` on each seat's state issue, and creates no
label, so a run that asks nothing adds only a label the repository holds. pkit
never judges an issue by the label: the hidden marker stays the one way it
tells a state issue (DEC-058 point 2).
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from _lib import comment_log, state_issues, topology
from _lib import instance_ownership as ownership
from _lib.gh import refused_for_rights

#: The name of the label a person filters state issues by, and the marker its
#: description carries (DEC-095 point 1).
NAME = "state-issue"
MARKER = "(pkit:label=state-issue)"
DESCRIPTION = f"Holds pkit's shared state, never work: hide with -label:{NAME} {MARKER}"

#: How many of the repository's labels one listing reads.
LABEL_LIMIT = 1000

#: A runner of `gh`: takes the argv, returns what ``subprocess.run`` returns.
Gh = Callable[[list[str]], Any]


@dataclass(frozen=True)
class Label:
    """A label the seats use: its name, its description, which carries pkit's
    marker, the ``gh`` call that creates it, what it gives the person, what the
    seats do without it, and the seat whose label it is, where it is one."""

    name: str
    description: str
    argv: tuple[str, ...]
    gives: str
    without: str
    seat: str | None = None


def state_issue_label() -> Label:
    """The label a person filters state issues by."""
    return Label(
        NAME,
        DESCRIPTION,
        ("gh", "label", "create", NAME, "--description", DESCRIPTION),
        gives=f"you hide the seats' state issues from GitHub's list of issues with -label:{NAME}",
        without=(
            "the state issues show among the issues of work in GitHub's list; pkit's own "
            "listings leave them out either way"
        ),
    )


def seat_label(seat: str, *, recorded: bool) -> Label:
    """``seat``'s label, which the ownership seam names and builds. ``recorded``
    says that the topology keeps owner summaries on the seats' labels already."""
    return Label(
        ownership.seat_label_name(seat),
        ownership.seat_label_description(seat),
        tuple(ownership.seat_label_create_args(seat=seat)),
        gives="the listings name each Task's owner without replaying the Task's history",
        without=(
            "the run stops, since the topology keeps owner summaries on the seats' labels"
            if recorded
            else "each Task's owner is kept in a block of its description instead"
        ),
        seat=seat,
    )


def read_labels(gh: Gh) -> tuple[dict[str, str] | None, str | None]:
    """The repository's labels, each name with its description, or None, and why."""
    argv = ["gh", "label", "list", "--limit", str(LABEL_LIMIT), "--json", "name,description"]
    try:
        proc = gh(argv)
    except FileNotFoundError:
        return None, "`gh` is not on PATH"
    if getattr(proc, "returncode", 1) != 0:
        return None, comment_log.said(proc)
    try:
        rows = json.loads(getattr(proc, "stdout", "") or "")
    except (TypeError, ValueError):
        return None, "gh's answer is not JSON"
    if not isinstance(rows, list):
        return None, "gh's answer is no list"
    return {
        str(row["name"]): str(row.get("description") or "")
        for row in rows
        if isinstance(row, dict) and row.get("name")
    }, None


def found(labels: Mapping[str, str]) -> tuple[str, str] | None:
    """The repository's label of :data:`NAME`, in any case, as its name and
    description; None where there is none. GitHub holds a label's name unique
    whatever its case."""
    return next(((n, d) for n, d in labels.items() if n.lower() == NAME), None)


def holds_state_label(labels: Mapping[str, str]) -> bool:
    """Whether the repository holds :data:`NAME` with pkit's marker."""
    existing = found(labels)
    return existing is not None and MARKER in existing[1]


@dataclass(frozen=True)
class Plan:
    """The labels the seats use, sorted against those the repository holds.

    ``there`` are held with pkit's marker, and ``missing`` are to create, the
    seats' labels first. ``foreign`` names :data:`NAME` where the repository
    holds it without the marker, and ``foreign_seats`` each seat's label it
    holds without the seat's marker."""

    there: tuple[Label, ...] = ()
    missing: tuple[Label, ...] = ()
    foreign: str | None = None
    foreign_seats: tuple[str, ...] = ()


def plan(
    labels: Mapping[str, str], seats: Iterable[str], *, seat_labels: bool, recorded: bool
) -> Plan:
    """Sort the labels the seats use against ``labels``, the repository's.
    ``seat_labels`` says that the run uses the seats' labels, and ``recorded``
    that the topology keeps owner summaries on them already."""
    there: list[Label] = []
    missing: list[Label] = []
    foreign_seats: list[str] = []
    for seat in seats if seat_labels else ():
        label = seat_label(seat, recorded=recorded)
        if label.name not in labels:
            missing.append(label)
        elif (
            ownership.seat_of_label({"name": label.name, "description": labels[label.name]}) == seat
        ):
            there.append(label)
        else:
            foreign_seats.append(label.name)
    existing = found(labels)
    foreign = None
    if existing is None:
        missing.append(state_issue_label())
    elif MARKER in existing[1]:
        there.append(state_issue_label())
    else:
        foreign = existing[0]
    return Plan(tuple(there), tuple(missing), foreign, tuple(foreign_seats))


def describe(labels: Plan) -> list[str]:
    """The lines the question shows: each label, whether it is there or to be
    created, what it gives the person, and what the seats do without it."""
    lines = [
        "",
        "  the labels the seats use (DEC-095), asked for now, at the seats' setup; a later "
        "run creates none:",
    ]
    for label, state in [
        *((x, "create it") for x in labels.missing),
        *((x, "there") for x in labels.there),
    ]:
        lines += [
            f"    {label.name}: {state}",
            f"      with it, {label.gives}",
            f"      without it, {label.without}",
        ]
    if labels.foreign is not None:
        lines.append(
            f"    {labels.foreign}: exists without pkit's marker, and may be the project's own, so "
            "it is never used and the state issues stay unlabelled. Rename it, then run this "
            "again."
        )
    return lines


@dataclass(frozen=True)
class Created:
    """What :func:`create` did: ``refused``, the labels GitHub refused for want
    of rights; ``failed``, why GitHub failed, where it did, which stops the run."""

    refused: tuple[Label, ...] = ()
    failed: str | None = None


def create(missing: Iterable[Label], gh: Gh) -> Created:
    """Create each of ``missing``, in order. A label GitHub refuses for want of
    rights is kept in ``refused``, and the next is tried. Any other failure is
    GitHub failing, and stops at once, each label created staying."""
    refused: list[Label] = []
    for label in missing:
        try:
            proc = gh(list(label.argv))
        except FileNotFoundError:
            return Created(tuple(refused), "`gh` is not on PATH")
        if getattr(proc, "returncode", 1) == 0:
            print(f"  created the label {label.name}")
            continue
        said = comment_log.said(proc)
        if not refused_for_rights(said):
            return Created(tuple(refused), f"the label {label.name} could not be created: {said}")
        refused.append(label)
    return Created(tuple(refused))


def tell_the_manager(refused: Iterable[Label]) -> None:
    """Say which labels GitHub refused for want of rights, what the seats do
    without each, and each one's exact name and description, for the person to
    give whoever manages the repository."""
    labels = list(refused)
    if not labels:
        return
    print(
        f"warn: GitHub refused to create {len(labels)} label(s) for want of rights on this "
        "repository. The seats work without them:",
        file=sys.stderr,
    )
    for label in labels:
        print(f"  without {label.name}, {label.without}", file=sys.stderr)
    print(
        "  To have them, give whoever manages the repository these names and descriptions:",
        file=sys.stderr,
    )
    for label in labels:
        print(f"    name: {label.name}", file=sys.stderr)
        print(f"    description: {label.description}", file=sys.stderr)
    if any(label.name == NAME for label in labels):
        print(
            f"  Once {NAME} exists, the next run of this command puts it on the seats' state "
            "issues.",
            file=sys.stderr,
        )


def say_missing(foreign: str | None) -> None:
    """At a run that asks nothing: say why the seats' state issues stay
    unlabelled, the label being the project's own or absent, and how to have it."""
    if foreign is not None:
        print(
            f"warn: the label {foreign} exists without pkit's marker, and may be the project's "
            "own, so no state issue is given it (DEC-095 point 3). Rename it, then run this "
            "again to label the seats' state issues.",
            file=sys.stderr,
        )
        return
    print(
        f"note: the label {NAME} does not exist, so the seats' state issues stay unlabelled. "
        f"With it, you hide them from GitHub's list of issues with -label:{NAME}. This run "
        "creates no label: create it, or have whoever manages the repository create it, with",
    )
    print(f"    name: {NAME}")
    print(f"    description: {DESCRIPTION}")
    print("  and the next run of this command puts it on the seats' state issues.")


def label_state_issues(seats: Mapping[str, int], gh: Gh) -> int:
    """Have the state-issue seam put :data:`NAME` on the state issue of each
    seat in ``seats``, each seat's name with its state issue's number, where
    the one read of issues lists it open with the seat's marker (DEC-095 point
    5). It reads no issue's labels: an add of the label already there changes
    nothing. Returns 0, or 3 where the listing or an add failed; a number that
    names no open state issue of its seat is said, and fails nothing."""
    if not seats:
        return 0
    listed = state_issues.list_open(gh)
    if listed.rows is None:
        print(
            f"[error] the seats' state issues were not labelled {NAME}: {listed.cause}.",
            file=sys.stderr,
        )
        return 3
    failed = False
    for seat, number in sorted(seats.items(), key=lambda item: item[1]):
        written = state_issues.add_label(number, topology.SEAT_KIND, seat, NAME, listed.rows, gh)
        if written.outcome == state_issues.WROTE:
            print(f"  #{number}: labelled {NAME}")
        elif written.outcome == state_issues.NO_STATE_ISSUE:
            print(
                f"warn: #{number}, which the topology names as the seat {seat}'s state issue, is "
                f"not labelled {NAME}: {written.cause}.",
                file=sys.stderr,
            )
        else:
            failed = True
            print(f"[error] #{number} was not labelled {NAME}: {written.cause}.", file=sys.stderr)
    if failed:
        print("  → run this again: it adds the label to each seat's state issue.", file=sys.stderr)
        return 3
    return 0
