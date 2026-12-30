"""What a deployed copy says of the agents its grant reaches through a category (COR-079
point 4, ADR-124 point 5).

A definition may grant the tool that starts an agent narrowed to an *agent category*, as in
`Agent(<product.sketcher>)`. The agents area's check (`.pkit/agents/agent_categories.py`)
answers which agent each category stands for, or none and why. This module turns those
answers into what the deploy's resolver writes, and decides nothing of its own:

- the tool access of the copy (`written_access`), where a tool that starts an agent has
  one entry naming every agent the grant gives, so nothing rests on how Claude Code reads
  the same tool given twice;
- the paragraph of the statement that opens the copy's instructions (`shown`);
- what the deploy warns of (`warnings`).
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from types import ModuleType
from typing import Any

#: What opens a warning of this module, after the resolver's own prefix. The agent runner
#: holds the same words, and a test holds the two equal: such a warning drops nothing the
#: run passes, so the run goes on.
WARNING = "agent category "

#: The words before the block that shows each category's agent, or why there is none.
OPENING = (
    "**Agents your grant reaches through a category.** For each category below, your grant "
    "lets you start the agent shown, or `null` and the reason it lets you start none. Where a "
    "person asks for the work of such an agent and your grant reaches none, tell them the "
    "category's value, the reason, and that another candidate is appointed with `pkit agents "
    "appoint <category> <agent>`: offer to do it on their yes, where you may run it. Never "
    "start another agent in its place."
)

_UNDECLARED_TOOL = "the adapter does not declare its tool as one that starts an agent"


def written_access(
    reader: ModuleType, access: Any, declaration: Any, held: Iterable[Any], answers: Iterable[Any]
) -> Any:
    """The tool access a copy is written with, from its definition's *access* as *reader*
    read it, which the harness of *declaration* was found to enforce.

    *held* are the access's entries whose whole argument is a category's placeholder, and
    *answers* the check's answer for each category. No entry holding a placeholder is
    written. A tool that starts an agent gets one entry, in the place of its first, naming
    the agents the grant names and then those its categories stand for. Where the grant
    names a category, that entry is never the tool whole, even where the grant gives the
    tool whole beside it: whole, it would give every agent. A withheld list names no
    category and is written as it was read.
    """
    if access.form != reader.GRANT:
        return access
    category_of = {each.entry: each.category for each in held}
    agent_of = {answer.category: answer.agent for answer in answers}
    entries: list[Any] = []
    merged: set[str] = set()
    for entry in access.entries:
        tool = declaration.starting_tool(entry.tool)
        if tool is None:
            if entry not in category_of:
                entries.append(entry)
        elif entry.tool not in merged:
            merged.add(entry.tool)
            same = [other for other in access.entries if other.tool == entry.tool]
            entries.extend(_one_entry(reader, tool, same, category_of, agent_of))
    return access._replace(entries=tuple(entries))


def _one_entry(
    reader: ModuleType,
    tool: Any,
    entries: list[Any],
    category_of: Mapping[Any, str],
    agent_of: Mapping[str, str | None],
) -> list[Any]:
    """The *entries* of one starting *tool* as one that names every agent they give."""
    named = [entry for entry in entries if entry not in category_of]
    narrowed = [entry for entry in named if entry.argument is not None]
    if len(named) == len(entries) and len(narrowed) < len(named):
        return named  # the author gives the tool whole, and names no category
    names = [name for entry in narrowed for name in tool.names(entry.argument)]
    names += [agent_of[category_of[entry]] for entry in entries if entry in category_of]
    given = list(dict.fromkeys(name for name in names if name is not None))
    if not given:
        return []
    if not tool.narrows(len(given)):
        return narrowed  # each was measured to hold alone, and several names were not
    separator = tool.separators[0] if len(given) > 1 else ""
    return [reader.Entry(tool.tool, separator.join(given))]


def warnings(access: Any, held: Iterable[Any], answers: Iterable[Any]) -> list[str]:
    """What the deploy warns of: each category that gets no agent in the grant though the
    project chose one, or whose tool starts none, with why; and each category beside its
    tool given whole, which the copy narrows all the same."""
    found = [
        f"{WARNING}<{answer.category}> gets no entry in the grant: "
        f"{answer.why if answer.recorded else _UNDECLARED_TOOL}"
        for answer in answers
        if answer.agent is None and (answer.part is not None or not answer.recorded)
    ]
    whole = {entry.tool for entry in access.entries if entry.argument is None}
    found += [
        f"{WARNING}<{each.category}> narrows `{each.entry.tool}`, which the grant also gives "
        "whole, so the grant is written with the agents it names alone"
        for each in held
        if each.starts_agent and each.entry.tool in whole
    ]
    return found


def shown(answers: Iterable[Any]) -> str:
    """The block of the statement, as indented JSON: for each agent category, the agent the
    grant lets its holder start, or null and the reason."""
    outcomes = {
        answer.category: (
            {"agent": answer.agent}
            if answer.agent is not None
            else {"agent": None, "reason": answer.why}
        )
        for answer in answers
        if answer.recorded
    }
    return json.dumps(outcomes, ensure_ascii=False, indent=2)
