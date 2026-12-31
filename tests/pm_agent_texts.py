"""The texts the project-manager agent works by, and how a test reads a part of one: the pm
skill's sub-procedures, the agent's definition and its storyboard."""

from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CAPABILITY = REPO / ".pkit" / "capabilities" / "project-management"
SKILL = CAPABILITY / "skills" / "pm"
LOOP = SKILL / "work-loop.md"
REVIEW_STEP = SKILL / "transition-state.md"
AGENT_FOLDER = CAPABILITY / "agents" / "project-manager"
STORYBOARD = AGENT_FOLDER / "storyboard.md"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def section(text: str, heading: str) -> str:
    """The section under *heading*, up to the next heading of its level or higher."""
    level = len(heading) - len(heading.lstrip("#"))
    after = text.split(f"{heading}\n", 1)[1]
    ends = re.search(rf"(?m)^#{{1,{level}}} ", after)
    return after[: ends.start()] if ends else after


def flat(text: str) -> str:
    """*text* on one line, so a phrase is found wherever its lines break."""
    return " ".join(text.split())
