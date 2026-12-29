"""Removing a worktree of the clone, and first those in its workspace that go with it
(ADR-121 point 5; ADR-127 points 1 and 2).

Each is parked in git first (`worktree_parking`), its workspace put through the workspace
removal's tests (`workspace_remove`), checked against its parked copy, and only then
removed by git. An unfinished worktree's workspace is parked with it. The removal under way
is recorded in the clone's common git directory, so one that did not finish is known.
"""

from __future__ import annotations

import contextlib
import os
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from project_kit import merged_heads, session_guard, workspace_remove
from project_kit import workspace_usage as usage
from project_kit import worktree_parking as parking
from project_kit.clone_files import read_json, write_json

#: The record of the removal under way, in the common git directory (ADR-121 point 6).
REMOVING = "pkit-cleanup-removing.json"


@dataclass
class Removed:
    """What one item's removal came to: removed, with its size and parked reference,
    or kept, with why."""

    item: str
    removed: bool
    size: int = 0
    parked: str | None = None
    why: str = ""
    kind: str = ""


def gone(outcomes: Iterable[Removed]) -> set[str]:
    """The items of `outcomes` that were removed."""
    return {outcome.item for outcome in outcomes if outcome.removed}


def half_removed(common: Path) -> str | None:
    """The worktree whose removal began in the clone and did not finish, or None."""
    with contextlib.suppress(OSError, ValueError, AttributeError):
        return cast(str | None, read_json(common / REMOVING).get("worktree"))
    return None


def remove_with_inner(
    reading: usage.Reading,
    tree: usage.Worktree,
    clearance: session_guard.Clearance,
    *,
    set_aside: frozenset[str] = frozenset(),
) -> list[Removed]:
    """Remove the worktree, first each one in its workspace that goes with it (ADR-127
    point 2). One of those that stays keeps it."""
    outcomes: list[Removed] = []
    for linked in tree.takes:
        if not os.path.lexists(linked.path):
            continue  # an earlier item of the same call took it
        if linked.name == half_removed(reading.common):
            kept = Removed(linked.name, False, why="its removal did not finish")
        else:
            kept = remove_worktree(reading, linked, clearance)
        outcomes.append(kept)
        if not kept.removed:
            why = f"the worktree {linked.name} in its workspace stays: {kept.why}"
            return [*outcomes, Removed(tree.name, False, why=why)]
    return [*outcomes, remove_worktree(reading, tree, clearance, set_aside=set_aside)]


def remove_worktree(
    reading: usage.Reading,
    tree: usage.Worktree,
    clearance: session_guard.Clearance,
    *,
    set_aside: frozenset[str] = frozenset(),
) -> Removed:
    """Park the worktree, test and empty its workspace, check the copy, and have git
    remove it (point 5's order). Anything that fails keeps it, its parked copy kept too."""
    common = reading.common
    runtime = [rel for rel, _ in tree.disposed.park_runtime]
    write_json(common / REMOVING, {"worktree": tree.name, "at": reading.now})
    try:
        copy = parking.park(tree, runtime, reading.now)
    except parking.ParkingFailed as exc:
        _clear_removing(common)
        return Removed(tree.name, False, why=f"its parking failed: {exc}")
    emptied = _empty_workspace(reading, tree, clearance, set_aside)
    if emptied is not None:
        _clear_removing(common)
        return Removed(tree.name, False, parked=copy.ref, why=emptied)
    try:
        unchanged = parking.matches(tree, runtime, copy)
    except parking.ParkingFailed as exc:
        _clear_removing(common)
        why = f"it could not be checked against its parked copy: {exc}; kept"
        return Removed(tree.name, False, parked=copy.ref, why=why)
    if not unchanged:
        _clear_removing(common)
        return Removed(
            tree.name, False, parked=copy.ref, why="it changed after it was parked; kept"
        )
    if usage.LOCKED in set_aside:
        usage.git(reading.main, "worktree", "unlock", str(tree.path))
    done = usage.git(reading.main, "worktree", "remove", "--force", str(tree.path))
    if done.returncode != 0:
        _clear_removing(common)
        return Removed(tree.name, False, parked=copy.ref, why=f"git refused: {done.stderr.strip()}")
    _clear_removing(common)
    if tree.branch is not None and tree.branch in reading.records:
        merged_heads.delete(reading.main, tree.branch, reading.records[tree.branch].head)
    return Removed(tree.name, True, size=tree.size, parked=copy.ref)


def _clear_removing(common: Path) -> None:
    with contextlib.suppress(OSError):
        (common / REMOVING).unlink()


def _left_to_git(entry: usage.Entry) -> bool:
    """Whether git removes the entry with its worktree, since the removal command refuses
    it though it holds no worktree: a capability's folder that holds no file, or an entry
    with a repository in it (ADR-127 point 2)."""
    return entry.holds_git or (entry.lasting is not None and entry.empty_folder)


def _empty_workspace(
    reading: usage.Reading,
    tree: usage.Worktree,
    clearance: session_guard.Clearance,
    set_aside: frozenset[str],
) -> str | None:
    """Delete each entry of the worktree's workspace through the removal command's
    tests, save what goes with the worktree itself, by a keep set aside by name or as
    ADR-127 point 2 lets it; why not. A workspace parked with its worktree is only
    tested, since the check against its copy reads it: git then removes it."""
    lets_go = (usage.LASTING in set_aside, usage.MARKED in set_aside)
    paths: list[str] = []
    for entry in tree.entries:
        if (entry.lasting is not None and lets_go[0]) or (entry.marked and lets_go[1]):
            continue
        if _left_to_git(entry):
            continue
        paths.append(str(entry.path))
    if not paths:
        return None
    plan = workspace_remove.plan(paths, cwd=reading.main, root=clearance.directory)
    if plan.refused:
        held = plan.refused[0]
        return f"its workspace's {held.given} was refused: {held.why}"
    if tree.parks_workspace:
        return None
    outcome = workspace_remove.remove(plan, clearance)
    if outcome.stopped:
        return f"emptying its workspace stopped: {outcome.stopped[0].why}"
    return None
