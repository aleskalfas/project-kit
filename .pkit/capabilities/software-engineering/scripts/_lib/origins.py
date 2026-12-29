"""Each line's origin at the base ([software-engineering:DEC-005-floor-of-checks] point 7).

For each line at the head, its *origin* is the file of the base and the line in it that the
head's line came from, or none. A file at the head has an origin too where the change
renamed it, or where it kept its path. Every line with no origin the change added.

How origins are found (`trace`):

1. **A file against its own origin.** Each head file is compared with the base's file it
   was: the one git names as its rename's source, else the one at its path. The lines the
   comparison matches have their origins there, as a diff would keep them.
2. **Moved lines.** The head lines left without an origin are then compared with the lines
   of the base's files the change touched that step 1 left unclaimed: the lines the change
   removed from them. A run of at least two lines, one of them not blank, found in the same
   order in both, has its origins there.
3. **A base line is the origin of one head line at most.** So a copy, whose original stays
   where it was, finds no origin, and its lines are the change's.
4. **A file with no origin of its own** takes the base file more than half its lines came
   from, as a rename git did not see, such as a file moved in the working tree without
   `git mv`.

Lines are compared with their indentation and trailing space set aside, so a block moved
into or out of a class or a condition keeps its origins. A line moved and edited in one
change has none.

What a trace reads, its paths (`Scope`) and their lines (`Texts`), is kept, so a second
trace against the base as a formatter writes it reads the same
([software-engineering:DEC-012-copy-findings-by-origin] point 3).
"""

from __future__ import annotations

import difflib
from collections import Counter
from collections.abc import Mapping
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, field

#: A head line's origin: the base file and the line in it, from 1.
Origin = tuple[str, int]

#: The fewest lines a run of moved lines holds before it is taken as moved (step 2).
MOVED_RUN = 2


@dataclass
class Origins:
    """The origins `trace` found: of each traced head line, and of each traced head file."""

    lines: dict[str, dict[int, Origin]] = field(default_factory=dict)
    files: dict[str, str | None] = field(default_factory=dict)

    def of_line(self, path: str, line: int | None) -> Origin | None:
        if line is None:
            return None
        return self.lines.get(path, {}).get(line)

    def of_file(self, path: str) -> str | None:
        """The base file the head file `path` was. A file `trace` did not see, which the
        change did not touch, was the base's file at its path."""
        return self.files.get(path, path)

    def key_file(self, path: str, line: int | None) -> str:
        """The base file a finding at `path`, `line` counts under: its line's origin, else
        its file's, else its own path (DEC-005 point 7)."""
        origin = self.of_line(path, line)
        if origin is not None:
            return origin[0]
        return self.of_file(path) or path

    def of_any_line(self, path: str, line: int, touched: AbstractSet[str]) -> Origin | None:
        """The origin of the line `line` of the head file `path`, as `of_line` gives it. A
        file `trace` did not see, which the change did not touch, was the base's file at its
        path, so each of its lines is its own origin: the per-line form of `of_file`
        ([software-engineering:DEC-012-copy-findings-by-origin] point 3)."""
        if path in self.files or path in touched:
            return self.of_line(path, line)
        return (path, line)


@dataclass(frozen=True)
class Scope:
    """The paths a trace reads at the head and at the base, the base path git names as each
    renamed head path's source, and every path the change touched."""

    head: list[str]
    base: list[str]
    renamed: dict[str, str]
    touched: frozenset[str]


@dataclass(frozen=True)
class Texts:
    """The lines of the scope's files at each side, as read before the base's copy took the
    head's environment; `replaced` is the base paths that copy then took from the head or
    lost, whose base text only `base` still holds."""

    head: dict[str, list[str]]
    base: dict[str, list[str]]
    replaced: frozenset[str]


def _normal(lines: list[str]) -> list[str]:
    return [line.strip() for line in lines]


def trace(
    head: Mapping[str, list[str]],
    base: Mapping[str, list[str]],
    renamed: Mapping[str, str],
) -> Origins:
    """The origins of the lines of the head files `head`, against the base files `base`,
    each a file's lines by its path; `renamed` maps a head path to the base path git names
    as its rename's source."""
    origins = Origins()
    taken = {path: [False] * len(lines) for path, lines in base.items()}
    normal_base = {path: _normal(lines) for path, lines in base.items()}
    normal_head = {path: _normal(lines) for path, lines in head.items()}
    for path in sorted(head):
        own = renamed.get(path) or (path if path in base else None)
        origins.files[path] = own
        mapped = origins.lines.setdefault(path, {})
        if own is None or own not in base:
            continue
        _match(normal_head[path], normal_base[own], own, mapped, taken[own], minimum=1)
    for path in sorted(head):
        mapped = origins.lines[path]
        for source in sorted(base):
            if len(mapped) == len(head[path]):
                break
            _match(normal_head[path], normal_base[source], source, mapped, taken[source])
        if origins.files[path] is None and head[path]:
            counted = Counter(origin[0] for origin in mapped.values())
            if counted:
                source, lines = counted.most_common(1)[0]
                if 2 * lines > len(head[path]):
                    origins.files[path] = source
    return origins


def _match(
    head: list[str],
    base: list[str],
    source: str,
    mapped: dict[int, Origin],
    taken: list[bool],
    *,
    minimum: int = MOVED_RUN,
) -> None:
    """Match the head lines with no origin yet against the base lines not yet taken, in
    runs of at least `minimum` lines, one of them not blank, until no run is left."""
    while True:
        free_head = [i for i in range(len(head)) if i + 1 not in mapped]
        free_base = [j for j in range(len(base)) if not taken[j]]
        if not free_head or not free_base:
            return
        if minimum == 1 and len(free_head) == len(head) and head == base:
            runs = [(0, 0, len(head))]
        else:
            matcher = difflib.SequenceMatcher(
                None, [base[j] for j in free_base], [head[i] for i in free_head], autojunk=False
            )
            runs = [(b, h, size) for b, h, size in matcher.get_matching_blocks() if size]
        found = False
        for b, h, size in runs:
            pairs = [(free_head[h + k], free_base[b + k]) for k in range(size)]
            if not _contiguous(pairs) and minimum > 1:
                continue
            if size < minimum or not any(head[i] for i, _ in pairs):
                continue
            for i, j in pairs:
                mapped[i + 1] = (source, j + 1)
                taken[j] = True
            found = True
        if not found or minimum == 1:
            return


def _contiguous(pairs: list[tuple[int, int]]) -> bool:
    """Whether a run's lines follow each other on both sides, so a run the matcher pieced
    together across lines already matched is not taken as one block moved."""
    return all(b[0] == a[0] + 1 and b[1] == a[1] + 1 for a, b in zip(pairs, pairs[1:]))
