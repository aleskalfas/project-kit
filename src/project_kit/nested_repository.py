"""Whether a repository nested in a worktree's agent workspace may go with the worktree
(ADR-127 point 2).

A test or a review often leaves a throwaway repository in the workspace. It goes with
the worktree, unsaved, save where one of these holds, which `why_kept` names:

- git cannot read it, or its `.git` leads to a repository outside the worktree;
- it shares history with the project, and has a commit or an uncommitted change whose
  content the clone lacks;
- it has a remote outside the worktree, and a commit none of its remote-tracking
  references reaches, or an uncommitted change;
- a worktree outside rests on it, which its removal would break.

A commit is one its references, its HEAD, its stash or HEAD's history name, so a stash
under another and a commit made on no branch count too. The clone holds a commit's
content where it holds the commit, or its tree.

**Nothing of the repository's own configuration runs.** A configuration can name
programs git starts, such as a file-system monitor, and whoever wrote the repository
wrote that too. So git reads it through a git folder of this module's own, made in the
system's temporary folder for one reading, with a configuration of its own beside links
to the repository's references. The remotes are read from the configuration as data.
Nothing is fetched, and nothing in the repository changes.
"""

from __future__ import annotations

import hashlib
import os
import re
import stat
import subprocess
import tempfile
from collections.abc import Generator, Iterable, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit

#: How long one git command may take; past it the repository counts as unread.
GIT_SECONDS = 20

_ID = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_SUBMODULE = "S"


class _Unread(Exception):
    """The repository cannot be read; the message says why."""


def marks_repository(marker: str) -> bool:
    """Whether the `.git` entry at `marker` marks a repository or a worktree: any but an
    empty file, which a test leaves to stand for one."""
    try:
        info = os.lstat(marker)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return not (stat.S_ISREG(info.st_mode) and info.st_size == 0)


def why_kept(folder: Path, worktree: Path, clone: Path) -> str | None:
    """Why the repository checked out at `folder` keeps the worktree `worktree` it lies
    in, or None where it may go. `clone` is the project's common git directory."""
    outer = worktree.resolve()
    try:
        place = _locate(folder)
        if not (place.gitdir.is_relative_to(outer) and place.common.is_relative_to(outer)):
            return f"its .git leads to a repository outside the worktree, {place.common}"
        resting = _worktree_outside(place.common, outer)
        if resting is not None:
            return f"the worktree {resting} outside rests on it"
        with _opened(place) as repository:
            return _would_lose(repository, outer, clone)
    except _Unread as exc:
        return f"git cannot read it: {exc}"
    except OSError as exc:
        return f"it cannot be read: {exc.strerror or exc}"


# ---- where it lies -------------------------------------------------------------------


@dataclass(frozen=True)
class _Place:
    """A repository's checkout, its git folder, and the one its references lie in, which
    a linked worktree shares with its repository."""

    folder: Path
    gitdir: Path
    common: Path


def _locate(folder: Path) -> _Place:
    marker = (folder / ".git").resolve()
    gitdir = marker
    if marker.is_file():
        named = _text(marker).strip()
        if not named.startswith("gitdir:"):
            raise _Unread("its .git file names no git folder")
        gitdir = (marker.parent / named.removeprefix("gitdir:").strip()).resolve()
    if not gitdir.is_dir():
        raise _Unread("its git folder is not there")
    shared = gitdir / "commondir"
    common = (gitdir / _text(shared).strip()).resolve() if shared.is_file() else gitdir
    return _Place(folder, gitdir, common)


def _worktree_outside(common: Path, outer: Path) -> Path | None:
    """A worktree of the repository that stands outside `outer`, or None."""
    for entry in _linked(common):
        pointer = entry / "gitdir"
        if not pointer.is_file():
            continue
        checkout = (entry / _text(pointer).strip()).parent.resolve()
        if checkout.exists() and not checkout.is_relative_to(outer):
            return checkout
    return None


def _linked(common: Path) -> list[Path]:
    """The git folders of the repository's own linked worktrees."""
    folder = common / "worktrees"
    return sorted(folder.iterdir()) if folder.is_dir() else []


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="surrogateescape")


# ---- reading it ----------------------------------------------------------------------


@dataclass(frozen=True)
class _Repository:
    """A repository opened for one reading: `gitdir` is the git folder made for it, and
    `settings` what its own configuration says, as data."""

    place: _Place
    gitdir: Path
    settings: tuple[tuple[str, str], ...]
    object_format: str

    def git(self, *args: str, stdin: bytes = b"") -> bytes:
        """What git answers of the repository; `_Unread` where it cannot."""
        return _git(
            args,
            cwd=self.place.folder,
            env={
                "GIT_DIR": str(self.gitdir),
                "GIT_WORK_TREE": str(self.place.folder),
                "GIT_OBJECT_DIRECTORY": str(self.place.common / "objects"),
            },
            stdin=stdin,
        )

    def remotes(self) -> list[str]:
        return [
            value
            for key, value in self.settings
            if key.startswith("remote.") and key.endswith((".url", ".pushurl")) and value
        ]


