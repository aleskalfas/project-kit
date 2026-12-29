"""The words that say what each kind of removal does, and the clone's mark that they were
shown (COR-078 point 5; COR-084 points 3 and 4; ADR-121 point 8).

A clone removes nothing of a kind before it has shown the kind's words and the default
branch has moved since. The words of untouched worktrees state the size limit that
removes, so a lower limit than the one they stated shows them again. The mark also holds
each refusal, by which a person or an agent stops a kind in the clone.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from project_kit.clone_files import read_json, write_json
from project_kit.space_limit import SpaceLimit
from project_kit.standing_consents import FINISHED, OLD, UNTOUCHED, Consents

#: The version of each kind's words; a change to them shows them again.
VERSIONS = {FINISHED: 2, UNTOUCHED: 3, OLD: 2}

#: The mark's file in the common git directory, and its version.
MARK = "pkit-consents.json"
MARK_VERSION = 1

_PLACE = (
    "It is on unless the project turns it off, and takes only worktrees inside the "
    "project's folder; where its entry says `true`, it takes those elsewhere too."
)
_KEPT = (
    "Its branch is kept. It stays while something keeps it: a running program, uncommitted "
    "work past 100 MB, ignored files no tool rebuilds, lasting state, a lock, an operation "
    "in progress, commits nothing else reaches, or a repository or worktree inside it that "
    "holds work kept nowhere else."
)
_PARKED = (
    "Before a worktree goes, its uncommitted and staged work, and the runtime files its "
    "components declare to park, are parked in git for 90 days; `pkit workspace restore "
    "<name>` brings it back."
)
_LOST = (
    "Not saved, and lost for good: a throwaway repository in its agent workspace, its caches "
    "and rebuildable folders, the runtime files its components declare to go, its empty "
    "folders, its own references, its HEAD's history and its file times, and a parked copy's "
    "changes once its 90 days end."
)
_STOP = (
    "Keep a worktree with git's lock (`git worktree lock`). Stop this kind in this clone "
    "at once with `pkit workspace pause {kind}`; turn it off for the project by setting "
    "`cleanup.standing-consents.{kind}` to false in a change the person authorises."
)

_WORDS: dict[str, str] = {
    FINISHED: (
        "Finished worktrees: each linked worktree whose work merged, as the backbone recorded "
        "or git shows, is removed with its landing, or at the first landing after it is no "
        "longer in use. It waits two hours where a file of its agent workspace changed after "
        "the merge, or, where no merge is recorded, where anything in it changed. A worktree "
        "on no branch in its agent workspace goes too, parked, where nothing keeps it. "
        f"{_PLACE} {_KEPT} {_PARKED} Its agent workspace's scratch files are not saved. "
        f"{_LOST} {_STOP}"
    ),
    UNTOUCHED: (
        "Untouched worktrees: after each landing, each linked worktree nothing in which "
        f"changed for 7 days is removed, finished or not. {{size}} {_PLACE} {_KEPT} {_PARKED} "
        "An unfinished worktree's agent workspace is parked with it, and counts towards the "
        f"100 MB; a finished one's is not saved. {_LOST} {_STOP}"
    ),
    OLD: (
        "Old workspace entries: after each landing, each entry of an agent workspace "
        "nothing in which changed for 14 days is deleted for good, an agent's proposal "
        "awaiting a person among them, unless it is a capability's lasting state or a "
        "folder holding a `.pkit-keep` file at its top. It is on only where its entry says "
        "`true`. Keep an entry by putting it in a folder that holds `.pkit-keep`. Stop this "
        "kind in this clone at once with `pkit workspace pause old-workspace-entries`; turn "
        "it off for the project by setting `cleanup.standing-consents.old-workspace-entries` "
        "to false in a change the person authorises."
    ),
}


def words(kind: str, limit: SpaceLimit | str) -> str:
    """The words of `kind`, the size limit that removes in them, or why there is none."""
    return _WORDS[kind].replace("{size}", _size_words(limit)).replace("{kind}", kind)


def _size_words(limit: SpaceLimit | str) -> str:
    if isinstance(limit, str):
        return f"Nothing goes sooner by size, since the size limit cannot be read: {limit}."
    return (
        f"Past the project's size limit, {limit.written} (`cleanup.space-limit`), they go "
        "sooner. First the folders a tool rebuilds, such as caches and Python environments, "
        "are deleted from each worktree untouched for a day, save one locked or in use. If "
        "that is not enough, unfinished worktrees untouched for a day are removed, the longest "
        "untouched first, until the clone is under the limit, and none where removing them all "
        "would not bring it there."
    )


# ---- the mark ------------------------------------------------------------------------------


@dataclass
class Mark:
    """The clone's mark: for each kind, the words shown with the size limit they stated,
    the default branch's commit the run read when it showed them, and whether a refusal
    stops it."""

    kinds: dict[str, dict[str, Any]] = field(default_factory=lambda: {})

    def entry(self, kind: str) -> dict[str, Any]:
        return self.kinds.setdefault(kind, {})


def read_mark(common: Path) -> Mark | str:
    """The mark, or why it cannot be read. A version it does not know is never read."""
    path = common / MARK
    if not path.exists():
        return Mark()
    try:
        document = read_json(path)
    except (OSError, ValueError) as exc:
        return f"the mark {path} cannot be read: {exc}"
    if not isinstance(document, dict):
        return f"the mark {path} is not a mapping"
    found = cast(dict[str, Any], document)
    if found.get("schema_version") != MARK_VERSION:
        return (
            f"the mark {path} carries schema_version {found.get('schema_version')!r}, which "
            "this backbone does not know; it is left as it is"
        )
    kinds = found.get("kinds")
    if not isinstance(kinds, dict):
        return f"the mark {path} holds no kinds"
    return Mark(
        {
            k: dict(cast(dict[str, Any], v))
            for k, v in cast(dict[str, Any], kinds).items()
            if isinstance(v, dict)
        }
    )


def write_mark(common: Path, mark: Mark) -> None:
    write_json(common / MARK, {"schema_version": MARK_VERSION, "kinds": mark.kinds})


def to_show(entry: Mapping[str, Any], kind: str, limit: SpaceLimit | str) -> bool:
    """Whether the clone, whose mark holds `entry` for `kind`, has yet to show its words: at
    their version, and of untouched worktrees, stating a limit no higher than `limit`."""
    if entry.get("words") != VERSIONS[kind]:
        return True
    if kind != UNTOUCHED or isinstance(limit, str):
        return False
    stated = entry.get("limit")
    return not isinstance(stated, int) or limit.size < stated


# ---- arming --------------------------------------------------------------------------------


@dataclass(frozen=True)
class Arming:
    """The kinds a run may remove, the words it is to show, and what it says of the rest."""

    armed: frozenset[str] = frozenset()
    words: tuple[str, ...] = ()
    said: tuple[str, ...] = ()


def arm(common: Path, consents: Consents) -> Arming:
    """The kinds a run may remove: on, shown in this clone at its words, and the default
    branch read at another commit since. The words not shown yet are marked as shown."""
    said: list[str] = []
    if consents.problem is not None:
        said.append(f"no standing consent is read: {consents.problem}")
    if not consents.kinds:
        return Arming(said=tuple(said))
    mark = read_mark(common)
    if isinstance(mark, str):
        return Arming(said=(*said, f"no consent is acted on: {mark}"))
    armed: set[str] = set()
    shown: list[str] = []
    for kind in sorted(consents.kinds):
        entry = mark.entry(kind)
        if entry.get("refused"):
            said.append(f"{kind} is stopped in this clone (`pkit workspace resume {kind}`)")
        elif to_show(entry, kind, consents.limit):
            entry["words"] = VERSIONS[kind]
            entry["commit"] = consents.commit
            if kind == UNTOUCHED:
                limit = consents.limit
                entry["limit"] = None if isinstance(limit, str) else limit.size
            shown.append(words(kind, consents.limit))
        elif entry.get("commit") == consents.commit:
            said.append(f"{kind} waits for the next landing after its words were shown")
        else:
            armed.add(kind)
    if shown:
        try:
            write_mark(common, mark)
        except OSError as exc:
            said.append(f"the mark could not be written ({exc}), so nothing is removed")
            return Arming(said=tuple(said))
    return Arming(frozenset(armed), tuple(shown), tuple(said))
