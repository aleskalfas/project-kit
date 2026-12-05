"""The hold on a completed close of an issue that claims a deferred build
([project-management:DEC-087-deferred-builds-claimed] point 5).

An issue claims a deferred build with a ``Builds:`` line in its ``## Deferred builds``
section (DEC-087 point 1, read through ``_lib/build_claims``). When the capability
closes such an issue as completed, :func:`find` asks the backbone, for each point the
issue claims, whether an artefact marks it, and holds the close for the person who
authorises it unless one does. The closes that ask are every completed close the
capability makes:

- **a merge that closes the issue:** ``merge-pr``, ``done-work`` and ``land-work`` ask
  at the change's head and at the default branch's tip, since the artefact that
  carries the build out may land with the change or may have landed before;
- **a close with no merge:** ``close-issue --mode=completed`` (``manual-completed``)
  and ``--mode=cascade-eligibility-close``, which ask at the default branch's tip,
  and ``--mode=pr-merge --pr <M>`` on an open leaf the merge of M left open, which
  asks at M's head and at the tip, as a merge does.

For each point:

- **shown built:** an artefact marks it at a commit asked. Nothing is held for it.
- **not shown built:** the close is held.
- **no answer:** where the backbone gives no answer, the point is not shown built,
  and is held the same way, said to be unanswered.
- **no longer owed:** a point the head, or for a close with no merge the default
  branch's tip, does not hold as a deferred build owed is not asked about. Where the
  backbone could not read every record file, a point it does not list could be in one,
  so it is held, unanswered.

The person's go-ahead names each point held: ``--close-unmarked <point>``, or a yes at
a terminal asked once the hold is shown. A run authorised before the hold was shown,
a ``--yes`` that names no such point, stops (DEC-087 point 5). The go-ahead ends the
duty to claim the point, which then owes only a mark, and the view of the work lists
it as closed as completed, not shown built.

A close as not planned holds nothing, and ends no duty: :func:`left_unclaimed` names
each point it leaves that no other open issue claims, for the command to say so.

Each hold shows the other open issues that claim the point, read once from the
tracker (:func:`open_claimants`), since several issues may claim one point. A listing
that cannot be read in full still holds the close, and says so.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from _lib import backbone, build_claims, default_branch, issue_list, pr_head
from _lib.containment import CORPUS_CEILING

#: The flag that gives the person's go-ahead on a point, once a point a line.
GO_AHEAD = "--close-unmarked"
GO_AHEAD_DEST = "close_unmarked"

#: How a held point's line begins.
TAG = "[deferred build not shown built]"

#: How many open issues are listed to find the other claims on a point.
LIMIT = CORPUS_CEILING

Runner = build_claims.Runner
Fetch = Callable[[str, pr_head.Source], "str | None"]


@dataclass(frozen=True)
class Closing:
    """An issue a close completes, by its number and its body."""

    number: int
    body: str


@dataclass(frozen=True)
class Claimants:
    """The open issues that claim each point, as the tracker lists them, and why the
    listing is not whole (``problem``), None where it is."""

    by_point: Mapping[str, tuple[int, ...]] = field(default_factory=dict[str, tuple[int, ...]])
    problem: str | None = None

    def of(self, point: str, *, besides: Iterable[int] = ()) -> tuple[int, ...]:
        """The open issues that claim ``point``, save those of ``besides``."""
        left_out = set(besides)
        return tuple(n for n in self.by_point.get(point, ()) if n not in left_out)


@dataclass(frozen=True)
class Held:
    """A point a close is held for: the issue that claims it, its start as the record
    writes it, None where the backbone gave none, why the backbone gave no answer for
    it, None where it answered, and the other open issues that claim it, with why
    those could not be read in full."""

    point: str
    issue: int
    start: str | None = None
    unanswered: str | None = None
    claimants: tuple[int, ...] = ()
    claimants_unread: str | None = None

    def line(self) -> str:
        """The point as the person is shown it, on one line."""
        start = f", built once {self.start}" if self.start else ""
        why = (
            f"the backbone gave no answer whether an artefact marks it ({self.unanswered})"
            if self.unanswered
            else "no artefact marks it"
        )
        if self.claimants:
            others = f"Open issues that claim it too: {_issues(self.claimants)}."
        else:
            others = "No other open issue claims it."
        if self.claimants_unread:
            others += f" The open issues could not be read in full: {self.claimants_unread}."
        return (
            f"{TAG} {self.point}, claimed by #{self.issue}{start}: {why}. {others} "
            "Have the change mark the point, or go ahead: the close ends the duty to "
            "claim it, and it stays owed a mark."
        )


@dataclass(frozen=True)
class Hold:
    """The points a close is held for, none where nothing holds it."""

    held: tuple[Held, ...] = ()

    @property
    def points(self) -> tuple[str, ...]:
        """Each point held, once, in the order the closes claim them."""
        return tuple(dict.fromkeys(h.point for h in self.held))

    def uncovered(self, go_ahead: Iterable[str]) -> Hold:
        """What is left held once the person went ahead on each point of
        ``go_ahead``."""
        given = set(go_ahead)
        return Hold(tuple(h for h in self.held if h.point not in given))

    def lines(self) -> list[str]:
        """A line for each point held."""
        return [h.line() for h in self.held]

    def flags(self) -> list[str]:
        """The flags that give the go-ahead on each point held."""
        return [word for point in self.points for word in (GO_AHEAD, point)]

    def refusal(self, close: str, command: str) -> str:
        """Why a run authorised before the hold was shown stops: ``close`` names what
        was held, and ``command`` the run to give again with the go-ahead."""
        points = ", ".join(self.points)
        return (
            f"[held] {close} is held for the person: nothing shows {points} built, and "
            "the authorisation was given before the hold was shown (DEC-087 point 5).\n"
            "          → Show the person the points above. On their go-ahead, run "
            f"`{command} {' '.join(self.flags())}`; or have the change mark each point, "
            "then run again."
        )


def add_argument(parser: Any) -> None:
    """Add the go-ahead flag to a command's ``parser``."""
    parser.add_argument(
        GO_AHEAD,
        dest=GO_AHEAD_DEST,
        action="append",
        default=[],
        metavar="POINT",
        help=(
            "The person's go-ahead on a deferred build the close is held for: close "
            "as completed though no artefact marks POINT, such as `PRJ-012#4`. "
            "Repeatable, once a point. The go-ahead ends the duty to claim the point, "
            "which stays owed a mark (DEC-087 point 5)."
        ),
    )


