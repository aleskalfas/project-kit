"""How a listing signs each open issue by its owner (DEC-035 point 7).

A listing shows every open issue signed ``mine``, ``other instance`` or
``unclaimed``, and a flag narrows it to this instance's own. Each sign comes
from the ownership seam's fold of the issue's whole log, as the clash guard
folds it (``_lib/instance_claims.read_owner``, ADR-041 points 1 and 3), so every
instance signs an issue alike:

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

Pure: the caller reads the listing and folds each issue, and this module decides
the sign and the line a person reads.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from _lib import instance_claims as claims
from _lib import instance_ownership as ownership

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
