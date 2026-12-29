"""One walk of a checkout, or of its agent workspace alone: what lies in it, how much it
takes and when it last changed (ADR-121 points 1, 3, 4 and 12; ADR-127 point 2).

The walk runs no git command, changes nothing, and follows no symbolic link. Each file is
counted at what the file system counts for it, and one with several links once in a run
(`Counted`). A file's latest change is the later of its modification and status-change
times.
"""

from __future__ import annotations

import fnmatch
import os
import stat
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from project_kit import nested_repository
from project_kit.cleanup_touches import Touch
from project_kit.workspace import WORKSPACE_DIR

#: The file whose presence at a folder entry's top keeps the entry (point 4).
KEEP_MARKER = ".pkit-keep"

#: The cache-directory tag's file and the signature it opens with.
CACHEDIR_TAG = "CACHEDIR.TAG"
_CACHEDIR_SIGNATURE = b"Signature: 8a477f597d28d172789f06886806bc55"


@dataclass
class Walked:
    """What one walk of a folder found."""

    size: int = 0
    latest: float = 0.0
    dir_bytes: dict[str, int] = field(default_factory=lambda: {})
    tagged: set[str] = field(default_factory=lambda: set())
    declared: dict[str, bool] = field(default_factory=lambda: {})
    nested: list[str] = field(default_factory=lambda: [])
    unreadable: list[str] = field(default_factory=lambda: [])
    entry_latest: dict[str, float] = field(default_factory=lambda: {})
    entry_unreadable: dict[str, str] = field(default_factory=lambda: {})
    marked_entries: set[str] = field(default_factory=lambda: set())
    git_entries: set[str] = field(default_factory=lambda: set())
    entries_with_files: set[str] = field(default_factory=lambda: set())
    workspace_files: list[tuple[str, int, float]] = field(default_factory=lambda: [])

    def rebuilt(self) -> set[str]:
        """The folders a tool rebuilds: tagged, or declared and holding nothing else."""
        return self.tagged | {folder for folder, clean in self.declared.items() if clean}

    def workspace_latest(self) -> float:
        """The latest change of a file of the workspace, its folders' own aside."""
        return max((changed for _, _, changed in self.workspace_files), default=0.0)

    def holds_no_file(self, entry: str) -> bool:
        """Whether the workspace's folder `entry` was read whole and holds no file."""
        return (
            entry in self.entry_latest
            and entry not in self.entries_with_files
            and entry not in self.entry_unreadable
        )

    def subtree(self, rel: str) -> int:
        """The bytes under the folder `rel` (repo-relative, no trailing slash)."""
        prefix = rel + "/"
        return sum(b for d, b in self.dir_bytes.items() if d == rel or d.startswith(prefix))


class Counted:
    """The files counted so far in a run, by device and inode, so a file with several
    links counts once (point 1)."""

    def __init__(self) -> None:
        self.seen: set[tuple[int, int]] = set()

    def size(self, info: os.stat_result) -> int:
        if info.st_nlink > 1:
            key = (info.st_dev, info.st_ino)
            if key in self.seen:
                return 0
            self.seen.add(key)
        return _size_of(info)


def _size_of(info: os.stat_result) -> int:
    """What the file system counts for a file (point 12)."""
    blocks = getattr(info, "st_blocks", None)
    return blocks * 512 if isinstance(blocks, int) else info.st_size


def changed_at(info: os.stat_result) -> float:
    return max(info.st_mtime, info.st_ctime)


def touched_at(rel: str, info: os.stat_result, own: Mapping[str, Touch]) -> float:
    """When `rel` last changed, the cleanup's `own` changes aside."""
    touch = own.get(rel)
    return touch.before if touch is not None and touch.stands(info) else changed_at(info)


