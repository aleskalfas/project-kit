"""What filing an issue and editing its body check of its claims on deferred builds
and of its watch ([project-management:DEC-087-deferred-builds-claimed] points 1 to 3).

``create-issue`` and ``edit-issue`` check each ``Builds:`` and ``Watches:`` line of the
body they write, read through the one reader (``_lib/build_claims``). :func:`check`
gives, as hard rejects (DEC-014):

- **a ``Builds:`` line that is no claim:** its point is not in the form DEC-087 point
  1 gives, or it names a capability's record without its capability
- **a ``Watches:`` line with no start**
- **a ``Watches:`` line beside a ``Builds:`` line,** since a watch issue claims nothing
- **a watch issue given a parent,** an issue or a milestone, since a watch issue sits
  under nothing (DEC-087 point 2)

and, for an issue that claims a point, as warnings:

- **a point the default branch does not hold as a deferred build owed,** where the
  issue records no open wait on another issue. A claim filed while its record is still
  proposed waits on the issue whose change proposes it, so a claim with neither names
  nothing that owes a build. Which builds are owed is asked of the backbone only
  where no open wait settles it, and where it cannot tell, that is said.
- **no wait on a watch issue,** the issue that stands for the build's start.

A wait counts whatever form it is recorded in: the body's typed lines, the waits the
command writes, and, for an issue already filed, its links, as ``_lib/wait_filing``
reads them. A wait is open unless its work has landed; one whose end cannot be told
counts as open. A wait on a watch issue is not counted as the open wait that excuses
a point the default branch does not owe: a watch issue names no record, so it is
never the issue whose change proposes one, and every claim waits on one while its
start has not come. :func:`claim_waits` gives that reading of an issue's waits to the
view of the work too (``_lib/build_listing``). Each finding is ``(severity, label,
detail)``, as the body rules give them (``_lib/body_rules``). Nothing here writes.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib import body_rules, build_claims, containment, wait_filing, waits
from _lib.lifecycle_inference import integration_slug

#: The labels of what this module reports.
NO_CLAIM = "body.deferred-builds.no-claim"
NO_START = "body.deferred-builds.no-start"
WATCH_BESIDE_CLAIM = "body.deferred-builds.watch-beside-claim"
WATCH_PARENT = "body.deferred-builds.watch-parent"
NOT_OWED = "body.deferred-builds.not-owed"
NO_WATCH = "body.deferred-builds.no-watch"

HARD_REJECT = "hard-reject"
WARNING = "warning"

Finding = body_rules.Finding


def check(
    given: wait_filing.Body,
    *,
    reader: waits.Reader,
    parents: Sequence[str],
    owed: Callable[[], build_claims.Owed],
) -> list[Finding]:
    """What the ``## Deferred builds`` section of ``given`` reports, as the module
    docstring says. ``parents`` names each parent the issue has once the command has
    written, such as ``#5`` or ``milestone 3``, read by the caller only for a watch
    issue. ``owed`` reads the deferred builds the default branch owes, called only
    where a warning turns on it."""
    lines = build_claims.read(given.body)
    if not lines.any:
        return []
    findings: list[Finding] = []
    for claim in lines.claims:
        if claim.why is not None:
            findings.append(
                (
                    HARD_REJECT,
                    NO_CLAIM,
                    f"the line `{claim.line}` is no claim: it {claim.why} (DEC-087 point 1)",
                )
            )
    for watch in lines.watches:
        if not watch.start:
            findings.append(
                (
                    HARD_REJECT,
                    NO_START,
                    f"the line `{watch.line}` names no start: write the build's start "
                    "after it, word for word from the record's name (DEC-087 point 2)",
                )
            )
    if lines.watches and lines.claims:
        findings.append(
            (
                HARD_REJECT,
                WATCH_BESIDE_CLAIM,
                f"the `## {build_claims.SECTION}` section holds a `{build_claims.WATCHES}:` "
                f"line beside a `{build_claims.BUILDS}:` line: a watch issue claims no "
                "build, so file the claim as an issue of its own that waits on the watch "
                "issue (DEC-087 point 2)",
            )
        )
    if lines.watches and parents:
        findings.append(
            (
                HARD_REJECT,
                WATCH_PARENT,
                f"a watch issue has no parent, and this one is given {_and(parents)}: "
                "file it with none, and no first line naming one (DEC-087 point 2)",
            )
        )
    if lines.points:
        findings += _waits(given, lines.points, reader, owed)
    return findings


@dataclass(frozen=True)
class ClaimWaits:
    """What a claiming issue's waits say of its claims: whether one names an issue
    other than a watch issue whose work has not landed (``open``), each watch issue
    it waits on, and each waited issue whose record could not be read, with why."""

    open: bool
    watches: tuple[int, ...]
    unread: tuple[str, ...]


def claim_waits(
    given: wait_filing.Body,
    reader: waits.Reader,
    *,
    issue_of: Callable[[int], Mapping[str, Any] | containment.UnreadIssue] | None = None,
) -> ClaimWaits:
    """What ``given``'s waits say of its claims, as the module docstring counts them.
    ``issue_of`` reads a waited issue, by default its record through ``reader``; a
    caller that holds a listing of the issues passes ``reader.issue``."""

    def record_of(number: int) -> Mapping[str, Any] | containment.UnreadIssue:
        record = reader.record(number)
        return record if isinstance(record, containment.UnreadIssue) else record.issue

    read_issue = issue_of or record_of
    slug = integration_slug(given.body)
    open_wait = False
    watches: list[int] = []
    unread: list[str] = []
    for number in sorted(wait_filing.waited_on(given, reader)):
        issue = read_issue(number)
        if isinstance(issue, containment.UnreadIssue):
            unread.append(f"#{number} ({issue.detail})")
        elif build_claims.read(str(issue.get("body") or "")).is_watch:
            # A watch issue names no record, so a wait on it is never the wait on the
            # issue that proposes one.
            watches.append(number)
            continue
        end, _why = reader.end(number, slug)
        if end != waits.ENDED:
            open_wait = True
    return ClaimWaits(open_wait, tuple(watches), tuple(unread))


def _waits(
    given: wait_filing.Body,
    points: tuple[str, ...],
    reader: waits.Reader,
    owed: Callable[[], build_claims.Owed],
) -> list[Finding]:
    """The warnings on a claiming issue's waits: on the claims, where no open wait
    names the issue whose change proposes their record, and on the watch issue."""
    said = claim_waits(given, reader)
    findings: list[Finding] = []
    if not said.open:
        findings += _owed(points, owed())
    if not said.watches:
        findings.append(_no_watch(list(said.unread)))
    return findings


def _owed(points: tuple[str, ...], reading: build_claims.Owed) -> list[Finding]:
    """A warning for each point the default branch does not hold as a deferred build
    owed, the issue recording no open wait on another issue."""
    if reading.problem is not None:
        return [
            (
                WARNING,
                NOT_OWED,
                f"whether the default branch owes {_and(points)} as a deferred build could "
                f"not be told: {reading.problem}",
            )
        ]
    findings: list[Finding] = []
    remedy = (
        "a claim filed before its record is accepted waits on the issue whose change "
        "proposes the record, so record that wait, or re-point the line (DEC-087 points "
        "2 and 3)"
    )
    for point in points:
        build = reading.build(point)
        if build is not None and build.owed:
            continue
        if not reading.whole:
            findings.append(
                (
                    WARNING,
                    NOT_OWED,
                    f"whether the default branch owes {point} as a deferred build could not "
                    f"be told: the backbone could not read {_and(reading.unread)} in full",
                )
            )
            continue
        findings.append(
            (
                WARNING,
                NOT_OWED,
                f"the issue claims {point}, the default branch {held(build)}, and the "
                f"issue records no open wait on another issue: {remedy}",
            )
        )
    return findings


def held(build: build_claims.Build | None) -> str:
    """What the default branch holds of a point a claim names and it does not owe:
    ``build`` is the deferred build its reading lists for the point, None for none."""
    if build is None:
        return "holds no such deferred build"
    if build.status == "proposed":
        return "holds its record as proposed"
    return "holds it as a deferred build no longer owed"


def _no_watch(unread: list[str]) -> Finding:
    """The warning of a claiming issue that records no wait on a watch issue."""
    if unread:
        return (
            WARNING,
            NO_WATCH,
            "whether the issue waits on a watch issue could not be told: the record of "
            f"{_and(unread)} could not be read",
        )
    return (
        WARNING,
        NO_WATCH,
        "the issue claims a deferred build and records no wait on a watch issue, which "
        "states the build's start: record a wait on one, filing it where the start has "
        f"none, with a `{build_claims.WATCHES}:` line in its `## {build_claims.SECTION}` "
        "section (DEC-087 point 2)",
    )


def _and(items: Sequence[str]) -> str:
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return f"{', '.join(items[:-1])} and {items[-1]}"
