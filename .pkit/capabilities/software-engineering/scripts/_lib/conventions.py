"""The project's conventions corpus as one commit holds it: each file the agents' overlay
names under `project-conventions` at that commit, with its text there (ADR-116 point 6).

The overlay's values are read by their one reader, `.pkit/agents/overlay_values.py`, as the
core installs it (COR-075 point 9, ADR-110 point 1).
"""

from __future__ import annotations

import posixpath
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from _lib import patterns, tree_module
from _lib.commit_tree import CommitTree, Unresolved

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
    its top level where `agent` is None. The reader is the one installed at `root`."""
    if not tree.holds(OVERLAY):
        return Conventions()
    try:
        reader = tree_module.load(root, OVERLAY_READER, "_agents_overlay_values")
    except Exception as exc:  # any failure to load is no answer
        raise Unresolved(
            f"{OVERLAY_READER} cannot be loaded here ({exc})", "run `pkit sync`"
        ) from exc
    try:
        overlay = reader.read(tree.text(OVERLAY))
    except (reader.DoesNotRead, OSError, UnicodeDecodeError) as exc:
        raise Unresolved(
            f"{OVERLAY} does not read at the commit: {exc}",
            f"mend {OVERLAY}, as `pkit validate` reports it",
        ) from exc
    given = overlay.given(agent, CATEGORY) if agent else overlay.top_level(CATEGORY)
    entries = tuple(given.values or ())
    files: dict[str, str] = {}
    unread: list[tuple[str, str]] = []
    for entry in entries:
        named = _named(entry, tree.files)
        if not named:
            unread.append((entry, "it names no file the commit holds"))
        for path in named:
            try:
                files[path] = tree.text(path)
            except (OSError, UnicodeDecodeError) as exc:
                unread.append((path, f"it cannot be read as text ({exc})"))
    return Conventions(entries, tuple(files.items()), tuple(unread))


def _named(entry: str, files: Sequence[str]) -> list[str]:
    """The commit's files an overlay entry names: the file, each file under the folder, or
    each file the pattern matches."""
    path = posixpath.normpath(entry)
    if any(char in path for char in _GLOB):
        return [file for file in files if patterns.matches(file, path)]
    return [file for file in files if file == path or path == "." or file.startswith(f"{path}/")]
