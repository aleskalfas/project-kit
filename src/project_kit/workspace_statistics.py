"""The statistics `pkit workspace usage` prints, and the listing `pkit workspace clean`
prints with no item (ADR-121 point 1): their lines, largest first, and their document
(ADR-097).

They render the one reading of the clone (`workspace_usage`), the limit and the state
of each consent the cleanup keeps (`workspace_cleanup`), and change nothing.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from project_kit import workspace_cleanup as cleanup
from project_kit import workspace_usage as usage


def usage_lines(reading: usage.Reading, root: Path) -> list[str]:
    """The statistics, largest first (point 1)."""
    now = reading.now
    limit, written = cleanup.space_limit(root)
    total = reading.total()
    out = [
        f"Total: {usage.human(total)} of {written} (cleanup.space-limit), "
        f"{usage.human(reading.rebuildable())} in folders a tool rebuilds"
    ]
    if total > limit:
        out.append("  past the limit")
    for tree in sorted(reading.worktrees, key=lambda t: -t.size):
        out.append(_tree_line(tree, now))
        for keep in tree.keeps:
            files = ", ".join(f"{p} ({usage.human(s)})" if s else p for p, s in keep.files[:5])
            set_aside = " — may be set aside by name" if keep.settable else ""
            out.append(
                f"    kept: {keep.kind}: {keep.why}{': ' + files if files else ''}{set_aside}"
            )
    entries = list(reading.entries)
    for tree in reading.worktrees:
        if tree.keeps:
            entries += tree.entries
    for entry in sorted(entries, key=lambda e: -e.size):
        keeps = entry.keeps(now)
        age = entry.age_days(now)
        status = ", ".join(k.kind for k in keeps) or (
            "untouched for 14 days" if entry.old(now) else "in use"
        )
        out.append(f"  {entry.item}: {usage.human(entry.size)}, {age} days, {status}")
    for copy in sorted(reading.parked, key=lambda p: p.time):
        past = " (past its 90 days)" if copy.expired(now) else ""
        out.append(f"  {copy.item}: {usage.human(copy.size)} parked{past}")
    return out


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
    """For each kind, whether the project consents, and whether this clone has shown
    the words, armed or stopped it, and when the last unattended run was."""
    consents = cleanup.read_consents(root)
    mark = cleanup.read_mark(common)
    out: list[str] = []
    if consents.problem is not None:
        out.append(f"No standing consent is read: {consents.problem}")
    for kind in cleanup.KINDS:
        given = kind in consents.kinds
        state = "not consented"
        if given and isinstance(mark, cleanup.Mark):
            entry = mark.kinds.get(kind, {})
            if entry.get("refused"):
                state = "consented, stopped in this clone"
            elif entry.get("words") != cleanup.WORDS_VERSION:
                state = "consented, its words not yet shown in this clone"
            elif entry.get("commit") == consents.commit:
                state = "consented, waiting for the next landing"
            else:
                state = "consented, armed"
        elif given:
            state = f"consented, but {mark}"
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
    half = cleanup.half_removed(common)
    if half is not None:
        out.append(f"Half-removed: {half}; name it to finish its removal.")
    out.append(
        "A new session's start does not warn of the size limit here: its hook runs only "
        "from the installed release's copy (ADR-095), which this clone does not have; the "
        "landing's warning stands alone."
    )
    return out


def usage_document(reading: usage.Reading, root: Path) -> dict[str, Any]:
    """The statistics as a document (ADR-097): each item's name, size, age, keeps and
    branch, and the total against the limit."""
    now = reading.now
    limit, written = cleanup.space_limit(root)
    entries = list(reading.entries)
    for tree in reading.worktrees:
        if tree.keeps:
            entries += tree.entries
    return {
        "schema_version": cleanup.USAGE_VERSION,
        "total": reading.total(),
        "rebuildable": reading.rebuildable(),
        "limit": limit,
        "limit_written": written,
        "past_limit": reading.total() > limit,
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
