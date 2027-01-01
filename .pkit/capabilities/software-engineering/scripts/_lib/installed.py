"""The packages installed in the project's tree, linked into each copy of a commit the floor's
check writes ([software-engineering:DEC-023-bundles-languages-and-links] point 2).

A bundle's entry names the folder its language's packages are installed in, such as
`node_modules`, and the check knows no more of the language than that name.

- **What is found** (`find`): each folder of that name that lies in a folder the head or the
  base holds, and what each of its entries leads to.
- **An installed package** is linked where it lies. A folder among the packages that itself
  holds a link to one of the project's own, such as a scope's, is made in the copy and its
  entries linked one by one.
- **A package of the project's own** is a link to a path the head or the base holds, in this
  checkout or another of the repository's. In the copy it leads to the same path there, by a
  relative link, so a copy of the copy keeps its own. Where the base holds no file there,
  since the change moved the package, it leads in a copy of the base to the folder the
  change moved it from (`Change.moved_from`): the one git's renames of its files name, or
  else the one whose files at the same paths in it the change removed, staged or not. A
  folder the head still holds one of the package's files in, at the same path, it was not
  moved from.
- **Not linked, and reported** (`Unlinked`): an installed folder that is itself a link, and a
  package that leads out of the tree to anything else.
- **Where a link is laid** (`Installed.lay`): only in a folder the copy holds, through no
  link, and over nothing already there.
"""

from __future__ import annotations

import os
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from _lib.change import BaseUnreadable

#: The path of the tree's own root, relative to it.
ROOT = "."


@dataclass(frozen=True)
class Link:
    """One link to lay: its name in its folder, and where it leads. `own` says that is a path
    in the copy, relative to its root, and not an absolute one, and `was` where it leads in a
    copy of the base, where the change moved that folder there from."""

    name: str
    leads_to: str
    own: bool = False
    was: str | None = None


@dataclass(frozen=True)
class Folder:
    """One folder of packages to make in a copy, by its path there, with its links."""

    path: str
    links: list[Link] = field(default_factory=list)


@dataclass(frozen=True)
class Unlinked:
    """An installed folder or a package that is not linked: its path, the name of the folder
    of packages it is or lies in, and where it leads."""

    path: str
    folder: str
    leads_to: str


@dataclass(frozen=True)
class Installed:
    """What is installed in the tree: the folders to make in a copy, each before those in it,
    and what is not linked."""

    folders: list[Folder] = field(default_factory=list)
    unlinked: list[Unlinked] = field(default_factory=list)

    def moved(self) -> dict[str, str]:
        """Each package of the project's own the change moved: its folder at the head, with
        the one at the base."""
        return {
            link.leads_to: link.was
            for folder in self.folders
            for link in folder.links
            if link.own and link.was is not None
        }

    def lay(self, copy: Path, *, base: bool = False) -> None:
        """Lay the links in the copy of a commit at `copy`, a copy of the base's where `base`
        says so (module docstring)."""
        for folder in self.folders:
            try:
                _lay(copy, folder, base)
            except OSError as exc:
                raise _unreadable(folder.path, exc) from exc


@dataclass(frozen=True)
class Change:
    """What the change holds: every file of the head and of the base, and each file it
    renamed, by its path at the head, with its path at the base."""

    head: frozenset[str]
    base: frozenset[str]
    renamed: Mapping[str, str] = field(default_factory=dict)

    def moved_from(self, folder: str) -> str | None:
        """Where the base holds `folder`, a folder of the head, where the change moved it
        there from another and the base holds no file in it; else None. A folder the head
        still holds a file of `folder` in, at the same path, was not moved: the change took
        part of a package out of one that stays, such as a module into a package of its
        own, and the new package's files would take the place of those of the one that
        stays."""
        if any(_inside(path, folder) for path in self.base):
            return None
        was = moved_from(folder, self.renamed) or self._removed_from(folder)
        if was is None or self._both_held(folder, was):
            return None
        return was

    def _both_held(self, folder: str, was: str) -> bool:
        """Whether the head holds a file at the same path in `folder` and in `was`."""
        inside = PurePosixPath(folder)
        return any(
            f"{was}/{PurePosixPath(path).relative_to(inside).as_posix()}" in self.head
            for path in self.head
            if _inside(path, folder)
        )

    def _removed_from(self, folder: str) -> str | None:
        """The folder whose files the change removed at the paths the head holds in `folder`,
        as a move git does not see as renames leaves them, unstaged or too changed to pair:
        the one that held most of them. None where none did, or two held as many."""
        inside = PurePosixPath(folder)
        held = {PurePosixPath(p).relative_to(inside) for p in self.head if _inside(p, folder)}
        counted: Counter[str] = Counter()
        for path in self.base - self.head:
            pure = PurePosixPath(path)
            for above in pure.parents:
                if above.parts and pure.relative_to(above) in held:
                    counted[above.as_posix()] += 1
        ranked = counted.most_common(2)
        if not ranked or (len(ranked) == 2 and ranked[0][1] == ranked[1][1]):
            return None
        return ranked[0][0]


