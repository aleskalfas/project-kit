"""The map, built from what a traced run recorded (ADR-114 point 2).

Each process of the run wrote a start file and its records (`hook/pkit_reach.py`).
This module reads them all, from every part of the run, and writes the map the
selector reads (`scripts/suite_selection/reach_map.py`):

- **A context's group** holds what every process recorded under that context: the
  files of the repository at the traced commit that it ran, read, looked for or
  copied, the folders it listed or copied files from, the paths it looked for that
  held nothing, and the folders it handed to a program the trace does not follow. A
  script so handed reaches its capability's whole folder.
- **A context lost a process,** and reaches every file, where a process recorded
  `lost:`, where one it started with the recorder never said it started, or where one
  started in it wrote no final records.
- **A test reaches** its own group, and each group it uses, those groups' in turn: its
  module's collection, the fixtures of a wider scope it asks for, the templates.
- **Left out of every group:** what runs the whole suite whatever the map says
  (`scripts/suite_selection/run_all.py`), so the map stays small.

A run whose own processes, the test runner's, did not end cleanly writes no map.
"""

from __future__ import annotations

import json
import posixpath
import subprocess
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from scripts.suite_selection.reach_map import Group, ReachMap
from scripts.suite_selection.run_all import runs_all

from tests.reach.plugin import TEST

#: The folder whose scripts a program handed one reaches whole: a capability's.
CAPABILITIES = ".pkit/capabilities"


class Incomplete(Exception):
    """The records are not a whole run's, and why."""


@dataclass
class Recorded:
    """What a run's processes recorded, by context, and which contexts lost a process."""

    contexts: dict[str, set[str]] = field(default_factory=lambda: {})
    lost: set[str] = field(default_factory=lambda: set())


def read_records(folders: Iterable[Path]) -> Recorded:
    """Every process's records under `folders`, each context's merged."""
    found = Recorded()
    starts: dict[str, Mapping[str, Any]] = {}
    finished: set[str] = set()
    for folder in folders:
        for path in sorted(folder.glob("start-*.json")):
            said = _json(path)
            starts[str(said.get("key"))] = said
        for path in sorted(folder.glob("rec-*.json")):
            said = _json(path)
            if said.get("final"):
                finished.add(str(said.get("key")))
            contexts = cast("Mapping[str, list[str]]", said.get("contexts") or {})
            for context, items in contexts.items():
                found.contexts.setdefault(context, set()).update(items)
    started_spawns = {str(s.get("spawn")) for s in starts.values() if s.get("spawn")}
    for key, start in starts.items():
        if key not in finished:
            context = str(start.get("context") or "")
            if not context:
                raise Incomplete(f"the process {key} of the test runner wrote no final records")
            found.lost.add(context)
    for context, items in found.contexts.items():
        for item in items:
            unstarted = item.startswith("spawn:") and item[len("spawn:") :] not in started_spawns
            if unstarted or item.startswith("lost:"):
                found.lost.add(context)
    return found


def _json(path: Path) -> Mapping[str, Any]:
    try:
        said = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Incomplete(f"{path.name} cannot be read: {exc}") from exc
    if not isinstance(said, Mapping):
        raise Incomplete(f"{path.name} is not an object")
    return cast("Mapping[str, Any]", said)


@dataclass(frozen=True)
class Tree:
    """The files and folders git tracks at the traced commit."""

    files: frozenset[str]
    folders: frozenset[str]

    @classmethod
    def of(cls, root: Path) -> Tree:
        listed = subprocess.run(
            ["git", "ls-files", "-z"], cwd=root, capture_output=True, text=True, check=True
        ).stdout
        files = frozenset(p for p in listed.split("\0") if p)
        folders: set[str] = {""}
        for path in files:
            folder = posixpath.dirname(path)
            while folder not in folders:
                folders.add(folder)
                folder = posixpath.dirname(folder)
        return cls(files, frozenset(folders))


def group(items: Iterable[str], tree: Tree, lost: bool) -> Group:
    """What one context reached, from its records, in paths `tree` tracks."""
    files: set[str] = set()
    folders: set[str] = set()
    looked: set[str] = set()
    trees: set[str] = set()
    everything = lost
    for item in items:
        kind, _, path = item.partition(":")
        if kind in ("run", "read", "copy"):
            path = source_of(path)
            if path in tree.files:
                files.add(path)
                if kind == "copy":
                    folders.add(posixpath.dirname(path))
            elif path not in tree.folders:
                looked.add(path)
        elif kind == "list" and path in tree.folders:
            folders.add(path)
        elif kind == "hand":
            if path == "":
                everything = True
            elif path in tree.folders:
                trees.add(path)
            elif path in tree.files:
                files.add(path)
                component = capability_of(path)
                if component is not None:
                    trees.add(component)
            else:
                looked.add(path)
    return Group(
        files=frozenset(p for p in files if runs_all(p) is None),
        folders=frozenset(folders),
        looked=frozenset(looked),
        trees=frozenset(trees),
        everything=everything,
    )


def source_of(path: str) -> str:
    """The source a compiled module was compiled from, else `path` itself."""
    folder, name = posixpath.split(path)
    if posixpath.basename(folder) == "__pycache__" and name.endswith(".pyc"):
        return posixpath.join(posixpath.dirname(folder), name.split(".", 1)[0] + ".py")
    return path


def capability_of(path: str) -> str | None:
    """The folder of the capability `path` lies in, or None."""
    parts = path.split("/")
    if path.startswith(f"{CAPABILITIES}/") and len(parts) > 3:
        return "/".join(parts[:3])
    return None


def build(recorded: Recorded, tree: Tree, commit: str) -> ReachMap:
    """The map of `commit` from what its traced run recorded."""
    uses: dict[str, set[str]] = {}
    tests: list[str] = []
    for context, items in recorded.contexts.items():
        uses[context] = {item[len("uses:") :] for item in items if item.startswith("uses:")}
        if TEST in items:
            tests.append(context)
    number: dict[str, int] = {}
    groups: list[Group] = []

    def numbered(context: str) -> int:
        if context not in number:
            number[context] = len(groups)
            groups.append(group(recorded.contexts.get(context, ()), tree, context in recorded.lost))
        return number[context]

    reached: dict[str, list[int]] = {}
    for test in sorted(tests):
        reached[test] = sorted({numbered(c) for c in _closure(test, uses)})
    return ReachMap(commit, groups, reached)


def _closure(context: str, uses: Mapping[str, set[str]]) -> set[str]:
    """`context` and every context it uses, directly or through others."""
    seen: set[str] = set()
    pending = [context]
    while pending:
        found = pending.pop()
        if found in seen:
            continue
        seen.add(found)
        pending += uses.get(found, set()) - seen
    return seen
