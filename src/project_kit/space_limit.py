"""The size a clone's worktrees and agent workspace may take, `cleanup.space-limit`
(COR-084 point 3; ADR-121 point 12; ADR-127 point 3).

Two readers ask for it, and a fault means another thing to each:

- **the removal** reads it at the default branch's tip (`declared`), where a value that is
  no size gives no limit, so nothing goes on a guess;
- **the warning** reads it in the working tree as any key is read (`in_working_tree`),
  where such a value reads as the default, since a warning removes nothing.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from project_kit.project_config import read_config
from project_kit.workspace_usage import parse_size

_KEY = "space-limit"


@dataclass(frozen=True)
class SpaceLimit:
    """A limit in bytes, and as it is written."""

    size: int
    written: str


#: The limit where the project sets none (COR-078 point 10).
DEFAULT = SpaceLimit(5 * 10**9, "5GB")


def declared(config: Mapping[str, Any]) -> SpaceLimit | str:
    """The limit `config` holds, the default where it holds none, or why it does not read."""
    block = config.get("cleanup", {})
    if not isinstance(block, Mapping):
        return "`cleanup` is not a mapping"
    entries = cast(Mapping[str, object], block)
    if _KEY not in entries:
        return DEFAULT
    raw = entries[_KEY]
    size = parse_size(raw)
    if size is None:
        return f"`cleanup.{_KEY}` is {raw!r}, which is not a size such as `5GB`"
    return SpaceLimit(size, str(raw))


def in_working_tree(root: Path) -> SpaceLimit:
    """The limit the working tree's configuration holds; a fault reads as the default."""
    found = declared(read_config(root))
    return DEFAULT if isinstance(found, str) else found
