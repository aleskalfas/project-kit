"""What a change makes owed that no open issue claims
([project-management:DEC-087-deferred-builds-claimed] point 4).

A record may name a point it leaves to build later as a *deferred build*, and an open
issue claims each such build while it is owed (COR-076 point 4). Where a change merges
into the default branch, the capability checks it where it puts the change up for
review, and again before it merges it, a merge that lands work among them, and
refuses the change, as a hard reject ``--force`` does not clear, where it makes a
deferred build owed that no open issue claims.

What the change makes owed
--------------------------
Each deferred build the change's head holds as owed and its base does not, as the
backbone answers for each state (``pkit decisions deferred-builds --json --at``, read
through ``_lib/build_claims``): one named in a record the change accepts, a new
record among them; a name the change adds to a record the base already holds as
accepted; and one the change brings back into force, by overturning or replacing the
record that took it up, overturned it or replaced its record. The backbone lists the
records of the project's own alone, those it does not receive by sync. A build an
artefact marks at the head is built (``pkit friction marks --json --at``), and owes
no claim; one the backbone gives no answer for is not shown built, and owes one.

Who claims it
-------------
The project's open issues are listed once, where some build is owed, and each one's
``Builds:`` lines are read through the one reader (``_lib/build_claims``). A build is
claimed where an open issue the change does not close claims it, since an issue the
change closes is closed once it lands. A name the change adds to a record the base
already holds as accepted may be claimed by an issue the change closes too, for a
part already built, whose close the capability then holds for a person (DEC-087
point 5). Where the base lists no such build and holds its record accepted, the name
is the change's.

What refuses the change
-----------------------
Each build made owed that no issue claims, named with its record, its start and how
the change makes it owed; a state of which the backbone gives no answer; a list of
the open issues that could not be read in full, since it does not show that each
build is claimed; and a change that cannot be read. An answer of the backbone that is
not whole is warned of, naming the record files it could not read, and the builds it
does list are checked: a project's record out of shape would otherwise refuse every
change, which DEC-087 point 7 keeps these checks from.

The check needs no key (DEC-087 point 7), and a change into another branch than the
default branch, such as a Task's into its integration branch, meets none of it.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import (
    build_claims,
    change_waits,
    containment,
    issue_list,
    sync_switch,
    wait_filing,
    wait_gates,
)

#: The open issues a check reads, at most.
LIMIT = containment.CORPUS_CEILING
#: A record's status that makes its names owed.
ACCEPTED = "accepted"

#: Which issues claim each point, by the point; or why the open issues could not be
#: read in full.
Claims = Callable[[], "Mapping[str, tuple[int, ...]] | str"]


@dataclass(frozen=True)
class Reads:
    """What a check reads: the deferred builds a commit owes, which of some points an
    artefact marks at a commit, the open issues' claims, and the status a record's
    file gives at a commit, by the commit and the file's path."""

    owed: Callable[[str], build_claims.Owed]
    marks: Callable[[Sequence[str], str], Mapping[str, build_claims.Shown]]
    claims: Claims
    status: Callable[[str, str], str | None]


def check(change: change_waits.Change, reads: Reads) -> change_waits.Found:
    """What ``change`` makes owed that no open issue claims, as the module docstring
    says: each refusal, and each warning. A change into another branch than the
    default branch is checked for nothing."""
    if change.base != change.default:
        return change_waits.Found()
    warnings: list[str] = []
    head = reads.owed(change.head)
    if head.problem is not None:
        return _untold(head.problem)
    warnings += _not_whole(head, f"the change's head `{_short(change.head)}`")
    owing = [build for build in head.builds if build.owed]
    if not owing:
        return change_waits.Found(warnings=tuple(warnings))
    base = reads.owed(change.base_commit)
    if base.problem is not None:
        return _untold(base.problem)
    warnings += _not_whole(base, f"`{change.base}`")
    made = [build for build in owing if not _owed_at(base, build.key)]
    if not made:
        return change_waits.Found(warnings=tuple(warnings))
    shown = reads.marks([build.key for build in made], change.head)
    unbuilt = [build for build in made if not _built(shown, build.key)]
    if not unbuilt:
        return change_waits.Found(warnings=tuple(warnings))
    claims = reads.claims()
    if isinstance(claims, str):
        keys = ", ".join(f"`{build.key}`" for build in unbuilt)
        return change_waits.Found(
            refusals=(
                f"the change makes {keys} owed, and the open issues could not be read in full, "
                f"so whether an open issue claims each could not be told: {claims} (DEC-087 "
                "point 4)",
            ),
            warnings=tuple(warnings),
        )
    refusals: list[str] = []
    for build in unbuilt:
        added = _added_name(build, base, change, reads)
        claimants = claims.get(build.key, ())
        if any(added or number not in change.closes for number in claimants):
            continue
        refusals.append(_unclaimed(build, change, base, added, claimants))
    return change_waits.Found(tuple(refusals), tuple(warnings))


def _owed_at(state: build_claims.Owed, key: str) -> bool:
    found = state.build(key)
    return found is not None and found.owed


def _built(shown: Mapping[str, build_claims.Shown], key: str) -> bool:
    found = shown.get(key)
    return found is not None and found.built


def _added_name(
    build: build_claims.Build,
    base: build_claims.Owed,
    change: change_waits.Change,
    reads: Reads,
) -> bool:
    """Whether the change adds ``build``'s name to a record the base already holds as
    accepted: the base lists no such build, and holds its record accepted."""
    if base.build(build.key) is not None or not build.path:
        return False
    return reads.status(change.base_commit, build.path) == ACCEPTED


