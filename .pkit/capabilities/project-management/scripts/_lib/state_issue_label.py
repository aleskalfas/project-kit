"""The label a person filters state issues out of the host's list by (DEC-095).

[project-management:DEC-095-state-issue-label] gives each seat's state issue a
label of its own, :data:`NAME`, so a person hides every state issue from the
host's page of issues with one filter, ``-label:state-issue``. The label's
description carries :data:`MARKER`, and a label of that name without it is the
project's own, which is never adopted ([project-management:DEC-036-substrate-pluggable-adoption]
point 5).

No command reads the label: the hidden marker stays the one way pkit tells a
state issue (DEC-058 point 2, ``_lib/state_issues``). So this module never
judges an issue by its label. It only finds which of the seats' state issues
lack it, and writes it on them.

:func:`label_seats` is the step `create-seats` runs after it creates the state
issues: it lists the open state issues through the one read of issues, which
keeps them apart, creates the label where the repository has none of its name,
and adds it to each state issue the topology names that lacks it. The state
issues are created first, through the state-issue seam, with no label, so a
label that cannot be set up never stops a seat from getting its state issue.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any

from _lib import comment_log, consent, issue_list, state_issues, topology

#: The label's name, and the marker its description carries (DEC-095 point 1).
NAME = "state-issue"
MARKER = "(pkit:label=state-issue)"
DESCRIPTION = f"Holds pkit's shared state, never work: hide with -label:{NAME} {MARKER}"

#: A runner of `gh`, and a reader of the repository's labels: each name with its
#: description, or None and why.
Gh = Callable[[list[str]], Any]
ReadLabels = Callable[[Gh], tuple[dict[str, str] | None, str | None]]


def create_args() -> list[str]:
    """The ``gh`` call that creates the label, with its marker."""
    return ["gh", "label", "create", NAME, "--description", DESCRIPTION]


def add_args(number: int) -> list[str]:
    """The ``gh`` call that puts the label on the issue ``number``."""
    return ["gh", "issue", "edit", str(number), "--add-label", NAME]


def found(labels: Mapping[str, str]) -> tuple[str, str] | None:
    """The repository's label of the label's name, in any case, as its name
    and description; None where there is none. GitHub holds a label's name
    unique whatever its case."""
    return next(((n, d) for n, d in labels.items() if n.lower() == NAME), None)


def unlabelled(rows: Iterable[Any], numbers: Iterable[int]) -> list[int]:
    """Of ``numbers``, those whose row among ``rows``, the open state issues a
    listing gave with their labels, lacks the label, in order. A number with
    no row, a closed issue or one past the listing, is left out."""
    wanted = set(numbers)
    out: list[int] = []
    for row in rows:
        if not isinstance(row, dict) or row.get("number") not in wanted:
            continue
        names = {
            str(label.get("name") or "").lower()
            for label in row.get("labels") or []
            if isinstance(label, dict)
        }
        if NAME not in names:
            out.append(int(row["number"]))
    return sorted(out)


def label_seats(
    capability_root: Path,
    *,
    gh: Gh,
    read_labels: ReadLabels,
    verb: str,
    dry_run: bool = False,
    yes: bool = False,
) -> int:
    """Put the label on each open state issue the working tree's topology
    names that lacks it, creating the label where the repository has none of
    its name (DEC-095 point 3). Returns the exit code: 0 where each is
    labelled, or the label cannot be set up, which the run says; 3 where
    GitHub failed."""
    tree = topology.read_working_tree(capability_root)
    numbers = sorted({s.state_issue for s in tree.seats if s.state_issue}) if tree else []
    if not numbers:
        return 0
    if dry_run:
        print(
            f"[dry-run] then: put the label {NAME} on each seat's state issue that lacks it, "
            f"so a person hides them with -label:{NAME} (DEC-095). Nothing is labelled."
        )
        return 0
    rows, cut, cause = _open_state_rows(gh)
    if rows is None:
        print(f"[error] the seats' state issues were not labelled: {cause}.", file=sys.stderr)
        return 3
    if cut:
        print(
            f"warn: the listing reached {state_issues.OPEN_LIMIT} open issues, so a state issue "
            f"past it is not given the label {NAME}.",
            file=sys.stderr,
        )
    missing = unlabelled(rows, numbers)
    if not missing:
        return 0
    labels, cause = read_labels(gh)
    if labels is None:
        print(
            f"[error] the seats' state issues were not labelled: the repository's labels could "
            f"not be read: {cause}.",
            file=sys.stderr,
        )
        return 3
    existing = found(labels)
    if existing is not None and MARKER not in existing[1]:
        print(
            f"warn: the label {existing[0]} exists without pkit's marker, and may be the "
            f"project's own, so no state issue is given it (DEC-095 point 3). Rename it, then "
            f"run this again to label the seats' state issues.",
            file=sys.stderr,
        )
        return 0
    shown = ", ".join(f"#{n}" for n in missing)
    print(f"\n{verb}: the label {NAME} lets a person hide state issues (DEC-095)")
    if existing is None:
        print(f"  create the label {NAME}")
    print(f"  put it on {shown}")
    stop = consent.authorise(
        "Proceed? [y/N] ", yes=yes, step="Labelling the seats' state issues", verb=verb
    )
    if stop is not None:
        return stop
    if existing is None:
        proc = gh(create_args())
        if getattr(proc, "returncode", 1) != 0:
            print(
                f"warn: the label {NAME} could not be created ({comment_log.said(proc)}), so "
                "the seats' state issues stay unlabelled. They need no label: only the filter "
                "is lost.",
                file=sys.stderr,
            )
            return 0
        print(f"  created the label {NAME}")
    return _add(missing, gh)


def _add(numbers: list[int], gh: Gh) -> int:
    """Put the label on each of ``numbers``; 3 where an addition failed."""
    failed = False
    for number in numbers:
        proc = gh(add_args(number))
        if getattr(proc, "returncode", 1) == 0:
            print(f"  #{number}: labelled {NAME}")
            continue
        failed = True
        said = comment_log.said(proc)
        print(f"[error] #{number} was not labelled {NAME}: {said}.", file=sys.stderr)
    if failed:
        print("  → run this again: it labels only what is still missing.", file=sys.stderr)
        return 3
    return 0


def _open_state_rows(gh: Gh) -> tuple[tuple[Any, ...] | None, bool, str | None]:
    """The open state issues, each with its number and labels, through the one
    read of issues, which keeps them apart; whether the listing reached its
    limit; or None, and why."""
    limit = state_issues.OPEN_LIMIT
    try:
        listing = issue_list.list_issues(
            {},
            ["--state", "open", "--limit", str(limit)],
            fields="number,labels",
            gh_call=lambda argv, _config, **_kw: gh(argv),
        )
    except FileNotFoundError:
        return None, False, "`gh` is not on PATH"
    if listing.rows is None:
        return None, False, f"the open issues could not be listed: {listing.why or 'no list'}"
    return listing.state_rows, listing.returned >= limit, None
