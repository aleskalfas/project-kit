"""The check before writing as a Task's owner
([project-management:DEC-059-topology-of-seats] point 9, refined by
[project-management:DEC-086-owner-summary] points 1 and 5, [pkit:ADR-108] point 2).

In a project with a topology, a worker checks its claim on the Task before it
pushes, through ``renew-claim``, since a push passes through no command of the
capability. The check judges the fold of the Task's whole comment log, read
through the ownership seam's shared reader (``instance_claims.read_owner``),
and never the Task's owner summary, which steers only the listings.

What it decides
---------------
:func:`judge` reads the fold and writes nothing:

- **This clone's claim no longer counts,** since it lapsed, its seat no longer
  holds it, or the Task holds no claim of this clone's: the session pushes
  nothing (:data:`NOT_HELD`).
- **A claim on the Task cannot be judged,** this clone's or another's, whatever
  its number: the session writes nothing beside it (:data:`UNJUDGED`), as no
  consumer treats such a claim as free (ADR-041 point 5).
- **This clone's claim counts, and so does another seat's of a lower number:**
  the lower number wins (DEC-035 point 6), so this clone has lost a race its
  take did not see (:data:`LOST`). It posts an abandon, :func:`abandon`, so its
  claim never holds the Task once the winner's ends, and pushes nothing.
- **Otherwise its claim holds the Task** (:data:`HOLDS`).

:func:`abandon` posts the abandon through the ownership seam's writer, naming
the seat, its number and the clone's key of the claim it ends (ADR-108 point 3).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from _lib import instance_ownership as ownership

#: A ``gh`` runner: takes the argv, returns what ``subprocess.run`` returns.
Gh = Callable[[list[str]], Any]

# What the check decided.
HOLDS = "holds"
NOT_HELD = "not-held"
UNJUDGED = "unjudged"
LOST = "lost"


@dataclass(frozen=True)
class Check:
    """What the check decided, and the line that says why."""

    outcome: str
    line: str = ""


def judge(resolution: ownership.OwnershipResolution, instance: int, issue_number: int) -> Check:
    """Whether the clone numbered ``instance`` may write as the owner of issue
    ``issue_number``, from the fold of its whole log, ``resolution``."""
    n = issue_number
    own = resolution.judgement(instance)
    if own is None:
        return Check(
            NOT_HELD,
            f"[refused] ownership: this clone, instance {instance}, holds no claim on #{n}.",
        )
    if own.verdict == ownership.VOID:
        return Check(
            NOT_HELD,
            f"[refused] ownership: this clone's claim on #{n} no longer counts, since "
            f"{own.reason} (DEC-059 point 9).",
        )
    unjudged = resolution.unjudged
    if unjudged:
        return Check(
            UNJUDGED,
            f"[warn] ownership: {_unjudged(unjudged, instance)} on #{n}, so this clone writes "
            "nothing beside it (ADR-108 point 2). Run this again.",
        )
    winner = resolution.winner
    if winner is not None and winner != instance:
        return Check(
            LOST,
            f"[refused] ownership: the claim of {_named(resolution, winner)}, a lower number, "
            f"counts on #{n} beside this clone's, and the lower number wins (DEC-035 point 6).",
        )
    return Check(HOLDS)


def _unjudged(claims: tuple[ownership.ClaimJudgement, ...], instance: int) -> str:
    """The clause that names each claim the fold could not judge, and why."""
    named = [
        ("this clone's claim" if j.instance == instance else f"the claim of {_seat(j)}")
        + f" cannot be judged, since {j.reason}"
        for j in claims
    ]
    return "; ".join(named)


def _named(resolution: ownership.OwnershipResolution, instance: int) -> str:
    judgement = resolution.judgement(instance)
    if judgement is None:
        return f"instance {instance}"
    return _seat(judgement)


def _seat(judgement: ownership.ClaimJudgement) -> str:
    if not judgement.seat:
        return f"instance {judgement.instance}"
    return f"seat {judgement.seat}, instance {judgement.instance}"


def abandon(
    gh: Gh,
    issue_number: int,
    resolution: ownership.OwnershipResolution,
    instance: int,
    *,
    versions: Any = None,
) -> str | None:
    """Post the abandon that ends the claim of the clone numbered ``instance``
    on issue ``issue_number``, naming the seat, its number and the clone's key
    of that claim, as ``resolution`` holds it; the failure, or None."""
    proc = gh(
        ownership.ownership_event_comment_args(
            issue_number=issue_number,
            versions=versions,
            event="abandon",
            instance=instance,
            **ownership.end_fields(resolution, instance),
        )
    )
    if getattr(proc, "returncode", 1) == 0:
        return None
    said = str(getattr(proc, "stderr", "") or "").strip().splitlines()
    return said[-1] if said else f"gh exited {getattr(proc, 'returncode', '?')}"
