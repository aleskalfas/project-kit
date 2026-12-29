"""The seats' labels, named in the seats' setup's one question (DEC-095).

[project-management:DEC-095-state-issues-hidden-by-lock] has `create-seats` ask
the person once, at the seats' setup and before it creates anything. Where the
seats' labels (``seat:<name>``, [project-management:DEC-086-owner-summary]
point 4) may be used, the question names each, whether it exists or is to be
created, what the labels give the person and what the seats do without them,
and, for one to create, its exact name and description, which whoever creates
it by hand uses word for word.

:func:`plan` sorts the labels against those the repository holds, into those
there, those to create, and those of a seat's name that lack the seat's marker,
which may be the project's own and are never adopted (DEC-036 point 5).
:func:`read_rights` reads, before the question, whether the account `gh` runs
as is likely to create labels. The read only advises: it never chooses where
owner summaries live, and never keeps the run from trying a label the person
chose. :func:`describe` gives the lines the question shows, and :func:`create`
creates the missing labels, stopping at the first that fails: a failure is
never read as a want of rights.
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

#: What the read of rights advises: the account may create labels; it likely
#: may not, its rights being below write access; or GitHub's answer does not
#: tell, as for a credential that is no person's or a read that failed.
MAY = "may"
LIKELY_NOT = "likely-not"
UNKNOWN = "unknown"

#: The rights of the repository's that let an account create a label: write
#: access or more. A role below write may grant it too, such as GitHub's
#: Moderate role or an organisation's custom role, which the read of the
#: repository does not show, so an account without these only likely may not.
_WRITE_OR_MORE = ("push", "maintain", "admin")

#: The two ways to keep owner summaries where the seats' labels are missing,
#: as the question and the run's stop name them.
TO_GO_WITHOUT = "run with --owner-summaries=description to keep them in each Task's description"

#: A runner of `gh`: takes the argv, returns what ``subprocess.run`` returns.
Gh = Callable[[list[str]], Any]


@dataclass(frozen=True)
class Label:
    """A seat's label: the seat, its name, its description, which carries the
    seat's marker, and the ``gh`` call that creates it."""

    seat: str
    name: str
    description: str
    argv: tuple[str, ...]


def seat_label(seat: str) -> Label:
    """``seat``'s label, which the ownership seam names and builds."""
    return Label(
        seat,
        ownership.seat_label_name(seat),
        ownership.seat_label_description(seat),
        tuple(ownership.seat_label_create_args(seat=seat)),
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


def read_rights(gh: Gh) -> tuple[str, str | None]:
    """What the read of the repository advises on whether the account `gh`
    runs as may create labels: MAY, with write access or more; LIKELY_NOT,
    below it; or UNKNOWN, where GitHub's answer holds no rights to tell by,
    or the read failed, with why."""
    try:
        proc = gh(["gh", "api", "repos/{owner}/{repo}"])
    except FileNotFoundError:
        return UNKNOWN, "`gh` is not on PATH"
    if getattr(proc, "returncode", 1) != 0:
        return UNKNOWN, comment_log.said(proc)
    try:
        repo = json.loads(getattr(proc, "stdout", "") or "")
    except (TypeError, ValueError):
        return UNKNOWN, "gh's answer is not JSON"
    rights = repo.get("permissions") if isinstance(repo, dict) else None
    if not isinstance(rights, dict):
        return UNKNOWN, None
    if any(rights.get(right) is True for right in _WRITE_OR_MORE):
        return MAY, None
    if all(rights.get(right) is False for right in _WRITE_OR_MORE):
        return LIKELY_NOT, None
    return UNKNOWN, None


@dataclass(frozen=True)
class Plan:
    """The seats' labels, sorted against those the repository holds: ``there``,
    held with the seat's marker; ``missing``, to create; and ``foreign``, each
    name the repository holds without the seat's marker."""

    there: tuple[Label, ...] = ()
    missing: tuple[Label, ...] = ()
    foreign: tuple[str, ...] = ()


def plan(labels: Mapping[str, str], seats: Iterable[str]) -> Plan:
    """Sort the labels of ``seats`` against ``labels``, the repository's."""
    there: list[Label] = []
    missing: list[Label] = []
    foreign: list[str] = []
    for seat in seats:
        label = seat_label(seat)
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


def describe(labels: Plan, rights: str | None, cause: str | None, *, required: bool) -> list[str]:
    """The lines the question shows: each seat's label, whether it is there or
    to be created, or held without the seat's marker; what the labels give,
    and, where ``required`` says the topology keeps owner summaries on them
    and the run chooses no place, what the seats do without them; and, for
    those to create, what the read of rights advises and the exact text to
    create them by."""
    if not labels.there and not labels.missing and not labels.foreign:
        return []
    lines = ["", "  the seats' labels (DEC-086 point 4, DEC-095):"]
    lines += [f"    {label.name}: create it" for label in labels.missing]
    lines += [f"    {label.name}: there" for label in labels.there]
    lines += [
        f"    {name}: held without the seat's marker, so never adopted: rename or remove it "
        "before choosing seat-label"
        for name in labels.foreign
    ]
    lines.append("    with them, the listings name each Task's owner without replaying its history")
    if required:
        lines.append(
            "    without one, the run stops, since the topology keeps owner summaries on them: "
            f"{TO_GO_WITHOUT}"
        )
    if not labels.missing:
        return lines
    if rights == LIKELY_NOT:
        lines += [
            "    your account's rights on this repository are below write access, so it likely",
            "    may not create labels, though GitHub's Moderate role or an organisation's custom",
            "    role may still. Where the labels are used, the run tries each all the same: ask",
            "    whoever manages the repository to create them first, or keep owner summaries in",
            "    each Task's description.",
        ]
    elif rights == UNKNOWN:
        why = f" ({cause})" if cause else ""
        lines.append(
            f"    GitHub did not say whether your credential may create labels{why}: a label it "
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
