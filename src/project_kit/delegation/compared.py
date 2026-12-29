"""The two states each sign of a change compares: the default branch's tip, and the
landing state, what the change's merge would leave (ADR-126 point 5)."""

from __future__ import annotations

import os
import posixpath
from collections.abc import Callable, Collection, Generator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Any, Self, TypeVar, cast

from project_kit import commit_contributions as contributions
from project_kit import friction_discovery as fd
from project_kit.delegation.parts import PartsUnread, parsed
from project_kit.friction_git import LINK_MODE, BlobReader, CommitTree, TreeEntry
from project_kit.project_config import PROJECT_CONFIG_RELPATH

CONFIG = PROJECT_CONFIG_RELPATH.as_posix()
MANIFEST = ".pkit/manifest.yaml"

#: The kinds of component the registry records.
ADAPTER = "adapter"
CAPABILITY = "capability"

_T = TypeVar("_T")


class Unread(Exception):
    """A part of a sign cannot be read, and the message says why."""


@dataclass
class Look:
    """What one sign's reading comes to: each thing it found, as a phrase, and why each
    part it could not read was not. One part unread leaves the others read."""

    found: list[str] = field(default_factory=list[str])
    unread: list[str] = field(default_factory=list[str])

    @contextmanager
    def part(self) -> Generator[None]:
        try:
            yield
        except Unread as exc:
            self.unread.append(str(exc))


class _Readings:
    """What was read of one thing, each reading made once for every sign that asks."""

    def __init__(self) -> None:
        self._kept: dict[Any, Any] = {}

    def once(self, make: Callable[[Self], _T]) -> _T:
        if make not in self._kept:
            self._kept[make] = make(self)
        return cast(_T, self._kept[make])


class State(_Readings):
    """The files of one state, each read as the sign that opens it needs."""

    def __init__(self, root: Path, name: str, tree: CommitTree, blobs: BlobReader) -> None:
        super().__init__()
        self.root = root
        self.name = name  # in words, for a sentence
        self.tree = tree
        self._blobs = blobs

    @cached_property
    def files(self) -> frozenset[str]:
        return frozenset(self.tree.files())

    def text(self, path: str) -> str | None:
        """The file's text, `None` where the state holds no such file."""
        text, unread = fd.read_text_at(self.tree, path)
        if unread is not None:
            raise Unread(f"{path} {unread}, at {self.name}")
        return text

    def data(self, path: str) -> Any:
        """What the file holds, read by its format, `None` where there is no such file."""
        text = self.text(path)
        if text is None:
            return None
        try:
            return parsed(path, text)
        except PartsUnread as exc:
            raise Unread(f"{exc}, at {self.name}") from exc

    def mapping(self, path: str) -> Mapping[str, Any]:
        """The mapping a file holds, empty where the state holds no such file."""
        found = self.data(path)
        if found is None:
            return {}
        if not isinstance(found, Mapping):
            raise Unread(f"{path} holds no mapping, at {self.name}")
        return {str(key): value for key, value in cast(Mapping[Any, Any], found).items()}

    # --- links ---

    @cached_property
    def links(self) -> Mapping[str, str]:
        """Each link the state holds, with the path it leads to, from the repository's
        root (`leads_out`)."""
        written: dict[str, str] = {}
        for path in self.tree.files():
            entry = self.tree.entry(path)
            if entry is not None and entry[0] == LINK_MODE:
                written[path] = os.fsdecode(self._blobs.read_object(entry[1]) or b"")
        return {path: _led(path, text, written) for path, text in written.items()}

    # --- the registry ---

    @cached_property
    def components(self) -> tuple[Mapping[str, Any], ...]:
        """Each entry of the registry of components."""
        held: Any = self.mapping(MANIFEST).get("components") or []
        entries = cast(list[Any], held) if isinstance(held, list) else [None]
        if not all(isinstance(entry, Mapping) for entry in entries):
            raise Unread(f"{MANIFEST} does not list its components as it must, at {self.name}")
        return tuple(cast(Mapping[str, Any], entry) for entry in entries)


class Compared(_Readings):
    """The tip and the landing state, with what differs between them."""

    def __init__(self, root: Path, tip: State, landing: State) -> None:
        super().__init__()
        self.root = root
        self.tip = tip
        self.landing = landing

    @property
    def states(self) -> tuple[State, State]:
        return self.tip, self.landing

    @cached_property
    def altered(self) -> Mapping[str, tuple[TreeEntry, TreeEntry]]:
        """Each path one state holds otherwise than the other, with its entry at each."""
        return dict(
            contributions.raw_diff(self.root, self.tip.tree.commit, self.landing.tree.commit)
        )


@contextmanager
def compared(root: Path, tip: str, landing: str) -> Generator[Compared]:
    """The commit `tip` compared with the tree `landing`."""
    blobs = BlobReader(root)
    try:
        yield Compared(
            root,
            State(root, "the default branch's tip", CommitTree(root, tip, blobs), blobs),
            State(root, "the state its merge would leave", CommitTree(root, landing, blobs), blobs),
        )
    finally:
        blobs.close()


#: Where a link leads that this reading takes as out of the repository.
_OUT = "../"


def _led(path: str, written: str, links: Collection[str]) -> str:
    """Where the link at `path` leads, whose text is `written`. One that goes down another
    of `links` and up again counts as out: where it comes up is the other's to say."""
    if written.startswith("/"):
        return written
    at = posixpath.dirname(path)
    for step in written.split("/"):
        if step == ".." and at in links:
            return _OUT
        at = posixpath.normpath(posixpath.join(at, step))
    return _OUT if at == ".." else at


def leads_out(led: str) -> bool:
    """Whether where a link leads, as `State.links` gives it, is out of the repository.
    The repository's own root counts as out of it, since nothing the root holds is what a
    link to a file or a folder of its own should bring in."""
    return led == "." or led.startswith(("/", "../"))


def listed(items: Sequence[str]) -> str:
    """Names in words: `a, b and c`."""
    if len(items) < 2:
        return "".join(items)
    return f"{', '.join(items[:-1])} and {items[-1]}"