def _git(args: Sequence[str], *, cwd: Path, env: dict[str, str], stdin: bytes = b"") -> bytes:
    """Run git on nothing but the environment given and no configuration of a user's or
    the system's, never fetching a missing object. Any failure is `_Unread`."""
    inherited = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    ours = {
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_NO_LAZY_FETCH": "1",
        "LC_ALL": "C",
    }
    try:
        done = subprocess.run(
            ["git", "--no-optional-locks", *args],
            cwd=cwd,
            env={**inherited, **ours, **env},
            input=stdin,
            capture_output=True,
            check=False,
            timeout=GIT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        raise _Unread(f"git {args[0]} took more than {GIT_SECONDS} s") from None
    if done.returncode != 0:
        said = done.stderr.decode("utf-8", "replace").strip().splitlines()
        raise _Unread(said[0] if said else f"git {args[0]} exited {done.returncode}")
    return done.stdout


@contextmanager
def _opened(place: _Place) -> Generator[_Repository]:
    """The repository at `place` behind a git folder of our own, which holds none of its
    configuration."""
    with tempfile.TemporaryDirectory(prefix="pkit-nested-") as scratch:
        gitdir = Path(scratch)
        (gitdir / "objects").mkdir()
        settings = _settings(place, gitdir)
        named = dict(settings)
        if named.get("extensions.refstorage", "files").lower() != "files":
            raise _Unread("it keeps its references in a form not read here")
        object_format = named.get("extensions.objectformat", "sha1").lower()
        if object_format not in ("sha1", "sha256"):
            raise _Unread(f"its object format {object_format!r} is unknown")
        (gitdir / "config").write_text(
            "[core]\n\trepositoryformatversion = 1\n\tbare = false\n"
            f"[extensions]\n\tobjectformat = {object_format}\n",
            encoding="utf-8",
        )
        (gitdir / "HEAD").write_bytes((place.gitdir / "HEAD").read_bytes())
        for name in ("refs", "packed-refs", "shallow", "info"):
            _link(place.common / name, gitdir / name)
        _link(place.gitdir / "index", gitdir / "index")
        yield _Repository(place, gitdir, settings, object_format)


def _link(source: Path, target: Path) -> None:
    if source.exists():
        target.symlink_to(source)


def _settings(place: _Place, scratch: Path) -> tuple[tuple[str, str], ...]:
    """Every key and value of the repository's configuration files, read as data."""
    found: list[tuple[str, str]] = []
    for path in (place.common / "config", place.gitdir / "config.worktree"):
        if not path.is_file():
            continue
        listed = _git(
            ("config", "--file", str(path), "--includes", "--null", "--list"),
            cwd=scratch,
            env={"GIT_CEILING_DIRECTORIES": str(scratch.parent)},
        )
        for row in listed.decode("utf-8", "surrogateescape").split("\0"):
            key, _, value = row.partition("\n")
            if key:
                found.append((key, value))
    return tuple(found)


# ---- what would be lost --------------------------------------------------------------


def _would_lose(repository: _Repository, outer: Path, clone: Path) -> str | None:
    _refuse_unread_references(repository)
    named = _named_commits(repository.place)
    if any(_outside(url, repository.place.folder, outer) for url in repository.remotes()):
        if _commits(repository, named, "--max-count=1", "--not", "--remotes"):
            return (
                "it has a remote outside the worktree, and a commit no remote-tracking "
                "reference reaches"
            )
        if _changes(repository):
            return "it has a remote outside the worktree, and an uncommitted change"
    lacked = _lacked_by_clone(repository, _commits(repository, named), clone)
    if lacked is not None:
        return f"it shares the project's history, and the clone lacks {lacked}"
    return None


def _refuse_unread_references(repository: _Repository) -> None:
    """Raise `_Unread` where a reference names no object the repository holds, which the
    listing of its commits would pass over as it does a pruned one."""
    repository.git("rev-list", "--max-count=1", "--all")


def _named_commits(place: _Place) -> list[str]:
    """The commits HEAD's history and the stash's name, of the repository and of each of
    its linked worktrees: a reference reaches only the latest of each."""
    ids: list[str] = []
    for gitdir in dict.fromkeys([place.gitdir, place.common, *_linked(place.common)]):
        for path in (gitdir / "HEAD", gitdir / "logs" / "HEAD"):
            ids += _ids_in(path)
    ids += _ids_in(place.common / "logs" / "refs" / "stash")
    return list(dict.fromkeys(ids))


def _ids_in(path: Path) -> list[str]:
    """The object ids that open the lines of `path`, a HEAD or a history of one; the id of
    zeros a history opens with names nothing."""
    if not path.is_file():
        return []
    return [
        word
        for line in _text(path).splitlines()
        for word in line.split("\t", 1)[0].split()[:2]
        if _ID.fullmatch(word) and word.strip("0")
    ]


def _commits(repository: _Repository, named: Sequence[str], *limits: str) -> dict[str, str]:
    """The repository's commits, its remote-tracking references' own aside, each with its
    tree. A commit a history names and git has since pruned is passed over."""
    listed = repository.git(
        "rev-list",
        "--ignore-missing",
        "--format=%T",
        "--exclude=refs/remotes/*",
        "--all",
        "--stdin",
        *limits,
        stdin="".join(f"{commit}\n" for commit in named).encode(),
    )
    lines = listed.decode("ascii", "replace").splitlines()
    return {
        line.removeprefix("commit "): tree
        for line, tree in zip(lines[::2], lines[1::2], strict=True)
    }


@dataclass(frozen=True)
class _Change:
    """One uncommitted change: its path, the content staged for it, by object id, and
    whether the file in the checkout differs from what is staged."""

    path: str
    staged: tuple[str, ...]
    differs: bool


def _changes(repository: _Repository) -> list[_Change]:
    """The repository's uncommitted changes, untracked files among them. A submodule's own
    are its own, read where the walk finds it."""
    listed = repository.git(
        "status",
        "--porcelain=v2",
        "-z",
        "--no-renames",
        "--untracked-files=all",
        "--ignore-submodules=dirty",
    )
    found: list[_Change] = []
    for row in listed.decode("utf-8", "surrogateescape").split("\0"):
        kind = row[:1]
        if kind == "?":
            found.append(_Change(row[2:], (), differs=True))
        elif kind == "1":
            _, state, submodule, *_, staged, path = row.split(" ", 8)
            ids = () if state[0] == "." or not staged.strip("0") else (staged,)
            is_file = not submodule.startswith(_SUBMODULE)
            found.append(_Change(path, ids if is_file else (), is_file and state[1] not in ".D"))
        elif kind == "u":
            *_, first, second, third, path = row.split(" ", 10)
            ids = tuple(i for i in (first, second, third) if i.strip("0"))
            found.append(_Change(path, ids, differs=True))
    return found


def _outside(url: str, folder: Path, outer: Path) -> bool:
    """Whether the remote at `url` lies outside the worktree `outer`: every address but a
    path that leads into it."""
    if url.startswith("file://"):
        path = unquote(urlsplit(url).path)
    elif ":" in url.split("/", 1)[0] or url.startswith("~"):
        return True
    else:
        path = url
    return not (folder / path).resolve().is_relative_to(outer)


def _lacked_by_clone(
    repository: _Repository, commits: Mapping[str, str], clone: Path
) -> str | None:
    """The first work of the project's the repository holds and the clone lacks, or None:
    none where they share no commit, whose changes are then never read."""
    lacked = _missing_in(clone, commits)
    if len(lacked) == len(commits):
        return None
    lost_trees = _missing_in(clone, (commits[commit] for commit in lacked))
    for commit in lacked:
        if commits[commit] in lost_trees:
            return f"its commit {commit[:12]}"
    contents: dict[str, str] = {}
    for change in _changes(repository):
        contents.update(dict.fromkeys(change.staged, change.path))
        if change.differs:
            held = _content_id(repository.place.folder / change.path, repository.object_format)
            if held is not None:
                contents[held] = change.path
    lost = _missing_in(clone, contents)
    return f"its uncommitted change to {contents[min(lost)]}" if lost else None


def _missing_in(clone: Path, ids: Iterable[str]) -> set[str]:
    """Those of `ids` that name no object the clone holds."""
    asked = "".join(f"{one}\n" for one in ids).encode()
    checked = _git(
        ("cat-file", "--batch-check"), cwd=clone, env={"GIT_DIR": str(clone)}, stdin=asked
    )
    return _missing(checked)


def _missing(checked: bytes) -> set[str]:
    """The ids `git cat-file --batch-check` answered it lacks."""
    lines = checked.decode("ascii", "replace").splitlines()
    return {line.removesuffix(" missing") for line in lines if line.endswith(" missing")}


def _content_id(path: Path, object_format: str) -> str | None:
    """The id git gives the content of the file or link at `path`, or None where nothing
    there holds content. No filter a `.gitattributes` names is applied."""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(info.st_mode):
        content = os.fsencode(os.readlink(path))
    elif stat.S_ISREG(info.st_mode):
        content = path.read_bytes()
    else:
        return None
    header = f"blob {len(content)}\0".encode()
    return hashlib.new(object_format, header + content, usedforsecurity=False).hexdigest()