def find(root: Path, checkouts: Iterable[str], names: Iterable[str], change: Change) -> Installed:
    """What is installed in the tree at `root` in the folders called one of `names`, for
    `change`; `checkouts` are the repository's."""
    wanted = sorted(set(names))
    if not wanted:
        return Installed()
    files = set(change.head | change.base)
    folders = {str(above) for path in files for above in PurePosixPath(path).parents}
    folders.add(ROOT)
    search = _Search(root, checkouts, files | folders, change)
    for name in wanted:
        for above in sorted(folders):
            if name not in PurePosixPath(above).parts:
                search.read(PurePosixPath(above, name), name)
    return search.found


class _Search:
    """One reading of the installed folders of the tree at `root`; `own` is each file and
    folder of the head and of the base."""

    def __init__(self, root: Path, checkouts: Iterable[str], own: set[str], change: Change) -> None:
        self.found = Installed()
        self._change = change
        self._root = root
        self._tree = os.path.realpath(root)
        # The innermost first: a worktree may lie in the main checkout.
        self._checkouts = sorted(
            {self._tree, *map(os.path.realpath, checkouts)}, key=len, reverse=True
        )
        self._own = own

    def read(self, path: PurePosixPath, name: str) -> None:
        """Read the folder of packages `path`, called `name`, where there is one."""
        place = self._root / path
        if not place.is_symlink() and not place.is_dir():
            return
        target = os.path.realpath(place)
        # The folder may lie behind a link the working tree holds where a commit has a folder.
        if place.is_symlink() or not _within(target, self._tree):
            self.found.unlinked.append(Unlinked(str(path), name, target))
            return
        try:
            self._read_entries(path, name)
        except OSError as exc:
            raise _unreadable(str(path), exc) from exc

    def _read_entries(self, path: PurePosixPath, name: str) -> None:
        folder = Folder(str(path))
        self.found.folders.append(folder)
        for entry in _entries(self._root / path):
            if entry.is_symlink():
                link = self._link(entry)
                if link is None:
                    leads_to = os.path.realpath(entry.path)
                    self.found.unlinked.append(Unlinked(str(path / entry.name), name, leads_to))
                else:
                    folder.links.append(link)
            elif entry.is_dir() and self._holds_more_than_installed(entry):
                self._read_entries(path / entry.name, name)
            else:
                folder.links.append(Link(entry.name, os.path.realpath(entry.path)))

    def _holds_more_than_installed(self, folder: os.DirEntry[str]) -> bool:
        """Whether an entry of `folder` is a link to the project's own files or out of the
        tree, so that linking the folder whole would carry it into the copy."""
        links = [self._link(entry) for entry in _entries(folder) if entry.is_symlink()]
        return any(link is None or link.own for link in links)

    def _link(self, entry: os.DirEntry[str]) -> Link | None:
        """The link to lay for `entry`, a link itself, or None where it leads out of the tree
        to anything but the project's own files."""
        target = os.path.realpath(entry.path)
        checkout = next((c for c in self._checkouts if _within(target, c)), None)
        if checkout is not None:
            path = Path(os.path.relpath(target, checkout)).as_posix()
            if path in self._own:
                return Link(entry.name, path, own=True, was=self._change.moved_from(path))
        return Link(entry.name, target) if checkout == self._tree else None


def moved_from(folder: str, renamed: Mapping[str, str]) -> str | None:
    """The folder the change moved `folder` from, where git names a rename of a file in it
    from the same place in another folder; of several, the one most of its files came from.
    None where it names none."""
    counted: Counter[str] = Counter()
    for path, origin in renamed.items():
        if not _inside(path, folder):
            continue
        rest = PurePosixPath(path).relative_to(folder).as_posix()
        if origin.endswith(f"/{rest}") and origin != path:
            counted[origin[: -len(rest) - 1]] += 1
    return counted.most_common(1)[0][0] if counted else None


def _inside(path: str, folder: str) -> bool:
    return folder in (str(above) for above in PurePosixPath(path).parents)


def _lay(copy: Path, folder: Folder, base: bool) -> None:
    place = copy / folder.path
    if _is_plain_folder(copy, PurePosixPath(folder.path).parent) and not os.path.lexists(place):
        place.mkdir()
    if not _is_plain_folder(copy, PurePosixPath(folder.path)):
        return
    for link in folder.links:
        if not os.path.lexists(place / link.name):
            target = link.was if base and link.was is not None else link.leads_to
            leads_to = os.path.relpath(target, folder.path) if link.own else target
            (place / link.name).symlink_to(leads_to)


def _is_plain_folder(copy: Path, path: PurePosixPath) -> bool:
    """Whether `path` is a folder of `copy`, with no link on the way there."""
    place = copy
    for part in path.parts:
        place = place / part
        if place.is_symlink():
            return False
    return place.is_dir()


def _entries(folder: str | Path | os.DirEntry[str]) -> Sequence[os.DirEntry[str]]:
    with os.scandir(folder) as entries:
        return sorted(entries, key=lambda entry: entry.name)


def _within(path: str, folder: str) -> bool:
    return os.path.commonpath([path, folder]) == folder


def _unreadable(path: str, why: OSError) -> BaseUnreadable:
    return BaseUnreadable(f"the packages installed in {path} cannot be linked into a copy: {why}")