def walk(
    top: Path,
    counted: Counted,
    *,
    skip: Iterable[Path] = (),
    rebuilt_names: Mapping[str, Sequence[str]] | None = None,
    workspace: bool = False,
    own: Mapping[str, Touch] | None = None,
) -> Walked:
    """Walk the folder `top`, following no link: its size, its latest change, the
    bytes held directly in each folder, the folders carrying a cache-directory tag,
    the folders named as a declared rebuilt folder and whether they hold only what
    their declaration allows, the nested checkouts, what could not be read, and, for
    the agent workspace's entries, each one's latest change.

    An empty `.git` file marks no checkout (ADR-127 point 2). `skip` names the
    registered worktrees inside `top`, whose files are their own, and `own` the changes the
    cleanup itself made in folders of `top`, which count as none. A
    walk of a worktree skips its own `.git` file; `workspace` walks only its agent
    workspace, as the main checkout's is walked."""
    walked = Walked()
    skipped = {os.path.realpath(p) for p in skip}
    names = rebuilt_names or {}
    own_changes = own or {}
    base = top / WORKSPACE_DIR if workspace else top
    try:
        base_info = os.lstat(base)
    except OSError:
        return walked
    walked.latest = touched_at("", base_info, own_changes)
    stack: list[str] = [""]
    while stack:
        rel = stack.pop()
        folder = base / rel if rel else base
        here = (f"{WORKSPACE_DIR}/{rel}" if rel else WORKSPACE_DIR) if workspace else rel
        try:
            listing = list(os.scandir(folder))
        except OSError as exc:
            walked.unreadable.append(here or ".")
            _note_entry_unreadable(walked, here, f"cannot be read: {exc.strerror or exc}")
            continue
        direct = 0
        for item in listing:
            child_rel = f"{here}/{item.name}" if here else item.name
            if child_rel == ".git" and not workspace:
                continue
            try:
                info = item.stat(follow_symlinks=False)
            except OSError as exc:
                walked.unreadable.append(child_rel)
                _note_entry_unreadable(walked, child_rel, f"cannot be read: {exc.strerror or exc}")
                continue
            changed = touched_at(child_rel, info, own_changes)
            walked.latest = max(walked.latest, changed)
            _note_entry(walked, child_rel, changed)
            if stat.S_ISDIR(info.st_mode):
                marker = os.path.join(item.path, ".git")
                if os.path.lexists(marker):
                    _note_git(walked, child_rel)
                if os.path.realpath(item.path) in skipped:
                    continue
                if nested_repository.marks_repository(marker):
                    walked.nested.append(child_rel)
                if os.path.isfile(os.path.join(item.path, CACHEDIR_TAG)) and _tagged(
                    os.path.join(item.path, CACHEDIR_TAG)
                ):
                    walked.tagged.add(child_rel)
                if item.name in names:
                    walked.declared[child_rel] = True
                if (
                    workspace
                    and here == WORKSPACE_DIR
                    and os.path.isfile(os.path.join(item.path, KEEP_MARKER))
                ):
                    walked.marked_entries.add(item.name)
                inner = f"{rel}/{item.name}" if rel else item.name
                stack.append(inner)
            else:
                size = counted.size(info)
                direct += size
                walked.size += size
                _note_workspace_file(walked, child_rel, info)
                _declared_holds(walked, names, child_rel, item.name)
        walked.dir_bytes[here] = walked.dir_bytes.get(here, 0) + direct
    return walked


def _note_entry(walked: Walked, rel: str, changed: float) -> None:
    """Fold a change into the latest change of the workspace entry `rel` lies in."""
    prefix = WORKSPACE_DIR + "/"
    if not rel.startswith(prefix):
        return
    entry = rel[len(prefix) :].split("/", 1)[0]
    walked.entry_latest[entry] = max(walked.entry_latest.get(entry, 0.0), changed)


def _note_git(walked: Walked, rel: str) -> None:
    """Note the workspace entry `rel` lies in as holding a `.git` entry, and so a file."""
    prefix = WORKSPACE_DIR + "/"
    if rel.startswith(prefix):
        entry = rel[len(prefix) :].split("/", 1)[0]
        walked.git_entries.add(entry)
        walked.entries_with_files.add(entry)


def _note_workspace_file(walked: Walked, rel: str, info: os.stat_result) -> None:
    """Note a file or a link of the workspace. A socket or a pipe holds nothing to park,
    and git takes no path named `.git`, so an empty file of that name is left."""
    prefix = WORKSPACE_DIR + "/"
    if not rel.startswith(prefix):
        return
    walked.entries_with_files.add(rel[len(prefix) :].split("/", 1)[0])
    if rel.endswith("/.git"):
        return
    if stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode):
        walked.workspace_files.append((rel, _size_of(info), changed_at(info)))


def _note_entry_unreadable(walked: Walked, rel: str, why: str) -> None:
    prefix = WORKSPACE_DIR + "/"
    if rel.startswith(prefix):
        entry = rel[len(prefix) :].split("/", 1)[0]
        walked.entry_unreadable.setdefault(entry, why)


def _declared_holds(
    walked: Walked, names: Mapping[str, Sequence[str]], rel: str, filename: str
) -> None:
    """A file under a folder named as a declared rebuilt folder that its declaration
    does not allow makes that folder no rebuilt folder."""
    parts = rel.split("/")[:-1]
    for depth, part in enumerate(parts):
        holds = names.get(part)
        if holds is None:
            continue
        folder = "/".join(parts[: depth + 1])
        if folder in walked.declared and not any(
            fnmatch.fnmatchcase(filename, glob) for glob in holds
        ):
            walked.declared[folder] = False


def _tagged(path: str) -> bool:
    """Whether the file at `path` is a cache-directory tag: it opens with the signature."""
    try:
        with open(path, "rb") as handle:
            return handle.read(len(_CACHEDIR_SIGNATURE)) == _CACHEDIR_SIGNATURE
    except OSError:
        return False


def under(rel: str, folders: set[str]) -> bool:
    """Whether `rel` is one of `folders` or lies in one."""
    parts = rel.split("/")
    return any("/".join(parts[:depth]) in folders for depth in range(1, len(parts) + 1))
