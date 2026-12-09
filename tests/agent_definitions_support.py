"""The picker of an agent's definition, the lifecycle's reader of capability
records and the agents area's reader of overlay values, staged into a test's own
tree.

A command asks the picker, `.pkit/agents/definition_source.py`, which definition
of each name is the agent, and the picker reads which capabilities are installed,
their skips and the project's choices through `.pkit/lifecycle/capability_records.py`.
What the overlay gives each category the agent names, it asks the reader of overlay
values, `.pkit/agents/overlay_values.py` (ADR-110 point 1). Each is loaded from the
tree the command works on, or from the release it brings (ADR-087 point 2), so a
test that stands up a tree of its own copies them in.
"""

from __future__ import annotations

import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

#: The modules, relative to a `.pkit/` tree.
MODULES = (
    Path("agents") / "definition_source.py",
    Path("lifecycle") / "capability_records.py",
    Path("agents") / "overlay_values.py",
)


def stage_picker(pkit: Path) -> None:
    """Copy the picker, the records' reader and the reader of overlay values into the
    `.pkit/` tree *pkit*, a project's or a release's."""
    for module in MODULES:
        target = pkit / module
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / ".pkit" / module, target)