def _unclaimed(
    build: build_claims.Build,
    change: change_waits.Change,
    base: build_claims.Owed,
    added: bool,
    claimants: Collection[int],
) -> str:
    """The refusal of a build the change makes owed that no issue claims."""
    start = f'whose start is "{build.start}"' if build.start else "whose record writes no start"
    before = base.build(build.key)
    if added:
        how = f"the change names it in {build.record}, which `{change.base}` holds accepted"
    elif before is not None and before.status != "proposed":
        how = f"the change brings it back into force, where `{change.base}` holds it ended"
    else:
        how = f"the change makes {build.record} accepted"
    closed = ", ".join(f"#{number}" for number in sorted(claimants))
    who = (
        f"only {closed} claims it, which the change closes, so it is unclaimed once the change "
        "lands"
        if claimants
        else "no open issue claims it"
    )
    return (
        f"`{build.key}`, a deferred build of {build.record} {start}: {how}, and {who}. File an "
        f"open issue whose `## {build_claims.SECTION}` section holds "
        f"`{build_claims.BUILDS}: {build.key}`, or mark the point built (DEC-087 point 4)"
    )


def _untold(problem: str) -> change_waits.Found:
    return change_waits.Found(
        refusals=(
            f"which deferred builds the change makes owed could not be told: {problem} "
            "(DEC-087 point 4)",
        )
    )


def _not_whole(state: build_claims.Owed, where: str) -> list[str]:
    if state.whole:
        return []
    files = ", ".join(f"`{path}`" for path in state.unread) or "a record file"
    return [
        f"the backbone could not read {files} in full at {where}, so a deferred build the "
        "change makes owed may not be listed; the builds it lists are checked"
    ]


def _short(commit: str) -> str:
    return commit[:12]


# ---- the reads a gate hands the check ------------------------------------------------


def reads_of(root: Path, config: dict[str, Any]) -> Reads:
    """The reads of a check in the repository ``root``: the backbone's answers at each
    commit, the open issues listed once when first asked, and a record's status as each
    commit's file gives it."""
    git = change_waits.git_in(root)
    return Reads(
        owed=lambda commit: build_claims.owed(commit, cwd=root),
        marks=lambda points, commit: build_claims.marks(points, commit, cwd=root),
        claims=open_claims_of(config),
        status=lambda commit, path: wait_filing.status_at_commit(git, commit, path),
    )


def open_claims_of(config: dict[str, Any], *, gh_call: issue_list.GhCall | None = None) -> Claims:
    """Which open issues claim each point, the project's open issues listed once when
    first asked; or why they could not be read in full."""
    asked: list[Mapping[str, tuple[int, ...]] | str] = []

    def read() -> Mapping[str, tuple[int, ...]] | str:
        if not asked:
            asked.append(_open_claims(config, gh_call))
        return asked[0]

    return read


def _open_claims(
    config: dict[str, Any], gh_call: issue_list.GhCall | None
) -> Mapping[str, tuple[int, ...]] | str:
    try:
        listing = issue_list.list_issue_nodes(
            config, state="open", limit=LIMIT, fields="number,body", gh_call=gh_call
        )
    except FileNotFoundError:
        return "`gh` is not on PATH"
    if listing.rows is None:
        return listing.why or "the open issues could not be listed"
    if listing.returned >= LIMIT:
        return f"there are {LIMIT} open issues or more, past what is read"
    out: dict[str, list[int]] = {}
    for row in listing.rows:
        number = row.get("number") if isinstance(row, dict) else None
        if not isinstance(number, int):
            return "an open issue was listed without its number"
        for point in build_claims.read(str(row.get("body") or "")).points:
            out.setdefault(point, []).append(number)
    return {point: tuple(numbers) for point, numbers in out.items()}


# ---- the gate -------------------------------------------------------------------------


def gate(
    capability_root: Path,
    config: dict[str, Any],
    *,
    pr: int | None,
    base: str,
    head: str,
    head_branch: str,
    cross_repository: bool,
    closes: Collection[int],
    reads: Reads | None = None,
) -> wait_gates.Gate:
    """The gate on a change, where it is put up for review and before it merges:
    ``pr`` is its pull request, None before one is open, ``base`` the branch it merges
    into, ``head`` its head commit from ``head_branch``, and ``closes`` the issues it
    closes. Refused, as the module docstring says; with a line on what it read where
    it refuses nothing. ``reads`` stands for the check's reads where a test makes
    them."""
    if not head:
        return wait_gates.Gate(
            refusals=(
                "which deferred builds the change makes owed could not be read: its head "
                "names no commit",
            )
        )
    closing = tuple(dict.fromkeys(closes))
    change = wait_gates.read_change(
        capability_root, pr, base, head, head_branch, cross_repository, closing, ()
    )
    if isinstance(change, str):
        return wait_gates.Gate(
            refusals=(f"which deferred builds the change makes owed could not be read: {change}",)
        )
    if reads is None:
        reads = reads_of(sync_switch.repo_root(capability_root), config)
    found = check(change, reads)
    note = None
    if not found.refusals:
        note = (
            "  deferred builds: the change makes none owed that no open issue claims"
            if change.base == change.default
            else f"  deferred builds: not checked, the change merges into `{change.base}`"
        )
    return wait_gates.Gate(found.refusals, found.warnings, note)
