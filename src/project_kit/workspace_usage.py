"""The one reading of a clone's leftovers (ADR-121 points 1 to 4, 10, 12 and 13;
ADR-127 points 1 and 2).

`pkit workspace usage` shows it, and `pkit workspace clean` removes by it, so the
cleanup lists as removable exactly what the statistics show as removable at that
moment (point 1). The reading changes nothing, and asks no network.

- **The clone** is the main checkout and every linked worktree git registered in the
  repository's common git directory, wherever it lies, each read as ADR-060 point 3
  reads a worktree: its `.git` pointer names an entry git registered, which points
  back at it. A registered path that fails that reading is kept, untouched; one whose
  folder is gone holds nothing, and only git's record of it may go (point 1).
- **A worktree is finished** when its branch, not the default branch, merged: a
  merged head the backbone recorded names it and its tip is that head or behind it,
  or the commits its reflog records as made on it are all in the default branch
  (point 2, `merged_heads`).
- **What keeps a worktree** is each reason of point 3, each a `Keep` naming its files;
  the person's word may set aside the kinds `SETTABLE` names, and never the others.
- **A checkout inside a worktree** keeps it or goes with it (`inner_checkouts`).
- **A workspace entry** is a direct child of a checkout's agent workspace, judged by
  its latest change, a capability's lasting state and a keep-marker (point 4).
- **Each file is counted once**, in the innermost checkout that holds it (point 1).

The reading walks each worktree (`workspace_walk`) before it runs any git command there,
and runs every git command with `--no-optional-locks`, so its own reading never refreshes
the index it reads as activity (point 3).
"""

from __future__ import annotations

import calendar
import contextlib
import os
import re
import stat
import subprocess
import sys
import time
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from project_kit import (
    cleanup_touches,
    inner_checkouts,
    merged_heads,
    parked_workspace,
    recent_change,
    visibility,
)
from project_kit.manifest import read_backbone_manifest
from project_kit.workspace import WORKSPACE_DIR
from project_kit.workspace_walk import KEEP_MARKER, Counted, Walked, changed_at, under, walk

#: The window within which a change keeps a worktree, and the ages past which a
#: worktree and an entry go. Fixed: no run or configuration sets them (points 3 and 4;
#: ADR-127 point 1).
ACTIVE_SECONDS = 2 * 3600
WORKTREE_DAYS = 7
ENTRY_DAYS = 14
_DAY = 24 * 3600
#: How long a parked copy and a merged head's record are kept (points 2 and 11).
KEPT_SECONDS = 90 * 24 * 3600
#: What would be parked beyond which a worktree is kept (point 3).
PARK_LIMIT_BYTES = 100 * 1000 * 1000

# The keeps of point 3 and 4, by name. The person's word may set aside the first
# kinds, named for the item (point 5); the others guard what no listing shows.
LARGE = "large"
OPERATION = "operation"
IGNORED = "ignored"
LASTING = "lasting-state"
MARKED = "keep-marker"
LOCKED = "locked"
UNREACHED = "unreached-head"
SPARSE = "sparse-checkout"
FILTERED = "filtered-file"
NESTED = "another-checkout"
RUNNING = "running-program"
RECENT = "recent-change"
UNREADABLE = "unreadable"
UNWRITABLE = "unwritable"
OWN = "own-checkout"
DECLARATIONS = "declarations-unread"
UNREGISTERED = "not-a-worktree"
HALF_REMOVED = "half-removed"

SETTABLE = frozenset(
    {LARGE, OPERATION, IGNORED, LASTING, MARKED, LOCKED, UNREACHED, SPARSE, FILTERED}
)

#: How a worktree is finished (point 2).
RECORDED = "recorded-merge"
OWN_COMMITS = "own-commits-in-default-branch"

# The reflog entries that record a commit made on the branch itself (point 2).
_OWN_COMMIT_ENTRIES = ("commit:", "commit (amend):", "commit (initial):", "cherry-pick:")

# The operation in progress a worktree's git folder may hold, by the file or folder
# that marks it (point 3).
_OPERATIONS = (
    ("MERGE_HEAD", "a merge"),
    ("rebase-merge", "a rebase"),
    ("rebase-apply", "a rebase or `git am`"),
    ("CHERRY_PICK_HEAD", "a cherry-pick"),
    ("REVERT_HEAD", "a revert"),
    ("sequencer", "a sequence of picks or reverts"),
    ("BISECT_LOG", "a bisect"),
)


@dataclass(frozen=True)
class Keep:
    """One reason an item is kept, by its `kind`, in words, with the files and
    folders it names and their sizes, largest first."""

    kind: str
    why: str
    files: tuple[tuple[str, int], ...] = ()

    @property
    def settable(self) -> bool:
        """Whether the person's word may set it aside, named for the item (point 5)."""
        return self.kind in SETTABLE

    def as_json(self) -> dict[str, object]:
        return {
            "kind": self.kind,
            "why": self.why,
            "settable": self.settable,
            "files": [{"path": path, "size": size} for path, size in self.files],
        }


