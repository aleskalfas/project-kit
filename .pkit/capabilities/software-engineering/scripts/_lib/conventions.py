"""The project's conventions corpus as one commit holds it: each file the agents' overlay
names under `project-conventions` at that commit, with its text there (ADR-116 point 6).

The overlay's values are read by their one reader, `.pkit/agents/overlay_values.py`, and
each is compared with the commit's paths by the one rule for comparing paths, the ownership
module's, both as the core installs them (COR-075 point 9, ADR-110 point 1).
"""

from __future__ import annotations

import posixpath
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import patterns, tree_module
from _lib.commit_tree import CommitTree, Unresolved
from _lib.reach import OWNERSHIP

#: The overlay that names the corpus, its reader, and the category.
OVERLAY = ".pkit/agents/project/overlay.yaml"
OVERLAY_READER = Path(".pkit") / "agents" / "overlay_values.py"
CATEGORY = "project-conventions"

_GLOB = "*?"


@dataclass(frozen=True)
class Conventions:
    """The project's conventions at the commit: the entries the overlay names, each file they
    name with its text, and each entry or file that gives none, with why."""

    entries: tuple[str, ...] = ()
    files: tuple[tuple[str, str], ...] = ()
    unread: tuple[tuple[str, str], ...] = ()


def read(root: Path, tree: CommitTree, agent: str | None) -> Conventions:
    """The project's conventions at the commit, as its overlay names them for `agent`, or at
    its top level where `agent` is None. The reader of the overlay, and the rule for
    comparing paths, are those installed at `root`."""
    if not tree.holds(OVERLAY):
        return Conventions()
    reader = _installed(root, OVERLAY_READER, "_agents_overlay_values")
    try:
        overlay = reader.read(tree.text(OVERLAY))
    except (reader.DoesNotRead, OSError, UnicodeDecodeError) as exc:
        raise Unresolved(
            f"{OVERLAY} does not read at the commit: {exc}",
            f"mend {OVERLAY}, as `pkit validate` reports it",
        ) from exc
    given = overlay.given(agent, CATEGORY) if agent else overlay.top_level(CATEGORY)
    entries = tuple(given.values or ())
    if not entries:
        return Conventions()
    rule = _installed(root, OWNERSHIP, "_lifecycle_ownership").repository_path
    files: dict[str, str] = {}
    unread: list[tuple[str, str]] = []
    for entry in entries:
        named = _named(entry, tree.files, lambda path: rule(root, path))
        if not named:
            unread.append((entry, "it names no file the commit holds"))
        for path in named:
            try:
                files[path] = tree.text(path)
            except (OSError, UnicodeDecodeError) as exc:
                unread.append((path, f"it cannot be read as text ({exc})"))
    return Conventions(entries, tuple(files.items()), tuple(unread))


def _installed(root: Path, path: Path, name: str) -> Any:
    """The core's module at `path`, as installed at `root`."""
    try:
        return tree_module.load(root, path, name)
    except Exception as exc:  # any failure to load is no answer
        raise Unresolved(f"{path} cannot be loaded here ({exc})", "run `pkit sync`") from exc


def _named(entry: str, files: Sequence[str], rule: Callable[[str], str | None]) -> list[str]:
    """The commit's files an overlay entry names: the file, each file under the folder, or
    each file the pattern matches. `rule` gives a path from the repository's root, or None
    for one outside the repository. It normalises no pattern."""
    if any(char in entry for char in _GLOB):
        pattern = posixpath.normpath(entry)
        return [file for file in files if patterns.matches(file, pattern)]
    path = rule(entry)
    if path is None:
        return []
    return [file for file in files if file == path or path == "." or file.startswith(f"{path}/")]
