"""The map of what each test reaches, and what it answers of a path (ADR-114 points 2 and 3).

A traced run of the whole suite writes the map (`tests/reach/build.py`), and the
selector reads it. Each test reaches what its own context reached, and what each
context it used reached: a fixture of a wider scope, an adopter template, the
collection of its module. So the map keeps a *group* for each context, and lists for
each test the groups it reaches. A group holds paths from the repository's root:

- `files`: the files run, read, looked for and found, or copied;
- `folders`: the folders listed, or copied files from;
- `looked`: the paths looked for that held nothing;
- `trees`: the folders handed to a program the trace does not follow, each file
  under them reached;
- `everything`: a process the trace lost, so every file is reached.

The file is JSON, compressed with gzip, its paths listed once and named by their
index:

    {"format": "pkit-test-reach 1", "commit": "<sha>", "paths": [...],
     "groups": [{"files": [0, 3], "folders": [], "looked": [], "trees": [],
                 "everything": false}, ...],
     "tests": {"tests/test_x.py::test_y": [0, 7]}}
"""

from __future__ import annotations

import gzip
import json
import posixpath
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

FORMAT = "pkit-test-reach 1"

#: The name of the map's file, in the artifact a traced run keeps.
MAP_FILE = "test-reach-map.json.gz"

_SHA = re.compile(r"[0-9a-f]{40}")
_KINDS = ("files", "folders", "looked", "trees")


class Unreadable(Exception):
    """The map cannot be read as this format, and why."""


@dataclass(frozen=True)
class Group:
    """What one context reached: a test, a fixture of a wider scope, a template."""

    files: frozenset[str] = frozenset()
    folders: frozenset[str] = frozenset()
    looked: frozenset[str] = frozenset()
    trees: frozenset[str] = frozenset()
    everything: bool = False


@dataclass
class ReachMap:
    """The map a traced run of `commit` recorded."""

    commit: str
    groups: Sequence[Group]
    tests: Mapping[str, Sequence[int]]
    _by_group: dict[int, set[str]] = field(default_factory=lambda: {}, repr=False)
    _index: dict[str, dict[str, set[int]]] = field(default_factory=lambda: {}, repr=False)

    def __post_init__(self) -> None:
        for test, reached in self.tests.items():
            for group in reached:
                self._by_group.setdefault(group, set()).add(test)
        for kind in _KINDS:
            index: dict[str, set[int]] = {}
            for number, group in enumerate(self.groups):
                for path in getattr(group, kind):
                    index.setdefault(path, set()).add(number)
            self._index[kind] = index

    def knows(self, test: str) -> bool:
        return test in self.tests

    def everything(self) -> set[str]:
        """The tests a lost process makes reach every file."""
        return self._tests(n for n, group in enumerate(self.groups) if group.everything)

    def reaching(self, path: str) -> set[str]:
        """The tests that reach the file `path`: ran, read, looked for or copied it, or
        handed a folder it lies in to a program the trace does not follow."""
        return self._tests(self._index["files"].get(path, set()) | self._trees(path))

    def placing(self, path: str) -> set[str]:
        """The tests a file added or removed at `path` is placed by: each that looked
        for its path, listed its folder or copied its folder's files, or handed a
        folder it lies in to a program the trace does not follow. A folder no test
        listed or copied from is placed by its nearest one that some test did, short
        of the root."""
        groups = self._index["looked"].get(path, set()) | self._index["files"].get(path, set())
        folder = posixpath.dirname(path)
        while folder and folder not in self._index["folders"]:
            folder = posixpath.dirname(folder)
        if folder:
            groups = groups | self._index["folders"][folder]
        return self._tests(groups | self._trees(path))

    def _trees(self, path: str) -> set[int]:
        return {
            number
            for tree, numbers in self._index["trees"].items()
            if path == tree or path.startswith(f"{tree}/")
            for number in numbers
        }

    def _tests(self, groups: Iterable[int]) -> set[str]:
        found: set[str] = set()
        for group in groups:
            found |= self._by_group.get(group, set())
        return found


# --- the file -------------------------------------------------------------------------


def write(path: Path, reach: ReachMap) -> None:
    """Write `reach` to `path`, as `read` reads it."""
    paths = sorted({p for group in reach.groups for kind in _KINDS for p in getattr(group, kind)})
    number = {p: n for n, p in enumerate(paths)}
    document = {
        "format": FORMAT,
        "commit": reach.commit,
        "paths": paths,
        "groups": [
            {
                **{kind: sorted(number[p] for p in getattr(group, kind)) for kind in _KINDS},
                "everything": group.everything,
            }
            for group in reach.groups
        ],
        "tests": {test: sorted(groups) for test, groups in sorted(reach.tests.items())},
    }
    with gzip.open(path, "wt", encoding="utf-8") as out:
        json.dump(document, out, separators=(",", ":"))


def read(path: Path) -> ReachMap:
    """The map at `path`. Raises Unreadable where it is not a map of this format."""
    try:
        with gzip.open(path, "rt", encoding="utf-8") as source:
            document = json.load(source)
    except (OSError, EOFError, ValueError) as exc:
        raise Unreadable(f"{path.name} cannot be read: {exc}") from exc
    return parse(document)


def parse(document: object) -> ReachMap:
    """The map `document` holds. Raises Unreadable where it is not of this format."""
    if not isinstance(document, Mapping):
        raise Unreadable("the map is not an object")
    held = cast("Mapping[str, Any]", document)
    if held.get("format") != FORMAT:
        raise Unreadable(f"the map's format is {held.get('format')!r}, not {FORMAT!r}")
    commit, paths, groups, tests = (held.get(k) for k in ("commit", "paths", "groups", "tests"))
    if not (isinstance(commit, str) and _SHA.fullmatch(commit)):
        raise Unreadable("the map names no commit")
    if not (_strings(paths) and isinstance(groups, list) and isinstance(tests, Mapping)):
        raise Unreadable("the map holds no paths, groups and tests")
    named = cast("list[str]", paths)
    parsed = [_group(g, named) for g in cast("list[Any]", groups)]
    reached: dict[str, list[int]] = {}
    for test, numbers in cast("Mapping[Any, Any]", tests).items():
        if not (isinstance(test, str) and _indexes(numbers, len(parsed))):
            raise Unreadable("a test of the map is not a name and its groups")
        reached[test] = list(cast("list[int]", numbers))
    return ReachMap(commit, parsed, reached)


def _group(document: object, paths: Sequence[str]) -> Group:
    if not isinstance(document, Mapping):
        raise Unreadable("a group of the map is not an object")
    held = cast("Mapping[str, Any]", document)
    kinds: dict[str, frozenset[str]] = {}
    for kind in _KINDS:
        numbers = held.get(kind)
        if not _indexes(numbers, len(paths)):
            raise Unreadable(f"a group's {kind} are not paths of the map")
        kinds[kind] = frozenset(paths[n] for n in cast("list[int]", numbers))
    everything = held.get("everything")
    if not isinstance(everything, bool):
        raise Unreadable("a group does not say whether it reaches everything")
    return Group(everything=everything, **kinds)


def _strings(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) for v in cast("list[Any]", value))


def _indexes(value: object, count: int) -> bool:
    return isinstance(value, list) and all(
        isinstance(v, int) and not isinstance(v, bool) and 0 <= v < count
        for v in cast("list[Any]", value)
    )
