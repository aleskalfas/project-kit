"""The clear of owner summaries from the place the seats' setup did not choose (DEC-095 point 2).

[project-management:DEC-086-owner-summary] point 4 keeps the summary of each
Task's owner on its seat's label or in a block of its description, and
[project-management:DEC-095-state-issues-hidden-by-lock] point 2 has the
person choose which at the seats' setup. One place holds the summaries, so the
setup, once it has written them where they now live, clears the other place on
each open issue of work: pkit no longer reads it, and no clone keeps it true.

:func:`clear_place_not_chosen` runs that clear over the setup's rows, and
:func:`_clear_summary` clears one issue. Under a seat's label each seat's label
is removed; in the description each region and block leave, so the region holds
nothing, as it does where the summaries live on the labels (ADR-108 point 4).
The writes are the ownership seam's (``_lib/instance_ownership``, ADR-041
point 3). A clear that fails is named, and leaves no issue: pkit no longer
reads the place, and the setup run again clears it.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from _lib import comment_log, instance_claims, provenance
from _lib import instance_ownership as ownership


@dataclass(frozen=True)
class Cleared:
    """What the clear of the place not chosen did: the issues it cleared, and
    those whose clear failed, each with why."""

    cleared: tuple[int, ...] = ()
    failed: tuple[tuple[int, str], ...] = ()


def clear_place_not_chosen(
    rows: Iterable[Mapping[str, Any]],
    *,
    gh: instance_claims.Run,
    place: str,
    versions: provenance.Versions,
) -> Cleared:
    """Clear the summary of each issue among ``rows``, each with its number,
    labels and description, from the place other than ``place``, the one the
    setup chose."""
    other = next(p for p in ownership.SUMMARY_PLACES if p != place)
    cleared: list[int] = []
    failed: list[tuple[int, str]] = []
    for row in rows:
        number = row.get("number")
        if not isinstance(number, int):
            continue
        held, failure = _clear_summary(gh, number, row, place=other, versions=versions)
        if failure is not None:
            failed.append((number, failure))
        elif held:
            cleared.append(number)
    return Cleared(tuple(cleared), tuple(failed))


def _clear_summary(
    gh: instance_claims.Run,
    n: int,
    issue: Mapping[str, Any],
    *,
    place: str,
    versions: provenance.Versions,
) -> tuple[bool, str | None]:
    """Leave no summary of ``issue`` under ``place``: whether there was one to
    clear, and the failure, or None. Writes nothing where ``place`` holds none."""
    if place == ownership.SUMMARY_SEAT_LABEL:
        writes = ownership.summary_label_writes(
            issue_number=n, labels=list(issue.get("labels") or []), seat=None
        )
        for argv in writes:
            proc = gh(argv)
            if getattr(proc, "returncode", 1) != 0:
                return True, comment_log.said(proc)
        return bool(writes), None
    if place != ownership.SUMMARY_DESCRIPTION:
        return False, None
    head = provenance.strip_footer(str(issue.get("body") or ""))
    cleared = ownership.summary_body_cleared(head)
    if cleared == head:
        return False, None
    return True, instance_claims.write_body(gh, n, provenance.stamp(cleared, versions))