@dataclass
class Disposed:
    """What a worktree's removal does with its uncommitted and ignored files (point 3):
    `park`, what the parked copy keeps, an unfinished worktree's workspace among it;
    `go`, the runtime files declared to go; `rebuilt`, the folders a tool rebuilds that hold
    no checkout; and `repositories`, those of its workspace that go unsaved, each with its size."""

    park_changed: list[tuple[str, int]] = field(default_factory=lambda: [])
    park_runtime: list[tuple[str, int]] = field(default_factory=lambda: [])
    park_workspace: list[tuple[str, int]] = field(default_factory=lambda: [])
    repositories: list[tuple[str, int]] = field(default_factory=lambda: [])
    go: list[tuple[str, int]] = field(default_factory=lambda: [])
    rebuilt: list[tuple[str, int]] = field(default_factory=lambda: [])
    kept_ignored: list[tuple[str, int]] = field(default_factory=lambda: [])
    kept_runtime: list[tuple[str, int]] = field(default_factory=lambda: [])

    @property
    def parked(self) -> list[tuple[str, int]]:
        """Every file the parked copy keeps, largest first."""
        files = self.park_changed + self.park_runtime + self.park_workspace
        return sorted(files, key=lambda pair: -pair[1])

    @property
    def park_bytes(self) -> int:
        return sum(size for _, size in self.parked)


