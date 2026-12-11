"""The deferred builds the view of the work lists
([project-management:DEC-087-deferred-builds-claimed] point 6).

A record may leave a point to build later, once something outside the planned work
happens, and an open issue claims each such *deferred build* until it is built
(COR-076 points 4 and 5). The ladder of the work (``_lib/ladder``) lists them after
its steps and before its legend, whichever EPICs it shows, since a deferred build
belongs to no EPIC until an issue claims it, and a watch issue has no parent.
:func:`read` reads them from the default branch, through the backbone, and from every
issue of the tracker, through the one reader of claims (``_lib/build_claims``):

- **Unclaimed** (:attr:`Listing.unclaimed`): a deferred build owed, marked by no
  artefact, and claimed by no open issue and by no issue closed as completed. Each is
  shown with each closed issue that claimed it, with how it closed.
- **Closed as completed, not shown built** (:attr:`Listing.closed`): a deferred build
  owed, marked by no artefact, and claimed by an issue that closed as completed. Each
  is shown with each such issue, and each open issue that still claims it. An issue
  closed with no reason recorded counts as closed as completed, as the ladder counts
  it done.
- **Claims that name no deferred build** (:attr:`Listing.stray`): an open issue's
  ``Builds:`` line whose point the default branch does not hold as a deferred build
  owed, or that names no point at all. A line naming a point is left out where its
  issue has an open wait on an issue other than a watch issue, since its record may be
  on its way; a wait on a watch issue does not count, as at filing
  (``_lib/claim_filing``).
- **Open watch issues** (:attr:`Listing.watches`): each with its start and each open
  claim that waits on it.

**Nothing untold is shown built.** A deferred build whose mark the backbone gives no
answer for is listed, said to be untold. Where the backbone does not say which builds
the default branch owes, no build and no stray claim is listed, and the listing says
so. Where its answer is not whole, a claim of a point it does not list is said to be
untold, never to name nothing. Each read that is not whole is said in
:attr:`Listing.reasons`, for the view to say above itself.

Nothing here writes.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from _lib import build_claims, claim_filing

_OPEN = "OPEN"
_COMPLETED = "COMPLETED"
#: How :func:`_closed` reads a close as completed, or one with no reason recorded.
_COMPLETED_WORDS = "completed"
#: How a closed issue's state reason reads, where it is not completed.
_CLOSES = {"NOT_PLANNED": "not planned", "DUPLICATE": "as a duplicate"}

#: Gives a title in plain words, as the ladder gives a step's.
Words = Callable[[str], str]
#: Reads the deferred builds' marks: ``build_claims.marks`` at the default branch.
Marks = Callable[[Sequence[str]], Mapping[str, build_claims.Shown]]
#: Reads what an open claiming issue's waits say of its claims, from its number and
#: its body: ``claim_filing.claim_waits``.
WaitsOf = Callable[[int, str], claim_filing.ClaimWaits]


@dataclass(frozen=True)
class Claimant:
    """An issue that claims a deferred build: its number, its title in plain words,
    and how it closed, None while it is open."""

    number: int
    words: str
    closed: str | None = None


@dataclass(frozen=True)
class Unbuilt:
    """A deferred build owed and not shown built: its point as a claim names it, its
    start, None where none is written, the issues that claimed it and closed as
    completed, those that closed otherwise, those still open, and why the backbone
    could not tell whether an artefact marks it, None where it could."""

    point: str
    start: str | None
    completed: tuple[Claimant, ...] = ()
    dropped: tuple[Claimant, ...] = ()
    open: tuple[Claimant, ...] = ()
    untold: str | None = None


@dataclass(frozen=True)
class Stray:
    """An open issue's ``Builds:`` line that names no deferred build the default
    branch owes: the issue, the line as read, and why. ``untold`` where whether the
    default branch owes its point could not be told."""

    claimant: Claimant
    line: str
    why: str
    untold: bool = False


@dataclass(frozen=True)
class Watching:
    """An open watch issue: the issue, each start its lines name, and each open claim
    that waits on it."""

    watch: Claimant
    starts: tuple[str, ...]
    claims: tuple[Claimant, ...] = ()


@dataclass(frozen=True)
class Listing:
    """What the view of the work lists of the deferred builds, each way its reads
    were not whole, and why no build could be listed, None where the backbone said
    which builds the default branch owes."""

    unclaimed: tuple[Unbuilt, ...] = ()
    closed: tuple[Unbuilt, ...] = ()
    stray: tuple[Stray, ...] = ()
    watches: tuple[Watching, ...] = ()
    reasons: tuple[str, ...] = ()
    untold: str | None = None

    @property
    def empty(self) -> bool:
        return not (self.unclaimed or self.closed or self.stray or self.watches)


# ---- reading -------------------------------------------------------------------------


def read(
    issues: Mapping[int, Mapping[str, Any]],
    *,
    owed: build_claims.Owed,
    marks: Marks,
    waits_of: WaitsOf,
    words: Words,
) -> Listing:
    """The listing, from ``issues``, every issue of the tracker as its listing's rows
    give it (its ``title``, ``body``, ``state`` and ``stateReason``), and from what the
    default branch owes (``owed``), as the module docstring says."""
    claims: dict[int, build_claims.Lines] = {}
    people: dict[int, Claimant] = {}
    for number, row in sorted(issues.items()):
        lines = build_claims.read(str(row.get("body") or ""))
        if lines.any:
            claims[number] = lines
            people[number] = Claimant(number, words(str(row.get("title") or "")), _closed(row))
    claiming = {
        number: waits_of(number, str(issues[number].get("body") or ""))
        for number, lines in claims.items()
        if people[number].closed is None and lines.claims
    }
    reasons = [
        f"the waits of {_ref(people[number])} on {_and(said.unread)} could not be read, so "
        "whether it waits on a watch issue cannot be told"
        for number, said in claiming.items()
        if said.unread
    ]
    watches = tuple(
        Watching(
            people[number],
            tuple(w.start for w in lines.watches),
            tuple(people[n] for n, said in claiming.items() if number in said.watches),
        )
        for number, lines in claims.items()
        if lines.is_watch and people[number].closed is None
    )
    if owed.problem is not None:
        reasons.append(
            f"which deferred builds the default branch owes could not be told ({owed.problem}), "
            "so none is listed as unclaimed or closed, and no claim as naming none"
        )
        return Listing(watches=watches, reasons=tuple(reasons), untold=owed.problem)
    if not owed.whole:
        reasons.append(
            f"the backbone could not read {_and(owed.unread)} in full, so a deferred build "
            "it names may be missing from the list"
        )
    unclaimed, closed = _unbuilt(owed, claims, people, marks, reasons)
    stray = _stray(owed, claims, people, claiming)
    return Listing(unclaimed, closed, stray, watches, tuple(reasons))


def _unbuilt(
    owed: build_claims.Owed,
    claims: Mapping[int, build_claims.Lines],
    people: Mapping[int, Claimant],
    marks: Marks,
    reasons: list[str],
) -> tuple[tuple[Unbuilt, ...], tuple[Unbuilt, ...]]:
    """Each deferred build owed and not shown built that no open issue alone claims:
    unclaimed, and closed as completed."""
    candidates: list[Unbuilt] = []
    for build in owed.builds:
        if not build.owed:
            continue
        claimants = [people[n] for n, lines in claims.items() if build.key in lines.points]
        completed = tuple(c for c in claimants if c.closed == _COMPLETED_WORDS)
        still_open = tuple(c for c in claimants if c.closed is None)
        if still_open and not completed:
            continue
        dropped = tuple(c for c in claimants if c.closed not in (None, _COMPLETED_WORDS))
        candidates.append(Unbuilt(build.key, build.start, completed, dropped, still_open))
    shown = marks([c.point for c in candidates]) if candidates else {}
    unclaimed: list[Unbuilt] = []
    closed: list[Unbuilt] = []
    untold: dict[str, list[str]] = {}
    for candidate in candidates:
        mark = shown.get(candidate.point)
        if mark is not None and mark.built:
            continue
        if mark is None or not mark.answered:
            why = (mark.why if mark is not None else None) or "the backbone gave no answer"
            untold.setdefault(why, []).append(candidate.point)
            candidate = replace(candidate, untold=why)
        (closed if candidate.completed else unclaimed).append(candidate)
    reasons.extend(
        f"whether an artefact marks {_and(points)} could not be told ({why}), so each is "
        "listed as not shown built"
        for why, points in untold.items()
    )
    return tuple(unclaimed), tuple(closed)


def _stray(
    owed: build_claims.Owed,
    claims: Mapping[int, build_claims.Lines],
    people: Mapping[int, Claimant],
    claiming: Mapping[int, claim_filing.ClaimWaits],
) -> tuple[Stray, ...]:
    """Each open issue's ``Builds:`` line that names no deferred build the default
    branch owes."""
    stray: list[Stray] = []
    for number, said in claiming.items():
        for claim in claims[number].claims:
            if claim.point is None:
                stray.append(Stray(people[number], claim.line, f"it {claim.why}"))
                continue
            build = owed.build(claim.point)
            if (build is not None and build.owed) or said.open:
                continue
            if not owed.whole:
                why = "whether the default branch owes it could not be told"
                stray.append(Stray(people[number], claim.line, why, untold=True))
                continue
            stray.append(
                Stray(people[number], claim.line, f"the default branch {claim_filing.held(build)}")
            )
    return tuple(stray)


def _closed(row: Mapping[str, Any]) -> str | None:
    """How the issue closed, None while it is open: completed, also where no reason
    is recorded, not planned, or the tracker's reason in plain words."""
    if str(row.get("state") or "").upper() == _OPEN:
        return None
    reason = str(row.get("stateReason") or "").upper()
    if not reason or reason == _COMPLETED:
        return _COMPLETED_WORDS
    return _CLOSES.get(reason, reason.lower().replace("_", " "))


