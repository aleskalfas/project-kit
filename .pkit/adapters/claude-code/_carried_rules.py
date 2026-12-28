"""The project's operational rules, as the runner (`run-agent.py`) passes them (ADR-123).

A run nobody can answer loads no instruction file, so its agent's instructions end with
the text of every loaded rules file that binds. The backbone composes that text and
passes it in the request. The runner reads no rules file itself: it adds the text after
the agent's body, and refuses what it cannot pass (ADR-123 point 5).

The runner's process loads this module by name, from its own folder, under the system
`python3`, so it is standard library only.
"""

from __future__ import annotations

import json
import os
from typing import Any

#: The request's key that holds the text.
KEY = "carried_rules"

#: The bytes at which Linux refuses one argument of a command line, its closing NUL
#: counted. One bound for every platform, so a project's rules start no run on one
#: machine that they refuse on another.
ARGUMENT_LIMIT = 131_072


def request_problem(request: dict[str, Any]) -> str | None:
    """Why a request that must carry the rules does not, or None."""
    if KEY not in request:
        return (
            "the request holds no carried rules, as an older backbone sends it, so the agent "
            "would work without the project's operational rules. Bring the backbone up to date: "
            "run a pkit no older than this adapter (ADR-123 point 5)"
        )
    carried = request[KEY]
    if not isinstance(carried, str) or not carried.strip():
        return "the request's carried rules are empty, or not text (ADR-123 point 5)"
    return None


def added_to(definition: dict[str, Any], carried: str) -> dict[str, Any]:
    """The agent's checked definition with its instructions ended by *carried*, the body
    before it whole (ADR-123 point 1)."""
    return {**definition, "prompt": f"{definition['prompt']}\n\n{carried}"}


def argument(agents: dict[str, Any]) -> str:
    """The definitions *agents* as the command line carries them, a character outside
    ASCII as it is, so a project's language does not cost it the room."""
    return json.dumps(agents, ensure_ascii=False)


def argument_problem(text: str) -> str | None:
    """Why the command line cannot carry *text* as one argument, or None."""
    try:
        size = len(os.fsencode(text))
    except UnicodeEncodeError as exc:
        return (
            "the agent's definition, with the project's operational rules in it, holds a "
            f"character the command line cannot carry: {exc.reason} "
            "(ADR-123 point 5)"
        )
    if size < ARGUMENT_LIMIT:
        return None
    return (
        "the agent's definition, with the project's operational rules in it, is "
        f"{size} bytes on the command line, and one argument stays under {ARGUMENT_LIMIT}. "
        "Shorten the agent's instructions or the rules files (ADR-123 point 5)"
    )
