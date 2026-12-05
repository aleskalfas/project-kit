"""Which touched files are out of the floor's reach: those the core or an installed
capability owns, such as the ones sync refreshes under `.pkit/`
([software-engineering:DEC-005-floor-of-checks] point 8).

No change of the project's may fix such a file, and a sync that grew one would otherwise
fail the project's next change. So no bundle checks it, and the check states each run how
many touched files it left out so and why.

The question is the lifecycle's, asked of its ownership module in the project's tree,
`.pkit/lifecycle/ownership.py` (`is_synced_copy`), which no consumer re-derives. Where that
module cannot be loaded or cannot answer here, every file under `.pkit/` reads as out of
reach, the reading that never checks what it cannot tell is the project's, and `problem`
says why.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any, Callable

#: The lifecycle's ownership module, relative to the repository's root.
OWNERSHIP = Path(".pkit") / "lifecycle" / "ownership.py"

#: The tree the core and the capabilities keep what they ship in.
METHODOLOGY_TREE = ".pkit/"


class Reach:
    """The floor's reach in the repository at `root`."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.problem = ""
        self._synced: Callable[..., Any] | None = self._load()

    def _load(self) -> Callable[..., Any] | None:
        try:
            spec = importlib.util.spec_from_file_location("_floor_ownership", self.root / OWNERSHIP)
            if spec is None or spec.loader is None:
                raise ImportError("no loader")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        except Exception as exc:  # any failure to load is no answer
            self.problem = f"{OWNERSHIP} cannot be loaded here ({exc})"
            return None
        synced = getattr(module, "is_synced_copy", None)
        if not callable(synced):
            self.problem = f"{OWNERSHIP} has no `is_synced_copy`"
            return None
        return synced

    def out_of_reach(self, path: str) -> bool:
        """Whether the repository path `path` is the core's or a capability's to change."""
        if not path.startswith(METHODOLOGY_TREE):
            return False
        if self._synced is None:
            return True
        try:
            return bool(self._synced(self.root, path))
        except Exception as exc:  # an answer it cannot give is no answer
            self.problem = self.problem or f"{OWNERSHIP} could not answer here ({exc})"
            return True
