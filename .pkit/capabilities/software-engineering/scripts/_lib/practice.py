"""Which pages of good practice reach the agents, which files each binds on, and its place in
the order (ADR-116 points 2, 4 and 5; [software-engineering:DEC-013-pages-by-kind-of-software]
points 3, 6 and 8). It joins plain values and reads nothing: `_lib.practice_source` reads
them from a commit.

- **A page's fields say what it is written for:** a kind, a language's files (`covers`), both
  or neither. They set the files it binds on (`Page.binds_on`) and its place (`Page.place`).
- **The places,** from the one that holds over the others: 1, a kind and a language's files;
  2, one of the two; 3, neither, the general page. Pages at one place are peers.
- **The reading order** runs from the third place to the first, and carries no precedence.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import dataclass

from _lib import patterns

#: The places a page may take, in the order they are read.
READING_ORDER = (3, 2, 1)


@dataclass(frozen=True)
class Exclusion:
    """The files a declared kind leaves out, by pattern, and why."""

    pattern: str
    reason: str


@dataclass(frozen=True)
class Kind:
    """One kind of software the project declares, and the files it covers."""

    name: str
    covers: tuple[str, ...]
    exclusions: tuple[Exclusion, ...] = ()

    def holds(self, path: str) -> bool:
        """Whether `path` is the kind's: a pattern matches it and no exclusion does."""
        return patterns.matches_any(path, self.covers) and not patterns.matches_any(
            path, (exclusion.pattern for exclusion in self.exclusions)
        )


@dataclass(frozen=True)
class Page:
    """One entry of the list of pages. `contributed` says that a capability other than the
    one that defines the list, such as a language's, gave it."""

    id: str
    path: str
    kind: str | None = None
    covers: tuple[str, ...] | None = None
    contributed: bool = False
    origin: str = ""

    @property
    def place(self) -> int:
        """The page's place in the order, by what it is written for."""
        return 3 - (self.kind is not None) - (self.covers is not None)

    @property
    def written_ahead(self) -> bool:
        """Whether a language's capability wrote the page's entry before entries named their
        files: a contribution with neither field (ADR-116 point 4)."""
        return self.contributed and self.kind is None and self.covers is None

    def binds_on(self, path: str, kinds: Iterable[Kind]) -> bool:
        """Whether the page binds on `path`, given the project's declared kinds."""
        if self.covers is not None and not patterns.matches_any(path, self.covers):
            return False
        if self.kind is None:
            return True
        return any(kind.name == self.kind and kind.holds(path) for kind in kinds)


@dataclass(frozen=True)
class Selection:
    """The pages that reach the agents, in reading order, and those set aside because their
    kind is on no list."""

    pages: tuple[Page, ...]
    set_aside: tuple[Page, ...]


def select(pages: Iterable[Page], kinds: Iterable[Kind], names: Collection[str]) -> Selection:
    """The pages written for no kind and those of the declared `kinds`, among `pages`; `names`
    are the kinds software-engineering names."""
    declared = {kind.name for kind in kinds}
    known: list[Page] = []
    set_aside: list[Page] = []
    for page in pages:
        named = page.kind is None or page.kind in names
        (known if named else set_aside).append(page)
    reaching = [page for page in known if page.kind is None or page.kind in declared]
    return Selection(
        pages=tuple(page for place in READING_ORDER for page in reaching if page.place == place),
        set_aside=tuple(set_aside),
    )


def binding(path: str, pages: Iterable[Page], kinds: Iterable[Kind]) -> list[Page]:
    """The pages of `pages` that bind on `path`, the place that holds over the others
    first."""
    declared = list(kinds)
    bound = [page for page in pages if page.binds_on(path, declared)]
    return sorted(bound, key=lambda page: page.place)
