"""The signs this capability reads in a change: facts in its files that weaken a guard or
that always wait for a person ([project-management:DEC-109-merges-on-the-setting] point 5).

Each compares the default branch's tip with the landing state, the tree the change's
merge would leave. A sign is a fact, never a judgement of the change, and one that cannot
be read says so, since nobody knows what it hides. The backbone reads the others
([pkit:ADR-126] point 5).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from _lib import discovery, project_readings, reviewer_signs, sync_switch, workflow_signs
from _lib.delegation_levels import Levels
from _lib.tree_state import TreeState, Unread, written

#: Each sign, by its name.
TEST_GONE = "test-gone"
REVIEWER_GONE = "reviewer-gone"
CHECK_GONE = "check-gone"
CONSENT_CHANGED = "consent-changed"
KINDS_CHANGED = "kinds-changed"

#: The data point a project's declaration of kinds answers, by its address, which holds
#: whichever capability provides it.
_KINDS_POINT = "pkit::good-practice:kinds"

#: How many things found a sentence names before it counts the rest.
_NAMED = 5


@dataclass(frozen=True)
class Sign:
    """A sign found in a change, or one that could not be `read`. `loosens` is false for
    one that waits for a person at every step."""

    sign: str
    loosens: bool
    read: bool
    says: str  # one sentence a stop can show
    what: tuple[str, ...]  # each thing found, words that finish "This change ...", or each why


@dataclass(frozen=True)
class _Change:
    levels: Levels
    tip: TreeState
    landing: TreeState


@dataclass(frozen=True)
class _Kind:
    sign: str
    loosens: bool
    does: str  # what it looks for, words that finish "Whether this change ..."
    found: Callable[[_Change], Iterable[str]]


def read(levels: Levels, root: Path) -> tuple[Sign, ...]:
    """Each sign the change `levels` answers for shows, and each that cannot be read, from
    the repository at `root`."""
    change = _Change(
        levels,
        TreeState(root, levels.tip, "the default branch's tip"),
        TreeState(root, levels.landing_tree, "the state its merge would leave"),
    )
    return tuple(sign for kind in _KINDS_OF_SIGN for sign in _signs(kind, change))


def _signs(kind: _Kind, change: _Change) -> Iterator[Sign]:
    what: list[str] = []
    unread = ""
    try:
        for each in kind.found(change):
            what.append(each)
    except Unread as exc:
        unread = str(exc)
    if what:
        yield Sign(kind.sign, kind.loosens, True, f"This change {_listed(what)}.", tuple(what))
    if unread:
        says = f"Whether this change {kind.does} cannot be read: {unread.rstrip('.')}."
        yield Sign(kind.sign, kind.loosens, False, says, (unread,))


def _listed(items: list[str]) -> str:
    named = items[:_NAMED]
    if len(items) > _NAMED:
        named.append(f"does {len(items) - _NAMED} more such things")
    return " and ".join([", ".join(named[:-1]), named[-1]] if len(named) > 1 else named)


# --- the signs -------------------------------------------------------------------------


def _tests_gone(change: _Change) -> Iterator[str]:
    files = {file.path: file for file in change.levels.files}
    if any(file.test is None for file in files.values()):
        raise Unread("the setting does not say where the project's tests lie")
    for path, file in files.items():
        if not file.test or path in change.landing.files:
            continue
        moved = files.get(file.moved_to or "")
        if moved is None:
            yield f"deletes {path}"
        elif not moved.test:
            yield f"moves {path} to {moved.path}, where the project keeps no tests"


def _reviewers_gone(change: _Change) -> Iterator[str]:
    return reviewer_signs.reviewers_gone(change.tip, change.landing)


def _checks_gone(change: _Change) -> Iterator[str]:
    moved = {file.path: file.moved_to for file in change.levels.files if file.moved_to}
    return workflow_signs.checks_gone(change.tip, change.landing, moved)


def _consents_changed(change: _Change) -> Iterator[str]:
    """The switch that lets an unwatched run start a fixer (DEC-069 point 4) joins these
    with the change that builds it (project-kit#3050)."""
    was, now = (
        state.mapping(project_readings.CONFIG_FILE) for state in (change.tip, change.landing)
    )
    if written(was.get("fixers") or None) != written(now.get("fixers") or None):
        yield "changes which agents you granted or refused to fix documents on their own"
    if sync_switch.on_in(was) != sync_switch.on_in(now):
        yield "changes whether missing cards may be added to the board with nobody watching"


def _kinds_changed(change: _Change) -> Iterator[str]:
    if _declared_kinds(change.tip) != _declared_kinds(change.landing):
        yield "changes which kinds of software the project says its code is"


def _declared_kinds(state: TreeState) -> str | None:
    commit = state.commit()
    try:
        document = discovery.document_at(commit, cwd=state.root)
        root = discovery.internal_root(document, discovery.command_at(commit))
    except discovery.NoAnswer as exc:
        raise Unread(
            f"where the project's own files lie is not known, at {state.name}: {exc}"
        ) from exc
    return state.text(_answer_file(root, _KINDS_POINT))


def _answer_file(internal_root: str, point: str) -> str:
    """The project's own file for the data point at the address `point` (the lifecycle
    reference, "Where a project filler file lives")."""
    publisher, rest = point.split("::")
    role, name = rest.split(":")
    return PurePosixPath(
        internal_root, "pkit", "fillers", publisher, role, f"{name}.yaml"
    ).as_posix()


_KINDS_OF_SIGN = (
    _Kind(TEST_GONE, True, "takes a test away", _tests_gone),
    _Kind(REVIEWER_GONE, True, "takes a reviewer away", _reviewers_gone),
    _Kind(CHECK_GONE, True, "takes a check away", _checks_gone),
    _Kind(CONSENT_CHANGED, False, "changes what only you may allow", _consents_changed),
    _Kind(KINDS_CHANGED, False, "changes the project's kinds of software", _kinds_changed),
)
