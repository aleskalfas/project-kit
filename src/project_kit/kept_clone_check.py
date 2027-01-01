"""What a kept clone holds, and the check of it after a working run (ADR-073 point 1,
ADR-134 point 4).

`baseline` reads what the clone holds as it is made, and the run's record keeps it. Every
later check of the clone compares with that: the run's own, the ones between and after a
build's checks, and the one right before a hand-back.

**The checks fail closed.** Nothing of the clone's own shapes the reading: its references
are read as files, its objects through a repository of the reader's own (`git_objects`),
and its working tree by its files, never through git's index, in which a changed file can
be marked as unchanged. What cannot be read is a breach.

A breach is each of these:

- HEAD off the caller's branch, or on a commit that does not descend from the one the
  branch started at, or, in a later check, other than the one the run's own check saw;
- any other reference that moved, appeared or went;
- a change to git's configuration, its hooks folder, or a file of the clone's that says
  what git ignores, how it treats a file or where it reads from (`GIT_PATHS`);
- a file of the working tree that is not the one the head's commit holds, one it holds
  that is missing, and one it does not hold that no committed rule ignores. Where a rule
  of the clone's own would hide it, the line names that rule.

**Ignored files are listed, and are no breach** where a `.gitignore` the head holds covers
them, grouped by folder, with those that only a rule the build committed covers marked.
The run's own folder is left out by its name.
"""

from __future__ import annotations

import hashlib
import os
import stat
import tempfile
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from project_kit.agent_confinement import (
    BREACH,
    CLEAN,
    CLONE,
    WORKSPACE,
    record_entry,
    shown,
)
from project_kit.git_objects import (
    EXECUTABLE,
    LINK,
    SUBMODULE,
    ObjectReader,
    TreeEntry,
    Unreadable,
)

#: The files and folders of a clone's `.git` that shape what git reads, runs, ignores or
#: takes a file for. The `info` folder itself is left out, since git writes there too.
GIT_PATHS = (
    "config",
    "config.worktree",
    "hooks",
    "info/exclude",
    "info/attributes",
    "info/sparse-checkout",
    "info/grafts",
    "shallow",
    "commondir",
    "objects/info/alternates",
    "objects/info/http-alternates",
)

#: How many folders of ignored files a check lists, and how many of its breaches' lines.
#: It says how many more there are.
LISTED_FOLDERS = 200
LISTED_CHANGES = 500

_ALTERNATES = ("objects/info/alternates", "objects/info/http-alternates")
_BRANCHES = "refs/heads/"
_RULE_FILES = (".gitignore", ".gitattributes")


@dataclass(frozen=True)
class Baseline:
    """What a kept clone held when it was made: the files of `GIT_PATHS` and under them,
    and each reference with what it names. It held no ignored file outside the run's
    folder, since its working tree was its commit's."""

    git_files: Mapping[str, str]
    references: Mapping[str, str]

    def as_json(self) -> dict[str, Any]:
        return {"git_files": dict(self.git_files), "references": dict(self.references)}

    @classmethod
    def from_json(cls, document: object) -> Baseline:
        """The baseline a record keeps. Raises `ValueError` where it is not whole."""
        if not isinstance(document, Mapping):
            raise ValueError("the baseline is no object")
        fields = cast("Mapping[str, object]", document)
        return cls(
            _texts(fields.get("git_files"), "git's files"),
            _texts(fields.get("references"), "the references"),
        )


@dataclass(frozen=True)
class IgnoredFolder:
    """The ignored files one folder holds that the clone did not hold when it was made.
    `by_build` where only a rule the build itself committed covers some of them."""

    folder: str
    files: int
    by_build: bool

    def as_json(self) -> dict[str, Any]:
        return {"folder": self.folder, "files": self.files, "by_build": self.by_build}


@dataclass(frozen=True)
class CloneCheck:
    """One check of a kept clone: its verdict, each breach on a line, the commit it saw at
    the branch's head where it could read one, and the ignored files it lists.
    `ignored_more` is how many folders of them the list leaves out."""

    verdict: str
    changes: tuple[str, ...] = ()
    head: str | None = None
    ignored: tuple[IgnoredFolder, ...] = ()
    ignored_more: int = 0

    def as_json(self) -> dict[str, Any]:
        return {
            "verdict": self.verdict,
            "changes": list(self.changes),
            "head": self.head,
            "ignored": [folder.as_json() for folder in self.ignored],
            "ignored_more": self.ignored_more,
        }


