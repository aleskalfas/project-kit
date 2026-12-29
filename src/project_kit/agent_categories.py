"""The command's one loader of the tree's check of which agent a grant's category stands
for (ADR-124 point 2).

One module, `.pkit/agents/agent_categories.py`, holds that check and the one test of
whether a deploy refuses a definition. It is propagated neutral code, which the
adapters' scripts load in the project's tree, so the command loads the same file from
the tree it works on rather than keeping a check of its own (ADR-003), beside its
loaders of the reader of tool access, the picker and the reader of overlay values.

A command that cannot reach it refuses that step, as ADR-086 point 5 has it, save the
question the backbone asks before it starts a deploy or a run (`agents_pkit`).
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from types import ModuleType

from project_kit import agent_tool_access

#: Where the agents area puts the module, relative to the project root.
MODULE = Path(".pkit") / "agents" / "agent_categories.py"


def load(target_root: Path, functions: Sequence[str]) -> ModuleType:
    """The module of the tree at *target_root*, holding each of *functions*. Raises
    `agent_tool_access.Unreachable`, naming the side to bring up to date."""
    return agent_tool_access.load_module(
        target_root,
        MODULE,
        "the check of which agent a grant's category stands for",
        (*functions, "CannotTell"),
    )
