"""How a listing signs each open issue by its owner (DEC-035 point 7).

A listing shows every open issue signed ``mine``, ``other instance`` or
``unclaimed``, and a flag narrows it to this instance's own. Each sign comes
from the ownership seam's fold of the issue's whole log, as the clash guard
folds it (``_lib/instance_claims.read_owner``, ADR-041 points 1 and 3), so every
instance signs an issue alike, save where owner summaries are kept (below):

- **mine:** the claim that wins is this clone's instance, made from its
  account. A clone that only reads, under a credential that names no user's
  account, owns nothing, so it signs nothing ``mine``.
- **other instance:** another instance's claim holds the issue, or a claim the
  fold cannot judge, which no consumer takes for free (ADR-041 point 5). The
  sign names it, with its seat where its claim names one, and the account whose
  markers were folded where that is not this clone's.
- **unclaimed:** no claim holds the issue, the *commons* (DEC-035 point 3).
- **unread:** the issue, or its whole log, could not be read, so whose it is
  cannot be told. Narrowed to this instance's own, such an issue stays, since it
  may be this clone's.

Where owner summaries are kept
------------------------------
Where the topology records where owner summaries live
([project-management:DEC-086-owner-summary]), the listing reads each issue's
summary, and the region of the seat it names, in the call that lists the issues,
and folds no log (ADR-108 point 9). The summary is read as the pool reads it
(``_lib/task_pool.summary_offers``), so the two never judge one apart, and
:func:`sign_of_summary` signs it: ``mine`` where it names this clone's seat,
``other instance`` where it names a seat that holds the issue, ``unclaimed``
where it names no owner, and ``unread``, saying why, where it cannot hold. A
summary is a hint: the comments decide every write (DEC-086 point 1).

Pure: the caller reads the listing and folds each issue, or reads its summary,
and this module decides the sign and the line a person reads.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from _lib import instance_claims as claims
from _lib import instance_ownership as ownership
from _lib import task_pool

MINE = "mine"
OTHER = "other instance"
UNCLAIMED = "unclaimed"
UNREAD = "unread"


@dataclass(frozen=True)
class Signed:
    """One open issue, signed by its owner. ``owner`` names the other instance,
    for ``other instance``, and is empty otherwise."""

    number: int
    title: str
    assignees: tuple[str, ...]
    sign: str
    owner: str = ""

    def line(self) -> str:
        """The line a listing prints for the issue."""
        mark = f"{self.sign}: {self.owner}" if self.owner else self.sign
        who = " ".join(f"@{a}" for a in self.assignees) or "unassigned"
        return f"#{self.number}  [{mark}]  {self.title}  ({who})"


def sign(resolution: ownership.OwnershipResolution | None, clone: claims.Clone) -> tuple[str, str]:
    """The sign of an issue whose fold is ``resolution``, for this clone, and
    the owner it names: ``resolution`` is None where the issue could not be
    read."""
    if resolution is None:
        return UNREAD, ""
    if not resolution.claimants:
        return UNCLAIMED, ""
    first = min(resolution.claimants)
    mine = (
        not clone.reads_only
        and resolution.assignee == clone.login
        and first == clone.instance
        and first in resolution.owners
    )
    if mine:
        return MINE, ""
    account = resolution.assignee
    whose = f" of @{account}" if account and account != clone.login else ""
    return OTHER, f"{claims.owner_named(resolution, first)}{whose}"


def signed(
    row: dict[str, Any], resolution: ownership.OwnershipResolution | None, clone: claims.Clone
) -> Signed:
    """The listing's ``row`` of an issue, signed by its fold."""
    mark, owner = sign(resolution, clone)
    return Signed(_number(row), str(row.get("title") or ""), _assignees(row), mark, owner)


def sign_of_summary(
    offer: task_pool.Offer, clone: claims.Clone, holder: str | None
) -> tuple[str, str]:
    """The sign of an issue whose summary the pool's reading made ``offer`` of,
    for this clone, and the owner it names. ``holder`` is the account the
    region of the seat it names shows holding it, where it shows one."""
    if offer.verdict == task_pool.OWN:
        return MINE, ""
    if offer.verdict == task_pool.HELD and offer.seat is not None:
        number = next((s.number for s in clone.seats if s.name == offer.seat), None)
        named = f"seat {offer.seat}" + (f", instance {number}" if number is not None else "")
        whose = f" of @{holder}" if holder and holder != clone.login else ""
        return OTHER, f"{named}{whose}"
    if offer.holds:
        return UNCLAIMED, ""
    return UNREAD, offer.why


def signed_by_summary(
    row: dict[str, Any], offer: task_pool.Offer, clone: claims.Clone, holder: str | None
) -> Signed:
    """The listing's ``row`` of an issue, signed by its summary."""
    mark, owner = sign_of_summary(offer, clone, holder)
    return Signed(_number(row), str(row.get("title") or ""), _assignees(row), mark, owner)


def unsigned(row: dict[str, Any]) -> str:
    """The line a listing prints for an issue it does not sign."""
    who = " ".join(f"@{a}" for a in _assignees(row)) or "unassigned"
    return f"#{_number(row)}  {row.get('title') or ''}  ({who})"


def narrowed(rows: Iterable[Signed]) -> list[Signed]:
    """The issues this instance owns, and those whose owner could not be read."""
    return [r for r in rows if r.sign in (MINE, UNREAD)]


def _number(row: dict[str, Any]) -> int:
    number = row.get("number")
    return number if isinstance(number, int) else 0


def _assignees(row: dict[str, Any]) -> tuple[str, ...]:
    return tuple(
        str(a.get("login"))
        for a in row.get("assignees") or []
        if isinstance(a, dict) and a.get("login")
    )