@dataclass(frozen=True)
class Expected:
    """What a check holds a clone to: its baseline, the branch, the commit the branch
    started at, the default branch's head the run's rules came from, and, in a later
    check, the head the run's own check saw."""

    baseline: Baseline
    branch: str
    commit: str
    default_head: str
    head: str | None = None


def baseline(clone: Path) -> Baseline:
    """What `clone` holds now, before anything ran in it. Raises `Unreadable`."""
    unread: list[str] = []
    git_files = _git_files(clone, unread)
    references = _references(clone, unread)
    if unread:
        raise Unreadable("the clone cannot be read before the run: " + "; ".join(unread))
    return Baseline(git_files, references)


def check(clone: Path, expected: Expected) -> CloneCheck:
    """Check `clone` against `expected`. Never raises: what cannot be read is a breach."""
    found = _Found()
    try:
        with tempfile.TemporaryDirectory(prefix="check-", dir=_beside(clone)) as scratch:
            _check(clone, expected, Path(scratch), found)
    except (OSError, Unreadable, ValueError) as exc:
        found.changes.append(f"unreadable: {exc}")
    changes = found.changes
    if len(changes) > LISTED_CHANGES:
        left = len(changes) - LISTED_CHANGES
        changes = [*changes[:LISTED_CHANGES], f"and {left} more"]
    return CloneCheck(
        BREACH if changes else CLEAN,
        tuple(changes),
        found.head,
        tuple(found.ignored[:LISTED_FOLDERS]),
        max(len(found.ignored) - LISTED_FOLDERS, 0),
    )


@dataclass
class _Found:
    """What a check has found so far."""

    changes: list[str] = field(default_factory=list[str])
    head: str | None = None
    ignored: list[IgnoredFolder] = field(default_factory=list[IgnoredFolder])


def _beside(clone: Path) -> Path:
    """The folder made for the clone, which no command of the run writes. Raises `OSError`
    where the clone is no folder there."""
    if clone.name != CLONE or not stat.S_ISDIR(os.lstat(clone).st_mode):
        raise OSError(f"{clone} is no kept clone")
    return clone.parent


def _check(clone: Path, expected: Expected, scratch: Path, found: _Found) -> None:
    """The check's work, its findings in `found`. Raises for what cannot be read."""
    git = clone / ".git"
    if not stat.S_ISDIR(os.lstat(git).st_mode):
        raise OSError("the clone's .git is no folder")
    unread: list[str] = []
    git_files = _git_files(clone, unread)
    references = _references(clone, unread)
    found.changes += [f"unreadable: {line}" for line in unread]
    found.changes += _changed(expected.baseline.git_files, git_files, "")
    own = f"{_BRANCHES}{expected.branch}"
    found.changes += _changed(
        {name: value for name, value in expected.baseline.references.items() if name != own},
        {name: value for name, value in references.items() if name != own},
        "reference ",
    )
    head = references.get(own)
    if references.get("HEAD") != f"ref: {own}":
        found.changes.append(f"HEAD is not on the branch {shown(expected.branch)}")
    if any(_names_a_folder(git / name) for name in _ALTERNATES):
        return  # git would follow it out of the clone, and it is a breach already
    objects = git / "objects"
    if not stat.S_ISDIR(os.lstat(objects).st_mode):
        raise OSError("the clone's objects are no folder")
    reader = ObjectReader(objects, scratch / "reader")
    if head is None or len(head) != 40 or not reader.holds(head):
        found.changes.append(f"the branch {shown(expected.branch)} names no commit")
        return
    found.head = head
    if not reader.descends(head, expected.commit):
        found.changes.append(f"the branch does not descend from {expected.commit}")
    if expected.head is not None and head != expected.head:
        found.changes.append(f"the branch is at {head}, and the run's check saw {expected.head}")
    _check_tree(clone, expected, reader, scratch, head, found)


def _names_a_folder(alternates: Path) -> bool:
    """Whether git could read a folder of objects out of `alternates`: of anything there but
    an empty file, as the clone is made with."""
    try:
        held = os.lstat(alternates)
    except FileNotFoundError:
        return False
    return not stat.S_ISREG(held.st_mode) or held.st_size > 0


