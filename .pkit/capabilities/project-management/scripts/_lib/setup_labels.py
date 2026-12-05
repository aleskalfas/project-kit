"""The seats' labels, asked for once, before the seats' setup creates anything (DEC-095).

[project-management:DEC-095-state-issues-hidden-by-lock] has `create-seats` ask
the person once, at the seats' setup and before it creates anything, about each
seat's label (``seat:<name>``, [project-management:DEC-086-owner-summary] point
4), where the run sets up owner summaries or the topology keeps them on the
seats' labels. The question names each label, with what it gives the person,
what the seats do without it, and, for one to create, its exact name and
description, which whoever creates it by hand uses word for word.

:func:`plan` sorts the labels against those the repository holds, into those
there, those to create, and those of a seat's name that lack the seat's marker,
which may be the project's own and are never adopted (DEC-036 point 5).
:func:`read_rights` reads, before the question, whether the account `gh` runs
as may create labels, so the question says so where it may not, and the
person chooses to go on without them or to stop and ask the repository's
manager. :func:`describe` gives the lines the question shows, and
:func:`create` creates the missing labels, stopping at the first that fails:
a failure is never read as a want of rights, which only the read of rights
tells.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from _lib import comment_log
from _lib import instance_ownership as ownership

#: How many of the repository's labels one listing reads.
LABEL_LIMIT = 1000

#: What the read of rights answers: the account may create labels, may not,
#: or GitHub's answer does not say, as for a credential that is no person's.
MAY = "may"
MAY_NOT = "may-not"
UNKNOWN = "unknown"

#: The rights of the repository's that let an account create a label: write
#: access or more.
_WRITE_OR_MORE = ("push", "maintain", "admin")

#: A runner of `gh`: takes the argv, returns what ``subprocess.run`` returns.
Gh = Callable[[list[str]], Any]


@dataclass(frozen=True)
class Label:
    """A seat's label: the seat, its name, its description, which carries the
    seat's marker, the ``gh`` call that creates it, what it gives the person
    and what the seats do without it."""

    seat: str
    name: str
    description: str
    argv: tuple[str, ...]
    gives: str
    without: str


def seat_label(seat: str, *, recorded: bool) -> Label:
    """``seat``'s label, which the ownership seam names and builds. ``recorded``
    says that the topology keeps owner summaries on the seats' labels already."""
    return Label(
        seat,
        ownership.seat_label_name(seat),
        ownership.seat_label_description(seat),
        tuple(ownership.seat_label_create_args(seat=seat)),
        gives="the listings name each Task's owner without replaying the Task's history",
        without=(
            "the run stops, since the topology keeps owner summaries on the seats' labels"
            if recorded
            else "each Task's owner is kept in a block of its description instead"
        ),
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


def read_rights(gh: Gh) -> tuple[str | None, str | None]:
    """Whether the account `gh` runs as may create labels on the repository,
    which needs write access or more: MAY, MAY_NOT, or UNKNOWN where GitHub's
    answer holds no rights it can tell by; or None, and why the read failed."""
    try:
        proc = gh(["gh", "api", "repos/{owner}/{repo}"])
    except FileNotFoundError:
        return None, "`gh` is not on PATH"
    if getattr(proc, "returncode", 1) != 0:
        return None, comment_log.said(proc)
    try:
        repo = json.loads(getattr(proc, "stdout", "") or "")
    except (TypeError, ValueError):
        return None, "gh's answer is not JSON"
    rights = repo.get("permissions") if isinstance(repo, dict) else None
    if not isinstance(rights, dict):
        return UNKNOWN, None
    if any(rights.get(right) is True for right in _WRITE_OR_MORE):
        return MAY, None
    if all(rights.get(right) is False for right in _WRITE_OR_MORE):
        return MAY_NOT, None
    return UNKNOWN, None


@dataclass(frozen=True)
class Plan:
    """The seats' labels, sorted against those the repository holds: ``there``,
    held with the seat's marker; ``missing``, to create; and ``foreign``, each
    name the repository holds without the seat's marker."""

    there: tuple[Label, ...] = ()
    missing: tuple[Label, ...] = ()
    foreign: tuple[str, ...] = ()


def plan(labels: Mapping[str, str], seats: Iterable[str], *, recorded: bool) -> Plan:
    """Sort the labels of ``seats`` against ``labels``, the repository's.
    ``recorded`` says that the topology keeps owner summaries on them already."""
    there: list[Label] = []
    missing: list[Label] = []
    foreign: list[str] = []
    for seat in seats:
        label = seat_label(seat, recorded=recorded)
        if label.name not in labels:
            missing.append(label)
        elif (
            ownership.seat_of_label({"name": label.name, "description": labels[label.name]}) == seat
        ):
            there.append(label)
        else:
            foreign.append(label.name)
    return Plan(tuple(there), tuple(missing), tuple(foreign))


def for_the_manager(labels: Iterable[Label]) -> list[str]:
    """The exact name and description of each of ``labels``, for whoever
    creates them by hand, who must use them word for word, since pkit uses a
    seat's label only where its description carries the seat's marker."""
    lines = [
        "    to create them by hand, use each name and description word for word: pkit uses",
        "    a seat's label only where its description carries the seat's marker",
    ]
    for label in labels:
        lines += [f"      name: {label.name}", f"      description: {label.description}"]
    return lines


def describe(labels: Plan, rights: str | None) -> list[str]:
    """The lines the question shows: each seat's label, whether it is there or
    to be created, what it gives the person and what the seats do without it;
    for those to create, the exact text to create them by; and, where
    ``rights`` says the account may not create labels, what each answer does."""
    if not labels.there and not labels.missing:
        return []
    lines = ["", "  the seats' labels (DEC-086 point 4, DEC-095):"]
    for label, state in [
        *((x, "create it") for x in labels.missing),
        *((x, "there") for x in labels.there),
    ]:
        lines += [
            f"    {label.name}: {state}",
            f"      with it, {label.gives}",
            f"      without it, {label.without}",
        ]
    if not labels.missing:
        return lines
    if rights == MAY_NOT:
        lines += [
            "    your account may not create labels on this repository: that needs write access.",
            "    Answer y to go on without them, or N to stop and ask whoever manages the",
            "    repository to create them, then run this again.",
        ]
    elif rights == UNKNOWN:
        lines.append(
            "    GitHub did not say whether your credential may create labels: a label it "
            "refuses stops the run."
        )
    return lines + for_the_manager(labels.missing)


def create(missing: Iterable[Label], gh: Gh) -> str | None:
    """Create each of ``missing``, in order, and stop at the first that fails,
    each label created staying. None once all are created, else what failed.
    No failure is read as a want of rights: GitHub answers some of its own
    failures, such as a limit on the rate of calls, as it answers a refusal."""
    for label in missing:
        try:
            proc = gh(list(label.argv))
        except FileNotFoundError:
            return "`gh` is not on PATH"
        if getattr(proc, "returncode", 1) != 0:
            return f"the label {label.name} could not be created: {comment_log.said(proc)}"
        print(f"  created the label {label.name}")
    return None
