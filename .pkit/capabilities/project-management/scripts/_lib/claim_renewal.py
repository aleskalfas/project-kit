"""The renewal of a claim on a Task by its owner's work
([project-management:DEC-059-topology-of-seats] point 9, [pkit:ADR-041] points 3
and 7).

In a project with a topology, a claim on a Task In Progress lapses once its work
has not renewed it within the topology's limit, so a Task whose session died
returns to the pool. The work renews it with a ``renew`` event of its own, which
the audit-log facility builds and renders as one line (DEC-044 point 4), and the
ownership seam's writer posts (ADR-041 point 3). It names the claim's seat, its
number and the clone's key, and changes no owner.

Who renews
----------
- **The worker's loop,** through ``renew-claim``, before each push and at least
  once within :func:`interval`, a part of the limit. It renews whenever this
  clone's claim holds the Task.
- **The capability's commands that act as the Task's owner,** through the clash
  guard, as it passes them on the Task this clone's claim holds
  (``instance_claims.guard``). Each renews only where the claim's last renewal is
  older than :func:`interval`, so a chain of commands, such as
  ``review-work`` and the ``move-issue`` it runs, posts one renewal at most.

What it decides
---------------
:func:`decide` reads the fold of the issue's whole log, its lapse judged, and
writes nothing. Only a claim that counts and wins, on a Task In Progress, is
renewed. A claim on any other issue never lapses, so it needs none. A claim that
lapsed, that its seat no longer holds, or that another claim of a lower number
beats, is not renewed: a renewal would revive a claim another clone may have
taken over, so the line says the claim no longer holds, and the session parks its
work (DEC-059 point 9). A claim the fold could not judge is not renewed either,
and a later run tries again. :func:`post` writes the renewal.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from _lib import instance_ownership as ownership

#: A ``gh`` runner: takes the argv, returns what ``subprocess.run`` returns.
Gh = Callable[[list[str]], Any]

#: The part of the limit within which a claim is renewed: a quarter, so a claim
#: renewed as often as that has three quarters of the limit left at any time.
PART = 4

# What a renewal decided, or did.
RENEW = "renew"
RENEWED = "renewed"
NOT_DUE = "not-due"
NO_LAPSE = "no-lapse"
NOT_HELD = "not-held"
UNJUDGED = "unjudged"
FAILED = "failed"


@dataclass(frozen=True)
class Renewal:
    """What a renewal decided or did, and the line that says so."""

    outcome: str
    line: str


def interval(limit: timedelta) -> timedelta:
    """How often a claim is renewed at least: a part of ``limit``."""
    return limit / PART


def hours(span: timedelta) -> str:
    """``span`` in hours, as a line names it."""
    value = span.total_seconds() / 3600
    return f"{value:g} hour" + ("" if value == 1 else "s")


def decide(
    resolution: ownership.OwnershipResolution,
    instance: int,
    issue_number: int,
    *,
    only_when_due: bool,
) -> Renewal:
    """Whether the clone numbered ``instance`` renews its claim on issue
    ``issue_number``, from the issue's fold with its lapse judged, and why.
    With ``only_when_due``, a claim whose last renewal is younger than
    :func:`interval` is not renewed. Outcome :data:`RENEW` means a renewal is to
    be posted."""
    n = issue_number
    lapse = resolution.lapse
    if lapse is None or lapse.in_progress is False:
        return Renewal(
            NO_LAPSE,
            f"[ok] ownership: #{n} is no Task In Progress, whose claim alone lapses, so its "
            "claim needs no renewal.",
        )
    judgement = resolution.judgement(instance)
    if judgement is None:
        return Renewal(
            NOT_HELD,
            f"[refused] ownership: this clone, instance {instance}, holds no claim on #{n}, so "
            "it renews none.",
        )
    if judgement.verdict == ownership.UNJUDGED:
        return Renewal(
            UNJUDGED,
            f"[warn] ownership: this clone's claim on #{n} cannot be judged, since "
            f"{judgement.reason}, so it is not renewed. Run this again.",
        )
    if judgement.verdict == ownership.VOID:
        return Renewal(
            NOT_HELD,
            f"[refused] ownership: this clone's claim on #{n} no longer counts, since "
            f"{judgement.reason}, so it is not renewed (DEC-059 point 9).",
        )
    winner = min(resolution.claimants)
    if winner != instance:
        return Renewal(
            NOT_HELD,
            f"[refused] ownership: the claim of instance {winner}, a lower number, holds #{n} "
            "beside this clone's, so this clone's claim is not renewed (DEC-035 point 6).",
        )
    if (
        only_when_due
        and judgement.renewed is not None
        and lapse.now is not None
        and lapse.now - judgement.renewed < interval(lapse.limit)
    ):
        return Renewal(NOT_DUE, "")
    return Renewal(RENEW, "")


def post(
    gh: Gh,
    issue_number: int,
    *,
    instance: int,
    seat: str,
    seat_number: int,
    key: str,
    limit: timedelta,
    versions: Any = None,
) -> Renewal:
    """Post the renewal of the claim of ``seat``, its number ``seat_number`` and
    the clone's ``key``, on issue ``issue_number``, through the seam's writer."""
    args = ownership.ownership_event_comment_args(
        issue_number=issue_number,
        versions=versions,
        event=ownership.RENEW,
        instance=instance,
        seat=seat,
        seat_number=seat_number,
        clone=key,
    )
    proc = gh(args)
    if getattr(proc, "returncode", 1) != 0:
        said = str(getattr(proc, "stderr", "") or "").strip().splitlines()
        cause = said[-1] if said else f"gh exited {getattr(proc, 'returncode', '?')}"
        return Renewal(
            FAILED, f"[warn] ownership: the renewal of the claim on #{issue_number} failed: {cause}"
        )
    return Renewal(
        RENEWED,
        f"[ok] ownership: renewed the claim of seat {seat} on #{issue_number}. Renew it again "
        f"within {hours(interval(limit))}; it lapses {hours(limit)} after its last renewal "
        "(DEC-059 point 9).",
    )