# --- git's own files and references ------------------------------------------------------


def _git_files(clone: Path, unread: list[str]) -> dict[str, str]:
    """Each file of `GIT_PATHS` and under them, as `agent_confinement` records an entry."""
    entries: dict[str, str] = {}
    for name in GIT_PATHS:
        record_entry(clone / ".git" / name, f".git/{name}", entries, unread)
    return entries


def _references(clone: Path, unread: list[str]) -> dict[str, str]:
    """Each reference by its name, with what it names: a loose one before a packed one, as
    git reads them. So packing the references moves none."""
    git = clone / ".git"
    found: dict[str, str] = {}
    try:
        packed = (git / "packed-refs").read_text(encoding="utf-8", errors="surrogateescape")
    except FileNotFoundError:
        packed = ""
    except OSError as exc:
        unread.append(f".git/packed-refs: {exc.strerror or exc}")
        packed = ""
    for line in packed.splitlines():
        if line and line[0] not in "#^":
            named, _, name = line.partition(" ")
            found[name] = named
    loose = [git / "HEAD", *_files_under(git / "refs", unread)]
    for path in loose:
        name = os.fspath(path.relative_to(git))
        try:
            if stat.S_ISLNK(os.lstat(path).st_mode):
                found[name] = f"a link to {os.readlink(path)}"
            else:
                found[name] = path.read_text(encoding="utf-8", errors="surrogateescape").strip()
        except OSError as exc:
            unread.append(f".git/{shown(name)}: {exc.strerror or exc}")
    return found


def _files_under(folder: Path, unread: list[str]) -> list[Path]:
    """Every entry under `folder` that is no folder, following no link."""
    found: list[Path] = []
    stack = [folder]
    while stack:
        here = stack.pop()
        try:
            with os.scandir(here) as listing:
                entries = sorted(listing, key=lambda entry: entry.name)
        except OSError as exc:
            unread.append(f"{shown(os.fspath(here))}: {exc.strerror or exc}")
            continue
        for entry in entries:
            if entry.is_dir(follow_symlinks=False):
                stack.append(Path(entry.path))
            else:
                found.append(Path(entry.path))
    return found


def _changed(before: Mapping[str, str], now: Mapping[str, str], what: str) -> list[str]:
    """One line for each entry of `before` or `now` that is not the same in both."""
    lines: list[str] = []
    for name in sorted(before.keys() | now.keys()):
        if before.get(name) == now.get(name):
            continue
        how = "appeared" if name not in before else "removed" if name not in now else "changed"
        lines.append(f"{what}{how}: {shown(name)}")
    return lines


# --- the working tree --------------------------------------------------------------------


def _check_tree(
    clone: Path,
    expected: Expected,
    reader: ObjectReader,
    scratch: Path,
    head: str,
    found: _Found,
) -> None:
    """Hold the clone's files against the tree of `head`, and judge each file it lacks."""
    tree = reader.tree(head)
    rules = scratch / "head"
    _rules_of(reader, tree, rules)
    unread: list[str] = []
    present = _working_files(clone, unread)
    found.changes += [f"unreadable: {line}" for line in unread]
    for path, entry in sorted(tree.items()):
        if entry.mode == SUBMODULE:
            continue  # git holds no file of it; one put there is a file the head lacks
        if path not in present:
            found.changes.append(f"removed: {shown(path)}")
        elif not _is_as_committed(clone / path, path, entry, reader, rules):
            found.changes.append(f"changed: {shown(path)}")
    extra = sorted(present - tree.keys())
    ignored = reader.ignored_by(rules, extra)
    hidden = _hidden_by(clone, reader, [path for path in extra if path not in ignored])
    for path in extra:
        if path in ignored:
            continue
        rule = hidden.get(path)
        why = f", which no commit shows: {shown(rule)} hides it" if rule else ""
        found.changes.append(f"not committed: {shown(path)}{why}")
    listed = [path for path in extra if path in ignored]
    found.ignored = _by_folder(listed, _before_the_build(reader, expected, scratch, listed))


def _rules_of(reader: ObjectReader, tree: Mapping[str, TreeEntry], folder: Path) -> None:
    """Write into `folder` the files of `tree` that say what git ignores or how it treats a
    file, and nothing else. Git follows no link of those names, so none is written."""
    folder.mkdir()
    reader.write(
        {path: entry for path, entry in tree.items() if entry.mode != LINK},
        folder,
        lambda path: path.rpartition("/")[2] in _RULE_FILES,
    )


