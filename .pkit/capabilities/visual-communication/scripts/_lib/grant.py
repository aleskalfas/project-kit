"""The designer's grant: the paths the agents overlay gives `graphic-designer` through the
capability's category `visual-communication.work` (DEC-030 point 5, COR-073).

- **Read as the deploy reads it.** What the overlay, `.pkit/agents/project/overlay.yaml`,
  gives the category is the answer of the agents area's reader of overlay values,
  `.pkit/agents/overlay_values.py`, the deploy's own reader (COR-075 point 9, ADR-109
  point 1): the top-level value, which the designer's own block under `overrides:`
  replaces, never merged with it, each value the text the overlay writes. A key that is
  absent, or holds no value, gives the category no value: the deploy then skips the
  designer. An overlay that does not read is a `ReadError`, naming why.
- **Paths compared by the one rule.** A path is relative to the repository's top, as the
  lifecycle area's ownership module's rule for comparing a repository path normalises it
  (`repository_path`). A path *covers* a location where it is the location or a folder
  that holds it, as the check of owners reads two paths (ADR-051 point 3), so a pattern
  such as `visual/**` covers no folder. A path lies inside the methodology's folder where
  it is `.pkit` or lies under it.
- **Each module from the tree.** The capability cannot import the backbone (ADR-057 point
  1), so both modules are loaded by the paths this library holds to them, from the tree at
  the root it is given, writing no bytecode beside them.
- **The line to change.** Moving the location names the overlay line a person changes
  with it (`moved_with`). The capability writes nothing in the agents' area: the overlay's
  writers are the backbone's (COR-073 point 4).

Reads only, and needs no network.
"""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

from _lib.reading import ReadError

#: The overlay category the capability declares for its designer's writes, in
#: `package.yaml`'s `write_categories`.
CATEGORY = "visual-communication.work"

#: The one agent that owns the category.
OWNER = "graphic-designer"

#: The agents overlay, relative to the project root (COR-013 point 5).
OVERLAY = ".pkit/agents/project/overlay.yaml"

#: The overlay's block of per-agent values.
OVERRIDES = "overrides"

#: The agents area's reader of overlay values, relative to the project root.
OVERLAY_VALUES = ".pkit/agents/overlay_values.py"

#: The lifecycle area's ownership module, which holds the rule for comparing a repository
#: path, relative to the project root.
OWNERSHIP = ".pkit/lifecycle/ownership.py"

#: The methodology's own folder, where the visual work never lies (DEC-002 point 1).
METHODOLOGY = ".pkit"

#: The overlay's top-level line of the category, in words.
TOP_LINE = f"the `{CATEGORY}:` line of {OVERLAY}"


@dataclass(frozen=True)
class Grant:
    """What the overlay gives the designer's category: the key that gives it, and its
    paths as written, or None where that key holds no value."""

    key: str
    paths: tuple[str, ...] | None

    @property
    def overridden(self) -> bool:
        """Whether the designer's own block gives the value."""
        return self.key != CATEGORY

    @property
    def line(self) -> str:
        """The overlay line that gives the value, in words."""
        if self.overridden:
            return f"`{CATEGORY}` under `{OVERRIDES}.{OWNER}` in {OVERLAY}"
        return TOP_LINE


def granted(root: Path) -> Grant | None:
    """What the overlay at `root` gives the designer's category, as the reader of overlay
    values answers it, or None where no key gives it. Raises ReadError where the overlay,
    or the reader, cannot be read."""
    path = root / OVERLAY
    if not path.is_file() or path.stat().st_size == 0:
        return None  # names nothing, as the reader reads it, so it need not be loaded
    reader = _load(root, OVERLAY_VALUES, "pkit_agents_overlay_values")
    try:
        given: Any = reader.read_file(path).given(OWNER, CATEGORY)
    except reader.DoesNotRead as exc:
        raise ReadError(f"{OVERLAY} does not read: {exc}") from None
    if given.key is None:
        return None
    paths = None if given.values is None else tuple(str(value) for value in given.values)
    return Grant(str(given.key), paths)


def moved_with(root: Path) -> str:
    """The designer's grant at `root` in words, as what a person moves with the location:
    its overlay line, and for the top-level line, the command that moves it while it stays
    as written (COR-073 point 5). The top-level line where the overlay cannot be read."""
    try:
        given = granted(root)
    except (ReadError, OSError):
        given = None
    if given is not None and given.overridden:
        return f"the designer's grant, {given.line}"
    return (
        f"the designer's grant, {TOP_LINE}, which `pkit agents reconcile --write` moves while "
        f"it stays as pkit wrote it"
    )


def relative(root: Path, path: str) -> str | None:
    """`path`, an entry of the grant, relative to the repository's top at `root`, by the
    ownership module's rule for comparing a repository path: `.` for the top itself, None
    for an empty entry or one outside the repository. Raises ReadError where the module
    cannot be loaded."""
    rule: Any = _load(root, OWNERSHIP, "pkit_lifecycle_ownership").repository_path
    found: Any = rule(root, path)
    return None if found is None else str(found)


def _load(root: Path, rel: str, name: str) -> ModuleType:
    """The module at `rel` in the tree at `root`, loaded by path, writing no bytecode
    beside it. Raises ReadError where the tree holds none, or it cannot be loaded."""
    module = root / rel
    spec = importlib.util.spec_from_file_location(name, module)
    if not module.is_file() or spec is None or spec.loader is None:
        raise ReadError(f"the tree holds no {rel}: sync the methodology first")
    loaded = importlib.util.module_from_spec(spec)
    before = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(loaded)
    except Exception as exc:
        raise ReadError(f"{rel} cannot be loaded: {exc}") from None
    finally:
        sys.dont_write_bytecode = before
    return loaded


def covers(rel: str, location: str) -> bool:
    """Whether the repository-relative path `rel` is the location or a folder that holds
    it."""
    return rel in (".", location) or location.startswith(f"{rel}/")


def in_methodology(rel: str) -> bool:
    """Whether the repository-relative path `rel` is the methodology's folder or lies under
    it."""
    return rel == METHODOLOGY or rel.startswith(f"{METHODOLOGY}/")