def claims(closing: Sequence[Closing]) -> bool:
    """Whether any of ``closing`` claims a point, so a close has anything to ask."""
    return any(build_claims.read(c.body).points for c in closing)


def find(
    closing: Sequence[Closing],
    *,
    root: Path,
    claimants: Callable[[], Claimants],
    head: str | None = None,
    source: pr_head.Source | None = None,
    run: Runner = backbone.run,
    fetch: Fetch = pr_head.fetch_head,
) -> Hold:
    """The points ``closing``'s completed close is held for, as the module docstring
    says. ``head`` is the change's head for a merge, fetched from ``source`` where this
    clone lacks it, and None for a close with no merge. ``claimants`` lists the open
    issues that claim each point, called only where a point is held. An issue that
    claims nothing asks the backbone nothing."""
    claimed = [(c.number, p) for c in closing for p in build_claims.read(c.body).points]
    if not claimed:
        return Hold()
    tip, tip_problem = _default_tip(root, run)
    missing = fetch(head, source) if head and source is not None else None
    owed_at = head or tip
    if missing is not None:
        owed = build_claims.Owed(problem=missing)
    elif owed_at is None:
        owed = build_claims.Owed(problem=tip_problem)
    else:
        owed = build_claims.owed(owed_at, cwd=root, run=run)
    asked = [held for number, point in claimed if (held := _owed(number, point, owed))]
    if not asked:
        return Hold()
    points = [h.point for h in asked]
    commits: list[tuple[str | None, str | None]] = []
    if head:
        commits.append((None if missing else head, missing))
    if tip is not None or tip_problem is not None:
        commits.append((tip, tip_problem))
    answers = [
        build_claims.marks(points, at, cwd=root, run=run)
        if at is not None
        else {p: build_claims.Shown(p, built=False, answered=False, why=problem) for p in points}
        for at, problem in commits
    ]
    held = [h for h in (_shown(h, answers) for h in asked) if h is not None]
    if not held:
        return Hold()
    listed = claimants()
    numbers = [c.number for c in closing]
    return Hold(
        tuple(
            replace(
                h,
                claimants=listed.of(h.point, besides=numbers),
                claimants_unread=listed.problem,
            )
            for h in held
        )
    )