def _before_the_build(
    reader: ObjectReader, expected: Expected, scratch: Path, paths: list[str]
) -> set[str]:
    """Which of `paths` a rule covers that the build did not commit: one its start commit
    or the default branch's head holds."""
    covered: set[str] = set()
    for number, commit in enumerate((expected.commit, expected.default_head)):
        if not paths or not reader.holds(commit):
            continue
        rules = scratch / f"before-{number}"
        _rules_of(reader, reader.tree(commit), rules)
        covered |= reader.ignored_by(rules, paths).keys()
    return covered


def _working_files(clone: Path, unread: list[str]) -> set[str]:
    """Every file and link of the working tree, outside git's folder and the run's."""
    left_out = {clone / ".git", clone / WORKSPACE}
    found: set[str] = set()
    for entry in sorted(os.scandir(clone), key=lambda entry: entry.name):
        path = Path(entry.path)
        if path in left_out and entry.is_dir(follow_symlinks=False):
            continue
        if entry.is_dir(follow_symlinks=False):
            found.update(os.fspath(each.relative_to(clone)) for each in _files_under(path, unread))
        else:
            found.add(entry.name)
    return found


def _is_as_committed(
    file: Path, path: str, entry: TreeEntry, reader: ObjectReader, rules: Path
) -> bool:
    """Whether the file on disk is the one `entry` names: of its kind, as executable, and
    with its content, read as the head's own attributes have git commit it."""
    held = os.lstat(file)
    if stat.S_ISLNK(held.st_mode):
        return entry.mode == LINK and _blob_id(os.fsencode(os.readlink(file))) == entry.id
    if entry.mode == LINK or not stat.S_ISREG(held.st_mode):
        return False
    if bool(held.st_mode & stat.S_IXUSR) != (entry.mode == EXECUTABLE):
        return False
    content = _content(file)
    return _blob_id(content) == entry.id or reader.id_as_committed(rules, path, content) == entry.id


def _content(file: Path) -> bytes:
    """A regular file's content, read through no link and never waiting on a pipe."""
    handle = os.open(file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(handle, "rb") as stream:
        return stream.read()


def _blob_id(content: bytes) -> str:
    """The id git gives `content`. It names an object here, and guards no secret."""
    header = b"blob %d\0" % len(content)
    return hashlib.sha1(header + content, usedforsecurity=False).hexdigest()


def _hidden_by(clone: Path, reader: ObjectReader, paths: list[str]) -> dict[str, str]:
    """The rule of the clone's own that would hide each of `paths` from git: one of its
    `.git/info/exclude`, or of an ignore file the head does not hold so."""
    hidden = reader.ignored_by(clone, paths)
    exclude = clone / ".git" / "info" / "exclude"
    left = [path for path in paths if path not in hidden]
    if left and exclude.is_file() and not exclude.is_symlink():
        with tempfile.TemporaryDirectory(prefix="hidden-", dir=clone.parent) as folder:
            (Path(folder) / ".gitignore").write_bytes(_content(exclude))
            for path, rule in reader.ignored_by(Path(folder), left).items():
                hidden[path] = ".git/info/exclude" + rule.removeprefix(".gitignore")
    return hidden


def _by_folder(paths: Iterable[str], before_the_build: set[str]) -> list[IgnoredFolder]:
    """`paths` grouped by the folder each lies in, in the folders' order."""
    grouped: dict[str, list[str]] = {}
    for path in paths:
        grouped.setdefault(path.rpartition("/")[0] or ".", []).append(path)
    return [
        IgnoredFolder(folder, len(files), any(path not in before_the_build for path in files))
        for folder, files in sorted(grouped.items())
    ]


def _texts(value: object, what: str) -> dict[str, str]:
    """A mapping of names to texts, as a record keeps one. Raises `ValueError`."""
    if not isinstance(value, Mapping):
        raise ValueError(f"the baseline does not name {what}")
    items = cast("Mapping[object, object]", value)
    if not all(isinstance(key, str) and isinstance(held, str) for key, held in items.items()):
        raise ValueError(f"the baseline's {what} are not names and texts")
    return cast("dict[str, str]", dict(items))
