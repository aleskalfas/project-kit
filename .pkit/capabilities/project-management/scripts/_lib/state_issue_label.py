"""The label a person filters state issues out of the host's list by (DEC-095).

[project-management:DEC-095-state-issue-label] gives each seat's state issue a
label of its own, :data:`NAME`, so a person hides every state issue from the
host's page of issues with one filter, ``-label:state-issue``. The label's
description carries :data:`MARKER`, and a label of that name without it is the
project's own, which is never adopted ([project-management:DEC-036-substrate-pluggable-adoption]
point 5).

pkit never judges an issue by the label: the hidden marker stays the one way it
tells a state issue (DEC-058 point 2, ``_lib/state_issues``). This module reads
no issue's labels either. It reads the repository's labels, to learn whether
the label exists and is pkit's, and creates it where there is none.

:func:`label_seats` is the last step `create-seats` runs. It asks the
state-issue seam to put the label on the state issue of each seat in use,
whether or not it carries it, since an add of a label already there changes
nothing. The seam stays the one code that writes to a state issue
([project-management:DEC-086-owner-summary] point 8). The state issues are
created first, through the seam, with no label, so a label that cannot be set
up never stops a seat from getting its state issue.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from _lib import comment_log, consent, state_issues, topology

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


def found(labels: Mapping[str, str]) -> tuple[str, str] | None:
    """The repository's label of the label's name, in any case, as its name
    and description; None where there is none. GitHub holds a label's name
    unique whatever its case."""
    return next(((n, d) for n, d in labels.items() if n.lower() == NAME), None)


def label_seats(
    capability_root: Path,
    *,
    gh: Gh,
    read_labels: ReadLabels,
    verb: str,
    dry_run: bool = False,
    yes: bool = False,
) -> int:
    """Put the label on the state issue of each seat in use that the working
    tree's topology names, creating the label where the repository has none of
    its name (DEC-095 point 3). Returns the exit code: 0 where each is
    labelled, or the label cannot be set up, which the run says; 3 where
    GitHub failed; or the code of a refused authorisation."""
    tree = topology.read_working_tree(capability_root)
    numbers = sorted({s.state_issue for s in tree.active if s.state_issue}) if tree else []
    if not numbers:
        return 0
    if dry_run:
        print(
            f"[dry-run] then: put the label {NAME} on each seat's state issue, so a person "
            f"hides them with -label:{NAME} (DEC-095). Nothing is labelled."
        )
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
    shown = ", ".join(f"#{n}" for n in numbers)
    print(f"\n{verb}: the label {NAME} lets a person hide state issues (DEC-095)")
    if existing is None:
        print(f"  create the label {NAME}")
    print(f"  put it on {shown}, where it is not there already")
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
    return _add(numbers, gh)


def _add(numbers: list[int], gh: Gh) -> int:
    """Have the seam put the label on each of ``numbers``; 3 where an
    addition failed."""
    failed = False
    for number in numbers:
        written = state_issues.add_label(number, NAME, gh)
        if written.outcome == state_issues.WROTE:
            print(f"  #{number}: labelled {NAME}")
            continue
        failed = True
        print(f"[error] #{number} was not labelled {NAME}: {written.cause}.", file=sys.stderr)
    if failed:
        print("  → run this again: it adds the label to each seat's state issue.", file=sys.stderr)
        return 3
    return 0