# ---- rendering -------------------------------------------------------------------------


def render(listing: Listing, *, numbers: bool = False) -> list[str]:
    """The listing for a person, as lines of the view of the work: each group that
    holds anything, its items in plain words, a point by its record and point.
    ``numbers`` adds each issue's number."""
    out = ["Deferred builds, as the default branch holds them"]
    if listing.untold is not None:
        out.append(
            "  Which deferred builds the default branch owes could not be told, so none is "
            f"listed, and no claim is listed as naming none: {listing.untold}"
        )
    elif listing.empty:
        out.append(
            "  Nothing to list: each deferred build owed is claimed by an open issue or "
            "shown built, each claim names one, and no watch issue is open."
        )
    if listing.unclaimed:
        out.append("  Owed, and claimed by no open issue:")
        out.extend(f"    - {_unclaimed(item, numbers)}" for item in listing.unclaimed)
    if listing.closed:
        out.append("  Closed as completed, not shown built:")
        out.extend(f"    - {_closed_item(item, numbers)}" for item in listing.closed)
    if listing.stray:
        out.append("  Claims that name no deferred build:")
        out.extend(
            f"    - {_named(item.claimant, numbers)}: `{item.line}` — {item.why}"
            for item in listing.stray
        )
    if listing.watches:
        out.append("  Open watch issues:")
        out.extend(f"    - {_watching(item, numbers)}" for item in listing.watches)
    return out


