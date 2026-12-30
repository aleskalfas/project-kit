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

The Claude Code adapter's resolver loads more of the tree: the reader of tool access,
the check of an agent category with its one test of a deploy's refusal, and the
lifecycle's ownership module (`stage_resolver`).
"""

from __future__ import annotations

import shutil
from collections.abc import Iterable
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

#: The modules, relative to a `.pkit/` tree.
MODULES = (
    Path("agents") / "definition_source.py",
    Path("lifecycle") / "capability_records.py",
    Path("agents") / "overlay_values.py",
)

#: What the resolver loads of a `.pkit/` tree beside those.
RESOLVER_LOADS = (
    Path("agents") / "tool_access.py",
    Path("agents") / "agent_categories.py",
    Path("lifecycle") / "ownership.py",
)

#: The resolver, the modules it imports from its own folder, and the adapter's
#: declaration of tool access beside them.
RESOLVER_FILES = (
    "_resolve_agent.py",
    "_agent_candidates.py",
    "_agent_reach.py",
    "tool-access.json",
)


def stage_picker(pkit: Path) -> None:
    """Copy the picker, the records' reader and the reader of overlay values into the
    `.pkit/` tree *pkit*, a project's or a release's."""
    _copy(pkit, MODULES)


def stage_resolver(pkit: Path) -> None:
    """Copy the Claude Code adapter's resolver, its declaration of tool access and all
    they load into the `.pkit/` tree *pkit*."""
    adapter = Path("adapters") / "claude-code"
    _copy(pkit, (*MODULES, *RESOLVER_LOADS, *(adapter / name for name in RESOLVER_FILES)))


def _copy(pkit: Path, files: Iterable[Path]) -> None:
    for file in files:
        target = pkit / file
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / ".pkit" / file, target)
