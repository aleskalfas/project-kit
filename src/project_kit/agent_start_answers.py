"""What an adapter answers of the three requirements a narrowed start of agents rests on,
and where its declaration of tool access says more, or less, than those answers
(COR-079 points 5 and 6; ADR-124 point 4).

An adapter says twice how far its harness holds an agent to the agents its grant names:
in its declaration of tool access, which the deploy acts on, and in its support
declaration, which records what was measured and on which versions. `contradictions`
finds where the two disagree, and `in_words` says an answer to a person.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any, cast

from project_kit import harness_support

#: A whole session's agent, granted a tool that starts an agent narrowed to names,
#: starts no other: the measurement the declaration of tool access rests on.
SESSION_NARROWED = "session-agent-start-narrowed"
#: The same for a helper another agent started.
HELPER_NARROWED = "helper-start-narrowed"
#: An agent started by a name runs the copy the deploy wrote under it.
STARTED_IS_DEPLOYED = "started-agent-is-deployed"
#: The three, in the order a report names them (COR-079 point 6).
REQUIREMENTS = (SESSION_NARROWED, HELPER_NARROWED, STARTED_IS_DEPLOYED)

#: The key of an answer to `SESSION_NARROWED` that says how many agents one argument
#: named where the narrowing was measured to hold, and its value for several.
_AGENTS_NAMED = "agents_named"
_SEVERAL = "several"


def in_words(target_root: Path, adapter: str, requirement: str) -> str:
    """*adapter*'s answer to *requirement* with the harness versions it was measured on,
    or `unanswered`."""
    try:
        answer = _answer(target_root, adapter, requirement)
    except harness_support.SupportError as exc:
        return f"cannot be told: {exc}"
    if answer is None:
        return "unanswered"
    versions: Any = answer.get("harness_versions")
    if versions == harness_support.UNBOUNDED:
        measured = "on every version"
    elif versions:
        low, high = cast("list[Any]", versions)
        measured = f"on version {low}" if low == high else f"on versions {low} to {high}"
    else:
        measured = "on no version yet"
    count = {"one": "one agent", _SEVERAL: "several agents"}.get(str(answer.get(_AGENTS_NAMED)))
    named = f", for {count} named" if count else ""
    return f"{answer.get('grade')} {measured}{named}"


def contradictions(target_root: Path, adapter: str, declaration: Any) -> list[str]:
    """Each way *adapter*'s *declaration* of tool access, as the tree's reader gives it,
    says otherwise than its support declaration of how far a tool that starts an agent is
    narrowed to the agents a grant names."""
    tools: tuple[Any, ...] = declaration.starting_tools
    if not tools:
        return []
    try:
        answer = _answer(target_root, adapter, SESSION_NARROWED) or {}
        one = harness_support.answers_achievable(target_root, adapter, SESSION_NARROWED)
    except harness_support.SupportError as exc:
        return [
            f"the {adapter} adapter names tools that start an agent, and its support "
            f"declaration, which says what was measured of them, cannot be read ({exc})"
        ]
    several = one and answer.get(_AGENTS_NAMED) == _SEVERAL
    found: list[str] = []
    for tool in tools:
        for holds, measured, named in (
            (tool.one, one, "one agent"),
            (tool.several, several, "several agents"),
        ):
            if holds == measured:
                continue
            found.append(
                f"the {adapter} adapter's declaration of tool access says that `{tool.tool}` is "
                + (
                    f"narrowed to {named}, while its support declaration does not answer "
                    f"`{SESSION_NARROWED}` as achievable for {named} on any version. A grant "
                    "would then reach what nobody measured"
                    if holds
                    else f"not narrowed to {named}, while its support declaration answers "
                    f"`{SESSION_NARROWED}` as achievable for {named}. A grant is then refused "
                    "that its harness holds"
                )
                + ": bring both to what the measurement found (COR-079 point 5)."
            )
            break
    return found


def _answer(target_root: Path, adapter: str, requirement: str) -> Mapping[str, Any] | None:
    document = harness_support.load_declaration(target_root, adapter) or {}
    answers: Any = document.get("requirements") or {}
    answer: Any = cast("Mapping[str, Any]", answers).get(requirement)
    return cast("Mapping[str, Any]", answer) if isinstance(answer, Mapping) else None