def _unclaimed(item: Unbuilt, numbers: bool) -> str:
    parts = [_point(item)]
    if item.dropped:
        parts.append(
            "claimed before by "
            + "; ".join(f"{_named(c, numbers)}, closed {c.closed}" for c in item.dropped)
        )
    return " — ".join(parts + _untold(item))


def _closed_item(item: Unbuilt, numbers: bool) -> str:
    parts = [_point(item), "closed as completed by " + _list(item.completed, numbers)]
    if item.open:
        parts.append("still claimed by " + _list(item.open, numbers))
    return " — ".join(parts + _untold(item))


def _watching(item: Watching, numbers: bool) -> str:
    starts = "; ".join(start or "(no start written)" for start in item.starts)
    said = f"{_named(item.watch, numbers)}, watching for: {starts}"
    if item.claims:
        return f"{said} — waited on by {_list(item.claims, numbers)}"
    return f"{said} — no open claim waits on it, so it may be closed as not planned"


def _point(item: Unbuilt) -> str:
    start = f"start: {item.start}" if item.start else "no start written"
    return f"{item.point}, {start}"


def _untold(item: Unbuilt) -> list[str]:
    if item.untold is None:
        return []
    return [f"whether an artefact marks it could not be told: {item.untold}"]


def _list(claimants: Sequence[Claimant], numbers: bool) -> str:
    return _and([_named(c, numbers) for c in claimants])


def _named(claimant: Claimant, numbers: bool) -> str:
    return f"“{claimant.words}”" + (f" (#{claimant.number})" if numbers else "")


def _ref(claimant: Claimant) -> str:
    return f"“{claimant.words}” (#{claimant.number})"


def _and(items: Sequence[str]) -> str:
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return f"{', '.join(items[:-1])} and {items[-1]}"
