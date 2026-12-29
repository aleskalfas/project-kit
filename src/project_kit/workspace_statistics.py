"""The statistics `pkit workspace usage` prints, and the listing `pkit workspace clean`
prints with no item (ADR-121 point 1): their lines, largest first, and their document
(ADR-097).

They render the one reading of the clone (`workspace_usage`), the limit and the state
of each kind the cleanup keeps (`workspace_cleanup`), and change nothing.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from project_kit import cleanup_words, space_limit
from project_kit import workspace_cleanup as cleanup
from project_kit import workspace_usage as usage
from project_kit import worktree_removal as removal


def usage_lines(reading: usage.Reading, root: Path) -> list[str]:
    """The statistics, largest first (point 1)."""
    now = reading.now
    limit = space_limit.in_working_tree(root)
    total = reading.total()
    out = [
        f"Total: {usage.human(total)} of {limit.written} (cleanup.space-limit), "
        f"{usage.human(reading.rebuildable())} in folders a tool rebuilds"
    ]
    if total > limit.size:
        out.append("  past the limit")
    for tree in sorted(reading.worktrees, key=lambda t: -t.size):
        out.append(_tree_line(tree, now))
        for keep in tree.keeps:
            files = ", ".join(f"{p} ({usage.human(s)})" if s else p for p, s in keep.files[:5])
            set_aside = " — may be set aside by name" if keep.settable else ""
            out.append(
                f"    kept: {keep.kind}: {keep.why}{': ' + files if files else ''}{set_aside}"
            )
        out += _goes_with(tree)
    entries = list(reading.entries)
    for tree in reading.worktrees:
        if tree.keeps:
            entries += tree.entries
    for entry in sorted(entries, key=lambda e: -e.size):
        keeps = entry.keeps(now)
        age = entry.age_days(now)
        status = ", ".join(k.kind for k in keeps) or (
            f"untouched for {usage.ENTRY_DAYS} days" if entry.old(now) else "in use"
        )
        out.append(f"  {entry.item}: {usage.human(entry.size)}, {age} days, {status}")
    for copy in sorted(reading.parked, key=lambda p: p.time):
        past = " (past its 90 days)" if copy.expired(now) else ""
        out.append(f"  {copy.item}: {usage.human(copy.size)} parked{past}")
    return out


def _goes_with(tree: usage.Worktree) -> list[str]:
    """What stands in the worktree's workspace and would go with it (ADR-127 point 2)."""
    out = [
        f"    goes with it, not saved: the repository {rel} ({usage.human(size)})"
        for rel, size in tree.disposed.repositories
    ]
    return out + [f"    goes with it, parked: the worktree {t.name}" for t in tree.takes]


def _tree_line(tree: usage.Worktree, now: float) -> str:
    if not tree.exists:
        return (
            f"  {tree.name}: its folder is gone; name `record:{tree.name}` to remove git's record"
        )
    finished = (
        f"finished ({tree.finished})" if tree.finished else f"not finished: {tree.unfinished}"
    )
    branch = f"branch {tree.branch!r}" if tree.branch else "no branch"
    safe = "" if tree.keeps else " — looks safe to remove"
    return (
        f"  {tree.name} ({branch}, {tree.state}): {usage.human(tree.size)}, "
        f"{tree.age_days(now)} days, {finished}{safe}"
    )


def consent_lines(root: Path, common: Path) -> list[str]:
    """For each kind, whether it is on, by an entry or by none, and whether this clone has
    shown the words, armed or stopped it, and when the last unattended run was."""
    consents = cleanup.read_consents(root)
    mark = cleanup_words.read_mark(common)
    out: list[str] = []
    if consents.problem is not None:
        out.append(f"No standing consent is read: {consents.problem}")
    for kind in cleanup.KINDS:
        on = "consented" if kind in consents.given else "on, no entry turning it off"
        state = "not consented"
        if kind in consents.kinds and isinstance(mark, cleanup_words.Mark):
            entry = mark.kinds.get(kind, {})
            if entry.get("refused"):
                state = f"{on}, stopped in this clone"
            elif cleanup_words.to_show(entry, kind, consents.limit):
                state = f"{on}, its words not yet shown in this clone"
            elif entry.get("commit") == consents.commit:
                state = f"{on}, waiting for the next landing"
            else:
                state = f"{on}, armed"
        elif kind in consents.kinds:
            state = f"{on}, but {mark}"
        out.append(f"{kind}: {state}")
    last = cleanup.last_unattended(common)
    if last is None:
        out.append(
            "No unattended run has run in this clone; run `pkit workspace clean --unattended`."
        )
    else:
        days = int((time.time() - last) // 86400)
        out.append(f"Last unattended run: {days} days ago.")
        if days >= 14:
            out.append("None ran in the last 14 days; run `pkit workspace clean --unattended`.")
    half = removal.half_removed(common)
    if half is not None:
        out.append(f"Half-removed: {half}; name it to finish its removal.")
    out.append(
        "A new session's start gives no warning of the size limit: that warning is not "
        "built yet (#4034), so the landing's warning stands alone."
    )
    return out


def usage_document(reading: usage.Reading, root: Path) -> dict[str, Any]:
    """The statistics as a document (ADR-097): each item's name, size, age, keeps and
    branch, and the total against the limit."""
    now = reading.now
    limit = space_limit.in_working_tree(root)
    entries = list(reading.entries)
    for tree in reading.worktrees:
        if tree.keeps:
            entries += tree.entries
    return {
        "schema_version": cleanup.USAGE_VERSION,
        "total": reading.total(),
        "rebuildable": reading.rebuildable(),
        "limit": limit.size,
        "limit_written": limit.written,
        "past_limit": reading.total() > limit.size,
        "worktrees": [
            {
                "item": tree.item,
                "path": str(tree.path),
                "exists": tree.exists,
                "branch": tree.branch,
                "state": tree.state,
                "size": tree.size,
                "rebuildable": tree.rebuildable,
                "age_days": tree.age_days(now),
                "finished": tree.finished,
                "unfinished": tree.unfinished,
                "untouched": tree.untouched(now),
                "keeps": [keep.as_json() for keep in tree.keeps],
                "takes": [linked.item for linked in tree.takes],
                "repositories": [rel for rel, _ in tree.disposed.repositories],
            }
            for tree in reading.worktrees
        ],
        "entries": [
            {
                "item": entry.item,
                "size": entry.size,
                "age_days": entry.age_days(now),
                "old": entry.old(now),
                "keeps": [keep.as_json() for keep in entry.keeps(now)],
            }
            for entry in entries
        ],
        "parked": [
            {
                "item": copy.item,
                "ref": copy.ref,
                "size": copy.size,
                "stood_on": copy.stood_on,
                "expired": copy.expired(now),
            }
            for copy in reading.parked
        ],
    }