def _default_tip(root: Path, run: Runner) -> tuple[str | None, str | None]:
    """The default branch's commit, or why it could not be read. Both None where the
    branch has no commit yet: nothing there owes or marks a point."""
    try:
        branch = default_branch.read(cwd=root, run=run).default_branch
    except default_branch.Unanswered as exc:
        return None, f"the default branch could not be read: {exc}"
    if branch.unborn:
        return None, None
    if branch.commit is None:
        return None, f"the default branch `{branch.name}` resolves to no commit"
    return branch.commit, None


def _owed(number: int, point: str, owed: build_claims.Owed) -> Held | None:
    """The point as the close asks about it, or None where the state does not owe it."""
    if owed.problem is not None:
        return Held(point, number, unanswered=owed.problem)
    build = owed.build(point)
    if build is None:
        if owed.whole:
            return None
        unread = ", ".join(owed.unread) or "some record files"
        return Held(point, number, unanswered=f"the backbone could not read {unread}")
    if not build.owed:
        return None
    return Held(point, number, start=build.start)


def _shown(asked: Held, answers: Sequence[Mapping[str, build_claims.Shown]]) -> Held | None:
    """``asked`` as held, or None where an artefact marks its point at a commit asked.
    A point no commit answered for is said to be unanswered."""
    said = [a[asked.point] for a in answers if asked.point in a]
    if any(s.built for s in said):
        return None
    why = asked.unanswered or next((s.why for s in said if not s.answered), None)
    if not said and why is None:
        why = "no commit could be asked"
    return replace(asked, unanswered=why)


def open_claimants(
    config: dict[str, Any], *, gh_call: issue_list.GhCall | None = None
) -> Claimants:
    """The open issues that claim each point, from one listing of the open issues and
    their bodies, read through the one reader."""
    listing = issue_list.list_issue_nodes(
        config, state="open", limit=LIMIT, fields="number,body", gh_call=gh_call
    )
    if listing.rows is None:
        return Claimants(problem=f"the open issues could not be listed: {listing.why}")
    found: dict[str, list[int]] = {}
    for row in listing.rows:
        number = row.get("number") if isinstance(row, Mapping) else None
        if not isinstance(number, int):
            continue
        for point in build_claims.read(str(row.get("body") or "")).points:
            found.setdefault(point, []).append(number)
    problem = f"only the first {LIMIT} were listed" if listing.returned >= LIMIT else None
    return Claimants({p: tuple(n) for p, n in found.items()}, problem)


def left_unclaimed(closed: Closing, claimants: Callable[[], Claimants]) -> list[str]:
    """For a close as not planned, a line for each point ``closed`` claims that no
    other open issue claims, none where it claims nothing. The close holds nothing,
    and the view of the work lists such a point as unclaimed (DEC-087 points 5 and
    6). ``claimants`` is called only where ``closed`` claims a point."""
    points = build_claims.read(closed.body).points
    if not points:
        return []
    listed = claimants()
    lines: list[str] = []
    for point in points:
        if listed.of(point, besides=(closed.number,)):
            continue
        unread = (
            f" (the open issues could not be read in full: {listed.problem})"
            if listed.problem
            else ""
        )
        lines.append(
            f"[deferred build left unclaimed] #{closed.number} claimed {point}, and no "
            f"other open issue claims it{unread}. Where the point is still owed, file "
            "an issue that claims it."
        )
    return lines


def _issues(numbers: Sequence[int]) -> str:
    return ", ".join(f"#{n}" for n in numbers)
