"""What goes sooner once a clone is past its size limit (COR-084 point 3; ADR-127 point 3).

The step removes on the consent to untouched worktrees, from those worktrees alone that it
covers, and in this order:

1. **the folders a tool rebuilds,** from each worktree untouched for a day, save one locked
   or in use;
2. **unfinished worktrees** untouched for a day that nothing keeps, parked, the longest
   untouched first, until the clone is under the limit. Where all of them would not bring
   it there, none goes, and the step says so.

It waits until each covered worktree was measured within the last hour, by this run or an
earlier one, and counts only what size can ever remove (`Standing.counted`). It never acts
on an earlier run's measure: a worktree is judged in this run before its folders go, and
judged once more just before it goes itself.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, cast

from project_kit import rebuilt_folders, session_guard
from project_kit import workspace_usage as usage
from project_kit import worktree_removal as removal
from project_kit.space_limit import SpaceLimit

#: How old a worktree's measure may be, and how long a worktree must be untouched.
MEASURED_SECONDS = 3600
UNTOUCHED_SECONDS = 24 * 3600

#: What keeps a worktree's rebuilt folders: a lock, its being in use, and what stops this
#: run from judging it or writing in it.
_KEEPS_FOLDERS = frozenset(
    {
        usage.LOCKED,
        usage.RUNNING,
        usage.OWN,
        usage.UNREGISTERED,
        usage.UNREADABLE,
        usage.UNWRITABLE,
        usage.DECLARATIONS,
    }
)


@dataclass(frozen=True)
class Standing:
    """What a worktree was found to be when it was last measured."""

    size: int
    rebuildable: int
    latest: float | None
    finished: bool
    keeps: frozenset[str]

    @classmethod
    def of(cls, tree: usage.Worktree) -> Standing:
        """The worktree `tree`, judged already."""
        return cls(
            tree.size,
            tree.rebuildable,
            tree.latest,
            tree.finished is not None,
            frozenset(tree.keep_kinds()),
        )

    def counted(self) -> int:
        """What of it counts against the limit: nothing of a locked one, and only the
        rebuilt folders of one that is held, or finished, which never goes by size."""
        if usage.LOCKED in self.keeps:
            return 0
        return self.rebuildable if self.keeps or self.finished else self.size

    def untouched(self, now: float) -> bool:
        return self.latest is not None and now - self.latest >= UNTOUCHED_SECONDS

    def folders_may_go(self, now: float) -> bool:
        return self.rebuildable > 0 and self.untouched(now) and not self.keeps & _KEEPS_FOLDERS

    def may_go(self, now: float) -> bool:
        return self.untouched(now) and not self.finished and not self.keeps


@dataclass
class BySize:
    """What the step did: the rebuilt folders deleted, the worktrees removed and those a
    removal failed on, and what the person is told where the clone stays past the limit."""

    cleared: list[rebuilt_folders.Cleared] = field(default_factory=lambda: [])
    removed: list[removal.Removed] = field(default_factory=lambda: [])
    kept: list[removal.Removed] = field(default_factory=lambda: [])
    warning: list[str] = field(default_factory=lambda: [])


class SizeStep:
    """One run's removal by size over the worktrees `covered`. `recorded` is the clone's
    last measurement, and `late` says when the run may start nothing more."""

    def __init__(
        self,
        reading: usage.Reading,
        judge: usage.Judge,
        covered: Sequence[usage.Worktree],
        limit: SpaceLimit,
        *,
        recorded: Mapping[str, Any],
        clearance: session_guard.Clearance,
        late: Callable[[], bool],
    ) -> None:
        self.reading = reading
        self.judge = judge
        self.covered = list(covered)
        self.limit = limit
        self.recorded = recorded
        self.clearance = clearance
        self.late = late
        self.done = False
        self._earlier: dict[str, Standing | None] = {}
        self._failed: set[str] = set()

    # ---- what is known ---------------------------------------------------------------------

    def standing(self, tree: usage.Worktree) -> Standing | None:
        """The worktree as this run judged it, else as one within the last hour did, else
        None."""
        if tree.name in self.reading.measured:
            return Standing.of(tree)
        if tree.name not in self._earlier:
            self._earlier[tree.name] = self._measured_earlier(tree)
        return self._earlier[tree.name]

    def _measured_earlier(self, tree: usage.Worktree) -> Standing | None:
        """The worktree by the clone's last measurement, None where that is older than an
        hour or lacks what is asked of it. Whether it finished is read anew, since a
        landing may have finished it since."""
        try:
            checkout = self.recorded["checkouts"][tree.name]
            line = self.recorded["lines"][tree.name]
            age = self.reading.now - float(checkout["measured_at"])
            latest = line["latest"]
            found = Standing(
                int(checkout["size"]),
                int(checkout["rebuildable"]),
                None if latest is None else float(latest),
                False,
                frozenset(str(keep) for keep in cast(list[object], line["keeps"])),
            )
        except (KeyError, TypeError, ValueError):
            return None
        if not 0 <= age <= MEASURED_SECONDS:
            return None
        usage.settle_finished(tree, self.reading)
        return replace(found, finished=tree.finished is not None)

    def _known(self) -> list[tuple[usage.Worktree, Standing]]:
        """Each covered worktree measured in time, the longest untouched first."""
        pairs = [(tree, self.standing(tree)) for tree in self.covered]
        known = [(tree, found) for tree, found in pairs if found is not None]
        return sorted(known, key=lambda pair: pair[1].latest or 0.0)

    def counted(self) -> int:
        """What of the covered worktrees counts against the limit, as far as it is known."""
        return sum(found.counted() for _, found in self._known())

    # ---- the step --------------------------------------------------------------------------

    def run(self, gone: set[str]) -> BySize | None:
        """Do the step, once in a run, as soon as each covered worktree still standing was
        measured in time; None until then. `gone` names those the run removed already."""
        self._drop(gone)
        if self.done or any(self.standing(tree) is None for tree in self.covered):
            return None
        self.done = True
        did = BySize()
        if self.counted() > self.limit.size:
            self._clear_folders(did)
            self._remove_worktrees(did)
        return did

    def unmeasured(self) -> str | None:
        """Why nothing went by size, where what is measured already passes the limit and the
        run ended before it had measured the rest."""
        waiting = sum(self.standing(tree) is None for tree in self.covered)
        if self.done or not waiting or self.counted() <= self.limit.size:
            return None
        return (
            f"past the size limit of {self.limit.written}, but {waiting} of the worktrees were "
            "not measured within the last hour, so nothing went by size; the next run goes on"
        )

    def _drop(self, gone: set[str]) -> None:
        self.covered = [tree for tree in self.covered if tree.name not in gone]

    def _clear_folders(self, did: BySize) -> None:
        now = self.reading.now
        for tree, found in self._known():
            if not found.folders_may_go(now):
                continue
            if self.late():
                return
            self.judge.worktree(tree)
            judged = self.standing(tree)
            # Judging a large worktree may itself outlast the bound.
            if judged is not None and judged.folders_may_go(now) and not self.late():
                did.cleared.append(rebuilt_folders.clear(tree, self.reading.common))

    def _remove_worktrees(self, did: BySize) -> None:
        while self.counted() > self.limit.size:
            chosen = self._chosen()
            if chosen is None:
                return
            if self._left_after(chosen) > self.limit.size:
                did.warning.append(self._not_enough(chosen))
                return
            for tree in chosen:
                outcomes = self._remove(tree)
                if outcomes is None:
                    return
                for outcome in outcomes:
                    (did.removed if outcome.removed else did.kept).append(outcome)
                gone = removal.gone(outcomes)
                self._drop(gone)
                if tree.name not in gone:
                    self._failed.add(tree.name)
                    break  # choose again without it

    def _chosen(self) -> list[usage.Worktree] | None:
        """The longest untouched worktrees that together bring the clone under the limit, or
        all that may go where that is not enough; None where the run's time ended first."""
        if self.late():
            return None
        chosen: list[usage.Worktree] = []
        for tree, found in self._known():
            if self._left_after(chosen) <= self.limit.size:
                break
            if tree.name in self._failed or not found.may_go(self.reading.now):
                continue
            if self.late():
                return None
            self.judge.worktree(tree)
            judged = self.standing(tree)
            if judged is not None and judged.may_go(self.reading.now):
                chosen.append(tree)
        return chosen

    def _left_after(self, chosen: Sequence[usage.Worktree]) -> int:
        """What would count against the limit once `chosen` are gone."""
        return self.counted() - sum(tree.size for tree in chosen)

    def _not_enough(self, chosen: Sequence[usage.Worktree]) -> str:
        left = usage.human(self._left_after(chosen))
        return (
            f"The worktrees the cleanup may remove by size take {usage.human(self.counted())}, "
            f"past the limit of {self.limit.written}. Removing each unfinished one untouched "
            f"for a day would still leave {left}, so none of them was removed."
        )

    def _remove(self, tree: usage.Worktree) -> list[removal.Removed] | None:
        """Judge the worktree again as it stands now, and remove it, parked. None where the
        run's time ended first."""
        if self.late():
            return None
        again = replace(
            self.reading, worktrees=usage.registered(self.reading.common), measured=set()
        )
        found = again.worktree(tree.name)
        if found is not None and found.exists:
            usage.Judge(again, self.judge.protected).worktree(found)
            if self.late():
                return None
            if Standing.of(found).may_go(self.reading.now):
                return removal.remove_with_inner(again, found, self.clearance)
        return [removal.Removed(tree.name, False, why="it changed since it was measured")]