@dataclass
class Entry:
    """A direct child of a checkout's agent workspace (point 4). `checkout` is `.`
    for the main checkout's, else the worktree's registered name."""

    checkout: str
    checkout_path: Path
    name: str
    size: int = 0
    latest: float | None = None
    lasting: str | None = None
    marked: bool = False
    unreadable: str | None = None
    empty_folder: bool = False
    holds_git: bool = False

    @property
    def item(self) -> str:
        """How a call names it (point 5)."""
        return f"entry:{self.checkout}/{self.name}"

    @property
    def path(self) -> Path:
        return self.checkout_path / WORKSPACE_DIR / self.name

    def keeps(self, now: float) -> list[Keep]:
        """What keeps the entry on every route, its age aside (point 4)."""
        found: list[Keep] = []
        if self.lasting is not None:
            found.append(Keep(LASTING, self.lasting))
        if self.marked:
            found.append(Keep(MARKED, f"holds {KEEP_MARKER} at its top"))
        if self.unreadable is not None:
            found.append(Keep(UNREADABLE, self.unreadable))
        elif self.latest is not None and now - self.latest < ACTIVE_SECONDS:
            found.append(Keep(RECENT, "changed within the last two hours"))
        return found

    def age_days(self, now: float) -> int | None:
        return None if self.latest is None else int((now - self.latest) // 86400)

    def old(self, now: float) -> bool:
        """Untouched for 14 days or more, of 24 hours each (point 4)."""
        return self.latest is not None and now - self.latest >= ENTRY_DAYS * _DAY


@dataclass
class Worktree:
    """A linked worktree git registered, as the reading finds it. `takes` names the
    worktrees in its workspace that go with it."""

    name: str
    path: Path
    gitdir: Path
    exists: bool = True
    branch: str | None = None
    head: str | None = None
    size: int = 0
    rebuildable: int = 0
    latest: float | None = None
    finished: str | None = None
    unfinished: str | None = None
    keeps: list[Keep] = field(default_factory=lambda: [])
    disposed: Disposed = field(default_factory=Disposed)
    state: str = ""
    half_removed: bool = False
    entries: list[Entry] = field(default_factory=lambda: [])
    takes: list[Worktree] = field(default_factory=lambda: [])

    @property
    def parks_workspace(self) -> bool:
        """Whether its workspace is parked with it: an unfinished worktree's is, and a
        finished one's scratch is lost (ADR-127 point 1)."""
        return self.finished is None

    @property
    def item(self) -> str:
        """How a call names it: the name git registered it under (point 5)."""
        return self.name

    def age_days(self, now: float) -> int | None:
        return None if self.latest is None else int((now - self.latest) // 86400)

    def untouched(self, now: float) -> bool:
        """Untouched for 7 days or more, of 24 hours each (ADR-127 point 1)."""
        return self.latest is not None and now - self.latest >= WORKTREE_DAYS * _DAY

    def keep_kinds(self) -> set[str]:
        return {keep.kind for keep in self.keeps}


@dataclass
class Parked:
    """A parked copy (point 11): its worktree's name, its time in the reference's own
    form, its reference, the commit it stood on, the size parked beyond it, when it
    was parked, and whether a branch or a remote-tracking reference reaches the commit
    it stood on."""

    worktree: str
    time: str
    ref: str
    stood_on: str | None
    size: int
    parked_at: float | None
    reached: bool

    @property
    def item(self) -> str:
        return f"parked:{self.worktree}@{self.time}"

    def expired(self, now: float) -> bool:
        return self.parked_at is not None and now - self.parked_at >= KEPT_SECONDS


@dataclass
class Reading:
    """One reading of the clone."""

    main: Path
    common: Path
    now: float
    default_branch: str | None
    default_commit: str | None
    default_problem: str | None
    worktrees: list[Worktree]
    entries: list[Entry]
    parked: list[Parked]
    records: dict[str, merged_heads.MergedHead]
    fetched_at: float | None
    measured: set[str] = field(default_factory=lambda: set())

    def worktree(self, name: str) -> Worktree | None:
        return next((w for w in self.worktrees if w.name == name), None)

    def total(self) -> int:
        """What counts against the size limit: the linked worktrees whole and the
        main checkout's agent workspace (point 12)."""
        main = sum(e.size for e in self.entries if e.checkout == ".")
        return main + sum(w.size for w in self.worktrees)

    def rebuildable(self) -> int:
        return sum(w.rebuildable for w in self.worktrees)


# ---- git ---------------------------------------------------------------------------------


def git(
    cwd: Path, *args: str, env: Mapping[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Run git with no optional locks, so a reading never writes the index (point 3).
    A git that cannot be run is an answer that failed, never an exception."""
    try:
        return subprocess.run(
            ["git", "--no-optional-locks", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
            env={**os.environ, **env} if env is not None else None,
        )
    except OSError as exc:
        return subprocess.CompletedProcess(["git", *args], 127, "", str(exc))


def common_dir(cwd: Path) -> Path | None:
    """The clone's common git directory, as git names it from `cwd`."""
    done = git(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")
    text = done.stdout.strip()
    return Path(text).resolve() if done.returncode == 0 and text else None


def main_checkout(common: Path, near: Iterable[Path] = ()) -> Path:
    """The main checkout: the folder whose `.git` is the common git directory, or a file
    that names it where it lies apart. Git records where that folder is for a submodule
    alone, so it is looked for above each path of `near` first. Where none is found, the
    folder of a `.git`, or else the git directory itself, where git commands still reach
    this clone and no repository around it."""
    for path in near:
        real = Path(os.path.realpath(path))
        for folder in (real, *real.parents):
            if _is_main_checkout(folder, common):
                return folder
    recorded = checkout_of(common)
    if recorded is not None and _is_main_checkout(recorded, common):
        return recorded
    return common.parent if common.name == ".git" else common


def _is_main_checkout(folder: Path, common: Path) -> bool:
    marker = os.path.realpath(folder / ".git")
    return marker == os.path.realpath(common) or _points_back(folder, common)


def checkout_of(path: Path) -> Path | None:
    """The checkout `path` lies in, as git names its top."""
    done = git(path, "rev-parse", "--show-toplevel")
    text = done.stdout.strip()
    return Path(text).resolve() if done.returncode == 0 and text else None


# ---- the worktrees git registered (point 1) ----------------------------------------------


def registered(common: Path) -> list[Worktree]:
    """Every linked worktree git registered in `common`, read as ADR-060 point 3 reads
    a worktree. A registered path filled by another checkout, or whose `.git` names
    another entry, is listed with the keep that leaves it untouched."""
    found: list[Worktree] = []
    folder = common / "worktrees"
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return found
    for name in names:
        gitdir = folder / name
        try:
            pointer = (gitdir / "gitdir").read_text(encoding="utf-8").strip()
        except OSError:
            continue
        marker = Path(pointer) if os.path.isabs(pointer) else (gitdir / pointer)
        path = Path(os.path.normpath(marker)).parent
        tree = Worktree(name, path, gitdir)
        if not os.path.lexists(path):
            tree.exists = False
        elif not _points_back(path, gitdir):
            tree.keeps.append(
                Keep(
                    UNREGISTERED,
                    f"{path} is not the worktree git registered as {name}: its `.git` does "
                    "not point back at that entry, so nothing in it is touched",
                )
            )
        _read_head(tree)
        found.append(tree)
    return found


def _points_back(path: Path, gitdir: Path) -> bool:
    marker = path / ".git"
    try:
        if not stat.S_ISREG(os.lstat(marker).st_mode):
            return False
        text = marker.read_text(encoding="utf-8").strip()
    except OSError:
        return False
    if not text.startswith("gitdir:"):
        return False
    named = text.removeprefix("gitdir:").strip()
    target = named if os.path.isabs(named) else os.path.join(path, named)
    return os.path.realpath(target) == os.path.realpath(gitdir)


def _read_head(tree: Worktree) -> None:
    """The worktree's branch, or its commit where it has none, from its HEAD file."""
    try:
        text = (tree.gitdir / "HEAD").read_text(encoding="utf-8").strip()
    except OSError:
        return
    if text.startswith("ref: refs/heads/"):
        tree.branch = text.removeprefix("ref: refs/heads/")
    elif re.fullmatch(r"[0-9a-f]{40}([0-9a-f]{24})?", text):
        tree.head = text


# ---- runtime-ignore globs ----------------------------------------------------------------


def _glob_regex(pattern: str) -> tuple[re.Pattern[str], bool]:
    """A repo-root-relative runtime-ignore glob as a regular expression over a path,
    and whether it names a folder (a trailing slash), whose files it then matches too."""
    folder = pattern.endswith("/")
    body = pattern.strip("/")
    out: list[str] = []
    index = 0
    while index < len(body):
        if body.startswith("**/", index):
            out.append("(?:.*/)?")
            index += 3
        elif body.startswith("**", index):
            out.append(".*")
            index += 2
        elif body[index] == "*":
            out.append("[^/]*")
            index += 1
        elif body[index] == "?":
            out.append("[^/]")
            index += 1
        else:
            out.append(re.escape(body[index]))
            index += 1
    return re.compile("".join(out) + "$"), folder


class _Dispositions:
    """The runtime-ignore globs with how the cleanup disposes of their files."""

    def __init__(self, declared: Sequence[tuple[str, str]]) -> None:
        self.globs = [(*_glob_regex(pattern), how) for pattern, how in declared]

    def of(self, rel: str, *, is_folder: bool) -> str | None:
        """How the file or folder `rel` goes, by the last glob that matches it or a
        folder above it; None where none does."""
        found: str | None = None
        parts = rel.split("/")
        for regex, folder, how in self.globs:
            for depth in range(1, len(parts) + 1):
                candidate = "/".join(parts[:depth])
                whole = depth == len(parts)
                if folder and whole and not is_folder:
                    continue
                if regex.fullmatch(candidate):
                    found = how
                    break
        return found


# ---- reading a worktree ------------------------------------------------------------------


def _status(path: Path) -> tuple[list[tuple[str, str]], str | None]:
    """The worktree's status: each changed, untracked and ignored path with its code,
    ignored folders whole (`--ignored=matching`), or why git cannot say."""
    done = git(
        path,
        "status",
        "--porcelain=v1",
        "-z",
        "--untracked-files=all",
        "--ignored=matching",
    )
    if done.returncode != 0:
        return [], done.stderr.strip() or f"git status exited {done.returncode}"
    rows: list[tuple[str, str]] = []
    fields = done.stdout.split("\0")
    index = 0
    while index < len(fields):
        row = fields[index]
        index += 1
        if len(row) < 4:
            continue
        code, rel = row[:2], row[3:]
        if code[0] in "RC":
            index += 1  # the rename's source follows
        rows.append((code, rel))
    return rows, None


def read_worktree(
    tree: Worktree,
    reading: Reading,
    counted: Counted,
    *,
    protected: Iterable[Path],
    running: frozenset[str] | None,
    inner: Sequence[Worktree],
) -> list[Entry]:
    """Judge one registered worktree in place: its size, latest change, finished or
    not, its keeps, what its removal would do, and its line. Its workspace's entries
    are returned, for the reading to judge where the worktree is kept. `inner` holds
    the registered worktrees inside it, each judged already."""
    now = reading.now
    if not tree.exists:
        tree.state = "its folder is gone"
        return []
    if UNREGISTERED in tree.keep_kinds():
        return []
    declarations = visibility.cleanup_declarations(tree.path)
    rebuilt_names = {folder: holds for folder, holds in declarations.rebuilt}
    walked = walk(
        tree.path,
        counted,
        skip=[t.path for t in inner],
        rebuilt_names=rebuilt_names,
        own=cleanup_touches.of_worktree(reading.common, tree.name),
    )
    latest = walked.latest
    for name in ("index", "HEAD"):
        with contextlib.suppress(OSError):
            latest = max(latest, changed_at(os.lstat(tree.gitdir / name)))
    tree.size = walked.size
    tree.latest = latest
    # Git is asked only once the times are read.
    settle_finished(tree, reading)
    tree.state = branch_state(tree, reading)
    entries = _entries(tree.name, tree.path, walked)
    rows, unread = _status(tree.path)
    keeps: list[Keep] = list(tree.keeps)
    if any(os.path.realpath(tree.path) == os.path.realpath(p) for p in protected):
        keeps.append(
            Keep(OWN, "is the main checkout, the checkout the command runs in, or the session's")
        )
    if unread is not None:
        keeps.append(Keep(UNREADABLE, f"git cannot read its status: {unread}"))
    if declarations.unread is not None:
        keeps.append(
            Keep(DECLARATIONS, f"what its components declare cannot be read: {declarations.unread}")
        )
    disposed = _dispose(tree.path, rows, walked, declarations)
    top = os.path.realpath(tree.path)
    checkouts = [*walked.nested, *(os.path.relpath(os.path.realpath(t.path), top) for t in inner)]
    disposed.rebuilt = inner_checkouts.apart_from_checkouts(
        disposed.rebuilt, walked.rebuilt(), checkouts
    )
    if tree.parks_workspace:
        disposed.park_workspace = parked_workspace.files_to_park(walked)
    tree.disposed = disposed
    tree.rebuildable = sum(size for _, size in disposed.rebuilt)
    keeps += _keeps(tree, reading, walked, disposed, entries, running, now)
    tree.takes, holding = inner_checkouts.judge_worktrees(
        tree.path, inner, finished=tree.finished is not None
    )
    keeps += [Keep(NESTED, held.why, ((held.folder, 0),)) for held in holding]
    tree.keeps = keeps
    return entries


def settle_finished(tree: Worktree, reading: Reading) -> None:
    """Say of `tree` whether its work merged, as git shows it now. It walks no file, so it
    also serves for a worktree this run has not judged."""
    _resolve_head(tree, reading)
    _finished(tree, reading)


def _resolve_head(tree: Worktree, reading: Reading) -> None:
    if tree.branch is not None:
        done = git(
            reading.main, "rev-parse", "--verify", "--quiet", f"refs/heads/{tree.branch}^{{commit}}"
        )
        tree.head = done.stdout.strip() or None


def _finished(tree: Worktree, reading: Reading) -> None:
    """Whether the worktree's work merged, by either reading of point 2, or why not."""
    if tree.branch is None:
        tree.unfinished = "no branch checked out"
        return
    if reading.default_branch is None or reading.default_commit is None:
        tree.unfinished = (
            f"the default branch cannot be resolved: {reading.default_problem or 'unknown'}"
        )
        return
    if tree.branch == reading.default_branch:
        tree.unfinished = "it is the default branch"
        return
    if tree.head is None:
        tree.unfinished = "its branch names no commit"
        return
    record = reading.records.get(tree.branch)
    if record is not None:
        if _is_ancestor(reading.main, tree.head, record.head):
            tree.finished = RECORDED
            return
        if not _own_commits_merged(tree, reading):
            tree.unfinished = f"its branch moved on past the merged head {record.head[:12]}"
            return
    if _own_commits_merged(tree, reading):
        tree.finished = OWN_COMMITS
        return
    tree.unfinished = "no record of a merge and no commit of its own in the default branch"


def _is_ancestor(cwd: Path, older: str, newer: str) -> bool:
    return git(cwd, "merge-base", "--is-ancestor", older, newer).returncode == 0


def _own_commits_merged(tree: Worktree, reading: Reading) -> bool:
    """Whether the branch's reflog records at least one commit made on it, and its tip
    and every such commit are in the default branch (point 2)."""
    assert tree.branch is not None and tree.head is not None
    assert reading.default_commit is not None
    done = git(
        reading.main, "reflog", "show", "--format=%H%x09%gs", f"refs/heads/{tree.branch}", "--"
    )
    if done.returncode != 0:
        return False
    own = [
        line.split("\t", 1)[0]
        for line in done.stdout.splitlines()
        if "\t" in line and line.split("\t", 1)[1].startswith(_OWN_COMMIT_ENTRIES)
    ]
    if not own:
        return False
    return all(
        _is_ancestor(reading.main, commit, reading.default_commit)
        for commit in dict.fromkeys([tree.head, *own])
    )


def _entries(checkout: str, path: Path, walked: Walked) -> list[Entry]:
    """The workspace entries a walk found, with their sizes and latest changes."""
    found: list[Entry] = []
    folder = path / WORKSPACE_DIR
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return found
    for name in names:
        rel = f"{WORKSPACE_DIR}/{name}"
        entry = Entry(checkout, path, name)
        try:
            info = os.lstat(folder / name)
        except OSError as exc:
            entry.unreadable = f"cannot be read: {exc.strerror or exc}"
            found.append(entry)
            continue
        if stat.S_ISDIR(info.st_mode):
            entry.size = walked.subtree(rel)
            entry.empty_folder = walked.holds_no_file(name)
            entry.marked = name in walked.marked_entries or os.path.isfile(
                folder / name / KEEP_MARKER
            )
        else:
            entry.size = (getattr(info, "st_blocks", 0) or 0) * 512 or info.st_size
        entry.latest = max(changed_at(info), walked.entry_latest.get(name, 0.0))
        entry.unreadable = walked.entry_unreadable.get(name)
        entry.holds_git = name in walked.git_entries
        found.append(entry)
    return found


def _dispose(
    path: Path,
    rows: list[tuple[str, str]],
    walked: Walked,
    declarations: visibility.CleanupDeclarations,
) -> Disposed:
    """What a removal does with each changed, untracked and ignored file (point 3)."""
    disposed = Disposed()
    rules = _Dispositions(declarations.dispositions)
    rebuilt = walked.rebuilt()
    for code, rel in rows:
        if code == "!!":
            _ignored(path, rel, walked, rules, rebuilt, disposed)
        else:
            disposed.park_changed.append((rel, _file_size(path / rel)))
    for kept in (disposed.park_changed, disposed.park_runtime, disposed.go, disposed.rebuilt):
        kept.sort(key=lambda pair: -pair[1])
    disposed.kept_ignored.sort(key=lambda pair: -pair[1])
    return disposed


def _ignored(
    path: Path,
    rel: str,
    walked: Walked,
    rules: _Dispositions,
    rebuilt: set[str],
    disposed: Disposed,
) -> None:
    """Judge one ignored file or folder: rebuilt by its tool, as its runtime glob
    declares, or a keep; a folder none of these covers is judged file by file."""
    is_folder = rel.endswith("/")
    rel = rel.rstrip("/")
    if rel == WORKSPACE_DIR or rel.startswith(WORKSPACE_DIR + "/"):
        return
    if under(rel, rebuilt):
        disposed.rebuilt.append((rel, walked.subtree(rel) if is_folder else _file_size(path / rel)))
        return
    how = rules.of(rel, is_folder=is_folder)
    size = walked.subtree(rel) if is_folder else _file_size(path / rel)
    if how is not None:
        {"park": disposed.park_runtime, "go": disposed.go, "keep": disposed.kept_runtime}[
            how
        ].append((rel + ("/" if is_folder else ""), size))
        return
    if not is_folder:
        disposed.kept_ignored.append((rel, size))
        return
    # A folder no rule covers: what lies in it is judged file by file, its rebuilt
    # folders taken whole.
    left = 0
    for inner, files in _files_below(path, rel, rebuilt):
        if inner is not None:
            disposed.rebuilt.append((inner, walked.subtree(inner)))
            continue
        for file_rel, file_size in files:
            file_how = rules.of(file_rel, is_folder=False)
            if file_how is None:
                left += file_size
            else:
                {"park": disposed.park_runtime, "go": disposed.go, "keep": disposed.kept_runtime}[
                    file_how
                ].append((file_rel, file_size))
    if left:
        disposed.kept_ignored.append((rel + "/", left))


def _files_below(
    path: Path, rel: str, rebuilt: set[str]
) -> Iterable[tuple[str | None, list[tuple[str, int]]]]:
    """Walk the folder `rel`, giving each rebuilt folder below it once, whole, and the
    other files with their sizes, folder by folder."""
    stack = [rel]
    while stack:
        here = stack.pop()
        try:
            listing = list(os.scandir(path / here))
        except OSError:
            continue
        files: list[tuple[str, int]] = []
        for item in listing:
            child = f"{here}/{item.name}"
            try:
                info = item.stat(follow_symlinks=False)
            except OSError:
                continue
            if stat.S_ISDIR(info.st_mode):
                if child in rebuilt:
                    yield child, []
                else:
                    stack.append(child)
            else:
                files.append((child, (getattr(info, "st_blocks", 0) or 0) * 512 or info.st_size))
        yield None, files


def _file_size(path: Path) -> int:
    try:
        info = os.lstat(path)
    except OSError:
        return 0
    if stat.S_ISDIR(info.st_mode):
        return 0
    return (getattr(info, "st_blocks", 0) or 0) * 512 or info.st_size


def _keeps(
    tree: Worktree,
    reading: Reading,
    walked: Walked,
    disposed: Disposed,
    entries: list[Entry],
    running: frozenset[str] | None,
    now: float,
) -> list[Keep]:
    """Each reason of point 3 that keeps the worktree, its files named."""
    keeps: list[Keep] = []
    if disposed.park_bytes > PARK_LIMIT_BYTES:
        keeps.append(
            Keep(
                LARGE,
                f"what would be parked comes to {human(disposed.park_bytes)}, past 100 MB",
                tuple(disposed.parked[:20]),
            )
        )
    for marker, what in _OPERATIONS:
        if os.path.lexists(tree.gitdir / marker):
            keeps.append(Keep(OPERATION, f"{what} is in progress in it"))
            break
    if disposed.kept_ignored:
        keeps.append(
            Keep(
                IGNORED,
                "holds ignored files that no tool rebuilds and no component declares to park "
                "or to go",
                tuple(disposed.kept_ignored[:20]),
            )
        )
    if disposed.kept_runtime:
        keeps.append(
            Keep(
                IGNORED,
                "holds runtime files its components declare to keep it",
                tuple(disposed.kept_runtime[:20]),
            )
        )
    lasting = _lasting_names(tree.path)
    for entry in entries:
        entry.lasting = _lasting_why(entry.name, lasting)
        if entry.lasting is not None and not entry.empty_folder:
            keeps.append(
                Keep(
                    LASTING,
                    f"its workspace holds {WORKSPACE_DIR}/{entry.name}, {entry.lasting}",
                    ((f"{WORKSPACE_DIR}/{entry.name}", entry.size),),
                )
            )
        if entry.marked:
            keeps.append(
                Keep(
                    MARKED,
                    f"its workspace's {entry.name} holds {KEEP_MARKER}",
                    ((f"{WORKSPACE_DIR}/{entry.name}", entry.size),),
                )
            )
    if isinstance(lasting, str):
        keeps.append(Keep(LASTING, lasting))
    if os.path.lexists(tree.gitdir / "locked"):
        keeps.append(Keep(LOCKED, "git's lock is on it"))
    if tree.branch is None and tree.head is not None and not _reached(reading.main, tree.head):
        keeps.append(
            Keep(UNREACHED, "its HEAD is reached by no branch, tag or remote-tracking reference")
        )
    if _sparse(tree):
        keeps.append(Keep(SPARSE, "git's sparse checkout is on in it"))
    filtered = _filtered(tree.path, [rel for rel, _ in disposed.parked])
    if filtered:
        keeps.append(
            Keep(
                FILTERED,
                "a file to park has a filter attribute with a driver set",
                tuple((f, 0) for f in filtered),
            )
        )
    going, holding = inner_checkouts.judge_repositories(tree.path, reading.common, walked.nested)
    disposed.repositories = [(rel, walked.subtree(rel)) for rel in going]
    keeps += [Keep(NESTED, held.why, ((held.folder, 0),)) for held in holding]
    if running is None:
        keeps.append(Keep(RUNNING, "whether a running program works in it cannot be told here"))
    elif any(_within(cwd, tree.path) for cwd in running):
        keeps.append(Keep(RUNNING, "a running program works in it"))
    merge = reading.records.get(tree.branch or "") if tree.finished == RECORDED else None
    recent = recent_change.why_kept(
        latest=tree.latest,
        workspace_latest=walked.workspace_latest(),
        merged_at=merge.recorded_at if merge else None,
        now=now,
        window=ACTIVE_SECONDS,
    )
    if recent is not None:
        keeps.append(Keep(RECENT, recent))
    if walked.unreadable:
        keeps.append(
            Keep(
                UNREADABLE,
                "the walk met files or folders it cannot read",
                tuple((u, 0) for u in walked.unreadable[:20]),
            )
        )
    if not os.access(tree.path, os.W_OK) or not os.access(tree.path.parent, os.W_OK):
        keeps.append(Keep(UNWRITABLE, "not writable from here"))
    return keeps


def _lasting_names(checkout: Path) -> frozenset[str] | str:
    """The capabilities the checkout's manifest registers, whose names are lasting
    state in its workspace (point 4; ADR-060 point 10), or why they cannot be read."""
    try:
        manifest = read_backbone_manifest(checkout)
    except Exception as exc:  # whatever stops the reading keeps, never passes
        return (
            "which entries are a capability's lasting state is unknown: its manifest does not "
            f"read ({exc})"
        )
    if manifest is None:
        return frozenset()
    return frozenset(c.name for c in manifest.components if c.kind == "capability")


def _lasting_why(name: str, lasting: frozenset[str] | str) -> str | None:
    if isinstance(lasting, str):
        return None
    folded = unicodedata.normalize("NFC", name).casefold()
    for capability in lasting:
        if unicodedata.normalize("NFC", capability).casefold() == folded:
            return f"the lasting state of the capability {capability}"
    return None


def _reached(cwd: Path, commit: str) -> bool:
    done = git(
        cwd,
        "for-each-ref",
        "--count=1",
        "--contains",
        commit,
        "refs/heads",
        "refs/tags",
        "refs/remotes",
    )
    return done.returncode == 0 and bool(done.stdout.strip())


def _sparse(tree: Worktree) -> bool:
    if not (tree.gitdir / "info" / "sparse-checkout").is_file():
        return False
    done = git(tree.path, "config", "--bool", "core.sparseCheckout")
    return done.stdout.strip() == "true"


def _filtered(path: Path, files: Sequence[str]) -> list[str]:
    """The files to park whose filter attribute names a driver the configuration sets."""
    if not files:
        return []
    done = subprocess.run(
        ["git", "--no-optional-locks", "check-attr", "-z", "--stdin", "filter"],
        cwd=path,
        input="\0".join(f.rstrip("/") for f in files) + "\0",
        capture_output=True,
        encoding="utf-8",
        errors="surrogateescape",
        check=False,
    )
    if done.returncode != 0:
        return []
    fields = done.stdout.split("\0")
    found: list[str] = []
    for index in range(0, len(fields) - 2, 3):
        rel, _, value = fields[index : index + 3]
        if value in ("unspecified", "unset", "set", ""):
            continue
        driver = git(
            path, "config", "--get-regexp", rf"^filter\.{re.escape(value)}\.(clean|smudge|process)$"
        )
        if driver.returncode == 0 and driver.stdout.strip():
            found.append(rel)
    return found


def _within(inner: str, outer: Path) -> bool:
    top = os.path.realpath(outer)
    return inner == top or inner.startswith(top + os.sep)


# ---- running programs --------------------------------------------------------------------


def running_folders() -> frozenset[str] | None:
    """The working directories of the running processes this run may read, or None
    where it cannot tell on this platform (point 3)."""
    if sys.platform.startswith("linux"):
        found: set[str] = set()
        try:
            pids = [p for p in os.listdir("/proc") if p.isdigit()]
        except OSError:
            return None
        for pid in pids:
            try:
                found.add(os.path.realpath(os.readlink(f"/proc/{pid}/cwd")))
            except OSError:
                continue
        return frozenset(found)
    if sys.platform == "darwin":
        try:
            done = subprocess.run(
                ["lsof", "-a", "-d", "cwd", "-F", "n"],
                capture_output=True,
                text=True,
                check=False,
                timeout=20,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None
        if done.returncode not in (0, 1) or not done.stdout:
            return None
        return frozenset(
            os.path.realpath(line[1:]) for line in done.stdout.splitlines() if line.startswith("n")
        )
    return None


# ---- branch state (point 13) -------------------------------------------------------------


def branch_state(tree: Worktree, reading: Reading) -> str:
    """The worktree's branch's state, read from the clone's references alone."""
    if tree.branch is None:
        if tree.head is None:
            return "no branch"
        return (
            f"no branch, {_only_here(reading.main, tree.head)} commits only here{_as_of(reading)}"
        )
    record = reading.records.get(tree.branch)
    if record is not None:
        when = (
            time.strftime("%Y-%m-%d", time.gmtime(record.recorded_at))
            if record.recorded_at is not None
            else "at a time not recorded"
        )
        return f"merged at {record.head[:12]}, recorded {when}"
    if tree.head is None:
        return "its branch names no commit"
    upstream = git(
        reading.main,
        "for-each-ref",
        "--format=%(upstream)%09%(upstream:track)",
        f"refs/heads/{tree.branch}",
    ).stdout.strip()
    up, _, track = upstream.partition("\t")
    remotes = git(reading.main, "remote").stdout.split()
    tracking = {f"refs/remotes/{remote}/{tree.branch}" for remote in remotes}
    named = git(
        reading.main, "for-each-ref", "--format=%(refname)%09%(objectname)", "refs/remotes"
    ).stdout
    same_name = [line.split("\t") for line in named.splitlines() if line.split("\t")[0] in tracking]
    here = _only_here(reading.main, tree.head)
    if up and "gone" in track:
        return f"deleted on the remote, {here} commits only here{_as_of(reading)}"
    if not up and not same_name:
        return f"never pushed{_as_of(reading)}"
    if any(len(pair) == 2 and pair[1] == tree.head for pair in same_name):
        return f"pushed, up to date{_as_of(reading)}"
    return f"pushed, {here} commits only here{_as_of(reading)}"


def _only_here(cwd: Path, commit: str) -> int:
    done = git(cwd, "rev-list", "--count", commit, "--not", "--remotes")
    try:
        return int(done.stdout.strip())
    except ValueError:
        return 0


def _as_of(reading: Reading) -> str:
    if reading.fetched_at is None:
        return ", as of the last fetch: this clone never fetched"
    when = time.strftime("%Y-%m-%d %H:%M", time.gmtime(reading.fetched_at))
    return f", as of the last fetch ({when} UTC)"


# ---- parked copies -----------------------------------------------------------------------

#: Where the parked copies live (point 11).
PARKED_PREFIX = "refs/pkit/parked/"


def parked(main: Path) -> list[Parked]:
    """Every parked copy of the clone, with what its commit message records."""
    done = git(main, "for-each-ref", "--format=%(refname)%09%(objectname)", PARKED_PREFIX)
    found: list[Parked] = []
    for line in done.stdout.splitlines():
        ref, _, commit = line.partition("\t")
        rest = ref.removeprefix(PARKED_PREFIX)
        name, _, stamp = rest.rpartition("/")
        fields = parked_fields(main, commit)
        stood_on = fields.get("stood-on") or None
        try:
            size = int(fields.get("parked-bytes", "0"))
        except ValueError:
            size = 0
        found.append(
            Parked(
                worktree=name,
                time=stamp,
                ref=ref,
                stood_on=stood_on,
                size=size,
                parked_at=parse_stamp(stamp),
                reached=stood_on is not None
                and bool(
                    git(
                        main,
                        "for-each-ref",
                        "--count=1",
                        "--contains",
                        stood_on,
                        "refs/heads",
                        "refs/remotes",
                    ).stdout.strip()
                ),
            )
        )
    return found


def parked_fields(main: Path, commit: str) -> dict[str, str]:
    """The `key: value` lines of a parked commit's message."""
    body = git(main, "show", "-s", "--format=%B", commit).stdout
    fields: dict[str, str] = {}
    for line in body.splitlines():
        key, sep, value = line.partition(": ")
        if sep and re.fullmatch(r"[a-z-]+", key):
            fields[key] = value.strip()
    return fields


def stamp(moment: float) -> str:
    """A time in the reference's basic UTC form, such as `20261201T101500Z`."""
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(moment))


def parse_stamp(text: str) -> float | None:
    try:
        return float(calendar.timegm(time.strptime(text, "%Y%m%dT%H%M%SZ")))
    except ValueError:
        return None


# ---- the reading -------------------------------------------------------------------------


class Judge:
    """What judging the clone's items shares across one run: the files counted so far,
    the checkouts no route removes, and the running programs' folders."""

    def __init__(self, reading: Reading, protected: Iterable[Path]) -> None:
        self.reading = reading
        self.counted = Counted()
        self.protected = [reading.main, *protected]
        self.running = running_folders()

    def worktree(self, tree: Worktree) -> None:
        """Judge `tree` in place, its workspace's entries with it, each worktree inside
        it first. One judged already in this run stands as it was judged."""
        if tree.name in self.reading.measured:
            return
        self.reading.measured.add(tree.name)
        inner = [
            t
            for t in self.reading.worktrees
            if t.exists and inner_checkouts.stands_inside(t.path, tree.path)
        ]
        for linked in inner:
            self.worktree(linked)
        tree.entries = read_worktree(
            tree,
            self.reading,
            self.counted,
            protected=self.protected,
            running=self.running,
            inner=inner,
        )

    def main(self) -> None:
        """Judge the main checkout's agent workspace, entry by entry."""
        reading = self.reading
        registered_paths = [t.path for t in reading.worktrees if t.exists]
        walked = walk(reading.main, self.counted, skip=registered_paths, workspace=True)
        entries = _entries(".", reading.main, walked)
        lasting = _lasting_names(reading.main)
        for entry in entries:
            entry.lasting = (
                lasting if isinstance(lasting, str) else _lasting_why(entry.name, lasting)
            )
        reading.entries = entries
        reading.measured.add(".")


def prepare(
    start: Path,
    *,
    default_branch: str | None,
    default_commit: str | None,
    default_problem: str | None = None,
    now: float | None = None,
) -> Reading:
    """The clone `start` lies in, its worktrees registered and nothing judged yet."""
    common = common_dir(start)
    if common is None:
        raise ValueError(f"{start} lies in no git repository")
    worktrees = registered(common)
    main = main_checkout(common, [start, *(tree.path for tree in worktrees)])
    return Reading(
        main=main,
        common=common,
        now=time.time() if now is None else now,
        default_branch=default_branch,
        default_commit=default_commit,
        default_problem=default_problem,
        worktrees=worktrees,
        entries=[],
        parked=parked(main),
        records=merged_heads.read(main),
        fetched_at=_fetched_at(common),
    )


def read(
    start: Path,
    *,
    protected: Iterable[Path] = (),
    default_branch: str | None,
    default_commit: str | None,
    default_problem: str | None = None,
    names: Iterable[str] | None = None,
    now: float | None = None,
) -> Reading:
    """Read the clone `start` lies in whole: every worktree judged, or those `names`
    names, and the main checkout's workspace entries."""
    reading = prepare(
        start,
        default_branch=default_branch,
        default_commit=default_commit,
        default_problem=default_problem,
        now=now,
    )
    judge = Judge(reading, protected)
    wanted = None if names is None else set(names)
    for tree in reading.worktrees:
        if wanted is None or tree.name in wanted:
            judge.worktree(tree)
    judge.main()
    return reading


def _fetched_at(common: Path) -> float | None:
    try:
        return os.lstat(common / "FETCH_HEAD").st_mtime
    except OSError:
        return None


# ---- words -------------------------------------------------------------------------------


def human(size: int) -> str:
    """A size in powers of 1000, as the limit is written."""
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1000:
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1000
    return f"{value:.1f} TB"


_SIZE = re.compile(r"^([0-9]+(?:\.[0-9]+)?) ?(B|KB|MB|GB|TB)$")
_UNITS = {"B": 1, "KB": 10**3, "MB": 10**6, "GB": 10**9, "TB": 10**12}


def parse_size(text: object) -> int | None:
    """A size as `cleanup.space-limit` takes it, in bytes, or None where it is none."""
    if not isinstance(text, str):
        return None
    match = _SIZE.fullmatch(text.strip())
    if match is None:
        return None
    return int(float(match.group(1)) * _UNITS[match.group(2)])
